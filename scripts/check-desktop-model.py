"""Run Prism's desktop policy checks without an X server or a user profile."""
from pathlib import Path
import sys
import unittest
from tempfile import TemporaryDirectory
from xml.etree import ElementTree

root = Path(__file__).resolve().parents[1] / "overlay"
sys.path.insert(0, str(root / "usr/lib/tidelight"))
from desktop_model import backdrop_key, create_item, image_size, needs_xfdesktop, sort_items, unpack_clipboard


class DesktopTests(unittest.TestCase):
    def test_existing_profiles(self):
        self.assertFalse(needs_xfdesktop({}))
        self.assertFalse(needs_xfdesktop({"/desktop-icons/style": 0,
                                          "/desktop-menu/show": False}))
        key = backdrop_key("DP-2")
        self.assertEqual(key, "/backdrop/screen0/monitorDP-2/workspace0/")
        for mode in (1, 2):
            self.assertFalse(needs_xfdesktop({"/desktop-icons/style": mode}))
        for setting, value in [("/desktop-icons/style", 3),
                               ("/backdrop/single-workspace-mode", False),
                               ("/backdrop/single-workspace-number", 2),
                               (key + "image-style", 6), (key + "backdrop-cycle-enable", True)]:
            with self.subTest(setting=setting, value=value):
                self.assertTrue(needs_xfdesktop({setting: value}))

    def test_sort(self):
        items = [("beta.txt", None, "file", "", 40, 20), ("Zulu", None, "folder", "", 0, 0),
                 ("Alpha.zip", None, "file", "", 20, 30)]
        for mode, first in [("size", "beta.txt"), ("name", "Alpha.zip"),
                            ("date", "Alpha.zip"), ("type", "beta.txt")]:
            ordered = sort_items(items, mode)
            self.assertEqual(ordered[0][0], "Zulu")
            self.assertEqual(ordered[1][0], first)

    def test_clipboard(self):
        self.assertEqual(unpack_clipboard(b"cut\nfile:///a%20b\n"), (True, ["file:///a%20b"]))
        self.assertEqual(unpack_clipboard(b"copy\nfile:///a\nfile:///b"), (False, ["file:///a", "file:///b"]))
        for invalid in (b"", b"delete\nfile:///tmp", b"cut", b"copy\nrelative"):
            with self.assertRaises(ValueError):
                unpack_clipboard(invalid)

    def test_geometry(self):
        for style, expected in enumerate([(400, 300), (400, 300), (1600, 900),
                                          (1200, 900), (1600, 1200)], 1):
            self.assertEqual(image_size(style, 1600, 900, 400, 300), expected)
        self.assertEqual(image_size(5, 900, 1600, 400, 300), (2133, 1600))
        self.assertEqual(image_size(4, 100, 100, 1, 9000), (1, 100))

    def test_new_items(self):
        with TemporaryDirectory() as tmp:
            self.assertTrue(create_item(tmp, "Prism photos", True).is_dir())
            note = create_item(tmp, "draft.txt", False)
            note.write_text("keep")
            link = Path(tmp) / "link"
            link.symlink_to(note)
            for name in ("draft.txt", "link", "Prism photos"):
                with self.assertRaises(FileExistsError):
                    create_item(tmp, name, False)
            self.assertEqual(note.read_text(), "keep")
            for name in ("", ".", "..", " ", "../escape", "/tmp/file", "x/y", "a\x00b"):
                with self.assertRaises(ValueError):
                    create_item(tmp, name, True)

    def test_session_defaults(self):
        xdg = root / "etc/xdg/xdg-tidelight"
        config = xdg / "xfce4/xfconf/xfce-perchannel-xml"
        settings = ElementTree.parse(config / "xfce4-session.xml")
        count = settings.find(".//property[@name='Failsafe']/property[@name='Count']")
        self.assertEqual(count.get("value"), "4")
        self.assertIn("Exec=/usr/lib/tidelight/desktop-session\n",
                      (xdg / "autostart/tidelight-desktop.desktop").read_text())
        desktop = ElementTree.parse(config / "xfce4-desktop.xml")
        self.assertEqual(desktop.find(".//property[@name='desktop-icons']/property[@name='style']")
                         .get("value"), "0")


if __name__ == "__main__":
    unittest.main()
