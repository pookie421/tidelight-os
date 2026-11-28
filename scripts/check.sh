#!/usr/bin/env bash
set -euo pipefail

cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.."
bash -n scripts/build-iso.sh
sh -n overlay/usr/lib/tidelight/open-software
sh -n overlay/usr/lib/tidelight/seed-wallpaper

python3 - <<'PY'
import ast
from configparser import ConfigParser, Error as ConfigError
from pathlib import Path
import re
import stat
from urllib.parse import unquote, urlsplit
import xml.etree.ElementTree as ET


root = Path.cwd()
overlay = root / "overlay"
errors = []

python_files = (
    Path("image/prepare.py"),
    Path("scripts/generate-xfwm-assets.py"),
    Path("overlay/usr/lib/tidelight/open-browser"),
    Path("overlay/usr/local/bin/tidelight-welcome"),
)
for path in python_files:
    try:
        ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    except (OSError, SyntaxError) as error:
        errors.append(str(error))

executables = (
    Path("scripts/build-iso.sh"),
    Path("scripts/check.sh"),
    Path("overlay/usr/lib/tidelight/open-browser"),
    Path("overlay/usr/lib/tidelight/open-software"),
    Path("overlay/usr/lib/tidelight/seed-wallpaper"),
    Path("overlay/usr/local/bin/tidelight-welcome"),
)
for path in executables:
    if not path.is_file() or not path.stat().st_mode & stat.S_IXUSR:
        errors.append(f"{path} must be executable")

for path in overlay.rglob("*"):
    label = path.relative_to(root)
    if path.is_symlink():
        try:
            path.resolve(strict=True).relative_to(overlay)
        except (OSError, ValueError, RuntimeError):
            errors.append(f"{label} must resolve within the overlay")
    elif path.suffix in {".xml", ".svg"}:
        try:
            ET.parse(path)
        except (ET.ParseError, OSError) as error:
            errors.append(f"{label}: {error}")
    elif path.suffix == ".desktop":
        entry = ConfigParser(interpolation=None)
        entry.optionxform = str
        try:
            with path.open(encoding="utf-8") as stream:
                entry.read_file(stream)
            fields = entry["Desktop Entry"]
            if not all(fields.get(key) for key in ("Type", "Name", "Exec")):
                errors.append(f"{label} needs Type, Name, and Exec")
        except (OSError, KeyError, ValueError, ConfigError) as error:
            errors.append(f"{label}: {error}")

link = re.compile(r"\[[^\]\n]*\]\(<([^>\n]+)>\)|\[[^\]\n]*\]\(([^)\s]+)\)")
markdown = [*root.glob("*.md"), *(root / "docs").rglob("*.md")]
for page in markdown:
    in_code_block = False
    for line_number, line in enumerate(page.read_text(encoding="utf-8").splitlines(), 1):
        if line.lstrip().startswith(("```", "~~~")):
            in_code_block = not in_code_block
            continue
        if in_code_block:
            continue
        for match in link.finditer(line):
            destination = urlsplit(match.group(1) or match.group(2))
            if destination.scheme or destination.netloc or not destination.path:
                continue
            target = (page.parent / unquote(destination.path)).resolve()
            if not target.is_relative_to(root) or not target.exists():
                errors.append(f"{page.relative_to(root)}:{line_number} has an invalid local link to {destination.path}")

if errors:
    raise SystemExit("\n".join(errors))

print(f"Passed syntax, desktop data, executable, symlink, and local link checks across {len(markdown)} guides.")
PY
