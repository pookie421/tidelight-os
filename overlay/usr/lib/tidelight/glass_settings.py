"""Shared, per-user desktop appearance preferences."""

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gio, Gtk


def settings():
    return Gio.Settings.new("org.tidelight.glass")


def appearance_controls():
    prefs = settings()
    group = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
    title = Gtk.Label(label="Glass and accessibility", xalign=0)
    title.get_style_context().add_class("section-title")
    group.add(title)
    row = Gtk.Box(spacing=12)
    row.add(Gtk.Label(label="Clearer"))
    slider = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 100, 1)
    slider.set_draw_value(False)
    slider.get_accessible().set_name("Panel and Dock tint")
    slider.set_value(prefs.get_int("tint"))
    slider.connect("value-changed", lambda widget: prefs.set_int("tint", round(widget.get_value())))
    row.pack_start(slider, True, True, 0)
    row.add(Gtk.Label(label="More tinted"))
    group.add(row)

    def update(*_args):
        row.set_sensitive(not (prefs.get_boolean("opaque") or prefs.get_boolean("contrast")))

    for key, caption in (("opaque", "Reduce transparency"), ("contrast", "Increase contrast"),
                         ("still", "Reduce motion"), ("dim", "Reduce bright effects")):
        button = Gtk.CheckButton(label=caption)
        prefs.bind(key, button, "active", Gio.SettingsBindFlags.DEFAULT)
        group.add(button)
    handler = prefs.connect("changed", update)
    group.connect("destroy", lambda *_: prefs.disconnect(handler))
    update()
    return group


def watch_appearance(window):
    prefs = settings()

    def update(*_args):
        context = window.get_style_context()
        for key in ("contrast", "still", "dim"):
            if prefs.get_boolean(key):
                context.add_class("tide-" + key)
            else:
                context.remove_class("tide-" + key)

    handler = prefs.connect("changed", update)
    window.connect("destroy", lambda *_: prefs.disconnect(handler))
    update()
