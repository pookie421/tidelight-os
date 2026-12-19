"""An interruptible selection indicator for the native GTK stack switcher."""

from math import cos, exp, sin, sqrt, tau


def spring(x, velocity, goal, seconds, damping=0.82, response=0.31):
    """Exact damped oscillator step, preserving velocity when retargeted."""
    omega = tau / response
    decay = damping * omega
    offset = x - goal
    speed = velocity + decay * offset
    rate = omega * sqrt(max(0, 1 - damping**2))
    c = cos(rate * seconds)
    s = sin(rate * seconds) / rate if rate else seconds
    fade = exp(-decay * seconds)
    return (goal + fade * (offset * c + speed * s),
            fade * (velocity * c - (decay * velocity + omega**2 * offset) * s))


def navigation(stack, switcher):
    from gi.repository import Gtk
    from glass_settings import settings

    prefs = settings()
    shell = Gtk.Overlay()
    shell.add(switcher)
    indicator = Gtk.Box(halign=Gtk.Align.START, valign=Gtk.Align.END, margin_bottom=5)
    indicator.get_style_context().add_class("position-mark")
    shell.add_overlay(indicator)
    shell.set_overlay_pass_through(indicator, True)
    position, velocity, last, tick = None, 0, 0, None

    def move(widget, clock):
        nonlocal position, velocity, last, tick
        active = next((b for b in switcher.get_children() if b.get_active()), None)
        if not active or active.get_allocated_width() <= 1:
            tick = None
            return False
        box = active.get_allocation()
        target = box.x - switcher.get_allocation().x + (box.width - 20)/2
        if widget.get_direction() == Gtk.TextDirection.RTL:
            target = widget.get_allocated_width() - target - 20
        now = clock.get_frame_time()
        if position is None or prefs.get_boolean("still") or not Gtk.Settings.get_default().get_property("gtk-enable-animations"):
            position, velocity = target, 0
        else:
            position, velocity = spring(position, velocity, target, min(0.05, (now-last)/1e6))
        last = now
        done = abs(position-target) < 0.15 and abs(velocity) < 2
        if done:
            position, velocity, tick = target, 0, None
        indicator.set_margin_start(max(0, round(position)))
        return not done

    def retarget(*_args):
        nonlocal tick
        if tick is None:
            tick = shell.add_tick_callback(move)

    switcher.connect("size-allocate", retarget)
    stack.connect("notify::visible-child", retarget)
    return shell
