"""Shared button styling for Tidelight Settings."""

from gi.repository import Gtk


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
