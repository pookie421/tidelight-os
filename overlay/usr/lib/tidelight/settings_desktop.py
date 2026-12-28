"""Appearance, desktop, accessibility and input settings."""
from pathlib import Path
import re

import shell_preferences as shell_config
from appearance import set_theme, wallpaper_colors
from desktop_model import CHANNEL as DESKTOP, backdrop_key
from desktop_ui import label
from glass_settings import settings
from settings_ui import entry
from workspace import button, styled
from gi.repository import Gdk, GdkPixbuf, Gio, GLib, Gtk

THEMES = {"Tidelight": ("Dark", "prism.jpg"), "Tidelight-Light": ("Light", "prism-light.jpg")}
BACKGROUNDS = Path("/usr/share/backgrounds/tidelight")
HD = Path("/usr/share/tidelight/hd")
X = "xsettings"
WM = "xfwm4"


def installed(folder, marker):
    names = set()
    for root in [*GLib.get_system_data_dirs(), GLib.get_user_data_dir()]:
        names.update(path.name for path in (Path(root) / folder).glob("*") if (path / marker).exists())
    return [(name, name) for name in sorted(names, key=str.casefold)]


def appearance(p):
    gtk = Gtk.Settings.get_default()
    theme = gtk.get_property("gtk-theme-name")
    choices = {}
    syncing = False

    def choose(value):
        if syncing or not value:
            return
        if value == gtk.get_property("gtk-theme-name"):
            # Clicking the selected card must not deselect the active theme.
            sync_theme()
        else:
            p.apply(lambda: set_theme(value))

    cards = Gtk.Box(spacing=12, homogeneous=True)
    p.add(cards)
    for name, (caption, wallpaper) in THEMES.items():
        card = styled(Gtk.ToggleButton(active=name == theme), "theme-choice")
        layout = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        preview = HD / wallpaper
        if not preview.is_file():
            preview = BACKGROUNDS / wallpaper
        image = GdkPixbuf.Pixbuf.new_from_file_at_scale(str(preview), 188, 92, False)
        layout.add(Gtk.Image.new_from_pixbuf(wallpaper_colors(image, preview)))
        layout.add(Gtk.Label(label=caption))
        card.add(layout)
        card.get_accessible().set_name(caption + " mode")
        choices[name] = card
        card.connect("clicked", lambda _, value=name: choose(value))
        cards.add(card)
    p.section("Style")
    picker = p.choice("Application theme", installed("themes", "gtk-3.0/gtk.css"), theme, choose)

    def sync_theme(*_):
        nonlocal syncing
        syncing = True
        try:
            current = gtk.get_property("gtk-theme-name")
            for name, card in choices.items():
                card.set_active(name == current)
            picker.set_active_id(current)
        finally:
            syncing = False

    handler = gtk.connect("notify::gtk-theme-name", sync_theme)
    p.connect("destroy", lambda *_: gtk.disconnect(handler))
    if GLib.getenv("TIDELIGHT_SESSION") == "wayland":
        interface = Gio.Settings.new("org.gnome.desktop.interface")
        p.choice("Icons", installed("icons", "index.theme"), interface.get_string("icon-theme"),
                 lambda value: interface.set_string("icon-theme", value))
        p.section("Text")
        for title, key in (("Interface", "font-name"), ("Monospace", "monospace-font-name")):
            font = Gtk.FontButton(font=interface.get_string(key), show_size=True)
            font.connect("font-set", lambda w, k=key: interface.set_string(k, w.get_font()))
            p.row(title, font)
        return
    p.select("Icons", X, "/Net/IconThemeName", installed("icons", "index.theme"), "Tidelight")
    p.select("Window borders", WM, "/general/theme", installed("themes", "xfwm4/themerc"), "Tidelight")
    p.section("Text")
    for title, channel, key, fallback in (("Interface", X, "/Gtk/FontName", "Noto Sans 11"),
                                          ("Monospace", X, "/Gtk/MonospaceFontName", "Monospace 10"),
                                          ("Window titles", WM, "/general/title_font", "Noto Sans Semi-Bold 11")):
        font = Gtk.FontButton(font=p.prefs.get(channel, key, fallback), show_size=True)
        font.connect("font-set", lambda w, ch=channel, k=key: p.apply(lambda: p.prefs.set(ch, k, w.get_font())))
        p.row(title, font)
    p.number("Text resolution (DPI)", X, "/Xft/DPI", 96, 72, 240)
    p.select("Font smoothing", X, "/Xft/Antialias", [(1, "On"), (0, "Off")], 1)
    p.select("Hinting", X, "/Xft/HintStyle", [(f"hint{k.lower()}", k) for k in
                                           ("None", "Slight", "Medium", "Full")], "hintslight")


