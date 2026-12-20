"""Exercise the build launcher's staging step without sudo or network access."""
from pathlib import Path
import runpy
from tempfile import TemporaryDirectory


root = Path(__file__).resolve().parents[1]
stage = runpy.run_path(str(root / "scripts/stage-source.py"))["stage"]
with TemporaryDirectory() as temporary:
    extracted = Path(temporary) / "Source ZIP"
    staged = Path(temporary) / "Linux build"
    stage(root, extracted)
    links = [path for path in extracted.rglob("*") if path.is_symlink()]
    for i, path in enumerate(links):
        destination = path.readlink()
        path.unlink()
        if i % 2:
            path.write_text(str(destination))
    for path in extracted.rglob("*"):
        if path.is_file():
            path.chmod(0o644)
    stage(extracted, staged)

    for directory in ("image", "overlay", "native", "scripts"):
        for path in (root / directory).rglob("*"):
            if path.name == ".DS_Store" or "__pycache__" in path.parts or path.suffix == ".pyc":
                continue
            copy = staged / path.relative_to(root)
            if path.is_symlink():
                assert copy.is_symlink() and copy.readlink() == path.readlink(), path
            elif path.is_file():
                assert not copy.is_symlink() and copy.read_bytes() == path.read_bytes(), path
                assert (copy.stat().st_mode ^ path.stat().st_mode) & 0o111 == 0, path
    assert not (staged / "dist").exists()
    print("Source staging preserved payload files, Unix permissions and symbolic links.")
