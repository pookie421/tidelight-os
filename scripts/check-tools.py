"""Run native GTK integration tests in a disposable graphical session."""
import argparse
import os
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
APPS = ("files", "calculator", "editor", "preview", "screenshot", "terminal", "web")


def check(apps, verbose=False):
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        env = dict(os.environ, GSETTINGS_BACKEND="memory", G_DEBUG="fatal-criticals",
                   XDG_STATE_HOME=str(folder / "state"), WEBKIT_DISABLE_DMABUF_RENDERER="1",
                   GSETTINGS_SCHEMA_DIR=tmp)
        subprocess.run(["glib-compile-schemas", "--targetdir", tmp,
                        ROOT / "overlay/usr/share/glib-2.0/schemas"], check=True)
        subprocess.run([ROOT / "scripts/build-apps.sh", tmp, "--tests", *apps], check=True)
        for app in apps:
            if verbose:
                print(f"Testing {app}", flush=True)
            with tempfile.TemporaryDirectory(dir=tmp) as work:
                subprocess.run([folder / f"tidelight-{app}"], cwd=work, env=env,
                               check=True, timeout=90)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("-v", "--verbose", action="store_true")
    parser.add_argument("--app", choices=APPS)
    args = parser.parse_args()
    check([args.app] if args.app else APPS, args.verbose)
