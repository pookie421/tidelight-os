"""Exercise the installed Tidelight tools inside a graphical session."""
from pathlib import Path
import runpy
import sys
from tempfile import TemporaryDirectory
import unittest

import cairo
import gi

gi.require_version("Gtk", "3.0")
sys.path.insert(0, "/usr/lib/tidelight")
from desktop_ui import DesktopApplication
from gi.repository import Gio, GLib, Gtk


class ToolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = DesktopApplication("org.tidelight.ToolTests")
        cls.app.set_flags(Gio.ApplicationFlags.NON_UNIQUE)
        cls.app.register(None)

    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.errors = []
        self.addCleanup(setattr, sys, "excepthook", sys.excepthook)
        sys.excepthook = lambda kind, error, trace: self.errors.append(str(error))

    def tearDown(self):
        self.assertFalse(self.errors)

    def tool(self, name):
        cls = runpy.run_path("/usr/bin/tidelight-" + name.lower(), run_name=name.lower())[name]
        window = cls(self.app)
        self.addCleanup(window.destroy)
        window.show_error = lambda title, error: self.errors.append(str(error))
        if not getattr(window, "start_hidden", False):
            window.show_all()
        self.assertTrue(window.get_style_context().has_class("workspace"))
        self.assertTrue(Gtk.IconTheme.get_default().has_icon(window.get_icon_name()))
        return window

    def until(self, condition):
        loop = GLib.MainLoop()
        deadline = GLib.get_monotonic_time() + 45_000_000

        def check():
            if condition() or self.errors or GLib.get_monotonic_time() >= deadline:
                loop.quit()
                return False
            return True

        GLib.timeout_add(50, check)
        loop.run()
        self.assertTrue(condition(), self.errors)

    def test_files(self):
        source = self.folder / "Sample.txt"
        source.write_text("hello")
        (self.folder / ".hidden").touch()
        window = self.tool("Files")
        window.start(str(self.folder))
        self.until(lambda: len(window.store) == 2)
        self.assertEqual(len(window.filtered), 1)
        window.toggle_hidden()
        self.assertEqual(len(window.filtered), 2)
        window.search.set_text("sample")
        window.filter_rows()
        self.assertEqual(len(window.filtered), 1)
        target = self.folder / "Copy.txt"
        window.transfer_to(Gio.File.new_for_path(str(source)), Gio.File.new_for_path(str(target)), False)
        self.until(lambda: target.exists() and len(window.store) == 3)
        self.assertEqual(target.read_text(), "hello")

    def test_folder_order(self):
        for name in ("zz", "alpha"):
            (self.folder / name).mkdir()
        for i in range(101):
            (self.folder / f"Wave {i:03}").touch()
        (self.folder / "Straße").touch()
        window = self.tool("Files")
        window.start(str(self.folder))
        self.until(lambda: window.status.get_text().startswith("104 items"))
        expected = ["alpha", "zz", "Straße"] + [f"Wave {i:03}" for i in range(101)]
        self.assertEqual([row[1] for row in window.filtered], expected)
        window.search.set_text("STRASSE")
        window.filter_rows()
        self.assertEqual([row[1] for row in window.filtered], ["Straße"])
        window.listing.get_selection().select_path(Gtk.TreePath.new_first())
        self.assertEqual(window.selected()[0].get_basename(), "Straße")
        window.refresh()
        window.visit(Gio.File.new_for_path(str(self.folder / "zz")))
        self.until(lambda: window.status.get_text().startswith("0 items"))
        self.assertFalse(len(window.filtered))
        window.back()
        self.until(lambda: window.status.get_text().startswith("104 items"))
        self.assertEqual([row[1] for row in window.filtered], expected)

    def test_editor(self):
        path = self.folder / "Tide.txt"
        path.write_text("One wave")
        window = self.tool("Editor")
        window.start(str(path))
        window.find.set_text("wave")
        window.find_next()
        self.assertTrue(window.buffer.get_has_selection())
        window.buffer.insert_at_cursor(" 🌊")
        self.assertTrue(window.buffer.get_modified())
        self.assertTrue(window.save())
        self.assertEqual(path.read_text(), "One wave 🌊")
        window.buffer.insert_at_cursor("unsaved")
        path.write_text("changed outside the editor")
        self.assertFalse(window.save())
        self.assertTrue(self.errors.pop())
        self.assertTrue(window.buffer.get_modified())
        self.assertEqual(path.read_text(), "changed outside the editor")

    def test_calculator(self):
        window = self.tool("Calculator")
        window.start()
        for key in "2+3×4=":
            window.press(key)
        self.assertEqual(window.display.get_text(), "14")
        for key in "÷2=":
            window.press(key)
        self.assertEqual(window.display.get_text(), "7")

    def test_preview(self):
        path = self.folder / "test.pdf"
        with cairo.PDFSurface(str(path), 200, 300) as surface:
            for _ in range(2):
                surface.show_page()
        window = self.tool("Preview")
        window.start(str(path))
        window.page(1)
        self.assertEqual(window.index, 1)
        window.load("/usr/share/backgrounds/tidelight/prism-light.jpg")
        frame = cairo.ImageSurface(cairo.FORMAT_ARGB32, 64, 64)
        window.viewer.paint(window.viewer.area, cairo.Context(frame))
        first = window.viewer.surface
        self.assertIsNone(first)  # The 24 MP wallpaper exceeds the cache budget.
        window.image = window.image.new_subpixbuf(0, 0, 120, 100)
        window.viewer.display(image=window.image)
        window.viewer.paint(window.viewer.area, cairo.Context(frame))
        first = window.viewer.surface
        self.assertIsNotNone(first)
        window.viewer.paint(window.viewer.area, cairo.Context(frame))
        self.assertIs(window.viewer.surface, first)
        height = window.image.get_height()
        window.turn()
        self.assertEqual(window.image.get_width(), height)
        self.assertIsNone(window.viewer.surface)

    def test_screenshot(self):
        window = self.tool("Screenshot")
        window.start()
        self.assertGreater(window.image.get_width(), 0)
        path = self.folder / "test.png"
        window.choose = lambda *_: str(path)
        window.save()
        self.assertTrue(path.read_bytes().startswith(b"\x89PNG"))

    def test_terminal(self):
        window = self.tool("Terminal")
        done = []
        window.term.connect("child-exited", lambda _, status: done.append(status))
        window.start("-x", "/usr/bin/true")
        self.until(lambda: bool(done))
        self.assertEqual(done, [0])

    def test_web(self):
        path = self.folder / "sample.html"
        path.write_text("<title>Local page</title><p>Example</p>")
        window = self.tool("Web")
        window.start(path.as_uri())
        self.until(lambda: window.view.get_title() == "Local page")
        self.assertEqual(window.address.get_text(), path.as_uri())
        self.assertTrue(window.view.get_context().get_sandbox_enabled())


if __name__ == "__main__":
    unittest.main()
