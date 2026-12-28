"""Run inside a Tidelight session. Only write to a disposable Xfconf channel."""
import runpy
import sys
import time
import unittest
from uuid import uuid4

settings = runpy.run_path("/usr/bin/tidelight-settings", run_name="settings")
from gi.repository import Gio, GLib, Gtk
from appearance import ThemeBridge
from settings_backend import Preferences, display_args, network_rows, parse_outputs


class SettingsTests(unittest.TestCase):
    def test_pages(self):
        app = settings["Settings"]()
        app.set_flags(app.get_flags() | Gio.ApplicationFlags.NON_UNIQUE)
        app.register(None)
        errors = []
        self.addCleanup(setattr, sys, "excepthook", sys.excepthook)
        sys.excepthook = lambda kind, error, tb: errors.append(str(error))
        w = settings["SettingsWindow"](app)
        self.addCleanup(w.destroy)
        w.error = lambda e: errors.append(str(e))
        for key in settings["PAGES"]:
            with self.subTest(page=key):
                w.navigate(key)
                deadline = time.monotonic() + 20
                while w.activity.props.active and time.monotonic() < deadline:
                    Gtk.main_iteration_do(False)
                    time.sleep(.01)
                self.assertFalse(w.activity.props.active)
                self.assertEqual(w.current, key)
                self.assertIsNotNone(w.page.group, [a.get_text() for a in w.page if isinstance(a, Gtk.Label)])
                self.assertEqual(errors, [])
        w.search.set_text("wallpaper")
        self.assertEqual(w.current, "desktop")
        w.search.set_text("tint")
        self.assertEqual(w.current, "glass")

    def test_round_trip(self):
        prefs = Preferences()
        channel = "tidelight-test-" + uuid4().hex
        for key, value, kind in (("/enabled", True, "b"), ("/delay", 14, "u"),
                                 ("/name", "Tide", "s"), ("/names", ["a", "b"], "av")):
            self.addCleanup(prefs.reset, channel, key)
            prefs.set(channel, key, value, kind)
            self.assertEqual(prefs.get(channel, key), value)
            self.assertEqual(prefs.channel(channel)[key].get_type_string(), kind)
        with self.assertRaises(GLib.Error):
            prefs.change([(channel, "/enabled", False), (channel, "invalid", True)])
        self.assertTrue(Preferences().get(channel, "/enabled"))

    def test_theme_bridge(self):
        # Exercise the actual session bus without changing the user's theme.
        store = Gio.Settings.new_with_backend("org.tidelight.appearance",
                                               Gio.memory_settings_backend_new())
        channel = "tidelight-test-" + uuid4().hex
        xf = Preferences()
        self.addCleanup(xf.reset, channel, ThemeBridge.KEY)
        xf.set(channel, ThemeBridge.KEY, "Custom theme")
        bridge = ThemeBridge(xf.bus, store, channel)
        self.addCleanup(bridge.close)

        def wait_for(name):
            deadline = time.monotonic() + 5
            while time.monotonic() < deadline:
                Gtk.main_iteration_do(False)
                if (bridge.current == name and not bridge.pending
                        and store.get_string("theme") == name):
                    self.assertEqual(Preferences().get(channel, ThemeBridge.KEY), name)
                    return
                time.sleep(.01)
            self.fail(f"Theme did not converge to {name}")

        wait_for("Custom theme")
        store.set_string("theme", "Tidelight-Light")
        store.set_string("theme", "Tidelight")
        wait_for("Tidelight")
        xf.set(channel, ThemeBridge.KEY, "External")
        wait_for("External")

    def test_devices(self):
        state = parse_outputs("HDMI-1 connected primary 1920x1080+0+0\n   1920x1080  60.00*+ 59.94\n")
        self.assertIn("--primary", display_args(state))
        state["HDMI-1"]["mode"] = None
        with self.assertRaises(ValueError):
            display_args(state)
        self.assertEqual(list(network_rows(r"Lab\:east:WPA2:80")), [["Lab:east", "WPA2", "80"]])


if __name__ == "__main__":
    unittest.main()
