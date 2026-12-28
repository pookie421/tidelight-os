"""Smoke-test a disposable, running Tidelight Hyprland session."""
import argparse
import json
import os
import subprocess
import time

import dbus
from dbus.mainloop.glib import DBusGMainLoop
from gi.repository import GLib


def ctl(*args):
    return subprocess.check_output(["hyprctl", *args], text=True, timeout=15).strip()


def wait_for(predicate):
    deadline = time.monotonic() + 35
    while not predicate():
        if time.monotonic() > deadline:
            raise RuntimeError("Session check timed out")
        time.sleep(0.5)


def request(bus, method, *params):
    loop = GLib.MainLoop()
    replies = {}
    def response(status, results, path=None):
        replies[str(path)] = (int(status), results)
        loop.quit()
    listener = bus.add_signal_receiver(response, "Response", "org.freedesktop.portal.Request",
                                       "org.freedesktop.portal.Desktop", path_keyword="path")
    try:
        path = str(method(*params, timeout=45))
        timeout = GLib.timeout_add_seconds(40, loop.quit)
        loop.run()
        if path not in replies:
            raise RuntimeError("No response for " + path)
        GLib.source_remove(timeout)
        return replies[path]
    finally:
        listener.remove()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--chooser", action="store_true", help="Open a chooser and wait for Cancel")
    args = parser.parse_args()
    if not os.getenv("HYPRLAND_INSTANCE_SIGNATURE"):
        raise SystemExit("Run inside the Tidelight Hyprland session.")
    assert not ctl("configerrors")
    def ready():
        layers = ctl("layers")
        return all("namespace: " + name in layers for name in ("prism-bar", "prism-background", "prism-dock"))
    wait_for(ready)
    print("Configuration and Prism surfaces passed.")

    DBusGMainLoop(set_as_default=True)
    bus = dbus.SessionBus()
    for name in ("org.freedesktop.Notifications", "org.kde.StatusNotifierWatcher"):
        assert bus.get_name_owner(name) == bus.get_name_owner("org.tidelight.Session"), name
    notice = dbus.Interface(bus.get_object("org.freedesktop.Notifications",
                            "/org/freedesktop/Notifications"), "org.freedesktop.Notifications")
    assert notice.GetServerInformation()[0] == "Prism"
    identity = notice.Notify("Tidelight", 0, "", "Desktop test", "Prism is running.", [], {}, 0)
    try:
        wait_for(lambda: "namespace: prism-banner" in ctl("layers"))
    finally:
        notice.CloseNotification(identity)
    print("Prism notification and status services passed.")

    service = "org.freedesktop.portal.Desktop"
    portal = bus.get_object(service, "/org/freedesktop/portal/desktop")
    share = dbus.Interface(portal, "org.freedesktop.portal.ScreenCast")
    status, result = request(bus, share.CreateSession, {"session_handle_token": "tidelight_test"})
    assert status == 0, result
    session = bus.get_object(service, result["session_handle"], introspect=False)
    dbus.Interface(session, "org.freedesktop.portal.Session").Close()
    print("Opened and closed a ScreenCast session without requesting any content.")
    if args.chooser:
        print("Click Cancel in the test chooser.")
        chooser = dbus.Interface(portal, "org.freedesktop.portal.FileChooser")
        status, _ = request(bus, chooser.OpenFile, "", "Choose a file", dbus.Dictionary({}, signature="sv"))
        assert status == 1
        print("Portal file chooser cancellation passed.")
    for monitor in json.loads(ctl("-j", "monitors")):
        image = subprocess.check_output(["/usr/lib/tidelight/wayland-capture", "monitor",
                                         str(monitor["x"]), str(monitor["y"])], timeout=45)
        assert image.startswith(b"\x89PNG\r\n\x1a\n")
        print("Captured", monitor["name"], "in memory.")


if __name__ == "__main__":
    main()
