"""Common GTK 3 widgets and window behavior for Tidelight desktop apps."""

from pathlib import Path
from navigation import navigation
from glass_settings import settings, watch_appearance
import sys

import gi

gi.require_version("Gdk", "3.0")
gi.require_version("Gtk", "3.0")
from gi.repository import Gdk, Gio, GLib, Gtk, Pango


def label(text, style=None, wrap=False):
    widget = Gtk.Label(label=text, xalign=0)
    if style:
        widget.get_style_context().add_class(style)
    if wrap:
        widget.set_line_wrap(True)
        widget.set_line_wrap_mode(Pango.WrapMode.WORD_CHAR)
    return widget


def notice(message, kind="info"):
    """Persistent context or recovery instructions. Always include meaningful text."""
    if kind not in ("info", "success", "warning", "error"):
        raise ValueError(f"Unknown notice kind: {kind}")
    row = Gtk.Box(spacing=12)
    row.get_style_context().add_class("notice")
    row.get_style_context().add_class("notice-" + kind)
    icon = Gtk.Image.new_from_icon_name(f"tidelight-{kind}-symbolic", Gtk.IconSize.BUTTON)
    icon.set_valign(Gtk.Align.START)
    row.pack_start(icon, False, False, 0)
    row.pack_start(label(message, wrap=True), True, True, 0)
    return row


def action_grid(actions, callback):
    grid = Gtk.FlowBox(
        homogeneous=True, min_children_per_line=1, max_children_per_line=2,
        selection_mode=Gtk.SelectionMode.NONE, row_spacing=4, column_spacing=4,
        valign=Gtk.Align.START,
    )
    for title, detail, icon, command in actions:
        button = Gtk.Button()
        button.get_style_context().add_class("action-card")
        button.get_accessible().set_name(title)
        button.get_accessible().set_description(detail)
        row = Gtk.Box(spacing=12)
        image = Gtk.Image.new_from_icon_name(icon, Gtk.IconSize.LARGE_TOOLBAR)
        image.set_pixel_size(32)
        image.get_style_context().add_class("action-icon")
        row.pack_start(image, False, False, 0)
        text = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=3)
        text.pack_start(label(title, "section-title", wrap=True), False, False, 0)
        description = label(detail, "muted", wrap=True)
        description.set_max_width_chars(30)
        text.pack_start(description, False, False, 0)
        row.pack_start(text, True, True, 0)
        button.add(row)
        button.connect("clicked", callback, title, command)
        wrapper = Gtk.FlowBoxChild(can_focus=False)
        wrapper.add(button)
        grid.add(wrapper)
    return grid


def fit_window(window, width, height):
    display = Gdk.Display.get_default()
    monitor = display.get_primary_monitor() or display.get_monitor(0)
    if monitor:
        area = monitor.get_workarea()
        width = min(width, max(1, area.width - 28))
        height = min(height, max(1, area.height - 54))
    window.set_default_size(width, height)
    window.set_position(Gtk.WindowPosition.CENTER)

    def keep_visible(_screen):
        surface = window.get_window()
        if surface is None or window.is_maximized():
            return
        monitor = display.get_monitor_at_window(surface)
        if monitor is None:
            return
        area = monitor.get_workarea()
        frame = surface.get_frame_extents()
        # Only adjust windows that would otherwise extend past the new edges.
        width, height = window.get_size()
        if frame.width > area.width or frame.height > area.height:
            window.resize(max(1, width - max(0, frame.width - area.width)),
                          max(1, height - max(0, frame.height - area.height)))
        x = max(area.x, min(frame.x, area.x + area.width - frame.width))
        y = max(area.y, min(frame.y, area.y + area.height - frame.height))
        if (x, y) != (frame.x, frame.y):
            window.move(x, y)

    screen = window.get_screen()
    handler = screen.connect("monitors-changed", keep_visible)
    window.connect("destroy", lambda _window: screen.disconnect(handler))


