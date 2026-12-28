"""Run in a disposable Prism login with a live user bus. No power actions."""
import sys
import time
import unittest
from types import SimpleNamespace

import dbus
from dbus.mainloop.glib import DBusGMainLoop
import gi
gi.require_version("Gtk", "3.0")
gi.require_version("Wnck", "3.0")
from gi.repository import GLib, Gtk

sys.path.insert(0, "/usr/lib/tidelight")
from prism_power import Power
from prism_notifications import NOTIFY, PATH
from prism_tray import WATCH
import shell_preferences as prefs

DBusGMainLoop(set_as_default=True)
bus = dbus.SessionBus()


class SessionTests(unittest.TestCase):
    def test_owners(self):
        owner = bus.get_name_owner("org.tidelight.Session")
        for name in (NOTIFY, WATCH):
            self.assertEqual(bus.get_name_owner(name), owner)
        self.assertFalse(bus.name_has_owner("org.xfce.SessionManager"))
        self.assertTrue(bus.name_has_owner("org.xfce.ScreenSaver"))

    def test_notifications(self):
        remote = dbus.Interface(bus.get_object(NOTIFY, PATH), NOTIFY)
        closed = []
        handler = remote.connect_to_signal("NotificationClosed", lambda i, r: closed.append((i, r)))
        self.addCleanup(handler.remove)
        self.assertIn("actions", remote.GetCapabilities())
        identifier = remote.Notify("Prism checks", 0, "", "Checking actions", "", ["open", "Open"], {}, 0)
        self.assertEqual(identifier, remote.Notify("Prism checks", identifier, "", "Updated", "", [], {}, 0))
        remote.CloseNotification(identifier)
        expires = remote.Notify("Prism checks", 0, "", "Timeout", "", [], {"transient": True}, 150)
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline and len(closed) < 2:
            GLib.MainContext.default().iteration(False)
            time.sleep(.02)
        self.assertIn((identifier, 3), closed)
        self.assertIn((expires, 1), closed)

    def test_shortcut(self):
        store = prefs.settings()
        saved = store.get_value("shortcuts")
        self.addCleanup(store.set_value, "shortcuts", saved)
        current = saved.unpack()
        self.assertTrue(current)
        self.assertTrue(store.get_value("wallpapers").unpack())
        key = "/commands/custom/<Primary><Shift><Alt>F9"
        self.assertNotIn(key, current)
        with self.assertRaises(ValueError):
            prefs.update("shortcuts", [("/commands/custom/<Alt><Shift><Primary>F9", "one"),
                                       (key, "two")])
        prefs.update("shortcuts", [(key, "tidelight-settings")])
        def wait(value):
            deadline = time.monotonic() + 6
            while time.monotonic() < deadline:
                if prefs.Preferences().get(prefs.KEYS, key) == value:
                    return
                time.sleep(.1)
            self.fail("X11 shortcut adapter did not converge")
        wait("tidelight-settings")
        prefs.update("shortcuts", [(key, None)])
        wait(None)

    def test_battery(self):
        readings = {"IsPresent": True, "State": 2, "Percentage": 14}
        messages = []
        probe = SimpleNamespace(low=False, device=SimpleNamespace(
            get_cached_property=lambda key: GLib.Variant("i", int(readings[key]))),
            notices=SimpleNamespace(settings=SimpleNamespace(get_int=lambda _: 15),
                                    Notify=lambda *msg: messages.append(msg)))
        for pct in (70, 15, 14, 12, 55, 14):
            readings["Percentage"] = pct
            Power.battery(probe)
        self.assertEqual(len(messages), 2)
        readings["State"] = 1
        Power.battery(probe)
        self.assertFalse(probe.low)


if __name__ == "__main__":
    unittest.main()
