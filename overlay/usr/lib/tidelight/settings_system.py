"""Session, system services and the typed desktop property editor."""
from datetime import datetime
from pathlib import Path
import platform
import shutil

import shell_preferences as shell_config
from settings_backend import command
from settings_ui import combo, entry
from workspace import button
from gi.repository import Gio, GLib, Gtk, Pango

CONFIG = Path(GLib.get_user_config_dir())
POWER = "xfce4-power-manager"
PREFIX = "/xfce4-power-manager/"


def power(p):
    if shell_config.PRISM:
        prefs = shell_config.settings()
        p.section("Battery")
        p.choice("Low battery alert", [(n, f"{n}%") for n in (5, 10, 15, 20, 25, 30)],
                 prefs.get_int("battery-warning"), lambda n: prefs.set_int("battery-warning", int(n)))
    p.section("Energy")
    p.switch("Presentation mode", POWER, PREFIX + "presentation-mode", False, "Keep the display awake.")
    p.switch("Display power management", POWER, PREFIX + "dpms-enabled", True)
    p.select("Power button", POWER, PREFIX + "power-button-action",
             [(0, "Do nothing"), (1, "Suspend"), (3, "Ask"), (4, "Shut down")], 3, "u")
    for source, title in (("ac", "Plugged in"), ("battery", "On battery")):
        p.section(title)
        p.number("Display sleep (minutes)", POWER, PREFIX + f"dpms-on-{source}-sleep",
                 10 if source == "ac" else 5, 0, 360, "u", "0 keeps the screen awake.")
        p.number("Switch off display (minutes)", POWER, PREFIX + f"dpms-on-{source}-off",
                 15 if source == "ac" else 10, 0, 360, "u")
        p.select("Suspend when idle", POWER, PREFIX + "inactivity-on-" + source,
                 [(14, "Never")] + [(n, f"{n} minutes") for n in (15, 20, 30, 45, 60, 90, 120)], 14, "u")
    p.section("Screen lock")
    saver = "xfce4-screensaver"
    p.switch("Enable screensaver", saver, "/saver/enabled", True)
    p.switch("Start when idle", saver, "/saver/idle-activation/enabled", True)
    p.number("Idle delay (minutes)", saver, "/saver/idle-activation/delay", 5, 1, 480)
    p.switch("Lock on screensaver activation", saver, "/lock/saver-activation/enabled", True)
    p.number("Lock delay (minutes)", saver, "/lock/saver-activation/delay", 0, 0, 480)
    if shell_config.PRISM:
        p.note("Prism requests a screen lock before sleep.")
        return
    p.toggle("Lock on sleep", p.prefs.get(POWER, PREFIX + "lock-screen-suspend-hibernate", True),
             lambda v: p.prefs.change([(POWER, PREFIX + "lock-screen-suspend-hibernate", v),
                                       (saver, "/lock/sleep-activation", v), ("xfce4-session", "/shutdown/LockScreen", v)]))


def notifications(p):
    if shell_config.PRISM:
        prefs = shell_config.settings()
        p.section("Notification Center")
        p.action("Recent notifications", "Open", lambda: shell_config.open_page("notifications"))
        quiet = p.row("Do not disturb", Gtk.Switch(), "Silence banners while you work.")
        prefs.bind("quiet", quiet, "active", Gio.SettingsBindFlags.DEFAULT)
        p.choice("Default banner duration", [(s, f"{s} seconds") for s in (3, 5, 8, 15, 30, 60)],
                 prefs.get_int("timeout"), lambda v: prefs.set_int("timeout", int(v)))
        p.section("History")
        p.toggle("Keep recent notifications", prefs.get_boolean("history"),
                 lambda v: prefs.set_boolean("history", v), "History is cleared when you sign out.")
        p.choice("Maximum entries", [(n, str(n)) for n in (10, 25, 50, 100, 200, 500)],
                 prefs.get_int("history-limit"), lambda v: prefs.set_int("history-limit", int(v)))
        return
    channel = "xfce4-notifyd"
    p.section("Banners")
    p.switch("Do not disturb", channel, "/do-not-disturb")
    p.switch("Hide automatically", channel, "/expire-timeout-enabled", True)
    p.number("Show for (seconds)", channel, "/expire-timeout", 10, 1, 120)
    p.switch("Allow apps to set duration", channel, "/expire-timeout-allow-override", True)
    p.switch("Fade out", channel, "/do-fadeout", True)
    p.switch("Slide out", channel, "/do-slideout")
    p.section("History")
    p.switch("Record notifications", channel, "/notification-log")
    p.number("Maximum entries", channel, "/log-max-size", 1000, 10, 10000, "u")
    known = p.prefs.get(channel, "/applications/known_applications", [])
    if known:
        p.section("Allow notifications")
    for name in known:
        key = "/applications/muted_applications"

        def change(allowed, app=name):
            muted = set(p.prefs.get(channel, key, []))
            (muted.discard if allowed else muted.add)(app)
            if muted:
                p.prefs.set(channel, key, sorted(muted), "av")
            else:
                p.prefs.reset(channel, key)

        p.toggle(name, name not in p.prefs.get(channel, key, []), change)


