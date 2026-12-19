"""X11 target. Space repaints, L toggles a light field, M moves, Esc closes."""
import gi

gi.require_version("Gtk","3.0")
gi.require_version("Gdk","3.0")
from gi.repository import Gdk, Gtk, GLib

GLib.set_prgname("Optics")
GLib.set_application_name("Optics")
screen = Gdk.Display.get_default()
monitor = screen.get_primary_monitor() or screen.get_monitor(0)
area = monitor.get_geometry()
window = Gtk.Window(title="Optics")
window.set_wmclass("optics","Optics")
window.set_decorated(False)
window.set_default_size(round(area.width*.54),area.height)
window.set_position(Gtk.WindowPosition.NONE)
window.move(area.x,area.y)
window.connect("destroy",Gtk.main_quit)
css = Gtk.CssProvider()
window.get_style_context().add_provider(css,Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
row = Gtk.Box(orientation=Gtk.Orientation.VERTICAL,halign=Gtk.Align.CENTER,valign=Gtk.Align.CENTER)
text = Gtk.Label()
row.add(text)
window.add(row)
flip = moved = light = False


def repaint():
    colors = (("#f9782b","#e42769","#692dde") if not flip else ("#145fe4","#08d5d4","#229d68"))
    if light:
        colors = ("#cfedff","#a8e2ff","#f5ecfc")
    # Sloped narrow lines make displacement at the curved perimeter visible.
    stripes = ("linear-gradient(128deg,transparent 0%, transparent 47%,"
               "rgba(255,255,255,.86) 47%, rgba(255,255,255,.86) 52%, transparent 52%)")
    css.load_from_data(("window { background-image: "+stripes+", linear-gradient(125deg,"+
                        ",".join(colors)+"); background-size: 104px 80px, cover; }").encode())
    ink = "#142131" if light else "#ffffff"
    text.set_markup(f'<span foreground="{ink}" weight="bold" size="xx-large">Glass test  ' +
                    ('B' if flip else 'A')+'</span>')


def move():
    window.move(area.x+(round(area.width*.46) if moved else 0),area.y)
    return False


def key(_,event):
    global flip,moved,light
    if event.keyval == Gdk.KEY_space:
        flip = not flip
        repaint()
    elif event.keyval == Gdk.KEY_l:
        light = not light
        repaint()
    elif event.keyval == Gdk.KEY_m:
        moved = not moved
        move()
    elif event.keyval == Gdk.KEY_Escape:
        window.destroy()


repaint()
window.connect("key-press-event",key)
window.show_all()
GLib.timeout_add(850,move)
Gtk.main()
