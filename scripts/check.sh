#!/usr/bin/env bash
set -euo pipefail

cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.."
bash -n build.sh
bash -n scripts/build-apps.sh
sh -n scripts/check-webkit.sh
bash -n scripts/build-iso.sh
sh -n image/brand-live.sh
python3 -B scripts/check-build-source.py
./scripts/check-display.sh
python3 -B scripts/design.py --check
python3 -B scripts/check-apps.py
if command -v c++ >/dev/null && command -v pkg-config >/dev/null && pkg-config --exists gio-2.0; then
    (
        work=$(mktemp -d)
        trap 'rm -f "$work/file-operations"; rmdir "$work"' EXIT
        c++ -std=c++17 -Wall -Wextra native/tests/file_operations.cpp \
            $(pkg-config --cflags --libs gio-2.0) -o "$work/file-operations"
        G_DEBUG=fatal-criticals "$work/file-operations"
    )
else
    echo "Skipping native Files tests. Install a C++17 compiler, pkg-config and GIO development files."
fi
python3 -B scripts/check-desktop-model.py
python3 -B scripts/check-prism-package.py
python3 -B scripts/check-motion.py
python3 -B scripts/check-panel-session.py
python3 -B scripts/check-performance.py
python3 -B scripts/check-live-root.py
# Verify the installed boot profile with and without an administrator override.
(
    unset GRUB_CMDLINE_LINUX
    GRUB_CMDLINE_LINUX_DEFAULT="quiet splash"
    . overlay/etc/default/grub.d/90-tidelight.cfg
    [[ "$GRUB_CMDLINE_LINUX_DEFAULT" == "quiet splash preempt=full" ]]
    GRUB_CMDLINE_LINUX="preempt=lazy"
    GRUB_CMDLINE_LINUX_DEFAULT="quiet"
    . overlay/etc/default/grub.d/90-tidelight.cfg
    [[ "$GRUB_CMDLINE_LINUX_DEFAULT" == "quiet" ]]
)

python3 - <<'PY'
import ast
from configparser import ConfigParser, Error as ConfigError
from pathlib import Path
import re
import shlex
import stat
import subprocess
import sys
from tempfile import TemporaryDirectory
from urllib.parse import unquote, urlsplit
import xml.etree.ElementTree as ET


root = Path.cwd()
payloads = (root / "overlay", root / "image/live", root / "image/wayland")
recipe = root / "image/prepare.py"
errors = []

if "ubuntu" in (root / "overlay/usr/lib/os-release").read_text().lower():
    errors.append("Unexpected upstream branding in release identity")
for branding in (root / "overlay/usr/share/applications", root / "image/live/usr/share/applications"):
    for entry in branding.glob("*.desktop"):
        if "ubuntu" in entry.read_text().lower():
            errors.append(f"Unexpected upstream branding in {entry.name}")

# Keep the material renderer out of scrolling content and GTK widgets.
runtime = root / "overlay/usr"
renderers = []
for path in [*(runtime / "bin").iterdir(), *(runtime / "lib/tidelight").iterdir()]:
    if not path.is_file() or not (path.suffix == ".py" or path.read_bytes().startswith(b"#!/usr/bin/python3")):
        continue
    for statement in ast.walk(ast.parse(path.read_text())):
        if ((isinstance(statement, ast.ImportFrom) and statement.module == "optics") or
                (isinstance(statement, ast.Import) and any(alias.name == "optics" for alias in statement.names))):
            renderers.append(path.name)
if renderers != ["panel-glass"]:
    errors.append("Only the native panel service should render glass")

def luminance(value):
    rgb = (byte/255 for byte in bytes.fromhex(value))
    linear = (v/12.92 if v <= 0.04045 else ((v+0.055)/1.055)**2.4 for v in rgb)
    return sum(a*b for a,b in zip(linear, (0.2126,0.7152,0.0722)))


for theme in ("Tidelight","Tidelight-Light"):
    css = (runtime / "share/themes" / theme / "gtk-3.0/gtk.css").read_text()
    palette = dict(re.findall(r"@define-color (tide_\w+) #([0-9a-fA-F]{6});", css))
    if theme == "Tidelight":
        for key in ("tide_surface", "tide_sidebar", "tide_header_start", "tide_header_end",
                    "tide_tray", "tide_tray_border"):
            if len(set(bytes.fromhex(palette[key]))) != 1:
                errors.append(f"Dark Prism surface {key} must be neutral gray")
    for bg in ("tide_paper", "tide_surface", "tide_sidebar", "tide_hover"):
        for fg in ("tide_ink", "tide_muted"):
            low,high = sorted(luminance(palette[color]) for color in (bg,fg))
            if (high+0.05)/(low+0.05) < 4.5:
                errors.append(f"{theme} has low contrast for {fg} over {bg}")
    if 1.05 / (luminance(palette["tide_accent"])+0.05) < 4.5:
        errors.append(f"{theme} has low contrast for white action labels")

# The Casper initramfs uses its internal build name to load overlayfs.
brand = (root / "image/brand-live.sh").read_text()
if re.search(r"^[^#\n]*BUILD_SYSTEM", brand, re.MULTILINE):
    errors.append("Leave the Casper BUILD_SYSTEM compatibility setting intact")

for path in (recipe, *(root / "scripts").glob("*.py")):
    try:
        ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    except (OSError, SyntaxError) as error:
        errors.append(str(error))


