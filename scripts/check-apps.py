"""Check the application defaults and calculator without GTK or a display."""
from configparser import ConfigParser
import subprocess
from tempfile import TemporaryDirectory
from pathlib import Path
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1] / "overlay"
SHARE = ROOT / "usr/share"
sys.path.insert(0, str(ROOT / "usr/lib/tidelight"))
from settings_catalog import PAGES, ROUTES


def config(file, section):
    parser = ConfigParser(interpolation=None)
    parser.read(file)
    return parser[section]


class ApplicationChecks(unittest.TestCase):
    def test_artwork(self):
        theme = SHARE / "icons/Tidelight"
        index = config(theme / "index.theme", "Icon Theme")
        for directory in ("actions", "places", "devices", "mimetypes"):
            self.assertIn("scalable/" + directory, index["Directories"].split(","))
        for name in ("folder", "user-home"):
            path = theme / f"scalable/places/{name}.svg"
            self.assertTrue(path.is_file() and not path.is_symlink())
        # Check the named GTK controls as well as dynamically built Settings rows.
        names = {icon for _, icon, _ in PAGES.values()}
        for folder in (ROOT.parent / "native/apps", ROOT / "usr/bin", ROOT / "usr/lib/tidelight"):
            for file in folder.iterdir():
                if file.is_file() and file.suffix in ("", ".cpp", ".hpp", ".py"):
                    names.update(re.findall(r'"([a-z0-9-]+)-symbolic"', file.read_text()))
        for name in sorted(names):
            directory = SHARE / "icons/hicolor/scalable/status" if name.startswith("tidelight-") else theme / "scalable/actions"
            self.assertTrue((directory / f"{name}-symbolic.svg").is_file(), name)
        for path in (SHARE / "tidelight/symbols").glob("*.svg"):
            self.assertIn('white', path.read_text(), path)

    def test_applications(self):
        for name in ("files", "editor", "terminal", "web", "screenshot", "preview", "calculator"):
            with self.subTest(name=name):
                entry = config(SHARE / f"applications/tidelight-{name}.desktop", "Desktop Entry")
                self.assertEqual(entry["Exec"].split()[0], f"/usr/bin/tidelight-{name}")
                self.assertEqual(entry["TryExec"], entry["Exec"].split()[0])
                icon = entry["Icon"]
                self.assertTrue((SHARE / f"icons/hicolor/scalable/apps/{icon}.svg").is_file())
                self.assertTrue((SHARE / f"tidelight/symbols/{icon.removeprefix('tidelight-')}.svg").is_file())

    def test_settings(self):
        desktop = config(SHARE / "applications/tidelight-settings.desktop", "Desktop Entry")
        self.assertEqual(desktop["Exec"], "/usr/bin/tidelight-settings")
        self.assertEqual(desktop["TryExec"], desktop["Exec"])
        self.assertTrue(set(ROUTES.values()).issubset(PAGES))
        shortcuts = ROOT / "etc/xdg/xdg-tidelight/xfce4/xfconf/xfce-perchannel-xml/xfce4-keyboard-shortcuts.xml"
        for file in (shortcuts, ROOT / "usr/lib/tidelight/panel-glass", ROOT / "usr/bin/tidelight-welcome"):
            source = file.read_text()
            self.assertIn("tidelight-settings", source)
            self.assertNotRegex(source, r"xfce4?-(?:display-|power-manager-)?settings|xfce4-notifyd-config|nm-connection-editor|pavucontrol")
        self.assertIn("tidelight-settings displays", shortcuts.read_text())

    def test_handlers(self):
        defaults = config(ROOT / "etc/xdg/xdg-tidelight/mimeapps.list", "Default Applications")
        for kind, value in defaults.items():
            name = value.rstrip(";")
            entry = config(SHARE / "applications" / name, "Desktop Entry")
            self.assertIn(kind, entry["MimeType"].split(";"))
            self.assertIn(entry["Exec"].split()[-1], ("%f", "%u"))
        for kind, tool in (("inode/directory", "files"), ("text/plain", "editor"),
                           ("image/jpeg", "preview"), ("application/pdf", "preview"),
                           ("x-scheme-handler/https", "web")):
            self.assertEqual(defaults[kind], f"tidelight-{tool}.desktop;")

    def test_expressions(self):
        with TemporaryDirectory() as tmp:
            program = Path(tmp) / "calculation"
            subprocess.run(["c++", "-std=c++17", ROOT.parent / "native/tests/calculation.cpp",
                            "-o", program], check=True)
            subprocess.run([program], check=True)


if __name__ == "__main__":
    unittest.main()
