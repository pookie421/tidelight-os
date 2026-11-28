"""Prepare the files that Tidelight adds to its pinned Xubuntu live image."""

from argparse import ArgumentParser
from fcntl import LOCK_EX, flock
from hashlib import md5, sha256
from os import link
from pathlib import Path
import re
import shutil
from struct import unpack_from
from subprocess import run
import sys
from zlib import crc32


LAYERS = ("minimal", "minimal.standard", "minimal.standard.live")
SUFFIX = "tidelight"
LIVE_LAYER = f"{LAYERS[-1]}.{SUFFIX}.squashfs"
GRUB_CONFIGS = ("boot/grub/grub.cfg", "boot/grub/loopback.cfg")
INSTALL_SOURCES = "casper/install-sources.yaml"
CHECKSUMS = "md5sum.txt"
SECTOR_SIZE = 512


def file_sha256(path):
    digest = sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def verify_base(path, size, digest):
    print("Verifying the pinned Xubuntu base ISO.", flush=True)
    if not path.is_file():
        raise ValueError(f"base ISO does not exist: {path}")
    if path.stat().st_size != size or file_sha256(path) != digest:
        raise ValueError(f"base ISO does not match the official image: {path}")


def cached_base(path, size, digest, url):
    if path.is_file():
        verify_base(path, size, digest)
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.with_suffix(".iso.lock").open("a") as lock:
        flock(lock, LOCK_EX)
        if path.is_file():
            verify_base(path, size, digest)
            return

        partial = path.with_suffix(".iso.part")
        if partial.is_symlink() or (partial.exists() and not partial.is_file()):
            raise ValueError(f"download path must be a regular file: {partial}")
        for _ in range(3):
            available = partial.stat().st_size if partial.exists() else 0
            if available >= size:
                break
            if not shutil.which("curl"):
                raise ValueError("curl is required to download the base ISO")
            if available:
                print(f"Resuming the Xubuntu download at {available // (1024 * 1024)} MiB.", flush=True)
            else:
                print(f"Downloading the official {path.name}.", flush=True)
            progress = ["--progress-bar"] if sys.stderr.isatty() else ["--silent", "--show-error"]
            transfer = run(
                [
                    "curl", "--disable", "--fail", "--location",
                    "--proto", "=https", "--proto-redir", "=https", "--connect-timeout", "20",
                    "--speed-limit", "1", "--speed-time", "45",
                    "--continue-at", "-", "--output", str(partial), *progress, url,
                ],
                pass_fds=(lock.fileno(),),
            )
            if transfer.returncode == 0:
                break
            if transfer.returncode not in {5, 6, 7, 18, 22, 28, 52, 55, 56, 92}:
                break

        if not partial.exists() or partial.stat().st_size < size:
            raise ValueError(f"download incomplete. Run the build again to resume from {partial}")
        try:
            verify_base(partial, size, digest)
        except ValueError:
            partial.unlink()
            raise ValueError("downloaded base image failed verification. Run the build again for a fresh copy") from None
        partial.replace(path)


def publish(image, output):
    sidecar = image.with_suffix(".sha256")
    name = output.name
    digest = file_sha256(image)
    if "\\" in name or "\n" in name:
        digest = "\\" + digest
        name = name.replace("\\", "\\\\").replace("\n", "\\n")
    sidecar.write_text(f"{digest}  {name}\n", encoding="utf-8")

    # The final ISO only appears after the checksum is ready. Link rather than
    # copy so a build never needs a second allocation for the completed image.
    link(sidecar, output.with_name(output.name + ".sha256"))
    link(image, output)


def upstream_files():
    yield from GRUB_CONFIGS
    yield INSTALL_SOURCES
    yield CHECKSUMS
    yield "casper/vmlinuz"
    for name in LAYERS:
        yield f"casper/{name}.manifest.full"


