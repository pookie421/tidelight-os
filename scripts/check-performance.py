"""Test the native and portable desktop paths, with optional local timing."""
import argparse
from pathlib import Path
import platform
import random
from statistics import median
import subprocess
import sys
from tempfile import TemporaryDirectory
from timeit import repeat
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "overlay/usr/lib/tidelight"))
import desktop_fast as fast


def catalog(count):
    titles = ("files", "network settings", "system files", "fișier", "音楽", "terminal")
    return [SimpleNamespace(name_key=title, search_key=title + " music tools " + str(i),
                            favorite=i < 2, info=SimpleNamespace(get_id=lambda n=i: str(n)))
            for i in range(count) for title in [titles[i % len(titles)]]]


def results(native):
    fast.native = native
    apps = catalog(120)
    index = fast.SearchIndex(apps, ("1", "0"))
    assert index.search([])[:2] == [apps[1], apps[0]]
    output = []
    for query in ("", "files", "tools", "settings network", "fiș", "音楽", "music 111", "none"):
        words = query.split()
        result = index.search(words)
        if words:
            matches = [app for app in apps if all(w in app.search_key for w in words)]
            assert result == sorted(matches, key=lambda app: (
                not app.name_key.startswith(query), not all(w in app.name_key for w in words),
                not app.favorite, app.name_key))
        output.append([item.search_key for item in result])
    assert not fast.SearchIndex([], ()).search(["missing"])
    rng = random.Random(12)
    for w in (1, 7, 47, 48, 95, 96, 530, 1024):
        stride = w + 7
        tile = rng.randbytes(stride * 19 * 4)
        converted = fast.bgra(bytearray(tile))
        assert converted[::4] == tile[2::4] and converted[3::4] == tile[3::4]
        output.append(bytes(converted))
        assert fast.bgra(converted) == tile
        for old in (True, False):
            for buf in (tile, converted):
                output.append(fast.light_plate(buf, (3, 1, w, 17, 0), stride, old))
    for was_light, threshold in ((True, 120), (False, 151)):
        for gray in (threshold, threshold + 1):
            assert fast.light_plate(bytes([gray]) * 4, (0, 0, 1, 1, 0), 1, was_light) == (gray > threshold)
    return output


def benchmark(native):
    apps = catalog(1000)
    tile = bytearray(1200 * 128 * 4)
    for backend in (None, native):
        fast.native = backend
        index = fast.SearchIndex(apps, ("1", "0"))
        print("C++" if backend else "Python", "(median microseconds per call)")
        for name, call, n in (
            ("1,000 entry search", lambda: index.search(["system", "files"]), 100),
            ("1200 × 128 BGRA", lambda: fast.bgra(tile), 100),
            ("ink selection", lambda: fast.light_plate(tile, (20, 12, 1160, 98, 0), 1200, True), 2000),
        ):
            print(f"  {name} {median(repeat(call, number=n, repeat=5)) * 1e6 / n:.2f}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--benchmark", action="store_true")
    args = parser.parse_args()
    with TemporaryDirectory() as tmp:
        library = Path(tmp) / "desktop-fast.so"
        subprocess.run([ROOT / "scripts/build-native.sh", library], check=True)
        if sys.platform == "linux" and platform.machine() == "x86_64":
            package = Path(tmp) / "desktop"
            subprocess.run([sys.executable, ROOT / "image/prepare.py", "package", ROOT, package,
                            "tidelight-desktop", "1", "--native", library], check=True)
            assert "Architecture: amd64" in (package / "DEBIAN/control").read_text()
            assert (package / "usr/lib/tidelight/desktop-fast.so").read_bytes() == library.read_bytes()
        native = fast.load(library)
        assert results(None) == results(native)
        for rect in ((-1, 0, 1, 1), (1, 0, 1, 1), (0, 1, 1, 1), (0, 0, 0, 0)):
            assert native.tl_light(b"abcd", 4, *rect, 1, False) == -1
        print("Native search, pixel conversion and ink selection match the portable paths.")
        if args.benchmark:
            benchmark(native)


if __name__ == "__main__":
    main()