def apps(p):
    p.section("Open by default")

    def choose(types):
        chooser = Gtk.AppChooserDialog.new_for_content_type(p.window, Gtk.DialogFlags.MODAL, types[0])
        chooser.get_widget().set_show_all(True)
        if chooser.run() == Gtk.ResponseType.OK:
            info = chooser.get_app_info()
        else:
            info = None
        chooser.destroy()
        if info:
            for kind in types:
                info.set_as_default_for_type(kind)
            p.window.reload_page()

    for title, types in (("Web browser", ("x-scheme-handler/https", "x-scheme-handler/http",
                                           "text/html", "application/xhtml+xml")),
                         ("Email", ("x-scheme-handler/mailto",)), ("Folders", ("inode/directory",)),
                         ("Plain text", ("text/plain",)), ("PDF documents", ("application/pdf",)),
                         ("Pictures", ("image/png", "image/jpeg", "image/tiff", "image/bmp", "image/gif"))):
        current = Gio.AppInfo.get_default_for_type(types[0], False)
        p.action(title, "Choose…", lambda kinds=types: choose(kinds),
                 current.get_display_name() if current else "No default")
    field = entry()
    field.set_placeholder_text("e.g. audio/mpeg")
    row = Gtk.Box(spacing=6)
    row.add(field)
    row.add(button("Choose…", lambda: p.apply(lambda: choose([field.get_text().strip()]))))
    p.row("Other file type", row)

    p.section("Desktop helpers")
    p.note("These choices apply to programs that request a desktop helper by role.")
    path = CONFIG / "xfce4/helpers.rc"
    defaults = {}
    for folder in [*reversed(GLib.get_system_config_dirs()), CONFIG]:
        config = Path(folder) / "xfce4/helpers.rc"
        if config.is_file():
            defaults.update(line.split("=", 1) for line in config.read_text().splitlines()
                            if "=" in line and not line.startswith("#"))
    helpers = {}
    for file in Path("/usr/share/xfce4/helpers").glob("*.desktop"):
        data = GLib.KeyFile()
        data.load_from_file(str(file), GLib.KeyFileFlags.NONE)
        group = "Desktop Entry"
        try:
            bins = data.get_string_list(group, "X-XFCE-Binaries")
            if any(shutil.which(b) for b in bins):
                category = data.get_string(group, "X-XFCE-Category")
                helpers.setdefault(category, []).append((file.stem, data.get_locale_string(group, "Name", None)))
        except GLib.Error:
            continue

    def save(role, value):
        lines = path.read_text().splitlines() if path.exists() else []
        lines = [line for line in lines if not line.startswith(role + "=")]
        path.parent.mkdir(parents=True, exist_ok=True)
        GLib.file_set_contents(str(path), ("\n".join([*lines, role + "=" + value]) + "\n").encode())

    for role, title in (("TerminalEmulator", "Terminal"), ("FileManager", "File manager"),
                        ("WebBrowser", "Browser"), ("MailReader", "Mail reader")):
        if role in helpers:
            p.choice(title, sorted(helpers[role]), defaults.get(role), lambda v, r=role: save(r, v))


