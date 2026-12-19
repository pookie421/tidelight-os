"""Check the application defaults and calculator without GTK or a display."""
from configparser import ConfigParser
from decimal import DecimalException
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1] / "overlay"
SHARE = ROOT / "usr/share"
sys.path.insert(0, str(ROOT / "usr/lib/tidelight"))
from calculation import calculate
from settings_catalog import PAGES, ROUTES


def config(file, section):
    parser = ConfigParser(interpolation=None)
    parser.read(file)
    return parser[section]


class ApplicationChecks(unittest.TestCase):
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
        for expression, result in (("0.1+0.2", "0.3"), ("−3×(8−2)÷2", "-9"),
                                   ("1 + 2 * 3", "7"), ("50% + .25", "0.75")):
            self.assertEqual(calculate(expression), result)
        for invalid in ("", "1/0", "1 2", "3+", "(4", "5**6", "abc", "2" * 257):
            with self.assertRaises((DecimalException, ValueError)):
                calculate(invalid)


if __name__ == "__main__":
    unittest.main()
