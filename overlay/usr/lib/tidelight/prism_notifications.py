"""Session-local freedesktop notifications. Never persist message bodies to disk."""
from datetime import datetime
from itertools import count
import dbus
import dbus.service
from gi.repository import Gdk, Gio, GLib, Gtk, Pango

NOTIFY = "org.freedesktop.Notifications"
PATH = "/org/freedesktop/Notifications"
SS = "org.xfce.ScreenSaver"


def label(text, style="", lines=2):
    item = Gtk.Label(label=text, xalign=0, wrap=True, lines=lines, max_width_chars=38,
                     ellipsize=Pango.EllipsizeMode.END, wrap_mode=Pango.WrapMode.WORD_CHAR)
    if style:
        item.get_style_context().add_class(style)
    return item


def icon(name, title, callback):
    item = Gtk.Button.new_from_icon_name(name + "-symbolic", Gtk.IconSize.BUTTON)
    item.set_tooltip_text(title)
    item.get_accessible().set_name(title)
    item.set_relief(Gtk.ReliefStyle.NONE)
    item.connect("clicked", lambda *_: callback())
    return item


def vertical(spacing=8, margin=0):
    return Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=spacing, margin=margin)


def area():
    display = Gdk.Display.get_default()
    return (display.get_primary_monitor() or display.get_monitor(0)).get_geometry()


def style():
    css = Gtk.CssProvider()
    css.load_from_data(b"""
        .prism-heading {font-size: 1.32em; font-weight: bold;}
        .prism-title {font-weight: bold;}
        .prism-secondary {opacity: 0.76; font-size: 0.92em;}
        .prism-card {background-color: alpha(@theme_fg_color,0.055);
                     border-radius: 12px; padding: 12px;}
        .prism-row {padding: 8px;}
    """)
    Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), css,
                                              Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)