def installed_path_exists(target):
    if target == "/usr/bin/start-hyprland":
        return "hyprland" in (root / "image/wayland.packages").read_text().splitlines()
    # The ISO builder compiles these directly into the desktop package.
    if target.startswith("/usr/bin/tidelight-"):
        name = target.removeprefix("/usr/bin/tidelight-")
        if (root / "native/apps" / (name + ".cpp")).is_file():
            return True
    return any((payload / target.lstrip("/")).exists() for payload in payloads)


paths = [
    *(path for payload in payloads for path in payload.rglob("*")),
    *(root / "image/debian").rglob("*"),
]
for path in paths:
    label = path.relative_to(root)
    if path.is_symlink():
        target = path.readlink()
        if target.is_absolute():
            if not installed_path_exists(target.as_posix()):
                errors.append(f"{label} points to a missing packaged file")
        else:
            try:
                resolved = path.resolve(strict=True)
                if not any(resolved.is_relative_to(payload) for payload in payloads):
                    errors.append(f"{label} must resolve within the image payload")
            except (OSError, ValueError, RuntimeError):
                errors.append(f"{label} has an invalid target")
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
            for key in ("Exec", "TryExec"):
                value = fields.get(key)
                if value:
                    command = shlex.split(value)[0]
                    if command.startswith("/") and not installed_path_exists(command):
                        errors.append(f"{label} references missing command {command}")
        except (OSError, KeyError, IndexError, ValueError, ConfigError) as error:
            errors.append(f"{label}: {error}")
    elif path.is_file():
        with path.open("rb") as stream:
            first_line = stream.readline(512)
        if first_line.startswith(b"#!") and not path.stat().st_mode & stat.S_IXUSR:
            errors.append(f"{label} must be executable")
        if path.suffix == ".py" or first_line.startswith(b"#!/usr/bin/python3"):
            try:
                ast.parse(path.read_text(encoding="utf-8"), filename=str(label))
            except (OSError, SyntaxError) as error:
                errors.append(str(error))
        elif first_line.rstrip() in {b"#!/bin/sh", b"#!/bin/bash"}:
            interpreter = first_line.rstrip()[2:]
            if subprocess.run([interpreter, "-n", path], check=False).returncode:
                errors.append(f"{label} has invalid shell syntax")

panel = root / "overlay/etc/xdg/xdg-tidelight/xfce4/panel/default.xml"
try:
    channel = ET.parse(panel)
    plugins = {item.get("name"): item for item in channel.findall("./property[@name='plugins']/property")}
    ids = [node.get("value") for node in channel.findall(".//property[@name='plugin-ids']/value")]
    if len(ids) != len(set(ids)) or {f"plugin-{i}" for i in ids} != set(plugins):
        errors.append("Panel plugins must be defined and assigned exactly once")
    for item in channel.findall(".//property[@name='items']/value"):
        value = item.get("value", "")
        if value.startswith("/") and not installed_path_exists(value):
            errors.append(f"Missing panel launcher {value}")
except ET.ParseError:
    pass  # Reported by the XML check above.

for name, scale in (("Tidelight", "1"), ("Tidelight-HiDPI", "2")):
    with TemporaryDirectory() as directory:
        subprocess.run([sys.executable, root / "scripts/generate-xfwm-assets.py",
                        "--scale", scale, directory], check=True)
        theme = root / "overlay/usr/share/themes" / name / "xfwm4"
        for generated in Path(directory).glob("*.png"):
            target = theme / generated.name
            if not target.is_file() or target.read_bytes() != generated.read_bytes():
                errors.append(f"Regenerate window decoration {target.name}")

release = root / "overlay/usr/lib/os-release"
build = re.search(r'^BUILD_ID="([a-z0-9]+)"$', release.read_text(encoding="utf-8"), re.MULTILINE)
version = re.search(r'^VERSION_ID="([0-9.]+)"$', release.read_text(encoding="utf-8"), re.MULTILINE)
if version is None:
    errors.append("The packaged OS release identity has no version")
else:
    package_version = version[1] + ("~" + build[1] if build else "")
    revision = re.search(r'^TIDELIGHT_REVISION="([0-9]+)"$', release.read_text(), re.MULTILINE)
    if revision is None:
        errors.append("The packaged OS release identity has no package revision")
    else:
        package_version += "-" + revision[1]
    pretty = re.search(r'^PRETTY_NAME="(.+)"$', release.read_text(), re.MULTILINE)[1]
    for label in ("image/grub.cfg", "image/live/etc/calamares/branding/tidelight/branding.desc",
                  "overlay/etc/issue", "overlay/etc/issue.net", "overlay/etc/lsb-release"):
        if pretty not in (root / label).read_text():
            errors.append(f"Release mismatch in {label}. Expected {pretty}")
    with TemporaryDirectory() as directory:
        for name in ("tidelight-desktop", "tidelight-live", "tidelight-wayland"):
            result = subprocess.run(
                [sys.executable, recipe, "package", root, Path(directory) / name, name, package_version],
                check=False,
            )
            if result.returncode:
                errors.append(f"Could not stage the {name} package")
        cursors = Path(directory) / "tidelight-desktop/usr/share/icons/Bibata-Modern-Ice/cursors"
        for shape in ("left_ptr", "default", "pointer", "text", "wait", "crosshair"):
            path = cursors / shape
            if not path.is_file() or not path.resolve().is_relative_to(cursors.resolve()):
                errors.append(f"Missing or invalid Bibata cursor: {shape}")
            else:
                with path.open("rb") as cursor:
                    if cursor.read(4) != b"Xcur":
                        errors.append(f"Invalid Xcursor header: {shape}")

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

print(f"Passed package staging, boot defaults, panel, decoration, syntax, desktop data, executable, symlink, and local link checks across {len(markdown)} guides.")
PY
