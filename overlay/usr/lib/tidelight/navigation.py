"""Frame-clock springs for the Prism shell and GTK stack switcher."""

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


class Spring:
    """One interruptible value. Use frame timestamps in microseconds."""

    def __init__(self, value, damping, response, tolerance=.003):
        self.value = self.target = value
        self.velocity = 0.
        self.last = None
        self.damping = damping
        self.response = response
        self.tolerance = tolerance

    def snap(self, value):
        self.value = self.target = value
        self.velocity = 0.
        self.last = None

    def advance(self, now):
        # Never integrate an idle interval on a new gesture. Once moving,
        # the exact solution can safely catch up even after a dropped frame.
        dt = 1/60 if self.last is None else max(0, now-self.last) / 1e6
        self.last = now
        self.value, self.velocity = spring(self.value, self.velocity, self.target,
                                           dt, self.damping, self.response)
        if abs(self.value-self.target) < self.tolerance and abs(self.velocity) < 15*self.tolerance:
            self.snap(self.target)
            return False
        return True


def navigation(stack, switcher):
    import cairo
    from gi.repository import Gdk, Gtk
    from glass_settings import settings

    prefs = settings()
    shell = Gtk.Overlay()
    shell.add(switcher)
    mark = Spring(0, .68, .29, .12)
    initialized = False
    tick = None

    def draw(_, cr):
        if initialized:
            # Paint in switcher coordinates, including RTL, without changing
            # margins and requesting another layout on every frame.
            color = switcher.get_style_context().get_color(switcher.get_state_flags())
            Gdk.cairo_set_source_rgba(cr, color)
            y = shell.get_allocated_height() - 6
            cr.set_line_width(2)
            cr.set_line_cap(cairo.LINE_CAP_ROUND)
            cr.move_to(mark.value - 9, y)
            cr.line_to(mark.value + 9, y)
            cr.stroke()
        return False

    def move(widget, clock):
        nonlocal tick
        if prefs.get_boolean("still") or not widget.get_settings().get_property("gtk-enable-animations"):
            mark.snap(mark.target)
        running = mark.advance(clock.get_frame_time())
        widget.queue_draw()
        if not running:
            tick = None
        return running

    def retarget(*_args):
        nonlocal initialized, tick
        active = next((b for b in switcher.get_children() if b.get_active()), None)
        if not active or active.get_allocated_width() <= 1:
            return
        point = active.translate_coordinates(shell, active.get_allocated_width()//2, 0)
        if point is None:
            return
        target = point[0]
        if not initialized:
            mark.snap(target)
            initialized = True
            shell.queue_draw()
        elif target != mark.target:
            mark.target = target
            if tick is None:
                tick = shell.add_tick_callback(move)

    shell.connect_after("draw", draw)
    shell.connect("map", retarget)
    switcher.connect("size-allocate", retarget)
    stack.connect("notify::visible-child", retarget)
    return shell