def glass(p):
    p.section("Menu bar and Dock")
    prefs = settings()
    tint = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 100, 1)
    tint.set_size_request(160, -1)
    tint.set_value_pos(Gtk.PositionType.RIGHT)
    tint.set_digits(0)
    prefs.bind("tint", tint.get_adjustment(), "value", Gio.SettingsBindFlags.DEFAULT)
    p.row("Glass tint", tint, "Higher values add more tint.")
    for key, title in (("opaque", "Reduce transparency"), ("contrast", "Increase contrast"),
                       ("dim", "Reduce bright effects")):
        prefs.bind(key, p.row(title, Gtk.Switch()), "active", Gio.SettingsBindFlags.DEFAULT)
    dock = shell_config.settings()
    p.choice("Dock icon size", [(0, "Automatic"), (28, "Small"), (36, "Medium"), (48, "Large")],
             dock.get_int("dock-size"), lambda value: dock.set_int("dock-size", int(value)),
             "Icons shrink when space is limited.")
    p.section("Pinned applications")
    def pin(key, enabled):
        pins = list(dock.get_strv("dock-pins"))
        if enabled and key not in pins:
            pins.insert(pins.index("trash") if "trash" in pins else len(pins), key)
        if not enabled and key in pins:
            pins.remove(key)
        dock.set_strv("dock-pins", pins)
    for key, name in (("web", "Web"), ("notes", "Text Editor"), ("preview", "Preview"),
                      ("terminal", "Terminal"), ("software", "Software"), ("os", "Tidelight Hub")):
        p.toggle(name, key in dock.get_strv("dock-pins"), lambda enabled, k=key: pin(k, enabled))
    p.section("Motion")
    switch = p.row("Reduce motion", Gtk.Switch(), "Keep the Dock still and switch pages instantly.")
    prefs.bind("still", switch, "active", Gio.SettingsBindFlags.DEFAULT)

    def sync(*_):
        tint.set_sensitive(not (prefs.get_boolean("opaque") or prefs.get_boolean("contrast")))

    handler = prefs.connect("changed", sync)
    p.connect("destroy", lambda *_: prefs.disconnect(handler))
    sync()
    p.note("Reduce transparency and Increase contrast make the panels solid and disable tint.", "info")