def volume_date(image):
    # Keep the source filesystem UUID used by embedded GRUB boot logic.
    with image.open("rb") as stream:
        stream.seek(16 * 2048)
        descriptor = stream.read(2048)
    if descriptor[:7] != b"\x01CD001\x01" or not descriptor[813:829].isdigit():
        raise ValueError("the base ISO has an invalid primary volume descriptor")
    return descriptor[813:829].decode("ascii")


def verify_disk_geometry(image):
    # A USB writer uses the physical file length, including any trailing padding.
    sectors, remainder = divmod(image.stat().st_size, SECTOR_SIZE)
    if remainder or sectors < 3:
        raise ValueError("the generated ISO has an invalid disk size")
    last_lba = sectors - 1
    with image.open("rb") as stream:
        for lba, alternate_lba in ((1, last_lba), (last_lba, 1)):
            stream.seek(lba * SECTOR_SIZE)
            header = stream.read(SECTOR_SIZE)
            if header[:8] != b"EFI PART" or unpack_from("<QQ", header, 24) != (lba, alternate_lba):
                raise ValueError("the generated ISO GPT headers do not match the image boundaries")
            size, expected_crc = unpack_from("<II", header, 12)
            if not 92 <= size <= SECTOR_SIZE:
                raise ValueError("the generated ISO has an invalid GPT header size")
            header = bytearray(header[:size])
            header[16:20] = bytes(4)
            if crc32(header) != expected_crc:
                raise ValueError("the generated ISO has a damaged GPT header")


def read_kernel_release(kernel):
    # The x86 boot protocol stores kernel_version relative to the setup header.
    with kernel.open("rb") as stream:
        header = stream.read(0x210)
        if header[0x1FE:0x200] != b"\x55\xaa" or header[0x202:0x206] != b"HdrS":
            raise ValueError("the base ISO does not contain an x86 Linux boot image")
        version_offset, = unpack_from("<H", header, 0x20E)
        stream.seek(0x200 + version_offset)
        version = re.match(rb"7\.[0-9]+\.[0-9]+[-.\w]*\s", stream.read(256))
    if version is None:
        raise ValueError("the base ISO kernel is outside the required Linux 7.x series")
    return version.group().strip().decode("ascii")


def patch_grub(text):
    if "layerfs-path=" in text:
        raise ValueError("the base ISO uses an unexpected GRUB layer argument")
    kernel_lines = re.compile(r"^([ \t]*linux[ \t]+/casper/vmlinuz)([ \t]+[^\n]+)", re.MULTILINE)
    entries = kernel_lines.findall(text)
    if len(entries) != 2 or sum("nomodeset" in args.split() for _, args in entries) != 1:
        raise ValueError("the base ISO has an unexpected GRUB boot menu layout")

    def boot_arguments(match):
        command, arguments = match.groups()
        if "nomodeset" in arguments.split():
            arguments = re.sub(r"[ \t]+(?:quiet|splash)(?=[ \t]|$)", "", arguments)
        return f"{command} layerfs-path={LIVE_LAYER}{arguments}"

    return kernel_lines.sub(boot_arguments, text).replace(
        "Try or Install Xubuntu", "Try or Install Tidelight OS"
    ).replace("Xubuntu (safe graphics)", "Tidelight OS (safe graphics)")


def patch_installer(text, layer_size):
    # Subiquity's two fsimage-layered entries retain their original source IDs.
    def update_source(match):
        name, size = match.groups()
        return f"  path: {name}.{SUFFIX}.squashfs\n  size: {int(size) + layer_size}"

    result, count = re.subn(
        r"^  path: (minimal(?:\.standard)?)\.squashfs\n  size: (\d+)$",
        update_source,
        text,
        flags=re.MULTILINE,
    )
    if count != 2 or result.count("type: fsimage-layered") != 2:
        raise ValueError("the base ISO has an unexpected Subiquity source catalog")
    return result.replace("Xubuntu Minimal", "Tidelight OS Minimal").replace(
        "Xubuntu Desktop", "Tidelight OS Desktop"
    )


