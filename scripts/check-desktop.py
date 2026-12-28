"""Run from a Tidelight graphical session to exercise the installed GTK apps."""

from pathlib import Path
import runpy
import sys
from types import SimpleNamespace
import unittest

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("GdkPixbuf", "2.0")
from gi.repository import Gdk, GdkPixbuf, GLib, Gtk


software = runpy.run_path("/usr/bin/tidelight-software", run_name="software")


class DesktopTests(unittest.TestCase):
    def test_prism_icons(self):
        theme = Gtk.IconTheme.new()
        theme.set_custom_theme("Tidelight")
        icons = Path("/usr/share/icons")
        files = [*(icons / "Tidelight/scalable").glob("*/*.svg"),
                 *(icons / "hicolor/scalable/apps").glob("tidelight-*.svg"),
                 *(icons / "hicolor/scalable/status").glob("tidelight-*.svg")]
        self.assertTrue((icons / "Tidelight/scalable/actions/edit-find-symbolic.svg") in files)
        for path in files:
            with self.subTest(name=path.stem):
                size = 16 if path.stem.endswith("-symbolic") else 48
                info = theme.lookup_icon(path.stem, size, Gtk.IconLookupFlags.FORCE_SIZE)
                self.assertIsNotNone(info)
                self.assertEqual(info.get_filename(), str(path))
                image = info.load_icon()
                self.assertEqual(image.get_width(), size)
                if image.get_has_alpha():
                    self.assertGreater(max(image.get_pixels()[3::4]), 100)

    def test_stylesheets(self):
        for name in ("themes/Tidelight/gtk-3.0/gtk.css", "themes/Tidelight-Light/gtk-3.0/gtk.css", "tidelight/desktop-apps.css", "tidelight/shell.css"):
            with self.subTest(name=name):
                css = Gtk.CssProvider()
                problems = []
                css.connect("parsing-error", lambda _css, _section, error: problems.append(str(error)))
                css.load_from_path(str(Path("/usr/share") / name))
                self.assertEqual(problems, [])

    def test_notices(self):
        from desktop_ui import notice
        theme = Gtk.IconTheme.get_default()
        for kind in ("info", "success", "warning", "error"):
            item = notice("Example", kind)
            self.addCleanup(item.destroy)
            image, message = item.get_children()
            name = image.get_icon_name()[0]
            self.assertEqual(name, f"tidelight-{kind}-symbolic")
            self.assertTrue(theme.has_icon(name))
            self.assertTrue(item.get_style_context().has_class("notice-" + kind))
            self.assertEqual(message.get_text(), "Example")
            self.assertTrue(message.get_line_wrap())
        self.assertRaises(ValueError, notice, "Example", "unknown")

    def test_dark_surfaces(self):
        gtk = Gtk.Settings.get_default()
        self.addCleanup(gtk.reset_property, "gtk-theme-name")
        gtk.set_property("gtk-theme-name", "Tidelight")
        window = Gtk.Window()
        self.addCleanup(window.destroy)
        context = window.get_style_context()
        for role in ("paper", "sidebar", "surface", "field", "border", "header_start",
                     "header_end", "button", "button_hover", "hover", "tray", "tray_hover"):
            with self.subTest(role=role):
                found, color = context.lookup_color("tide_" + role)
                self.assertTrue(found)
                self.assertAlmostEqual(color.red, color.green)
                self.assertAlmostEqual(color.green, color.blue)
        _, accent = context.lookup_color("tide_accent")
        self.assertGreater(accent.blue, accent.red)

    def test_default_wallpaper_colors(self):
        from appearance import wallpaper_colors
        for path, neutral in (("/usr/share/backgrounds/tidelight/prism.jpg", True),
                              ("/usr/share/tidelight/hd/prism.jpg", True),
                              ("/usr/share/backgrounds/tidelight/prism-light.jpg", False),
                              ("/home/tidelight/Pictures/prism.jpg", False)):
            with self.subTest(path=path):
                pixbuf = GdkPixbuf.Pixbuf.new(GdkPixbuf.Colorspace.RGB, False, 8, 32, 24)
                pixbuf.fill(0x6080FFFF)
                before = pixbuf.get_pixels()
                after = wallpaper_colors(pixbuf, path).get_pixels()
                if neutral:
                    self.assertEqual(len(set(after[:3])), 1)
                else:
                    self.assertEqual(after, before)

    def test_shell_menu_type_and_theme(self):
        panel = runpy.run_path("/usr/lib/tidelight/panel-glass", run_name="panel")
        css = Gtk.CssProvider()
        css.load_from_path("/usr/share/tidelight/shell.css")
        screen = Gdk.Screen.get_default()
        Gtk.StyleContext.add_provider_for_screen(screen, css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        self.addCleanup(Gtk.StyleContext.remove_provider_for_screen, screen, css)
        gtk = Gtk.Settings.get_default()
        # Override only this test process. Never write to the user's Xfconf.
        self.addCleanup(gtk.reset_property, "gtk-theme-name")
        bar = Gtk.Window()
        self.addCleanup(bar.destroy)
        row = Gtk.Box()
        row.get_style_context().add_class("command-row")
        bar.add(row)
        anchor = panel["button"]("Desktop", "Desktop", lambda *_: None, "front")
        row.add(anchor)
        bar.show_all()
        menu = Gtk.Menu()
        self.addCleanup(menu.destroy)
        menu.get_style_context().add_class("system-menu")
        menu.attach_to_widget(anchor, None)
        activated = []
        item = panel["menu_item"]("Home", lambda: activated.append(True), "user-home", "Super+E")
        menu.append(item)
        menu.show_all()
        _, label, shortcut = item.get_child().get_children()
        self.assertEqual(item.get_accessible().get_name(), "Home")

        def weight(widget):
            return widget.get_pango_context().get_font_description().get_weight()

        for theme in ("Tidelight", "Tidelight-Light", "Tidelight"):
            gtk.set_property("gtk-theme-name", theme)
            self.assertGreater(weight(anchor.get_child()), weight(label))
            self.assertEqual(weight(label), weight(shortcut))
            ink = label.get_style_context().get_color(Gtk.StateFlags.NORMAL)
            self.assertEqual(ink.red > .5, theme == "Tidelight")
        item.activate()
        self.assertEqual(activated, [True])

    def test_launcher_filter_and_keyboard(self):
        launcher = runpy.run_path("/usr/bin/tidelight-launcher", run_name="launcher")
        window = launcher["LauncherWindow"](None)
        self.addCleanup(window.destroy)
        def drain():
            while window.fill_source:
                GLib.MainContext.default().iteration(True)

        self.assertLessEqual(len(window.rows), 12)
        drain()
        rows = list(window.rows)
        self.assertGreater(len(rows), 1)
        pages = [row.application.page for row in rows if row.application.page]
        self.assertCountEqual(pages, launcher["PAGES"])
        for query, page in (("displays", "displays"), ("prism glass", "glass"), ("shortcuts", "shortcuts")):
            window.search.set_text(query)
            self.assertEqual(window.rows[0].application.page, page)
        for query in ("a", "ap", "app", "a", "e", "t", "ter", "terminal"):
            window.search.set_text(query)
            drain()
            self.assertEqual(window.rows, [row for row in window.results.get_children()
                                           if row.get_child_visible()])
        window.search.set_text("fílÈs")
        self.assertEqual(window.rows[0].application.info.get_id(), "tidelight-files.desktop")
        self.assertIs(window.results.get_selected_row(), window.rows[0])
        self.assertIn(window.rows[0], rows)
        window.search.set_text("no-app-with-this-tidelight-id")
        self.assertIsNone(window.results.get_selected_row())
        self.assertFalse(any(row.get_child_visible() for row in rows))
        window.search.set_text("")
        drain()
        self.assertEqual(window.rows, rows)
        window.dismiss()
        self.assertFalse(window.get_visible())
        window.reopen()
        self.assertTrue(window.get_visible())
        drain()
        self.assertEqual(window.rows, rows)
        for key, index in ((Gdk.KEY_Up, 0), (Gdk.KEY_Down, 1), (Gdk.KEY_Up, 0)):
            self.assertTrue(window.move_selection(None, SimpleNamespace(keyval=key)))
            self.assertIs(window.results.get_selected_row(), rows[index])
        window.load_applications()
        drain()
        self.assertEqual(len(window.results.get_children()), len(rows))

    def test_pinned_navigation(self):
        app = software["Software"]()
        window = Gtk.Window(title="Software")
        self.addCleanup(window.destroy)
        app.create_pages(window)
        app.stack.add_titled(Gtk.Label(label="Browse"), "browse", "Browse")
        app.stack.add_titled(Gtk.Label(label="Updates"), "updates", "Updates")
        window.show_all()
        self.assertEqual(window.get_title(), "Software")
        self.assertTrue(app.switcher.is_ancestor(window.get_titlebar()))
        app.stack.set_visible_child_name("updates")
        self.assertEqual(app.stack.get_visible_child_name(), "updates")

    def test_action_icons(self):
        hub = runpy.run_path("/usr/bin/tidelight-welcome", run_name="hub")
        theme = Gtk.IconTheme.get_default()
        actions = list(hub["HOME_ACTIONS"])
        for title, _, icon, _ in actions:
            self.assertTrue(theme.has_icon(icon), f"{title} requires {icon}")

    def test_packagekit_catalog(self):
        # Exercise both async callbacks without opening a registered app or
        # refreshing the network catalog. GI routes callback errors to excepthook.
        app = software["Software"]()
        app.packages = software["Pk"].Client.new()
        window = Gtk.Window()
        self.addCleanup(window.destroy)
        app.create_pages(window)
        app.stack.add_named(app.browse_page(), "browse")
        app.activity = Gtk.Label()
        app.progress = Gtk.ProgressBar()
        window.show_all()
        errors = []
        self.addCleanup(setattr, sys, "excepthook", sys.excepthook)
        sys.excepthook = lambda _kind, error, _traceback: errors.append(str(error))
        app.show_message = lambda title, detail: errors.append(f"{title} {detail}")
        app.search_entry.set_text("xfwm4")
        app.search_entry.emit("activate")
        deadline = GLib.get_monotonic_time() + 60 * 1_000_000
        loop = GLib.MainLoop()

        def check_done():
            if app.busy and GLib.get_monotonic_time() < deadline:
                return True
            loop.quit()
            return False

        GLib.timeout_add(100, check_done)
        loop.run()
        self.assertFalse(app.busy, "PackageKit search timed out")
        self.assertEqual(errors, [])
        self.assertTrue(app.browse_list.get_children(), app.browse_status.get_text())

    def test_software_search_reset(self):
        for title, _, icon, _ in software["EXAMPLES"]:
            self.assertTrue(Gtk.IconTheme.get_default().has_icon(icon), f"{title} requires {icon}")
        app = software["Software"]()
        page = app.browse_page()
        self.addCleanup(page.destroy)
        page.show_all()
        self.assertEqual(app.browse_content.get_visible_child_name(), "examples")
        app.browse_content.set_visible_child_name("results")
        package = software["Package"]("test", "Test", "1", "amd64", "Demo", None)
        app.add_package_row(app.browse_list, package, can_install=True)
        self.assertTrue(app.browse_list.get_visible())
        app.search_entry.set_text("another query")
        self.assertFalse(app.browse_list.get_children())
        self.assertEqual(app.browse_content.get_visible_child_name(), "examples")


if __name__ == "__main__":
    unittest.main()