def desktop(p):
    def wallpaper(key, value):
        shell_config.update("wallpapers", [(key, value)])
        p.prefs.cache.pop(DESKTOP, None)

    p.section("Wallpaper")
    display = p.get_display()
    monitors = [display.get_monitor(i).get_model() for i in range(display.get_n_monitors())]
    for monitor in dict.fromkeys(monitors):
        if not monitor:
            continue
        base = backdrop_key(monitor)
        key = base + "last-image"
        current = shell_config.settings().get_value("wallpapers").unpack().get(key, str(BACKGROUNDS / "prism.jpg"))

        def choose(k=key):
            chooser = Gtk.FileChooserDialog(title="Choose wallpaper", transient_for=p.window,
                                            action=Gtk.FileChooserAction.OPEN)
            chooser.add_buttons("Cancel", Gtk.ResponseType.CANCEL, "Choose", Gtk.ResponseType.OK)
            images = Gtk.FileFilter()
            images.set_name("Pictures")
            images.add_pixbuf_formats()
            chooser.add_filter(images)
            path = chooser.get_filename() if chooser.run() == Gtk.ResponseType.OK else None
            chooser.destroy()
            if path:
                if not GdkPixbuf.Pixbuf.get_file_info(path)[0]:
                    raise ValueError("Choose a readable image.")
                wallpaper(k, path)
                p.window.reload_page()

        p.action(monitor, "Choose image…", choose, Path(current).name)
        if GLib.getenv("TIDELIGHT_SESSION") == "wayland":
            p.action("Follow light and dark mode", "Restore", lambda k=key: p.apply(
                lambda: wallpaper(k, None), True))
            continue
        p.select("Image layout", DESKTOP, base + "image-style",
                 list(enumerate(("None", "Centered", "Tiled", "Stretched", "Scaled", "Zoomed", "Spanning"))), 5,
                 detail="Spanning across displays uses Xfdesktop.")
        p.action("Follow light and dark mode", "Restore", lambda k=key: p.apply(
            lambda: wallpaper(k, str(BACKGROUNDS / THEMES.get(
                Gtk.Settings.get_default().get_property("gtk-theme-name"), THEMES["Tidelight"])[1])), True))
    if GLib.getenv("TIDELIGHT_SESSION") == "wayland":
        p.section("Desktop files")
        p.action("Desktop folder", "Open", lambda: Gio.Subprocess.new(
            ["tidelight-files", GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_DESKTOP)], 0),
            "Files stay in your Desktop folder while icons are hidden.")
        return
    p.section("Desktop icons")
    p.select("Show", DESKTOP, "/desktop-icons/style",
             [(0, "No icons"), (1, "Minimized windows"), (2, "Files and launchers")], 0,
             detail="Icons appear on the primary display. Hiding them keeps your files in the Desktop folder.")
    p.number("Icon size", DESKTOP, "/desktop-icons/icon-size", 48, 16, 192, "u")
    for key, name in (("home", "Home"), ("filesystem", "File system"), ("trash", "Trash"),
                      ("removable", "Removable devices")):
        p.switch(name, DESKTOP, "/desktop-icons/file-icons/show-" + key, key == "removable")
    p.section("Menus")
    p.switch("Right-click desktop menu", DESKTOP, "/desktop-menu/show", True)
    p.switch("Middle-click window list", DESKTOP, "/windowlist-menu/show", True)


def windows(p):
    p.section("Focus and placement")
    p.switch("Click a window to focus", WM, "/general/click_to_focus", True)
    p.switch("Raise focused windows", WM, "/general/raise_on_focus")
    p.switch("Focus new windows", WM, "/general/focus_new", True)
    p.switch("Snap to screen edges", WM, "/general/snap_to_border", True)
    p.switch("Snap to other windows", WM, "/general/snap_to_windows")
    p.number("Snap distance (pixels)", WM, "/general/snap_width", 10, 0, 100)
    p.switch("Tile when dragged to an edge", WM, "/general/tile_on_move", True)
    p.section("Title bar")
    p.select("Title alignment", WM, "/general/title_alignment",
             [(k.lower(), k) for k in ("Left", "Center", "Right")], "center")
    p.select("Double-click action", WM, "/general/double_click_action",
             [(k.lower(), k) for k in ("Maximize", "Shade", "Hide", "Fill", "None")], "maximize")

    def side(value):
        left = value == "Left"
        p.prefs.change([(WM, "/general/button_layout", "CHM|" if left else "|HMC"),
                        (X, "/Gtk/DecorationLayout", "close,minimize,maximize:" if left else ":minimize,maximize,close")])

    p.choice("Window controls", [(v, v) for v in ("Left", "Right")],
             "Right" if p.prefs.get(X, "/Gtk/DecorationLayout", "").startswith(":") else "Left", side)
    p.section("Effects")
    p.switch("Compositing", WM, "/general/use_compositing", True, "Required for live glass.")
    p.switch("Window shadows", WM, "/general/show_frame_shadow", True)
    p.switch("Popup shadows", WM, "/general/show_popup_shadow", True)
    p.number("Inactive window opacity (%)", WM, "/general/inactive_opacity", 100, 20, 100)