def session(p):
    p.section("Sign-in")
    marker = CONFIG / "tidelight/welcome-at-login"

    def show_hub(active):
        if active:
            marker.parent.mkdir(parents=True, exist_ok=True)
            marker.touch()
        else:
            marker.unlink(missing_ok=True)

    p.toggle("Show Tidelight Hub at sign-in", marker.is_file(), show_hub)
    if shell_config.PRISM:
        p.action("Log out, restart or shut down", "Review…", lambda: shell_config.open_page("session"),
                 "Save your work and close all windows before signing out.")
    else:
        p.switch("Save session at logout", "xfce4-session", "/general/SaveOnExit")
        p.switch("Confirm logout", "xfce4-session", "/general/PromptOnLogout", True)
    p.section("Startup applications")
    autostart = CONFIG / "autostart"
    files = {}
    for base in [*reversed(GLib.get_system_config_dirs()), CONFIG]:
        for file in (Path(base) / "autostart").glob("*.desktop"):
            files[file.name] = file

    def enable(path, active):
        data = GLib.KeyFile()
        data.load_from_file(str(path), GLib.KeyFileFlags.KEEP_COMMENTS | GLib.KeyFileFlags.KEEP_TRANSLATIONS)
        data.set_boolean("Desktop Entry", "Hidden", not active)
        autostart.mkdir(parents=True, exist_ok=True)
        data.save_to_file(str(autostart / path.name))
        p.window.reload_page()

    for name, file in sorted(files.items()):
        if name.startswith("tidelight-"):
            continue
        data = GLib.KeyFile()
        try:
            data.load_from_file(str(file), GLib.KeyFileFlags.NONE)
            group = "Desktop Entry"
            fields = data.get_keys(group)[0]
            if "OnlyShowIn" in fields and "XFCE" not in data.get_string_list(group, "OnlyShowIn"):
                continue
            if "NotShowIn" in fields and "XFCE" in data.get_string_list(group, "NotShowIn"):
                continue
            if "NoDisplay" in fields and data.get_boolean(group, "NoDisplay"):
                continue
            enabled = "Hidden" not in fields or not data.get_boolean(group, "Hidden")
            title = data.get_locale_string(group, "Name", None)
            p.toggle(title, enabled, lambda v, path=file: enable(path, v))
        except GLib.Error:
            continue


def time(p):
    prefs = Gio.Settings.new("org.gnome.desktop.interface")
    p.section("Menu bar")
    p.choice("Clock format", [("24h", "24-hour"), ("12h", "12-hour")], prefs.get_string("clock-format"),
             lambda value: prefs.set_string("clock-format", value))
    p.toggle("Show date", prefs.get_boolean("clock-show-date"), lambda v: prefs.set_boolean("clock-show-date", v))
    p.section("System time")
    p.note("Changing the system clock or time zone may require administrator authentication.")

    def load():
        state = dict(line.split("=", 1) for line in command("timedatectl", "show").splitlines() if "=" in line)
        return state, command("timedatectl", "list-timezones").splitlines()

    def update(*args):
        p.background(lambda: command("timedatectl", *args, timeout=90))

    def render(result):
        state, zones = result
        automatic = state.get("NTP") == "yes"
        p.toggle("Automatic time", automatic, lambda v: update("set-ntp", "true" if v else "false"))
        zone = combo([(z, z) for z in zones], state["Timezone"])
        p.row("Time zone", zone)
        p.action("Use selected time zone", "Apply", lambda: update("set-timezone", zone.get_active_id()))

        def set_time():
            values = p.form("Set date and time", [("YYYY-MM-DD HH:MM:SS", entry(datetime.now().strftime("%F %T")))])
            if values:
                datetime.strptime(values[0], "%Y-%m-%d %H:%M:%S")
                update("set-time", values[0])
        p.action("Manual date and time", "Set…", set_time).set_sensitive(not automatic)
    p.background(load, render)


def system(p):
    p.section("This computer")
    for title, value in (("Operating system", platform.freedesktop_os_release().get("PRETTY_NAME")),
                         ("Kernel", platform.release()), ("Architecture", platform.machine()),
                         ("Free in Home", GLib.format_size(shutil.disk_usage(Path.home()).free)),
                         ("Signed in as", GLib.get_user_name())):
        p.row(title, Gtk.Label(label=value, selectable=True))

    def rename():
        answer = p.form("Device name", [("Host name", entry(platform.node()))])
        if answer and answer[0]:
            p.background(lambda: command("hostnamectl", "set-hostname", "--", answer[0], timeout=90))

    p.action("Device name", "Rename…", rename, platform.node())
    def account_name():
        answer = p.form("Account name", [("Display name", entry(GLib.get_real_name()))])
        if not answer or not answer[0].strip():
            return

        def save():
            bus = Gio.bus_get_sync(Gio.BusType.SYSTEM, None)
            service = "org.freedesktop.Accounts"
            user, = bus.call_sync(service, "/org/freedesktop/Accounts", service, "FindUserByName",
                                  GLib.Variant("(s)", (GLib.get_user_name(),)), None,
                                  Gio.DBusCallFlags.NONE, 5000, None).unpack()
            bus.call_sync(service, user, service + ".User", "SetRealName",
                          GLib.Variant("(s)", (answer[0].strip(),)), None,
                          Gio.DBusCallFlags.ALLOW_INTERACTIVE_AUTHORIZATION, 90000, None)
        p.background(save)

    p.action("Account display name", "Change…", account_name, "Visible at your next sign-in.")
    p.section("Updates")
    p.action("System updates", "Check for updates", lambda: Gio.Subprocess.new(
        ["tidelight-software", "--updates"], Gio.SubprocessFlags.NONE), "Review updates in Tidelight Software.")


