"""Restore Unix metadata in a private build tree after Windows ZIP extraction."""
from pathlib import Path
import shutil
import sys


def stage(source, target):
    target.mkdir()
    ignore = shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store")
    for directory in ("docs", "image", "native", "overlay", "scripts", ".github"):
        shutil.copytree(source / directory, target / directory, symlinks=True, ignore=ignore)
    for file in (*source.glob("*.md"), source / "LICENSE", source / "build.sh", source / "build.bat"):
        shutil.copyfile(file, target / file.name)

    # Explorer can omit links or extract the link target as a plain text file.
    places = target / "overlay/usr/share/icons/Tidelight/scalable/places"
    branding = target / "image/live/etc/calamares/branding/tidelight"
    for link, destination in (
        (places / "folder.svg", "../../../hicolor/scalable/apps/tidelight-files.svg"),
        (places / "user-home.svg", "../../../hicolor/scalable/apps/tidelight-files.svg"),
        (branding / "tidelight-os.svg", "/usr/share/icons/hicolor/scalable/apps/tidelight-os.svg"),
    ):
        link.parent.mkdir(parents=True, exist_ok=True)
        if link.is_symlink():
            continue
        if link.exists() and link.read_bytes().strip() != destination.encode():
            raise ValueError(f"Unexpected contents in {link.relative_to(target)}")
        link.unlink(missing_ok=True)
        link.symlink_to(destination)

    for path in target.rglob("*"):
        if path.is_symlink():
            continue
        if path.is_dir():
            path.chmod(0o755)
        elif path.is_file():
            with path.open("rb") as stream:
                executable = stream.read(2) == b"#!" and path != target / "image/brand-live.sh"
            path.chmod(0o755 if executable else 0o644)


if __name__ == "__main__":
    stage(Path(__file__).resolve().parents[1], Path(sys.argv[1]))