def workspaces(p):
    p.section("Virtual desktops")
    count = p.prefs.get(WM, "/general/workspace_count", 2)
    names = p.prefs.get(WM, "/general/workspace_names", [])
    p.choice("Number of workspaces", [(i, str(i)) for i in range(1, 33)], count,
             lambda value: p.apply(lambda: p.prefs.set(WM, "/general/workspace_count", int(value)), True))
    fields = []
    for i in range(count):
        value = names[i] if i < len(names) else str(i + 1)
        fields.append(p.row(f"Workspace {i + 1}", entry(value)))
    p.action("Workspace names", "Save", lambda: p.prefs.set(
        WM, "/general/workspace_names", [w.get_text() or str(i+1) for i, w in enumerate(fields)], "av"))
    p.switch("Wrap around at the edges", WM, "/general/wrap_layout", True)
    p.switch("Switch by scrolling the desktop", WM, "/general/scroll_workspaces", True)
    p.section("Screen margins")
    for edge in ("Top", "Right", "Bottom", "Left"):
        p.number(edge + " (pixels)", WM, "/general/margin_" + edge.lower(), 0, 0, 300)


def keyboard(p):
    p.section("Typing")
    p.switch("Repeat held keys", "keyboards", "/Default/KeyRepeat", True)
    p.number("Repeat delay (ms)", "keyboards", "/Default/KeyRepeat/Delay", 500, 100, 2000)
    p.number("Repeats per second", "keyboards", "/Default/KeyRepeat/Rate", 20, 1, 100)
    p.switch("Restore Num Lock at sign-in", "keyboards", "/Default/RestoreNumlock", True)
    p.switch("Blink text cursor", X, "/Net/CursorBlink", True)
    p.number("Blink interval (ms)", X, "/Net/CursorBlinkTime", 1200, 100, 3000)
    p.section("Input language")
    layouts = Path("/usr/share/X11/xkb/rules/base.lst").read_text().split("! layout")[1].split("!")[0]
    options = [line.split(None, 1) for line in layouts.splitlines() if line.strip()]
    channel = "keyboard-layout"
    p.switch("Use system layout", channel, "/Default/XkbDisable", True)
    p.choice("Keyboard layout", options, p.prefs.get(channel, "/Default/XkbLayout", "us"),
             lambda value: p.apply(lambda: p.prefs.change([
                 (channel, "/Default/XkbLayout", value), (channel, "/Default/XkbVariant", ""),
                 (channel, "/Default/XkbDisable", False)]), True), "Choosing a layout overrides the system layout.")
    p.row("Test typing", entry())


def shortcuts(p):
    channel = "xfce4-keyboard-shortcuts"
    props = {k: GLib.Variant("s", v) for k, v in shell_config.settings().get_value("shortcuts").unpack().items()}
    for prefix, heading in (("/commands/custom/", "Application shortcuts"),
                            ("/xfwm4/custom/", "Window shortcuts")):
        p.section(heading)

        def edit(old="", value="", base=prefix):
            values = p.form("Edit shortcut" if old else "Add shortcut",
                            [("Shortcut", entry(old)), ("Command" if base.startswith("/commands") else
                                                         "Window action", entry(value))],
                            detail="Use a combination such as <Super>n or <Primary><Alt>t.")
            if not values:
                return
            key, command = [v.strip() for v in values]
            code, mods = Gtk.accelerator_parse(key)
            if not code or not command or (not mods and code < Gdk.KEY_F1):
                raise ValueError("Enter a valid key combination and action.")
            key = Gtk.accelerator_name(code, mods)
            if key != old and base + key in props:
                raise ValueError("That shortcut is in use.")
            writes = [(channel, base + key, command)]
            if old and old != key:
                writes.append((channel, base + old))
            shell_config.update("shortcuts", [(w[1], w[2] if len(w) == 3 else None) for w in writes])
            p.window.reload_page()

        if prefix.startswith("/commands"):
            p.action("Custom command", "Add…", edit)
        for key, value in sorted(props.items()):
            if not key.startswith(prefix) or value.get_type_string() != "s":
                continue
            accel = key[len(prefix):]
            if "/" in accel:
                continue
            controls = Gtk.Box(spacing=6)
            controls.add(button("Edit", lambda k=accel, v=value.unpack(), fn=edit: p.apply(lambda: fn(k, v))))

            def remove(k=key, name=accel):
                if p.form("Remove shortcut?", [], "Remove", name, destructive=True) is not None:
                    shell_config.update("shortcuts", [(k, None)])
                    p.window.reload_page()

            controls.add(button("Remove shortcut", lambda fn=remove: p.apply(fn), "edit-delete"))
            p.row(Gtk.accelerator_get_label(*Gtk.accelerator_parse(accel)) or accel, controls, value.unpack())


