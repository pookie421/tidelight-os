"""Shared controls for Tidelight Settings pages."""
from threading import Thread
from subprocess import TimeoutExpired

from desktop_ui import label, notice
from workspace import button, styled
from gi.repository import GLib, Gtk, Pango


def combo(options, selected):
    widget = Gtk.ComboBoxText()
    for key, text in options:
        widget.append(str(key), text)
    widget.set_active_id(str(selected))
    for cell in widget.get_cells():
        cell.set_property("ellipsize", Pango.EllipsizeMode.END)
        cell.set_property("max-width-chars", 26)
    return widget


def entry(value=""):
    return Gtk.Entry(text=value, width_chars=19)


class Page(Gtk.Box):
    def __init__(self, window, title):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=8, margin=20,
                         valign=Gtk.Align.START)
        self.window = window
        self.prefs = window.prefs
        self.active = True
        self.connect("destroy", self.stop)
        self.add(label(title, "app-title"))
        self.group = None

    def stop(self, *_):
        self.active = False

    def section(self, title):
        heading = label(title, "section-title")
        heading.set_margin_top(8)
        self.add(heading)
        self.group = styled(Gtk.Box(orientation=Gtk.Orientation.VERTICAL), "setting-group")
        self.add(self.group)

    def note(self, text, kind=None):
        self.add(notice(text, kind) if kind else label(text, "muted", wrap=True))

    def row(self, title, widget, detail=None, *, group=None):
        row = styled(Gtk.Box(spacing=12), "setting-row")
        text = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=3, valign=Gtk.Align.CENTER)
        text.pack_start(label(title, wrap=True), False, False, 0)
        if detail:
            text.pack_start(label(detail, "muted", wrap=True), False, False, 0)
        row.pack_start(text, True, True, 0)
        widget.set_valign(Gtk.Align.CENTER)
        caption = widget.get_label() if isinstance(widget, Gtk.Button) else None
        widget.get_accessible().set_name(f"{caption} · {title}" if caption and caption != title else title)
        if detail:
            widget.get_accessible().set_description(detail)
        row.pack_end(widget, False, False, 0)
        (group if group is not None else self.group).add(row)
        return widget

    def action(self, title, caption, callback, detail=None):
        return self.row(title, button(caption, lambda: self.apply(callback)), detail)

    def apply(self, callback, refresh=False):
        try:
            callback()
        except (GLib.Error, OSError, ValueError, TypeError, OverflowError, TimeoutExpired) as error:
            self.window.error(error)
            refresh = True
        if refresh and self.active:
            GLib.idle_add(self.window.reload_page)

    def background(self, task, complete=None, busy=True):
        """Never wait on hardware discovery or authentication in the GTK loop."""
        window = self.window
        if busy:
            self.set_sensitive(False)
            window.activity.start()

        def finished(result, error):
            if not self.active:
                return
            if busy:
                window.activity.stop()
                self.set_sensitive(True)
            if error:
                window.error(error)
                if not complete:
                    window.reload_page()
            elif complete:
                self.apply(lambda: complete(result))
                self.show_all()
            else:
                window.reload_page()

        def worker():
            try:
                result = task()
            except Exception as error:
                GLib.idle_add(finished, None, error)
            else:
                GLib.idle_add(finished, result, None)

        Thread(target=worker, daemon=True).start()

    def toggle(self, title, active, callback, detail=None):
        item = Gtk.Switch(active=active)
        item.connect("notify::active", lambda w, *_: self.apply(lambda: callback(w.get_active())))
        return self.row(title, item, detail)

    def switch(self, title, channel, key, default=False, detail=None):
        return self.toggle(title, self.prefs.get(channel, key, default),
                           lambda value: self.prefs.set(channel, key, value), detail)

    def choice(self, title, options, current, callback, detail=None):
        widget = combo(options, current)
        widget.connect("changed", lambda w: self.apply(lambda: callback(w.get_active_id())))
        return self.row(title, widget, detail)

    def select(self, title, channel, key, options, default, kind=None, detail=None):
        return self.choice(title, options, self.prefs.get(channel, key, default),
                           lambda value: self.prefs.set(channel, key, type(default)(value), kind), detail)

    def number(self, title, channel, key, default, lower, upper, kind=None, detail=None):
        field = Gtk.SpinButton.new_with_range(lower, upper, 1)
        field.set_value(self.prefs.get(channel, key, default))
        field.connect("value-changed", lambda w: self.apply(
            lambda: self.prefs.set(channel, key, w.get_value_as_int(), kind)))
        return self.row(title, field, detail)

    def form(self, title, fields, accept="Save", detail=None, *, destructive=False):
        dialog = Gtk.Dialog(transient_for=self.window, title=title, modal=True, destroy_with_parent=True)
        dialog.add_button("Cancel", Gtk.ResponseType.CANCEL)
        styled(dialog.add_button(accept, Gtk.ResponseType.OK),
               "destructive-action" if destructive else "suggested-action")
        dialog.set_default_response(Gtk.ResponseType.CANCEL if destructive else Gtk.ResponseType.OK)
        area = dialog.get_content_area()
        area.set_margin_start(18)
        area.set_margin_end(18)
        area.set_margin_bottom(14)
        area.set_spacing(9)
        if detail:
            note = label(detail, wrap=True)
            note.set_max_width_chars(45)
            area.add(note)
        for name, widget in fields:
            area.add(label(name, "section-title", wrap=True))
            widget.get_accessible().set_name(name)
            if isinstance(widget, Gtk.Entry):
                widget.set_activates_default(True)
            area.add(widget)
        dialog.show_all()
        ok = dialog.run() == Gtk.ResponseType.OK
        values = [w.get_active_id() if isinstance(w, Gtk.ComboBox) else w.get_text()
                  for _, w in fields] if ok else None
        dialog.destroy()
        return values