class Notifications(dbus.service.Object):
    def __init__(self, bus, settings, layer=None):
        self.name = dbus.service.BusName(NOTIFY, bus, do_not_queue=True)
        super().__init__(bus, PATH)
        self.settings = settings
        self.ids = count(1)
        self.active = {}
        self.history = {}
        self.expiry = {}
        self.center = self.toast = None
        self.sleeping = False
        self.locked = True
        self.bus = bus
        self.settings.connect("changed", self.changed)
        self.layer = layer
        if layer:
            self.locked = False
            return
        bus.add_signal_receiver(self.screen, signal_name="ActiveChanged", dbus_interface=SS,
                                bus_name=SS, path="/org/xfce/ScreenSaver")
        bus.watch_name_owner(SS, self.locker)

    @property
    def private(self):
        return self.locked or self.sleeping

    def locker(self, owner):
        self.screen(True)
        if owner:
            obj = self.bus.get_object(SS, "/org/xfce/ScreenSaver", introspect=False)
            dbus.Interface(obj, SS).GetActive(reply_handler=self.screen, error_handler=lambda e: None)

    def screen(self, active):
        self.locked = bool(active)
        if self.private:
            for widget in (self.toast, self.center):
                if widget:
                    widget.destroy()

    def changed(self, _, key):
        if key == "history" and not self.settings.get_boolean("history"):
            self.history.clear()
            self.refresh()
        if key == "history-limit":
            self.trim()
        if key == "quiet" and self.settings.get_boolean("quiet") and self.toast:
            self.toast.destroy()

    @dbus.service.method(NOTIFY, out_signature="as")
    def GetCapabilities(self):
        return ["actions", "body"]

    @dbus.service.method(NOTIFY, out_signature="ssss")
    def GetServerInformation(self):
        return ("Prism", "Tidelight", "1.0", "1.2")

    @dbus.service.signal(NOTIFY, signature="uu")
    def NotificationClosed(self, identifier, reason):
        pass

    @dbus.service.signal(NOTIFY, signature="us")
    def ActionInvoked(self, identifier, key):
        pass

    @dbus.service.method(NOTIFY, in_signature="u")
    def CloseNotification(self, identifier):
        self.close(identifier, 3)

    @dbus.service.method(NOTIFY, in_signature="susssasa{sv}i", out_signature="u")
    def Notify(self, app, replaces, icon_name, title, body, actions, hints, timeout):
        identity = replaces if replaces in self.active else next(self.ids)
        if identity in self.expiry:
            GLib.source_remove(self.expiry.pop(identity))
        self.history.pop(identity, None)
        row = (str(app)[:80], str(title)[:180], str(body)[:1024],
               list(zip(actions[:16:2], actions[1:16:2])), datetime.now().strftime("%H:%M"))
        self.active[identity] = row
        if self.settings.get_boolean("history") and not hints.get("transient"):
            self.history[identity] = row
        self.trim()
        if timeout < 0:
            timeout = self.settings.get_int("timeout") * 1000
        if timeout:
            self.expiry[identity] = GLib.timeout_add(timeout, self.close, identity, 1)
        if self.toast:
            self.toast.destroy()
        if not self.private and not self.settings.get_boolean("quiet") and not self.center:
            self.banner(identity, row)
        self.refresh()
        return identity

    def trim(self):
        while len(self.history) > self.settings.get_int("history-limit"):
            self.history.pop(next(iter(self.history)))
        while len(self.active) > 500:
            self.close(next(iter(self.active)), 4)
        self.refresh()

    def close(self, identity, reason):
        if identity in self.expiry:
            timer = self.expiry.pop(identity)
            if reason != 1:
                GLib.source_remove(timer)
        if identity in self.active:
            del self.active[identity]
            self.NotificationClosed(identity, reason)
        if reason != 1:
            self.history.pop(identity, None)
        if self.toast and self.toast.identity == identity:
            self.toast.destroy()
        self.refresh()
        return False

    def invoke(self, identity, key):
        if identity in self.active:
            self.ActionInvoked(identity, key)
            self.close(identity, 2)
            if self.center:
                self.center.destroy()

    def card(self, identity, row):
        app, title, text, actions, time = row
        box = vertical(4)
        box.get_style_context().add_class("prism-card")
        top = Gtk.Box(spacing=8)
        top.pack_start(label(app or "Notification", "prism-secondary", 1), True, True, 0)
        top.add(label(time, "prism-secondary"))
        top.add(icon("window-close", "Dismiss", lambda: self.close(identity, 2)))
        box.add(top)
        box.add(label(title, "prism-title"))
        if text:
            box.add(label(text, lines=3))
        if identity in self.active and actions:
            buttons = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, max_children_per_line=2)
            for key, caption in actions:
                button = Gtk.Button()
                button.add(label(str(caption or "Open")[:40], lines=1))
                button.connect("clicked", lambda _, k=key: self.invoke(identity, k))
                buttons.add(button)
            box.add(buttons)
        return box

    def banner(self, identity, row):
        if self.layer:
            window = self.toast = Gtk.Window()
            self.layer(window)
        else:
            window = self.toast = Gtk.Window(type=Gtk.WindowType.POPUP)
        window.identity = identity
        window.set_type_hint(Gdk.WindowTypeHint.NOTIFICATION)
        window.set_accept_focus(False)
        window.connect("destroy", lambda *_: setattr(self, "toast", None))
        box = self.card(identity, row)
        window.add(box)
        box.show_all()
        rect = area()
        width = max(355, box.get_preferred_width()[1])
        window.set_default_size(width, -1)
        if not self.layer:
            window.move(rect.x + rect.width - width - 16, rect.y + 64)
        window.show_all()

    def clear(self):
        self.history.clear()
        for identity in list(self.active):
            self.close(identity, 2)
        self.refresh()

    def refresh(self):
        if not self.center:
            return
        for child in self.rows.get_children():
            child.destroy()
        rows = dict(self.history)
        rows.update(self.active)
        if not rows:
            self.rows.add(label("You’re all caught up.", "prism-secondary"))
        for identity, row in reversed(rows.items()):
            self.rows.add(self.card(identity, row))
        self.rows.show_all()

    def show(self):
        if self.private:
            return
        if self.center:
            self.center.present()
            return
        if self.toast:
            self.toast.destroy()
        window = self.center = Gtk.Window(title="Notifications", resizable=False)
        window.set_skip_taskbar_hint(True)
        window.connect("destroy", lambda *_: setattr(self, "center", None))
        window.connect("key-press-event", lambda w, e: w.destroy() if e.keyval == Gdk.KEY_Escape else False)
        root = vertical(12, 16)
        top = Gtk.Box(spacing=10)
        top.pack_start(label("Notifications", "prism-heading"), True, True, 0)
        clear = Gtk.Button(label="Clear All")
        clear.connect("clicked", lambda *_: self.clear())
        top.add(clear)
        root.add(top)
        switches = Gtk.Box(spacing=10)
        switches.pack_start(label("Do not disturb"), True, True, 0)
        quiet = Gtk.Switch()
        quiet.get_accessible().set_name("Do not disturb")
        self.settings.bind("quiet", quiet, "active", Gio.SettingsBindFlags.DEFAULT)
        switches.add(quiet)
        root.add(switches)
        rect = area()
        scroll = Gtk.ScrolledWindow()
        scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scroll.set_size_request(365, min(430, max(120, rect.height - 320)))
        self.rows = vertical()
        scroll.add(self.rows)
        root.add(scroll)
        window.add(root)
        self.refresh()
        window.move(rect.x + rect.width - 423, rect.y + 66)
        window.show_all()
