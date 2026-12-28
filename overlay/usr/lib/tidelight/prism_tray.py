"""StatusNotifier watcher and host for the Prism X11 session."""
import dbus
import dbus.service
from gi.repository import Gdk, Gtk
from prism_notifications import vertical, label

WATCH = "org.kde.StatusNotifierWatcher"
ITEM = "org.kde.StatusNotifierItem"
MENU = "com.canonical.dbusmenu"
PROPS = dbus.PROPERTIES_IFACE


class Tray(dbus.service.Object):
    def __init__(self, bus):
        self.bus = bus
        self.name = dbus.service.BusName(WATCH, bus, do_not_queue=True)
        super().__init__(bus, "/StatusNotifierWatcher")
        self.items = {}
        self.window = None
        bus.add_signal_receiver(self.departed, "NameOwnerChanged", dbus.BUS_DAEMON_IFACE,
                                dbus.BUS_DAEMON_NAME, dbus.BUS_DAEMON_PATH)

    @dbus.service.method(PROPS, in_signature="ss", out_signature="v")
    def Get(self, interface, key):
        return self.GetAll(interface)[key]

    @dbus.service.method(PROPS, in_signature="s", out_signature="a{sv}")
    def GetAll(self, interface):
        return {"RegisteredStatusNotifierItems": dbus.Array(self.items.keys(), signature="s"),
                "IsStatusNotifierHostRegistered": dbus.Boolean(True), "ProtocolVersion": dbus.Int32(0)}

    @dbus.service.signal(WATCH, signature="s")
    def StatusNotifierItemRegistered(self, item):
        pass

    @dbus.service.signal(WATCH, signature="s")
    def StatusNotifierItemUnregistered(self, item):
        pass

    @dbus.service.method(WATCH, in_signature="s")
    def RegisterStatusNotifierHost(self, name):
        pass

    @dbus.service.method(WATCH, in_signature="s", sender_keyword="sender")
    def RegisterStatusNotifierItem(self, value, sender=None):
        service, path = (sender, value) if value.startswith("/") else (value, "/StatusNotifierItem")
        if service != sender and (service.startswith(":") or self.bus.get_name_owner(service) != sender):
            return
        dbus.validate_object_path(path)
        key = service + path
        if key not in self.items:
            self.items[key] = (sender, path, service)
            self.StatusNotifierItemRegistered(key)
            self.show_if_open()

    def departed(self, name, old, new):
        if old:
            for key, (owner, _, service) in list(self.items.items()):
                if old == owner and name in (owner, service):
                    del self.items[key]
                    self.StatusNotifierItemUnregistered(key)
                    self.show_if_open()

    def show_if_open(self):
        if self.window:
            self.show()

    def show(self):
        if not self.window:
            self.window = Gtk.Window(title="Status Items", resizable=False)
            self.window.connect("destroy", lambda *_: setattr(self, "window", None))
            self.box = vertical(8, 14)
            self.window.add(self.box)
        for child in self.box.get_children():
            child.destroy()
        self.box.add(label("Status Items", "prism-heading"))
        if not self.items:
            self.box.add(label("No background apps to show.", "prism-secondary"))
        for key, (owner, path, service) in list(self.items.items()):
            widget = Gtk.Button()
            widget.set_size_request(280, -1)
            self.box.add(widget)
            obj = self.bus.get_object(owner, path, introspect=False)
            widget.set_label(str(service))
            dbus.Interface(obj, PROPS).GetAll(ITEM, signature="s",
                reply_handler=lambda props, w=widget, o=obj, s=owner: self.render(w, o, s, props),
                error_handler=lambda error, w=widget: w.set_sensitive(False))
        self.window.show_all()
        self.window.present()

    def render(self, button, obj, owner, props):
        if not button.get_parent():
            return
        caption = props.get("Title") or props.get("Id") or "Application"
        button.set_label(str(caption)[:64])
        name = props.get("IconName") or "application-x-executable"
        button.set_image(Gtk.Image.new_from_icon_name(name, Gtk.IconSize.LARGE_TOOLBAR))
        button.set_always_show_image(True)
        path = props.get("Menu")
        if path and path != "/":
            remote = dbus.Interface(self.bus.get_object(owner, path, introspect=False), MENU)
            button.connect("clicked", lambda *_: self.menu(remote, button))
        else:
            button.connect("clicked", lambda *_: dbus.Interface(obj, ITEM).Activate(0, 0, signature="ii",
                reply_handler=lambda: None, error_handler=lambda e: button.set_sensitive(False)))

    def menu(self, remote, button):
        def activate(_, item):
            remote.Event(item, "clicked", dbus.Int32(0, variant_level=1), Gtk.get_current_event_time(),
                         signature="isvu", reply_handler=lambda: None, error_handler=lambda e: None)

        def build(nodes):
            menu = Gtk.Menu()
            for number, props, children in nodes:
                if not props.get("visible", True):
                    continue
                if props.get("type") == "separator":
                    menu.append(Gtk.SeparatorMenuItem())
                    continue
                caption = str(props.get("label", "")).replace("_", "")[:100]
                if props.get("toggle-state", 0) == 1:
                    caption = "✓ " + caption
                row = Gtk.MenuItem(label=caption)
                row.set_sensitive(props.get("enabled", True))
                if children:
                    row.set_submenu(build(children))
                else:
                    row.connect("activate", activate, number)
                menu.append(row)
            return menu

        def render(revision, tree):
            if not button.get_parent():
                return
            menu = build(tree[2])
            menu.attach_to_widget(button, None)
            menu.connect("selection-done", lambda w: w.destroy())
            menu.show_all()
            menu.popup_at_widget(button, Gdk.Gravity.SOUTH_WEST, Gdk.Gravity.NORTH_WEST, None)

        def load(*_):
            remote.GetLayout(0, 4, ["type", "label", "enabled", "visible", "toggle-state"],
                             signature="iias", reply_handler=render, error_handler=lambda e: None)
        remote.AboutToShow(0, signature="i", reply_handler=load, error_handler=load)
