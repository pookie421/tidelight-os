"""Prism desktop files, devices and minimized windows."""
from pathlib import Path
import os

from gi.repository import Gdk, GdkPixbuf, Gio, GLib, Gtk, Pango, Wnck
from desktop_model import CHANNEL, sort_items, unpack_clipboard

COPIED = Gdk.Atom.intern("x-special/gnome-copied-files", False)
URI = Gdk.Atom.intern("text/uri-list", False)
ICONS = "/desktop-icons/"
SPECIAL = ICONS + "file-icons/show-"


def directory():
    path = GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_DESKTOP)
    if path and path != GLib.get_home_dir() and Path(path).is_dir():
        return path
    return None


def files(path):
    """Only query immediate children. Run directory I/O off the GTK thread."""
    root = Gio.File.new_for_path(path)
    attrs = "standard::name,standard::display-name,standard::icon,standard::is-hidden," \
            "standard::type,standard::size,time::modified"
    children = root.enumerate_children(attrs, Gio.FileQueryInfoFlags.NOFOLLOW_SYMLINKS, None)
    result = []
    try:
        while True:
            info = children.next_file(None)
            if not info:
                break
            if info.get_is_hidden():
                continue
            file = root.get_child(info.get_name())
            kind = "folder" if info.get_file_type() == Gio.FileType.DIRECTORY else "file"
            name, icon = info.get_display_name(), info.get_icon()
            if (info.get_file_type() == Gio.FileType.REGULAR and name.endswith(".desktop")
                    and info.get_size() < 1024 * 1024 and os.access(file.get_path(), os.X_OK)):
                # Only use themed icons here. Avoid loading arbitrary image paths
                # from a launcher just because it appeared in the folder.
                try:
                    app = Gio.DesktopAppInfo.new_from_filename(file.get_path())
                    if app and isinstance(app.get_icon(), Gio.ThemedIcon):
                        icon = app.get_icon()
                        name = name.removesuffix(".desktop")
                except (GLib.Error, TypeError):
                    pass
            result.append((name, icon, kind, file.get_uri(),
                           info.get_size(), info.get_attribute_uint64("time::modified")))
    finally:
        children.close(None)
    return result


def window_focus(screen, window):
    stamp = Gtk.get_current_event_time()
    space = window.get_workspace()
    if space and space != screen.get_active_workspace():
        space.activate(stamp)
    window.activate(stamp)


