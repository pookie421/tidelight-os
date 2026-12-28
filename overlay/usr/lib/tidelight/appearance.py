"""Tidelight owns the theme preference. The panel adapts it to X11."""
import sys

from gi.repository import Gio, GLib


def wallpaper_colors(image, path):
    """Match the neutral dark surfaces without filtering personal wallpapers."""
    if str(path) in ("/usr/share/backgrounds/tidelight/prism.jpg",
                     "/usr/share/tidelight/hd/prism.jpg"):
        image.saturate_and_pixelate(image, 0.0, False)
    return image


def preferences():
    return Gio.Settings.new("org.tidelight.appearance")


def set_theme(name):
    if not name.strip() or not preferences().set_string("theme", name):
        raise ValueError("The application theme could not be saved.")


class ThemeBridge:
    """Import once, then mirror changes in either direction without echoing writes."""

    SERVICE = "org.xfce.Xfconf"
    PATH = "/org/xfce/Xfconf"
    KEY = "/Net/ThemeName"

    def __init__(self, bus, prefs=None, channel="xsettings"):
        self.bus = bus
        self.channel = channel
        self.prefs = prefs if prefs is not None else preferences()
        self.current = None
        self.pending = None
        self.subscription = bus.signal_subscribe(
            self.SERVICE, self.SERVICE, "PropertyChanged", self.PATH, channel,
            Gio.DBusSignalFlags.NONE, self.external)
        self.handler = self.prefs.connect("changed::theme", self.apply)
        self.call("GetProperty", GLib.Variant("(ss)", (channel, self.KEY)), self.start)

    def call(self, method, params, callback):
        self.bus.call(self.SERVICE, self.PATH, self.SERVICE, method, params, None,
                      Gio.DBusCallFlags.NONE, 3000, None, callback)

    def start(self, bus, result):
        try:
            theme = bus.call_finish(result).unpack()[0]
        except GLib.Error as error:
            print(f"Could not import the X11 theme: {error}", file=sys.stderr)
            return
        if self.current is not None:
            return
        self.current = theme
        if self.prefs.get_user_value("theme") is None:
            self.prefs.set_string("theme", theme)
        else:
            self.apply()

    def external(self, bus, sender, path, interface, signal, params):
        _, key, theme = params.unpack()
        if key != self.KEY or not isinstance(theme, str) or not theme:
            return
        self.current = theme
        if not self.pending and self.prefs.get_string("theme") != theme:
            self.prefs.set_string("theme", theme)

    def apply(self, *_):
        # Send one write at a time. Rapid changes collapse to the most recent
        # preference when the in-flight D-Bus call completes.
        target = self.prefs.get_string("theme")
        if self.pending or target == self.current or not target:
            return
        self.pending = target
        value = GLib.Variant("s", target)
        self.call("SetProperty", GLib.Variant("(ssv)", (self.channel, self.KEY, value)), self.applied)

    def applied(self, bus, result):
        target, self.pending = self.pending, None
        try:
            bus.call_finish(result)
            self.current = target
        except GLib.Error as error:
            print(f"Could not apply the X11 theme: {error}", file=sys.stderr)
            if self.prefs.get_string("theme") == target:
                if self.current:
                    self.prefs.set_string("theme", self.current)
                return
        self.apply()

    def close(self):
        self.prefs.disconnect(self.handler)
        self.bus.signal_unsubscribe(self.subscription)
