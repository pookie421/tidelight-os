"""Validate Prism session staging and recovery."""
import ast
from configparser import ConfigParser
from pathlib import Path
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

root = Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as tmp:
    stage = Path(tmp) / "opt"
    subprocess.run([sys.executable, str(root / "image/prepare.py"), "package",
                    str(root), str(stage), "tidelight-wayland", "0.1"], check=True)
    control = (stage / "DEBIAN/control").read_text()
    for name in ("hyprland (>= 0.53.3)", "hyprland (<< 0.54)", "xdg-desktop-portal-hyprland",
                 "tidelight-desktop", "xwayland", "swaylock", "swayidle", "qt6-wayland", "grim", "wf-recorder"):
        assert name in control, name
    default = (stage / "etc/lightdm/lightdm.conf.d/95-prism.conf").read_text()
    for key in ("user-session", "autologin-session"):
        assert key + "=tidelight-hyprland" in default
    assert "tidelight.x11 nomodeset" in (root / "image/grub.cfg").read_text()
    # Simulate consecutive boots without touching the host's LightDM directory.
    chooser = stage / "usr/lib/tidelight/choose-session"
    hook = stage / "etc/systemd/system/lightdm.service.d/prism.conf"
    assert chooser.stat().st_mode & 0o111
    assert "ExecStartPre=/usr/lib/tidelight/choose-session" in hook.read_text()
    cmdline = stage / "cmdline"
    override = stage / "etc/lightdm/lightdm.conf.d/99-tidelight-boot.conf"
    source = chooser.read_text().replace("/proc/cmdline", '"$1"')
    source = source.replace("file=/" + override.relative_to(stage).as_posix(), 'file="$2"')
    assert 'file="$2"' in source
    for text, recovery in (("boot=casper", False), ("boot=casper nomodeset", True),
                           ("tidelight.x11 quiet", True), ("quiet splash", False)):
        cmdline.write_text(text)
        subprocess.run(["sh", "-c", source, "choose-session", cmdline, override], check=True)
        assert override.exists() == recovery
        if recovery:
            assert "autologin-session=tidelight\n" in override.read_text()
    config = (stage / "usr/share/tidelight/hyprland.conf").read_text()
    assert "float = yes" in config and "togglefloating" in config
    assert "wayland-shell" in config and "swaylock" in config
    entry = ConfigParser()
    entry.read(stage / "usr/share/wayland-sessions/tidelight-hyprland.desktop")
    start = stage / entry["Desktop Entry"]["Exec"].lstrip("/")
    assert start.stat().st_mode & 0o111
    subprocess.run(["sh", "-n", str(start)], check=True)
    shell = start.with_name("wayland-shell")
    assert shell.stat().st_mode & 0o111
    ast.parse(shell.read_text())
    for token in ("@tide_header_start", "@tide_header_end", "@tide_tray_border", "wallpaper_colors("):
        assert token in shell.read_text(), token
    assert not (root / "overlay/usr/share/wayland-sessions/tidelight-hyprland.desktop").exists()

desktop = root / "overlay"
assert (desktop / "usr/lib/tidelight/prism-session").stat().st_mode & 0o111
assert "tidelight-session --prism" in (desktop / "usr/share/xsessions/tidelight-prism.desktop").read_text()
assert "user-session=tidelight\n" in (desktop / "etc/lightdm/lightdm.conf.d/90-tidelight.conf").read_text()
schema = ET.parse(desktop / "usr/share/glib-2.0/schemas/org.tidelight.shell.gschema.xml")
keys = {key.attrib["name"] for key in schema.findall(".//key")}
assert {"shortcuts", "wallpapers", "dock-pins", "quiet", "history", "battery-warning"} <= keys
schema = ET.parse(desktop / "usr/share/glib-2.0/schemas/org.tidelight.files.gschema.xml")
storage = {key.attrib["name"]: key.findtext("default") for key in schema.findall(".//key")}
assert storage["automount"] == storage["open-mounted"] == storage["show-drives"] == "false"
assert storage["drive-notifications"] == "true"
for component in ("native/apps/files.cpp", "native/apps/file_operations.hpp", "native/apps/file_tasks.hpp",
                  "overlay/usr/lib/tidelight/desktop_items.py", "overlay/usr/lib/tidelight/removable.py"):
    code = (root / component).read_text().lower()
    assert "thunar" not in code and "org.xfce.filemanager" not in code, component
print("Prism login, shell, Files, removable storage and default Wayland package passed.")
