"""Compare shipped desktop and installer files with their source overlays."""

from argparse import ArgumentParser
from pathlib import Path
from subprocess import check_output, run
from tempfile import TemporaryDirectory
import tarfile


def verify_payload(squashfs, native=None, display_wallpapers=None, apps=None):
    project = Path(__file__).resolve().parents[1]
    listing = check_output(["unsquashfs", "-ls", squashfs, "usr/share/backgrounds"], text=True)
    gallery = {name for name in listing.splitlines() if name.lower().endswith(
        (".jpg", ".jpeg", ".png", ".svg", ".webp", ".avif"))}
    expected = {"squashfs-root/usr/share/backgrounds/tidelight/" + name
                for name in ("prism.jpg", "prism-light.jpg")}
    if gallery != expected:
        raise SystemExit(f"Unexpected wallpaper inventory: {gallery ^ expected}")
    files = {}
    if apps:
        for app in ("files", "editor", "terminal", "preview", "web", "calculator", "screenshot"):
            name = f"tidelight-{app}"
            files[Path("usr/bin") / name] = apps / name
    if native:
        files[Path("usr/lib/tidelight/desktop-fast.so")] = native
    if display_wallpapers:
        for name in ("prism.jpg", "prism-light.jpg"):
            files[Path("usr/share/tidelight/hd") / name] = display_wallpapers / name
    for directory in (project / "overlay", project / "image/live", project / "image/wayland"):
        for path in directory.rglob("*"):
            if path.is_symlink() or not path.is_file():
                continue
            if "__pycache__" in path.parts or path.name == ".DS_Store" or path.suffix in {".pyc", ".pyo"}:
                continue
            files[path.relative_to(directory)] = path

    with TemporaryDirectory() as tmp:
        dest = Path(tmp) / "root"
        cursor_theme = Path("usr/share/icons/Bibata-Modern-Ice")
        run(["unsquashfs", "-no-progress", "-d", dest, squashfs, *files, cursor_theme], check=True)
        with tarfile.open(project / "image/artwork/Bibata-Modern-Ice.tar.xz") as pack:
            for entry in pack:
                target = dest / "usr/share/icons" / entry.name
                if entry.issym() and str(target.readlink()) != entry.linkname:
                    raise SystemExit(f"Different cursor alias: {entry.name}")
                if entry.isfile() and target.read_bytes() != pack.extractfile(entry).read():
                    raise SystemExit(f"Different cursor data: {entry.name}")
        for name, source in files.items():
            target = dest / name
            if target.is_symlink() or not target.is_file() or target.read_bytes() != source.read_bytes():
                raise SystemExit(f"Different or missing file in the live filesystem: {name}")
            if (source.stat().st_mode ^ target.stat().st_mode) & 0o111:
                raise SystemExit(f"Executable permissions changed in the live filesystem: {name}")
    print(f"Verified {len(files)} installed desktop and installer files.")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("squashfs", type=Path)
    parser.add_argument("--apps", type=Path)
    parser.add_argument("--native", type=Path)
    parser.add_argument("--display-wallpapers", type=Path)
    args = parser.parse_args()
    verify_payload(args.squashfs, args.native, args.display_wallpapers, args.apps)
