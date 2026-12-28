"""Prism settings and the compatibility adapter for X11 desktop services."""
import os
import sys
from gi.repository import Gio, GLib, Gtk
from settings_backend import Preferences

WALL = "xfce4-desktop"
KEYS = "xfce4-keyboard-shortcuts"
PREFIXES = ("/commands/custom/", "/xfwm4/custom/")
PRISM = os.environ.get("TIDELIGHT_SESSION") in ("prism", "wayland")


def settings():
    return Gio.Settings.new("org.tidelight.shell")


def open_page(page):
    bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
    bus.call("org.tidelight.Session", "/org/tidelight/Session", "org.tidelight.Session",
             "Open", GLib.Variant("(s)", (page,)), None, Gio.DBusCallFlags.NO_AUTO_START,
             2000, None, None)


def notification_settings():
    store = settings()
    if store.get_boolean("notifications-imported"):
        return store
    try:
        props = Preferences().channel("xfce4-notifyd")
        for key, name in (("quiet", "/do-not-disturb"), ("history", "/notification-log"),
                          ("timeout", "/expire-timeout"), ("history-limit", "/log-max-size")):
            if name not in props or store.get_user_value(key) is not None:
                continue
            value = props[name].unpack()
            if key in ("quiet", "history"):
                store.set_boolean(key, bool(value))
            elif key == "timeout":
                store.set_int(key, min(120, max(1, value)))
            else:
                store.set_int(key, min(500, max(10, value)))
        store.set_boolean("notifications-imported", True)
    except (GLib.Error, TypeError) as error:
        print(error, file=sys.stderr)
    return store


def owned(channel, path):
    if channel == WALL:
        return path.startswith("/backdrop/screen") and path.endswith("/last-image")
    return channel == KEYS and path.startswith(PREFIXES) and path.count("/") == 3 and not path.endswith("/override")


def validate(bindings, existing=None):
    # Xfwm includes legacy aliases. A collision already present in an
    # imported profile must not prevent unrelated changes.
    existing = existing or {}
    seen = {}
    for path, command in bindings.items():
        key = path.rsplit("/", 1)[-1]
        code, mods = Gtk.accelerator_parse(key)
        edited = existing.get(path) != command
        if edited and (not owned(KEYS, path) or not command.strip() or not code):
            raise ValueError("Invalid shortcut " + key)
        token = (code, int(mods))
        if token in seen and (edited or seen[token]):
            raise ValueError("That shortcut is already assigned to another command or window action.")
        seen[token] = edited


def update(key, changes):
    prefs = settings()
    values = prefs.get_value(key).unpack()
    for path, value in changes:
        if value is None:
            values.pop(path, None)
        else:
            values[path] = value
    if key == "shortcuts":
        validate(values, prefs.get_value(key).unpack())
    if not prefs.set_value(key, GLib.Variant("a{ss}", values)):
        raise ValueError("Cannot save the shell preference.")


class X11Preferences:
    """Keep the X11 key grabbers and wallpaper cache in sync with Prism.

    The restore session can still edit Xfconf. Import its live changes and
    coalesce multi-property writes before updating either side.
    """
    def __init__(self, store=None, backend=None):
        self.store = store or settings()
        self.x = backend or Preferences()
        self.pending = {}
        for channel, key in ((WALL, "wallpapers"), (KEYS, "shortcuts")):
            self.x.bus.signal_subscribe("org.xfce.Xfconf", "org.xfce.Xfconf", None,
                                        "/org/xfce/Xfconf", channel, Gio.DBusSignalFlags.NONE,
                                        self.external, key)
            self.store.connect("changed::" + key, self.apply, channel)
            self.sync(channel, key, True)

    def read(self, channel):
        self.x.cache.pop(channel, None)
        return {k: v.unpack() for k, v in self.x.channel(channel).items()
                if owned(channel, k) and v.get_type_string() == "s"}

    def external(self, bus, sender, path, interface, signal, args, key):
        channel, prop, *_ = args.unpack()
        if owned(channel, prop) and key not in self.pending:
            self.pending[key] = GLib.timeout_add(180, self.sync, channel, key, False)

    def sync(self, channel, key, initial):
        self.pending.pop(key, None)
        try:
            current = self.read(channel)
            stored = self.store.get_user_value(key)
            if initial and stored is not None and PRISM:
                # Keep new outputs and shortcuts installed since the last login.
                current.update(stored.unpack())
            if stored is None or current != stored.unpack():
                self.store.set_value(key, GLib.Variant("a{ss}", current))
            elif initial and PRISM:
                self.apply(self.store, key, channel)
        except GLib.Error as error:
            print(error, file=sys.stderr)
        return False

    def apply(self, store, key, channel):
        if store.get_user_value(key) is None:
            self.sync(channel, key, False)
            return
        target = store.get_value(key).unpack()
        try:
            current = self.read(channel)
            if current == target:
                return
            if key == "shortcuts":
                validate(target, current)
            writes = [(channel, path) for path in current.keys() - target.keys() if channel == KEYS]
            writes.extend((channel, path, value) for path, value in target.items()
                          if owned(channel, path) and current.get(path) != value)
            self.x.change(writes)
        except (GLib.Error, ValueError) as error:
            print("Cannot apply Prism preferences", error, file=sys.stderr)
            GLib.idle_add(self.sync, channel, key, False)
