"""Shared, per-user desktop appearance preferences."""

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gio, Gtk


def settings():
    return Gio.Settings.new("org.tidelight.glass")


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
