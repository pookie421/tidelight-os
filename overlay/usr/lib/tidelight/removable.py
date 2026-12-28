"""Removable storage for Prism sessions. Leave device access and authentication to GIO."""
from gi.repository import Gio, GLib, Gtk


def removable(volume):
    drive = volume.get_drive()
    if not drive or not (drive.is_removable() or drive.is_media_removable()):
        return False
    mount = volume.get_mount()
    if mount and (mount.is_shadowed() or mount.get_root().get_path() in ("/", "/cdrom", "/boot", "/boot/efi")):
        return False
    return True


def volumes(monitor):
    return sorted((v for v in monitor.get_volumes() if removable(v)), key=lambda v: v.get_name().casefold())


def open_mount(mount):
    Gio.Subprocess.new(["tidelight-files", mount.get_root().get_uri()], Gio.SubprocessFlags.NONE)


def action(volume, mode, parent, finished):
    """Never force removal. Use the desktop password prompt for an encrypted volume."""
    op = Gtk.MountOperation.new(parent)

    def complete(obj, result, finish):
        try:
            finish(result)
        except GLib.Error as error:
            if error.matches(Gio.io_error_quark(), Gio.IOErrorEnum.CANCELLED):
                finished(None)
            else:
                finished(error.message)
            return
        finished("")

    mount = volume.get_mount()
    if mode == "mount" and not mount and volume.can_mount():
        volume.mount(Gio.MountMountFlags.NONE, op, None, complete, volume.mount_finish)
    elif mode == "unmount" and mount and mount.can_unmount():
        mount.unmount_with_operation(Gio.MountUnmountFlags.NONE, op, None, complete,
                                     mount.unmount_with_operation_finish)
    elif mode == "eject" and volume.can_eject():
        volume.eject_with_operation(Gio.MountUnmountFlags.NONE, op, None, complete,
                                    volume.eject_with_operation_finish)
    else:
        finished("The drive changed. Check its current status and try again.")


class Storage:
    def __init__(self, notices, update=None):
        self.notices = notices
        self.update = update
        self.settings = Gio.Settings.new("org.tidelight.files")
        self.monitor = Gio.VolumeMonitor.get()
        self.monitor.connect("volume-added", self.added)
        self.monitor.connect("mount-added", self.mounted)
        for signal in ("volume-removed", "volume-changed", "mount-removed"):
            self.monitor.connect(signal, self.changed)
        self.settings.connect("changed::show-drives", self.changed)

    def changed(self, *_):
        if self.update:
            self.update()

    def notify(self, title, detail):
        self.notices.Notify("Files", 0, "", title, detail, [], {}, -1)

    def added(self, _, volume):
        if not removable(volume):
            return
        self.changed()
        if volume.get_mount():
            return
        if (self.settings.get_boolean("automount") and volume.can_mount() and volume.should_automount()
                and not self.notices.private):
            def done(error):
                if error:
                    self.notify("Could not mount " + volume.get_name(), error)
            action(volume, "mount", None, done)
        elif self.settings.get_boolean("drive-notifications"):
            self.notify(volume.get_name(), "Connected. Open Files to mount the drive.")

    def mounted(self, _, mount):
        volume = mount.get_volume()
        if not volume or not removable(volume):
            return
        self.changed()
        if self.settings.get_boolean("drive-notifications"):
            self.notify(volume.get_name(), "Mounted and available in Files.")
        if self.settings.get_boolean("open-mounted") and not self.notices.private:
            open_mount(mount)


def settings_page(page, prefs):
    page.section("Connected drives")
    group = page.group
    page.section("Removable storage")
    for key, title in (("automount", "Mount new drives automatically"),
                       ("open-mounted", "Open mounted drives in Files"),
                       ("drive-notifications", "Show drive notifications"),
                       ("show-drives", "Show drives on the desktop")):
        if key == "show-drives" and GLib.getenv("TIDELIGHT_SESSION") != "wayland":
            continue
        prefs.bind(key, page.row(title, Gtk.Switch()), "active", Gio.SettingsBindFlags.DEFAULT)

    monitor = Gio.VolumeMonitor.get()
    pending = 0

    def refresh(*_):
        nonlocal pending
        if page.active and not pending:
            pending = GLib.timeout_add(300, reload)

    def reload():
        nonlocal pending
        pending = 0
        if page.active:
            for row in group.get_children():
                row.destroy()
            drive_rows(page, group, volumes(monitor), operate)
            group.show_all()
        return False

    def stop(*_):
        if pending:
            GLib.source_remove(pending)
        for handler in handlers:
            monitor.disconnect(handler)

    def operate(volume, mode, row):
        row.set_sensitive(False)
        def done(error):
            if page.active and error:
                page.window.error(error)
            refresh()
        action(volume, mode, page.window, done)

    handlers = [monitor.connect(signal, refresh) for signal in
                ("volume-added", "volume-removed", "volume-changed", "mount-added", "mount-removed")]
    page.connect("destroy", stop)
    reload()


def drive_rows(page, group, drives, operate):
    if not drives:
        group.add(Gtk.Label(label="No removable drives connected.", xalign=0, margin=14))
    for volume in drives:
        mount = volume.get_mount()
        row = Gtk.Box(spacing=6)
        page.row(volume.get_name(), row, mount.get_root().get_parse_name() if mount else "Not mounted",
                 group=group)
        if mount:
            button = Gtk.Button(label="Open")
            button.connect("clicked", lambda _, target=mount: open_mount(target))
            row.add(button)
        for mode, available in (("mount", not mount and volume.can_mount()),
                                ("unmount", mount and mount.can_unmount()), ("eject", volume.can_eject())):
            if available:
                button = Gtk.Button(label=mode.title())
                button.connect("clicked", lambda _, v=volume, m=mode, r=row: operate(v, m, r))
                row.add(button)