def write_media_checksums(original, patches):
    # Casper's media check uses MD5 for corruption detection. The base and final
    # ISO files are separately verified or accompanied by SHA-256.
    replacements = {}
    for path in patches.rglob("*"):
        if path.is_file():
            name = path.relative_to(patches).as_posix()
            replacements[f"./{name}"] = md5(path.read_bytes(), usedforsecurity=False).hexdigest()

    lines = []
    for line in original.splitlines():
        name = line[34:]
        if name in replacements:
            line = f"{replacements.pop(name)}  {name}"
        lines.append(line)
    lines.extend(f"{digest}  {name}" for name, digest in sorted(replacements.items()))
    (patches / CHECKSUMS).write_text("\n".join(lines) + "\n", encoding="utf-8")


def prepare(upstream, patches, overlay, squashfs):
    version = read_kernel_release(upstream / "casper/vmlinuz")
    layer_size = sum(path.stat().st_size for path in overlay.rglob("*")
                     if path.name != ".DS_Store" and not path.is_symlink() and path.is_file())

    (patches / "boot/grub").mkdir(parents=True)
    (patches / "casper").mkdir()
    for name in GRUB_CONFIGS:
        content = (upstream / name).read_text(encoding="utf-8")
        (patches / name).write_text(patch_grub(content), encoding="utf-8")

    sources = (upstream / INSTALL_SOURCES).read_text(encoding="utf-8")
    (patches / INSTALL_SOURCES).write_text(patch_installer(sources, layer_size), encoding="utf-8")

    for name in LAYERS:
        full_manifest = upstream / f"casper/{name}.manifest.full"
        packages = full_manifest.read_text(encoding="utf-8")
        if not re.search(rf"^linux-image-{re.escape(version)}\s", packages, re.MULTILINE):
            raise ValueError(f"{name} does not list the expected Linux kernel {version}")
        destination = patches / "casper"
        layer = f"{name}.{SUFFIX}"
        shutil.copyfile(squashfs, destination / f"{layer}.squashfs")
        shutil.copyfile(full_manifest, destination / f"{layer}.manifest.full")
        (destination / f"{layer}.manifest").touch()  # No package changes in this layer.
        (destination / f"{layer}.size").write_text(f"{layer_size}\n", encoding="utf-8")

    write_media_checksums((upstream / CHECKSUMS).read_text(encoding="utf-8"), patches)
    print(f"Verified the live kernel and both installer sources use Linux {version}.")


def main():
    parser = ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("upstream-files")
    commands.add_parser("volume-date").add_argument("image", type=Path)
    commands.add_parser("verify-disk-geometry").add_argument("image", type=Path)
    publication = commands.add_parser("publish")
    publication.add_argument("image", type=Path)
    publication.add_argument("output", type=Path)
    source = commands.add_parser("verify-base")
    source.add_argument("image", type=Path)
    source.add_argument("size", type=int)
    source.add_argument("digest")
    source.add_argument("--url")
    stage = commands.add_parser("prepare")
    for name in ("upstream", "patches", "overlay", "squashfs"):
        stage.add_argument(name, type=Path)
    args = parser.parse_args()
    try:
        if args.command == "upstream-files":
            print("\n".join(upstream_files()))
        elif args.command == "volume-date":
            print(volume_date(args.image))
        elif args.command == "verify-disk-geometry":
            verify_disk_geometry(args.image)
        elif args.command == "publish":
            publish(args.image, args.output)
        elif args.command == "verify-base":
            if args.url:
                cached_base(args.image, args.size, args.digest, args.url)
            else:
                verify_base(args.image, args.size, args.digest)
        else:
            prepare(args.upstream, args.patches, args.overlay, args.squashfs)
    except (OSError, ValueError) as error:
        parser.exit(1, f"Image preparation failed: {error}\n")


if __name__ == "__main__":
    main()