def scrollable(child):
    scroll = Gtk.ScrolledWindow(
        hscrollbar_policy=Gtk.PolicyType.NEVER,
        vscrollbar_policy=Gtk.PolicyType.AUTOMATIC,
    )
    scroll.add(child)
    return scroll


def in_live_session():
    try:
        return "boot=casper" in Path("/proc/cmdline").read_text(encoding="utf-8").split()
    except OSError:
        return False


class DesktopApplication(Gtk.Application):
    def __init__(self, application_id):
        super().__init__(
            application_id=application_id,
            flags=Gio.ApplicationFlags.HANDLES_COMMAND_LINE,
        )
        self.css = None
        self.css_active = False

    def do_startup(self):
        Gtk.Application.do_startup(self)
        css = Gtk.CssProvider()
        try:
            css.load_from_path("/usr/share/tidelight/desktop-apps.css")
        except GLib.Error as error:
            print(f"Tidelight application style: {error}", file=sys.stderr)
        else:
            self.css = css
            settings = Gtk.Settings.get_default()
            settings.connect("notify::gtk-theme-name", self.update_style)
            self.update_style(settings)

        self.set_accels_for_action("win.close", ["<Primary>w", "Escape"])

    def update_style(self, settings, _property=None):
        use_style = settings.get_property("gtk-theme-name") in ("Tidelight", "Tidelight-Light")
        if use_style == self.css_active:
            return
        screen = Gdk.Screen.get_default()
        if use_style:
            Gtk.StyleContext.add_provider_for_screen(screen, self.css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        else:
            Gtk.StyleContext.remove_provider_for_screen(screen, self.css)
        self.css_active = use_style

    def add_switch(self, name, description):
        self.add_main_option(name, 0, GLib.OptionFlags.NONE, GLib.OptionArg.NONE, description, None)

    def create_window(self, title, icon):
        window = Gtk.ApplicationWindow(application=self, title=title)
        fit_window(window, 820, 516)
        watch_appearance(window)
        window.set_icon_name(icon)
        window.get_style_context().add_class("tidelight-app")

        close = Gio.SimpleAction.new("close", None)
        close.connect("activate", lambda *_args: window.close())
        window.add_action(close)
        return window

    def create_pages(self, window):
        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=16, margin=20)
        window.add(content)
        self.stack = Gtk.Stack(homogeneous=False)
        self.switcher = Gtk.StackSwitcher(stack=self.stack, halign=Gtk.Align.CENTER)
        self.switcher.get_style_context().add_class("app-tabs")
        title = window.get_title() or "Navigation"
        header = Gtk.HeaderBar(title=title, show_close_button=True)
        header.set_custom_title(navigation(self.stack, self.switcher))
        window.set_titlebar(header)
        self.switcher.get_accessible().set_name(title)
        prefs = settings()
        gtk = window.get_settings()
        stack = self.stack

        def motion(*_):
            animate = not prefs.get_boolean("still") and gtk.get_property("gtk-enable-animations")
            stack.set_transition_type(Gtk.StackTransitionType.CROSSFADE if animate else Gtk.StackTransitionType.NONE)
            stack.set_transition_duration(120 if animate else 0)

        pref_id = prefs.connect("changed::still", motion)
        gtk_id = gtk.connect("notify::gtk-enable-animations", motion)
        stack.connect("destroy", lambda *_: prefs.disconnect(pref_id))
        stack.connect("destroy", lambda *_: gtk.disconnect(gtk_id))
        motion()
        content.pack_start(self.stack, True, True, 0)
        return content

    def show_message(self, title, detail, kind=Gtk.MessageType.ERROR):
        window = self.get_active_window()
        if window is None:
            return
        dialog = Gtk.MessageDialog(
            transient_for=window,
            modal=True,
            destroy_with_parent=True,
            message_type=kind,
            buttons=Gtk.ButtonsType.CLOSE,
            text=title,
        )
        dialog.format_secondary_text(detail)
        dialog.connect("response", lambda box, _response: box.destroy())
        dialog.present()
