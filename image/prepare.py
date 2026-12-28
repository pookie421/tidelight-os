"""Build Tidelight packages and verify the assembled hybrid live image."""

from argparse import ArgumentParser
from hashlib import md5, sha256
from os import O_DIRECTORY, O_RDONLY, close, fsync, link, open as open_fd
from pathlib import Path
import re
import shutil
from struct import unpack_from
from subprocess import CalledProcessError, check_output
import sys
import tarfile
from zlib import crc32


PACKAGES = {
    "tidelight-desktop": ("overlay", "desktop", "Tidelight OS desktop and distribution defaults"),
    "tidelight-live": ("image/live", "live", "Tidelight OS live installer"),
    "tidelight-wayland": ("image/wayland", "wayland", "Prism session for Hyprland"),
}
MEDIA_FILES = (
    ".disk/info",
    "boot/grub/grub.cfg",
    "casper/vmlinuz",
    "casper/initrd",
    "casper/filesystem.manifest",
    "casper/filesystem.size",
    "casper/filesystem.squashfs",
)


def digest_file(path, digest):
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def display_wallpapers(destination):
    """Precompute desktop-sized versions so xfdesktop needn't decode 36 MP per switch."""
    import gi
    gi.require_version("GdkPixbuf", "2.0")
    from gi.repository import GdkPixbuf

    share = destination / "usr/share"
    output = share / "tidelight/hd"
    output.mkdir(exist_ok=True)
    for name in ("prism.jpg", "prism-light.jpg"):
        source = share / "backgrounds/tidelight" / name
        bitmap = GdkPixbuf.Pixbuf.new_from_file_at_scale(str(source), -1, 1280, True)
        if bitmap.get_height() != 1280 or bitmap.get_width() < 1920:
            raise ValueError(f"Unexpected wallpaper size for {name}")
        bitmap.savev(str(output / name), "jpeg", ["quality"], ["95"])


def install_cursors(project, destination):
    # Preserve Linux aliases even when the source checkout was unzipped on Windows.
    archive = project / "image/artwork/Bibata-Modern-Ice.tar.xz"
    if digest_file(archive, sha256()) != "a68cae60c4dc706350e194ebc91c5fe48bc7bc9d59e119555834a2a7ee5078ef":
        raise ValueError("Unexpected Bibata cursor archive")
    with tarfile.open(archive) as pack:
        pack.extractall(destination / "usr/share/icons", filter="data")


def package(project, destination, name, version, native=None):
    source, seed, description = PACKAGES[name]
    shutil.copytree(
        project / source,
        destination,
        symlinks=True,
        ignore=shutil.ignore_patterns(".DS_Store", "__pycache__", "*.pyc", "*.pyo"),
    )
    architecture = "all"
    if native:
        # ELF64, little endian, shared object, x86-64. Never package a
        # developer's macOS or ARM test build.
        with native.open("rb") as stream:
            header = stream.read(20)
        if (name != "tidelight-desktop" or header[:6] != b"\x7fELF\x02\x01" or
                header[16:20] != b"\x03\x00\x3e\x00"):
            raise ValueError("Expected an amd64 Linux shared object for tidelight-desktop")
        architecture = "amd64"
        shutil.copy2(native, destination / "usr/lib/tidelight/desktop-fast.so")
    control_dir = destination / "DEBIAN"
    control_dir.mkdir()
    scripts = project / "image/debian" / name
    if scripts.is_dir():
        for path in scripts.iterdir():
            shutil.copy2(path, control_dir / path.name)

    dependencies = []
    if name == "tidelight-live":
        dependencies.append(f"tidelight-desktop (= {version})")
    for line in (project / "image" / f"{seed}.packages").read_text(encoding="utf-8").splitlines():
        dependency = line.split("#", 1)[0].strip()
        if dependency:
            if not re.fullmatch(r"[a-z0-9][a-z0-9+.-]+", dependency) or dependency in dependencies:
                raise ValueError(f"invalid or duplicate {seed} package: {dependency}")
            if name == "tidelight-wayland" and dependency == "hyprland":
                # Tidelight uses the Resolute Hyprlang window rule grammar.
                dependencies.extend(["hyprland (>= 0.53.3)", "hyprland (<< 0.54)"])
            else:
                dependencies.append(dependency)
    if not dependencies:
        raise ValueError(f"{seed} package list is empty")

    (control_dir / "control").write_text(
        f"Package: {name}\nVersion: {version}\nArchitecture: {architecture}\n"
        "Section: misc\nPriority: optional\nMaintainer: Tidelight OS contributors\n"
        f"Depends: {', '.join(dependencies)}\nDescription: {description}\n",
        encoding="utf-8",
    )
    copyright_dir = destination / "usr/share/doc" / name
    copyright_dir.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(project / "LICENSE", copyright_dir / "copyright")
    if name == "tidelight-desktop":
        install_cursors(project, destination)
        with (copyright_dir / "copyright").open("a") as stream:
            stream.write("\n" + (copyright_dir / "artwork").read_text())


def media(tree):
    lines = []
    for name in MEDIA_FILES:
        digest = digest_file(tree / name, md5(usedforsecurity=False))
        lines.append(f"{digest}  ./{name}")
    (tree / "md5sum.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")