def advanced(p):
    p.note("Edit desktop properties directly. Changes take effect immediately. Reset removes your override.")
    channels = p.prefs.channels()
    current = getattr(p.window, "channel", "xsettings")
    if current not in channels:
        current = channels[0]

    def select(channel):
        p.window.channel = channel
        p.window.reload_page()

    p.section("Configuration")
    p.choice("Channel", [(k, k) for k in channels], current, select)
    search = Gtk.SearchEntry(placeholder_text="Filter properties")
    p.add(search)
    store = Gtk.ListStore(str, str, str)
    values = p.prefs.channel(current)
    for key, val in sorted(values.items()):
        store.append([key, val.get_type_string(), val.print_(False)])
    filtered = store.filter_new()
    filtered.set_visible_func(lambda m, it, *_: search.get_text().casefold() in m.get_value(it, 0).casefold())
    search.connect("search-changed", lambda *_: filtered.refilter())
    tree = Gtk.TreeView(model=filtered)
    for i, title in enumerate(("Property", "Type", "Value")):
        cell = Gtk.CellRendererText(ellipsize=Pango.EllipsizeMode.END, ypad=7)
        column = Gtk.TreeViewColumn(title, cell, text=i)
        column.set_min_width(55 if i == 1 else 140)
        column.set_expand(i != 1)
        column.set_resizable(True)
        tree.append_column(column)
    scroll = Gtk.ScrolledWindow(height_request=230)
    scroll.add(tree)
    p.add(scroll)

    def edit(reset=False):
        model, it = tree.get_selection().get_selected()
        if it is None:
            raise ValueError("Select a property first.")
        key = model.get_value(it, 0)
        original = values[key]
        kind = original.get_type_string()
        if reset:
            if p.form("Reset property?", [], "Reset", key, destructive=True) is not None:
                p.prefs.reset(current, key)
                p.window.reload_page()
            return
        text = original.unpack() if kind == "s" else original.print_(False)
        result = p.form("Edit property", [(key, entry(text))], detail=f"Value type  ·  {kind}")
        if result:
            value = GLib.Variant("s", result[0]) if kind == "s" else GLib.Variant.parse(
                GLib.VariantType.new(kind), result[0], None, None)
            p.prefs.set(current, key, value)
            p.window.reload_page()

    def create():
        kinds = [("s", "Text"), ("b", "Boolean"), ("i", "Integer"),
                 ("u", "Unsigned integer"), ("d", "Decimal")]
        fields = p.form("Add property", [("Property path", entry("/")), ("Type", combo(kinds, "s")),
                        ("Value", entry())], "Add", "For boolean values enter true or false.")
        if not fields:
            return
        key, kind, text = fields
        if key in values or not key.startswith("/") or key == "/":
            raise ValueError("Enter a new path beginning with a slash.")
        value = GLib.Variant("s", text) if kind == "s" else GLib.Variant.parse(
            GLib.VariantType.new(kind), text, None, None)
        p.prefs.set(current, key, value)
        p.window.reload_page()

    tree.connect("row-activated", lambda *_: p.apply(edit))
    controls = Gtk.Box(spacing=8)
    controls.add(button("Add…", lambda: p.apply(create)))
    controls.add(button("Edit…", lambda: p.apply(edit)))
    controls.add(button("Reset…", lambda: p.apply(lambda: edit(True))))
    p.add(controls)


def media(p):
    prefs = Gio.Settings.new("org.tidelight.files")
    if shell_config.PRISM:
        from removable import settings_page
        settings_page(p, prefs)
    p.section("Tidelight Files")
    p.toggle("Show hidden files in new windows", prefs.get_boolean("show-hidden"),
             lambda active: prefs.set_boolean("show-hidden", active))
    p.toggle("Open with one click", prefs.get_boolean("single-click"),
             lambda active: prefs.set_boolean("single-click", active))
    if shell_config.PRISM:
        return
    p.section("Removable storage")
    p.switch("Manage removable devices", "thunar", "/misc-volume-management", True)
    for name, title in (("automount-drives", "Mount drives when connected"),
                        ("automount-media", "Mount media when inserted"),
                        ("autobrowse", "Browse newly mounted media")):
        p.switch(title, "thunar-volman", f"/{name}/enabled")
    p.section("Thunar compatibility")
    p.switch("Use single click", "thunar", "/misc-single-click")
    p.switch("Show full path in title", "thunar", "/misc-full-path-in-title")
    p.switch("Sort folders first", "thunar", "/misc-folders-first", True)
    p.switch("Show hidden files", "thunar", "/last-show-hidden")