class Items:
    def __init__(self, surface):
        self.surface = surface
        self.desktop = surface.desktop
        self.model = Gtk.ListStore(str, GdkPixbuf.Pixbuf, str, object)
        self.view = view = Gtk.IconView.new_with_model(self.model)
        view.set_name("prism-items")
        view.get_accessible().set_name("Desktop")
        view.set_selection_mode(Gtk.SelectionMode.MULTIPLE)
        view.set_item_padding(7)
        view.set_row_spacing(6)
        view.set_column_spacing(6)
        view.set_margin(10)
        self.icon = Gtk.CellRendererPixbuf()
        self.label = Gtk.CellRendererText(alignment=Pango.Alignment.CENTER,
                                           ellipsize=Pango.EllipsizeMode.END,
                                           xalign=.5, yalign=.5)
        view.pack_start(self.icon, False)
        view.add_attribute(self.icon, "pixbuf", 1)
        view.pack_start(self.label, False)
        view.add_attribute(self.label, "text", 0)
        view.set_tooltip_column(0)
        self.scroll = Gtk.ScrolledWindow()
        self.scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        self.scroll.set_margin_top(58)
        self.scroll.set_margin_bottom(84)
        self.scroll.add(view)
        surface.overlay.add_overlay(self.scroll)
        self.scroll.set_no_show_all(True)
        self.mode = 0
        self.directory = directory()
        self.pending = self.job = self.monitor = None
        self.signals = []
        self.window_signals = {}
        self.volumes = Gio.VolumeMonitor.get()
        self.clip = []
        for target, number in ((COPIED, 1), (URI, 2)):
            Gtk.selection_add_target(surface, Gdk.SELECTION_CLIPBOARD, target, number)
        surface.connect("selection-get", self.selection_get)
        view.connect("item-activated", lambda _, p: self.open(self.model[p]))
        view.connect("button-press-event", self.press)
        view.connect("popup-menu", lambda *_: self.popup(None))
        view.connect("key-press-event", self.key)
        # The entire desktop accepts drops, including the icon-free mode.
        target = [Gtk.TargetEntry.new("text/uri-list", 0, 0)]
        view.enable_model_drag_source(Gdk.ModifierType.BUTTON1_MASK, target, Gdk.DragAction.COPY)
        view.connect("drag-data-get", self.drag_data)
        for widget in (surface, view):
            widget.drag_dest_set(Gtk.DestDefaults.ALL, target, Gdk.DragAction.COPY)
            widget.connect("drag-data-received", self.drop)

    def connect(self, obj, name, fn):
        self.signals.append((obj, obj.connect(name, fn)))

    def stop(self):
        for obj, handler in self.signals:
            obj.disconnect(handler)
        self.signals.clear()
        for window, handler in self.window_signals.items():
            window.disconnect(handler)
        self.window_signals.clear()
        if self.monitor:
            self.monitor.cancel()
            self.monitor = None
        if self.pending:
            GLib.source_remove(self.pending)
            self.pending = None
        if self.job:
            self.job.cancel()
            self.job = None

    def configure(self, mode):
        if mode != self.mode:
            self.stop()
            self.mode = mode
            self.model.clear()
            if mode == 1:
                self.connect(self.desktop.screen, "window-opened", self.track)
                self.connect(self.desktop.screen, "window-closed", self.untrack)
                for window in self.desktop.screen.get_windows():
                    self.track(None, window)
            elif mode == 2:
                if self.directory:
                    root = Gio.File.new_for_path(self.directory)
                    self.monitor = root.monitor_directory(Gio.FileMonitorFlags.NONE, None)
                    self.connect(self.monitor, "changed", self.schedule)
                for name in ("mount-added", "mount-removed", "volume-added", "volume-removed"):
                    self.connect(self.volumes, name, self.schedule)
        self.scroll.set_visible(bool(mode))
        if mode:
            self.view.show()
            self.schedule()

    def track(self, _, window):
        if window not in self.window_signals:
            self.window_signals[window] = window.connect("state-changed", self.schedule)
        self.schedule()

    def untrack(self, _, window):
        if window in self.window_signals:
            window.disconnect(self.window_signals.pop(window))
        self.schedule()

    def schedule(self, *_):
        if not self.pending:
            self.pending = GLib.timeout_add(100, self.refresh)

    def refresh(self):
        self.pending = None
        if self.job:
            self.job.cancel()
            self.job = None
        if self.mode == 2 and self.directory:
            self.job = self.desktop.pool.submit(files, self.directory)
            self.job.add_done_callback(lambda job: GLib.idle_add(self.loaded, job))
        else:
            self.render([])
        return False

    def loaded(self, job):
        if job is self.job:
            self.job = None
            try:
                items = job.result()
            except (GLib.Error, OSError) as error:
                self.surface.error("Could not read the Desktop folder", str(error))
                items = []
            self.render(items)
        return False

    def specials(self):
        if self.mode == 1:
            for w in self.window_signals:
                if w.is_minimized() and not w.is_skip_tasklist():
                    yield w.get_name() or "Window", w.get_icon() or Gio.ThemedIcon.new("application-x-executable"), "window", w
            return
        for key, label, icon, target in [
                ("home", "Home", "user-home", Path.home().as_uri()),
                ("filesystem", "File System", "drive-harddisk", "file:///"),
                ("trash", "Trash", "user-trash", "trash:///")]:
            if self.desktop.values.get(SPECIAL + key, False):
                yield label, Gio.ThemedIcon.new(icon), "place", target
        if self.desktop.values.get(SPECIAL + "removable", True):
            for volume in self.volumes.get_volumes():
                mount = volume.get_mount()
                if mount and not mount.is_shadowed():
                    yield volume.get_name(), volume.get_icon(), "place", mount.get_root().get_uri()
                elif not mount and volume.can_mount():
                    yield volume.get_name(), volume.get_icon(), "volume", volume

    def render(self, items):
        size = min(192, max(16, self.desktop.values.get(ICONS + "icon-size", 48)))
        self.icon.set_fixed_size(size, size)
        self.icon.set_property("xalign", .5)
        self.view.set_item_width(max(size, 96))
        self.label.set_property("width", max(size, 96))
        selected = {row[3] for row in self.selected()}
        self.model.clear()
        theme = Gtk.IconTheme.get_default()
        cache = {}
        ordered = sort_items(items, self.desktop.values.get(ICONS + "prism-sort", "name"))
        for name, icon, kind, target, *_ in (*self.specials(), *ordered):
            if isinstance(icon, GdkPixbuf.Pixbuf):
                bitmap = icon.scale_simple(size, size, GdkPixbuf.InterpType.BILINEAR)
                self.model.append((name, bitmap, kind, target))
                continue
            key = icon.to_string() if icon else None
            if key not in cache:
                info = theme.lookup_by_gicon(icon, size, Gtk.IconLookupFlags.FORCE_SIZE) if icon else None
                try:
                    cache[key] = info.load_icon() if info else None
                except GLib.Error:
                    cache[key] = None
            self.model.append((name, cache[key], kind, target))
        for row in self.model:
            if row[3] in selected:
                self.view.select_path(row.path)

    def selected(self):
        return [self.model[p] for p in self.view.get_selected_items()]

    def selected_uris(self):
        return [row[3] for row in self.selected() if row[2] in ("file", "folder")]

    def open(self, row):
        name, icon, kind, target = row
        if kind == "window":
            window_focus(self.desktop.screen, target)
        elif kind == "volume":
            def mounted(volume, result):
                try:
                    volume.mount_finish(result)
                    mount = volume.get_mount()
                    if mount:
                        self.surface.launch("tidelight-files", mount.get_root().get_uri())
                except GLib.Error as error:
                    self.surface.error("Could not mount the volume", error.message)
            target.mount(Gio.MountMountFlags.NONE, Gtk.MountOperation.new(self.surface), None, mounted)
        elif kind in ("folder", "place"):
            self.surface.launch("tidelight-files", target)
        else:
            file = Gio.File.new_for_uri(target)
            path = file.get_path()
            try:
                if path.endswith(".desktop"):
                    self.launcher(path)
                elif file.query_file_type(Gio.FileQueryInfoFlags.NONE, None) == Gio.FileType.DIRECTORY:
                    self.surface.launch("tidelight-files", path)
                else:
                    Gio.AppInfo.launch_default_for_uri(target, self.view.get_display().get_app_launch_context())
            except (GLib.Error, OSError, TypeError, ValueError) as error:
                self.surface.error("Could not open " + name, str(error))

    def launcher(self, path):
        # A dropped .desktop file is data. Only run executable launchers
        # explicitly confirmed by the user, never a shell command from its name.
        if os.path.islink(path) or not os.access(path, os.X_OK):
            self.surface.launch("tidelight-editor", path)
            return
        app = Gio.DesktopAppInfo.new_from_filename(path)
        if app is None:
            raise ValueError("Invalid application launcher.")
        if self.surface.confirm("Run this launcher?", path + "\n" + (app.get_commandline() or app.get_name()), "Run"):
            app.launch([], self.view.get_display().get_app_launch_context())

    def press(self, view, event):
        if event.type != Gdk.EventType.BUTTON_PRESS:
            return False
        if event.button == 2:
            return self.surface.popup(event, 2)
        if event.button != 3:
            return False
        path = view.get_path_at_pos(int(event.x), int(event.y))
        if path is None or not view.path_is_selected(path):
            view.unselect_all()
            if path is not None:
                view.select_path(path)
        return self.popup(event)

    def popup(self, event):
        rows = [tuple(row) for row in self.selected()]
        if not rows:
            return self.surface.popup(event, 3)
        actions = [("Open", "folder-open", lambda: self.open(rows[0]))] if len(rows) == 1 else []
        uris = self.selected_uris()
        if uris and len(uris) == len(rows):
            actions.extend([("Copy", "edit-copy", lambda: self.copy(False)),
                            ("Cut", "edit-cut", lambda: self.copy(True))])
            if len(rows) == 1 and rows[0][2] == "folder":
                actions.append(("Paste Into Folder", "edit-paste", lambda: self.paste(uris[0])))
            actions.extend([None, ("Move to Trash…", "user-trash", self.trash)])
        if not actions:
            return True
        return self.surface.popup(event, 3, actions)

    def key(self, view, event):
        key = Gdk.keyval_to_lower(event.keyval)
        if event.state & Gdk.ModifierType.CONTROL_MASK:
            if key in (Gdk.KEY_c, Gdk.KEY_x):
                self.copy(key == Gdk.KEY_x)
                return True
            if key == Gdk.KEY_v:
                self.paste()
                return True
        if key == Gdk.KEY_Delete:
            self.trash()
            return True
        if key == Gdk.KEY_F5:
            self.schedule()
            return True
        return False

    def trash(self):
        uris = self.selected_uris()
        if uris and self.surface.confirm("Move selected items to Trash?",
                                         f"{len(uris)} selected. Restore them from Trash.", "Move to Trash"):
            self.operation("trash", uris)

    def copy(self, cut):
        uris = self.selected_uris()
        if uris and Gtk.selection_owner_set(self.surface, Gdk.SELECTION_CLIPBOARD, Gtk.get_current_event_time()):
            self.clip = uris
            self.cut = cut

    def selection_get(self, _, data, number, stamp):
        if number == 1:
            payload = "\n".join(["cut" if self.cut else "copy", *self.clip])
            data.set(COPIED, 8, payload.encode())
        else:
            data.set_uris(self.clip)

    def drag_data(self, _, context, data, info, stamp):
        data.set_uris(self.selected_uris())

    def drop(self, widget, context, x, y, data, info, stamp):
        destination = None
        if widget is self.view:
            path = self.view.get_path_at_pos(x, y)
            if path is not None and self.model[path][2] == "folder":
                destination = self.model[path][3]
        self.transfer(data.get_uris(), False, destination)

    def paste(self, destination=None):
        def received(clipboard, data):
            if data.get_length() < 0:
                clipboard.request_uris(lambda _, uris: self.transfer(uris, False, destination))
                return
            try:
                cut, uris = unpack_clipboard(data.get_data())
            except ValueError as error:
                self.surface.error("Cannot paste files", str(error))
                return
            self.transfer(uris, cut, destination)
        Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD).request_contents(COPIED, received)

    def transfer(self, uris, cut, destination):
        if not uris:
            self.surface.error("Cannot paste files", "Copy a file or folder first.")
            return
        if not destination:
            if not self.directory:
                self.surface.error("No Desktop folder", "Select a destination in Files.")
                return
            destination = Path(self.directory).as_uri()
        if cut and not self.surface.confirm("Move selected items?", f"{len(uris)} selected.", "Move"):
            return
        self.operation("move" if cut else "copy", uris, destination)

    def operation(self, mode, uris, destination=""):
        def done(process, result):
            try:
                process.wait_finish(result)
                if process.get_successful() and destination and not self.mode:
                    self.surface.launch("tidelight-files", destination)
            except GLib.Error as error:
                self.surface.error("File operation failed", error.message)
        try:
            process = Gio.Subprocess.new(["tidelight-files", "--desktop-operation", mode, destination, *uris],
                                         Gio.SubprocessFlags.NONE)
            process.wait_async(None, done)
        except GLib.Error as error:
            self.surface.error("File operation failed", error.message)
