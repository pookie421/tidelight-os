"""The shared frame and commands for Tidelight's single-window tools."""

from pathlib import Path
import sys

from desktop_ui import DesktopApplication, fit_window, label
from glass_settings import watch_appearance
from gi.repository import Gdk, Gio, GLib, Gtk, Pango


def styled(widget, style):
    widget.get_style_context().add_class(style)
    return widget


def button(title, callback, icon=None, primary=False):
    item = Gtk.Button()
    if icon:
        item.add(Gtk.Image.new_from_icon_name(icon + "-symbolic", Gtk.IconSize.BUTTON))
        item.set_tooltip_text(title)
        styled(item, "flat")
    else:
        item.set_label(title)
    if primary:
        styled(item, "suggested-action")
    item.get_accessible().set_name(title)
    item.connect("clicked", lambda *_: callback())
    return item


def canvas(child):
    scroll = styled(Gtk.ScrolledWindow(), "canvas")
    scroll.add(child)
    return scroll


class Workspace(Gtk.ApplicationWindow):
    size = (800, 510)

    def __init__(self, app, title, icon):
        super().__init__(application=app, title=title, icon_name="tidelight-" + icon)
        width, height = self.size
        display = Gdk.Display.get_default()
        monitor = display.get_primary_monitor() or display.get_monitor(0)
        if monitor:
            # Prism allows windows to pass behind the menu bar. Leave room
            # for the header and both sides of a centered window on launch.
            height = min(height, max(1, monitor.get_workarea().height - 174))
        fit_window(self, width, height)
        watch_appearance(self)
        styled(self, "tidelight-app")
        styled(self, "workspace")
        self.header = Gtk.HeaderBar(title=title, show_close_button=True, has_subtitle=False)
        self.set_titlebar(self.header)
        body = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, margin=12, spacing=10)
        self.add(body)
        self.tools = styled(Gtk.Box(spacing=4), "tools")
        body.pack_start(self.tools, False, False, 0)
        self.content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        body.pack_start(self.content, True, True, 0)
        self.status = label("", "muted")
        self.status.set_ellipsize(Pango.EllipsizeMode.MIDDLE)
        self.status.set_margin_start(6)
        body.pack_end(self.status, False, False, 0)
        self.bind("close", self.close, "<Primary>w")

    def bind(self, name, callback, *keys):
        action = Gio.SimpleAction.new(name, None)
        action.connect("activate", lambda *_: callback())
        self.add_action(action)
        self.get_application().set_accels_for_action("win." + name, list(keys))

    def tool(self, title, callback, icon=None, primary=False):
        item = button(title, callback, icon, primary)
        self.tools.pack_start(item, False, False, 0)
        return item

    def spacer(self):
        self.tools.pack_start(Gtk.Box(), True, True, 0)

    def show_error(self, title, error):
        self.get_application().show_message(title, str(error))

    def confirm(self, title, detail, accept, destructive=False):
        dialog = Gtk.MessageDialog(transient_for=self, modal=True, text=title,
                                   secondary_text=detail, message_type=Gtk.MessageType.QUESTION)
        dialog.add_button("Cancel", Gtk.ResponseType.CANCEL)
        action = dialog.add_button(accept, Gtk.ResponseType.ACCEPT)
        styled(action, "destructive-action" if destructive else "suggested-action")
        dialog.set_default_response(Gtk.ResponseType.CANCEL)
        result = dialog.run()
        dialog.destroy()
        return result == Gtk.ResponseType.ACCEPT

    def choose(self, save_name=None, folder=None, types=()):
        action = Gtk.FileChooserAction.SAVE if save_name else Gtk.FileChooserAction.OPEN
        title = "Save As" if save_name else "Open"
        dialog = Gtk.FileChooserDialog(title=title, transient_for=self, modal=True, action=action)
        dialog.add_buttons("Cancel", Gtk.ResponseType.CANCEL, title, Gtk.ResponseType.ACCEPT)
        dialog.set_default_response(Gtk.ResponseType.ACCEPT)
        if folder:
            dialog.set_current_folder(str(folder))
        if save_name:
            dialog.set_current_name(save_name)
            dialog.set_do_overwrite_confirmation(True)
        if types:
            choices = Gtk.FileFilter()
            choices.set_name("Supported files")
            for kind in types:
                choices.add_mime_type(kind)
            dialog.add_filter(choices)
        path = dialog.get_filename() if dialog.run() == Gtk.ResponseType.ACCEPT else None
        dialog.destroy()
        return path


def run(window_type):
    # Each invocation owns its arguments, working directory and window, even
    # when Shift-click opens another instance of the same tool from the Dock.
    program = Path(sys.argv[0]).name
    GLib.set_prgname(program)
    app = DesktopApplication("org.tidelight." + window_type.__name__)
    app.set_flags(Gio.ApplicationFlags.NON_UNIQUE)

    def activate(application):
        window = window_type(application)
        if not getattr(window, "start_hidden", False):
            window.show_all()
            window.present()
        window.start(*sys.argv[1:])

    app.connect("activate", activate)
    sys.exit(app.run(sys.argv[:1]))
