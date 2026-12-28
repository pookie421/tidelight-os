"""The system locker handles authentication. Leave power policy with the
installed power manager until the suspend and battery hardware gates pass.
"""
import os
import dbus
from gi.repository import Gio, GLib, Gtk, Wnck
from prism_notifications import SS, label, vertical

LOGIN = "org.freedesktop.login1"
MANAGER = LOGIN + ".Manager"
UP = "org.freedesktop.UPower"


def warn(text):
    dialog = Gtk.MessageDialog(text=text, message_type=Gtk.MessageType.WARNING,
                               buttons=Gtk.ButtonsType.CLOSE)
    dialog.connect("response", lambda w, *_: w.destroy())
    dialog.show_all()


def visible_windows():
    screen = Wnck.Screen.get_default()
    screen.force_update()
    return [w for w in screen.get_windows() if w.get_pid() != os.getpid()
            and w.get_window_type() in (Wnck.WindowType.NORMAL, Wnck.WindowType.DIALOG)
            and not w.is_skip_tasklist()]


class Power:
    def __init__(self, bus, notices, finish):
        self.bus = bus
        self.notices = notices
        self.finish = finish
        self.dialog = None
        self.delay = None
        self.low = False
        self.system = dbus.SystemBus()
        self.login = dbus.Interface(self.system.get_object(LOGIN, "/org/freedesktop/login1"), MANAGER)
        self.system.add_signal_receiver(self.sleep, "PrepareForSleep", MANAGER, LOGIN,
                                        "/org/freedesktop/login1")
        self.inhibit()
        self.session = None
        try:
            path = self.login.GetSessionByPID(os.getpid())
            self.session = dbus.Interface(self.system.get_object(LOGIN, path), LOGIN + ".Session")
            self.session.connect_to_signal("Lock", self.lock)
            self.bus.add_signal_receiver(self.idle, "ActiveChanged", SS, SS, "/org/xfce/ScreenSaver")
        except dbus.DBusException as error:
            print(error)
        self.device = Gio.DBusProxy.new_for_bus_sync(
            Gio.BusType.SYSTEM, Gio.DBusProxyFlags.NONE, None, UP,
            "/org/freedesktop/UPower/devices/DisplayDevice", UP + ".Device", None)
        self.device.connect("g-properties-changed", self.battery)
        notices.settings.connect("changed::battery-warning", self.battery)
        self.battery()

    def idle(self, active):
        # The locker is the X11 idle source. Never unlock in response to a
        # remote request. Authentication stays with the locker.
        self.session.SetIdleHint(bool(active), reply_handler=lambda: None,
                                 error_handler=lambda e: print(e))

    def battery(self, *_):
        def prop(key):
            value = self.device.get_cached_property(key)
            return value.unpack() if value else 0
        pct = prop("Percentage")
        threshold = self.notices.settings.get_int("battery-warning")
        low = prop("IsPresent") and prop("State") == 2 and pct <= threshold
        if low and not self.low:
            self.notices.Notify("Power", 0, "battery-low", f"Battery at {pct:.0f}%",
                                "Connect a charger and save your work.", [], {}, 15000)
        self.low = low

    def inhibit(self):
        try:
            self.delay = self.login.Inhibit("sleep", "Tidelight", "Activate the screen locker", "delay").take()
        except dbus.DBusException as error:
            print(error)

    def sleep(self, entering):
        self.notices.sleeping = bool(entering)
        if entering:
            self.notices.screen(True)
            self.lock()
        else:
            if self.delay is not None:
                os.close(self.delay)
                self.delay = None
            self.inhibit()
            self.notices.locker(self.bus.name_has_owner(SS))

    def lock(self):
        try:
            if not self.bus.name_has_owner(SS):
                raise RuntimeError("The screen locker is unavailable.")
            locker = dbus.Interface(self.bus.get_object(SS, "/org/xfce/ScreenSaver"), SS)
            locker.Lock(timeout=2)
            # A delay inhibitor is bounded by logind. Keep it until the
            # installed locker acknowledges activation or logind times out.
            attempts = 0
            def check():
                nonlocal attempts
                attempts += 1
                try:
                    if locker.GetActive(timeout=1):
                        if self.delay is not None and self.notices.sleeping:
                            os.close(self.delay)
                            self.delay = None
                        return False
                except dbus.DBusException:
                    pass
                if attempts >= 20:
                    warn("Screen lock was not confirmed.")
                    return False
                return True
            GLib.timeout_add(120, check)
        except (RuntimeError, dbus.DBusException) as error:
            warn("Could not lock the screen. " + str(error))

    def show(self):
        if self.dialog:
            self.dialog.present()
            return
        window = self.dialog = Gtk.Window(title="Session", resizable=False)
        window.set_position(Gtk.WindowPosition.CENTER)
        window.connect("destroy", lambda *_: setattr(self, "dialog", None))
        window.connect("key-press-event", lambda w, e: w.destroy() if e.keyval == 65307 else False)
        root = vertical(12, 22)
        root.add(label("End your session?", "prism-heading"))
        root.add(label("Save your work and close your windows first."))
        row = Gtk.Box(spacing=8, homogeneous=True)
        for title, action in (("Cancel", ""), ("Log Out", "Logout"), ("Restart", "Reboot"),
                              ("Shut Down", "PowerOff")):
            item = Gtk.Button(label=title)
            item.connect("clicked", lambda _, a=action: self.request(a))
            row.add(item)
        root.add(row)
        window.add(root)
        window.show_all()

    def request(self, action):
        self.dialog.destroy()
        if not action:
            return
        windows = visible_windows()
        if windows:
            warn("Close your open windows first.\n" + "\n".join(w.get_name() or "Window" for w in windows[:6]))
            return
        Gio.Settings.sync()
        if action == "Logout":
            self.finish()
        elif action in ("Reboot", "PowerOff"):
            try:
                getattr(self.login, action)(True, reply_handler=lambda: None,
                                            error_handler=lambda error: warn(str(error)), timeout=120)
            except dbus.DBusException as error:
                warn(str(error))