def mouse(p):
    p.section("Pointer")
    p.select("Cursor theme", X, "/Gtk/CursorThemeName", installed("icons", "cursors"), "Bibata-Modern-Ice")
    p.number("Cursor size", X, "/Gtk/CursorThemeSize", 24, 0, 96, detail="Use 0 for the theme default.")
    p.number("Double-click time (ms)", X, "/Net/DoubleClickTime", 400, 100, 1500)
    p.number("Drag threshold (pixels)", X, "/Net/DndDragThreshold", 8, 1, 48)
    p.switch("Disable touchpad while typing", "pointers", "/DisableTouchpadWhileTyping")
    devices = p.get_display().get_default_seat().get_slaves(Gdk.SeatCapabilities.POINTER)
    for device in devices:
        name = device.get_name()
        if name.startswith("Virtual core"):
            continue
        path = "/" + re.sub("[^a-zA-Z0-9_-]", "", name.replace(" ", "_"))
        p.section(name)
        p.switch("Right-handed buttons", "pointers", path + "/RightHanded", True)
        p.switch("Reverse scrolling", "pointers", path + "/ReverseScrolling")
        speed = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, -1, 1, .05)
        speed.set_size_request(175, -1)
        key = path + "/Properties/libinput_Accel_Speed"
        speed.set_value(p.prefs.get("pointers", key, 0.0))
        speed.connect("value-changed", lambda w, k=key: p.apply(
            lambda: p.prefs.set("pointers", k, w.get_value())))
        p.row("Speed", speed)
        if device.get_source() == Gdk.InputSource.TOUCHPAD or "touchpad" in name.lower():
            tap = path + "/Properties/libinput_Tapping_Enabled"
            p.toggle("Tap to click", bool(p.prefs.get("pointers", tap, 0)),
                     lambda enabled, k=tap: p.prefs.set("pointers", k, int(enabled)))


def accessibility(p):
    p.section("Assistance")
    p.switch("Assistive technologies at sign-in", "xfce4-session", "/general/StartAssistiveTechnologies")
    p.switch("Find pointer with Ctrl", "accessibility", "/FindCursor")
    p.switch("Control pointer with number pad", "accessibility", "/MouseKeys")
    p.section("Keyboard aids")
    p.switch("Enable accessibility shortcuts", "accessibility", "/AccessXKeys")
    p.switch("Sticky keys", "accessibility", "/StickyKeys")
    p.switch("Press twice to lock a modifier", "accessibility", "/StickyKeys/LatchToLock")
    p.switch("Slow keys", "accessibility", "/SlowKeys")
    p.number("Minimum press (ms)", "accessibility", "/SlowKeys/Delay", 100, 1, 2000)
    p.switch("Bounce keys", "accessibility", "/BounceKeys")
    p.number("Ignore repeat presses for (ms)", "accessibility", "/BounceKeys/Delay", 100, 1, 2000)
    p.section("Visual accessibility")
    p.action("Contrast, transparency and motion", "Prism glass", lambda: p.window.navigate("glass"))
