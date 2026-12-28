"""Prism settings specific to Hyprland."""
import json
import subprocess
from gi.repository import Gio, GLib, Gtk

OPTIONS = {
    "input:kb_layout": [("us", "English (US)"), ("gb", "English (UK)"), ("de", "German"),
                        ("fr", "French"), ("es", "Spanish"), ("in", "Indian")],
    "input:repeat_rate": [(str(v), str(v)) for v in (15, 25, 35, 50)],
    "input:sensitivity": [("-0.5", "Slow"), ("0", "Normal"), ("0.5", "Fast")],
    "input:touchpad:natural_scroll": [("false", "Standard"), ("true", "Natural")],
    "input:follow_mouse": [("0", "Click to focus"), ("1", "Focus on hover")],
    "decoration:rounding": [("0", "Square"), ("8", "Small"), ("14", "Prism"), ("20", "Large")],
    "animations:enabled": [("true", "On"), ("false", "Off")],
}


def ctl(*args):
    try:
        return subprocess.check_output(["hyprctl", *args], text=True, timeout=15).strip()
    except subprocess.TimeoutExpired as error:
        raise ValueError("Hyprland is busy. Reload the page to retry.") from error
    except subprocess.SubprocessError as error:
        raise ValueError("Hyprland could not apply this change.") from error


def keyword(name, value):
    result = ctl("keyword", name, value)
    if result != "ok":
        raise ValueError(result)


def prefs():
    return Gio.Settings.new("org.tidelight.shell")


def restore():
    for name, value in prefs().get_value("wayland-options").unpack().items():
        if name in OPTIONS and value in dict(OPTIONS[name]):
            try:
                keyword(name, value)
            except ValueError as error:
                print(error)


def option(p, label, key, default):
    def change(value):
        keyword(key, value)
        values = prefs().get_value("wayland-options").unpack()
        values[key] = value
        prefs().set_value("wayland-options", GLib.Variant("a{ss}", values))
    p.choice(label, OPTIONS[key], prefs().get_value("wayland-options").unpack().get(key, default), change)


def keyboard(p):
    p.section("Typing")
    option(p, "Keyboard layout", "input:kb_layout", "us")
    option(p, "Repeat rate", "input:repeat_rate", "25")


def mouse(p):
    p.section("Pointer")
    option(p, "Pointer speed", "input:sensitivity", "0")
    option(p, "Touchpad scrolling", "input:touchpad:natural_scroll", "false")


def windows(p):
    p.section("Window behavior")
    option(p, "Focus", "input:follow_mouse", "0")
    option(p, "Corners", "decoration:rounding", "14")
    option(p, "Animations", "animations:enabled", "true")
    p.note("Windows open floating. Press Super + T to tile the active window. "
           "Hold Super and drag with the left button to move or the right button to resize.")


def workspaces(p):
    p.section("Switch workspace")
    for n in ("1", "2"):
        p.action("Workspace " + n, "Switch", lambda number=n: ctl("dispatch", "workspace", number),
                 "Super + " + n + "   ·   Add Shift to move a window here.")


def shortcuts(p):
    p.section("Keyboard shortcuts")
    for title, keys in [("Applications", "Super + Space"), ("Files", "Super + E"),
                        ("Settings", "Super + ,"), ("Terminal", "Ctrl + Alt + T"),
                        ("Float or tile", "Super + T"), ("Maximize", "Super + F"),
                        ("Switch windows", "Alt + Tab"), ("Screenshot", "Print"),
                        ("Lock screen", "Super + L"), ("Reset displays", "Super + Shift + R")]:
        p.row(title, Gtk.Label(label=keys))


def power(p):
    p.section("Lock screen")
    if "boot=casper" in open("/proc/cmdline").read().split():
        p.note("Automatic locking is off on live media. The live account has no password.")
        return
    p.action("Lock now", "Lock", lambda: Gio.Subprocess.new(["swaylock", "-f", "-c", "101827"], 0),
             "Locks after five minutes of inactivity and before sleep. Press Super + L to lock manually.")


def session(p):
    p.section("Prism on Hyprland")
    def logout():
        p.window.close()
        Gio.Subprocess.new(["/usr/lib/tidelight/wayland-shell", "--logout"], 0)
    p.action("Sign out", "Log Out…", logout, "Save your work and close all windows first.")
    p.note("Select Tidelight (X11) at sign-in for compatibility. On live media choose X11 safe graphics at boot.")


def displays(p):
    p.note("Changes last for this session. Press Super + Shift + R to reset displays. "
           "If the driver rejects a change, sign out and back in.")
    def populate(outputs):
        for output in outputs:
            name = output["name"]
            p.section(output["description"] or name)
            current = f'{output["width"]}x{output["height"]}@{output["refreshRate"]:.2f}Hz'
            modes = list(dict.fromkeys([current, *output["availableModes"]]))
            def change(mode, scale, monitor=output):
                name = monitor["name"]
                old = f'{monitor["width"]}x{monitor["height"]}@{monitor["refreshRate"]}'
                position = f'{monitor["x"]}x{monitor["y"]}'
                def apply(resolution, factor):
                    keyword("monitor", f"{name},{resolution},{position},{factor}")
                apply(mode.removesuffix("Hz"), scale)
                dialog = Gtk.MessageDialog(transient_for=p.window, modal=True, text="Keep these display settings?",
                                           buttons=Gtk.ButtonsType.CANCEL)
                dialog.format_secondary_text("Previous settings return in 15 seconds.")
                dialog.add_button("Keep Changes", Gtk.ResponseType.OK)
                def revert():
                    dialog.response(Gtk.ResponseType.REJECT)
                    return False
                timer = GLib.timeout_add_seconds(15, revert)
                response = dialog.run()
                dialog.destroy()
                if response != Gtk.ResponseType.REJECT:
                    GLib.source_remove(timer)
                if response != Gtk.ResponseType.OK:
                    apply(old, monitor["scale"])
                GLib.idle_add(p.window.reload_page)
            p.choice("Resolution and refresh rate", [(m, m.replace("@", "  ·  ")) for m in modes],
                     current, lambda m, fn=change, s=output["scale"]: fn(m, s))
            p.choice("Scale", [(str(s), f"{s:.0%}") for s in (1.0, 1.25, 1.5, 2.0)],
                     str(float(output["scale"])), lambda s, fn=change, m=current: fn(m, s))
    p.background(lambda: json.loads(ctl("-j", "monitors")), populate)