def verify_gpt(image):
    # For USB use, the backup table must describe the last physical sector.
    sector_size = 512
    sectors, trailing = divmod(image.stat().st_size, sector_size)
    if trailing or sectors < 3:
        raise ValueError("invalid ISO sector geometry")
    last_lba = sectors - 1
    with image.open("rb") as stream:
        for lba, backup in ((1, last_lba), (last_lba, 1)):
            stream.seek(lba * sector_size)
            sector = stream.read(sector_size)
            if sector[:8] != b"EFI PART" or unpack_from("<QQ", sector, 24) != (lba, backup):
                raise ValueError("GPT primary and backup sector locations do not match the ISO")
            size, expected = unpack_from("<II", sector, 12)
            if not 92 <= size <= sector_size:
                raise ValueError("invalid GPT header size")
            header = bytearray(sector[:size])
            header[16:20] = bytes(4)
            if crc32(header) != expected:
                raise ValueError("invalid GPT header checksum")


def verify(image, tree, extracted):
    files = (*MEDIA_FILES, "md5sum.txt")
    command = [
        "xorriso", "-abort_on", "FAILURE", "-indev", str(image),
        "-report_el_torito", "plain", "-report_system_area", "plain", "-osirrox", "on",
    ]
    for name in files:
        path = extracted / name
        path.parent.mkdir(parents=True, exist_ok=True)
        command.extend(("-extract", f"/{name}", str(path)))
    report = check_output(command, text=True)
    for platform in ("BIOS", "UEFI"):
        if not re.search(rf"El Torito boot img\s*:\s*\d+\s+{platform}\s+y\b", report):
            raise ValueError(f"the ISO is missing a {platform} boot entry")
    system_area = next((line for line in report.splitlines() if "System area summary" in line), "")
    if "MBR" not in system_area or "GPT" not in system_area or "GPT backup problems" in report:
        raise ValueError("the ISO is missing valid hybrid USB boot structures")
    verify_gpt(image)

    for name in files:
        if digest_file(tree / name, sha256()) != digest_file(extracted / name, sha256()):
            raise ValueError(f"embedded ISO file differs from the staged version: {name}")
    root = extracted / "casper/filesystem.squashfs"
    release = check_output(["unsquashfs", "-cat", str(root), "usr/lib/os-release"], text=True)
    version = re.search(r'^VERSION_ID="([0-9.]+)"$', release, re.MULTILINE)
    if not version or not re.search(r"^ID=tidelight$", release, re.MULTILINE):
        raise ValueError("the bootable root filesystem has the wrong distribution identity")
    build_id = re.search(r'^BUILD_ID="([a-z0-9]+)"$', release, re.MULTILINE)
    expected = version[1] + (f"~{build_id[1]}" if build_id else "")
    revision = re.search(r'^TIDELIGHT_REVISION="([0-9]+)"$', release, re.MULTILINE)
    if revision:
        expected += "-" + revision[1]
    manifest = (extracted / "casper/filesystem.manifest").read_text(encoding="utf-8").splitlines()
    for name in PACKAGES:
        if f"{name} {expected}" not in manifest:
            raise ValueError(f"the bootable image does not contain {name} at version {expected}")
    print("Verified BIOS/UEFI boot metadata, embedded checksums, and Tidelight root filesystem.")


def publish(image, output):
    sidecar = image.with_suffix(".sha256")
    name = output.name
    with image.open("rb") as stream:
        fsync(stream.fileno())
    digest = digest_file(image, sha256())
    if "\\" in name or "\n" in name:
        digest = "\\" + digest
        name = name.replace("\\", "\\\\").replace("\n", "\\n")
    with sidecar.open("w", encoding="utf-8") as stream:
        stream.write(f"{digest}  {name}\n")
        stream.flush()
        fsync(stream.fileno())

    # Publish the checksum first so an advertised ISO is always verifiable.
    link(sidecar, output.with_name(output.name + ".sha256"))
    link(image, output)
    directory = open_fd(output.parent, O_RDONLY | O_DIRECTORY)
    try:
        fsync(directory)
    finally:
        close(directory)


def main():
    parser = ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    packaging = commands.add_parser("package")
    packaging.add_argument("project", type=Path)
    packaging.add_argument("destination", type=Path)
    packaging.add_argument("name", choices=PACKAGES.keys())
    packaging.add_argument("version")
    packaging.add_argument("--native", type=Path)
    commands.add_parser("wallpapers").add_argument("destination", type=Path)
    commands.add_parser("media").add_argument("tree", type=Path)
    verification = commands.add_parser("verify")
    verification.add_argument("image", type=Path)
    verification.add_argument("tree", type=Path)
    verification.add_argument("extracted", type=Path)
    publication = commands.add_parser("publish")
    publication.add_argument("image", type=Path)
    publication.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "package":
            package(args.project, args.destination, args.name, args.version, args.native)
        elif args.command == "wallpapers":
            display_wallpapers(args.destination)
        elif args.command == "media":
            media(args.tree)
        elif args.command == "verify":
            verify(args.image, args.tree, args.extracted)
        else:
            publish(args.image, args.output)
    except (CalledProcessError, OSError, ValueError) as error:
        print(f"Image preparation failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
