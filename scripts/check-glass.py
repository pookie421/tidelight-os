"""Run inside an X11 Tidelight session. No settings are changed."""
import ctypes
import sys
import unittest

import gi

gi.require_version("Gdk", "3.0")
gi.require_version("Gtk", "3.0")
from gi.repository import Gdk, GdkPixbuf, GLib, Gtk

sys.path.insert(0, "/usr/lib/tidelight")
from optics import draw, light_plate
from navigation import spring

def luminance(rgb):
    def linear(c):
        c /= 255
        return c/12.92 if c <= 0.04045 else ((c+0.055)/1.055)**2.4
    return sum(linear(c)*w for c, w in zip(rgb, (0.2126, 0.7152, 0.0722)))


def patterns():
    # Flat light, flat dark, a 12pt text surface, then vivid chroma transitions.
    data = bytearray()
    for y in range(96):
        data += bytes([255,255,255])*96 + bytes(96*3)
        data += bytes([255,255,255])*96
        data += bytes([255,0,170,0,255,215])*48
    bitmap = GdkPixbuf.Pixbuf.new_from_bytes(GLib.Bytes.new(bytes(data)),
        GdkPixbuf.Colorspace.RGB, False, 8, 384, 96, 384*3)
    import cairo
    surface = cairo.ImageSurface(cairo.FORMAT_RGB24, 96, 96)
    pen = cairo.Context(surface)
    pen.set_source_rgb(1,1,1)
    pen.paint()
    pen.set_source_rgb(0,0,0)
    pen.set_font_size(16)
    for baseline in range(14, 96, 16):
        pen.move_to(0, baseline)
        pen.show_text("Tidelight OS")
    surface.flush()
    result = bitmap.copy()
    raw = surface.get_data()
    # Neutral grayscale has identical RGB and BGR byte order.
    rgb = bytes(value for gray in raw[::4].tobytes() for value in (gray,)*3)
    text = GdkPixbuf.Pixbuf.new_from_bytes(GLib.Bytes.new(rgb),
        GdkPixbuf.Colorspace.RGB, False, 8, 96, 96, 288)
    text.copy_area(0, 0, 96, 96, result, 192, 0)
    return result


class GlassTests(unittest.TestCase):
    def test_adaptive_ink(self):
        for gray,states in ((20,(False,False)),(135,(False,True)),(240,(True,True))):
            # A bright guard band must not affect the icons.
            tile = (bytes([255])*40 + bytes([gray,gray,gray,255])*60 + bytes([255])*40)*40
            self.assertEqual(tuple(light_plate(tile,(10,0,60,40,20),80,old)
                                   for old in (False,True)),states)

    def test_spring(self):
        for damping in (0.82, 1.0):
            x, v = spring(0, 0, 140, 0.05, damping)
            self.assertGreater(v, 0)
            self.assertEqual(spring(x, v, 0, 0, damping), (x, v))
            for _ in range(120):
                x, v = spring(x, v, 0, 1/120, damping)
            self.assertAlmostEqual(x, 0, places=3)
            self.assertAlmostEqual(v, 0, places=2)

    def test_panel_render(self):
        window = Gtk.Window()
        self.addCleanup(window.destroy)
        window.realize()
        context = window.get_window().create_gl_context()
        context.set_use_es(False)
        context.realize()
        context.make_current()
        self.addCleanup(Gdk.GLContext.clear_current)
        gl = ctypes.CDLL("libGL.so.1")
        backdrop = patterns()
        bounds = [(0,0,384,40,14), (0,42,384,54,25)]
        ink = luminance((245,247,252))
        minimum = 21
        for step in range(101):
            frames = list(draw(gl, backdrop, (384,96), bounds, 1, step/100, 1,
                               (.098,.139,.215), dock_indices=(1,)))
            self.assertEqual(len(frames), 2)
            for frame in frames:
                row = frame.get_height()//2 * frame.get_rowstride()
                pixels = frame.get_pixels()
                for x in range(5, 379, 3):
                    pos = row + x*4
                    ratio = (ink + 0.05) / (luminance(pixels[pos:pos+3]) + 0.05)
                    minimum = min(minimum, ratio)
        self.assertGreaterEqual(minimum, 4.5)
        print(f"Minimum sampled label contrast {minimum:.2f} to 1")
        for strength in (1.0, 0.25):
            frames = list(draw(gl, backdrop, (384,96), bounds, 1, .38, strength, (.095,.125,.18)))
            self.assertEqual([f.get_height() for f in frames], [40,54])
        # A red strip starts four pixels inside a black image. With lighting
        # disabled the rim can only pick up red through displacement. The
        # flat centre and the opposite edge must remain black.
        band = b"".join((b"\xff\0\0" if 4 <= y < 14 else b"\0\0\0") * 384
                        for y in range(40))
        stripe = GdkPixbuf.Pixbuf.new_from_bytes(GLib.Bytes.new(band),
            GdkPixbuf.Colorspace.RGB, False, 8, 384, 40, 1152)
        result, = draw(gl, stripe, (384,40), bounds[:1], 1, 0, 0, (0,0,0))
        def red(y):
            return result.get_pixels()[y*result.get_rowstride()+192*4]
        print(f"Red at rim {red(1)}, centre {red(20)}, opposite rim {red(38)}")
        self.assertGreater(red(1), 60)
        self.assertLess(red(20), 10)
        self.assertLess(red(38), 10)
        # Near-black wallpaper should show a faint upper glint, no bright outline.
        strip,dock = draw(gl, backdrop, (384,96), [(96,0,96,40,20)]*2, 1, .38, 1,
                          (.098,.139,.215), dock_indices=(1,))
        def peak(frame):
            return max(frame.get_pixels()[4*24:4*72:4])
        self.assertLess(peak(strip), 52)
        self.assertLess(peak(strip), peak(dock))
        minimum = 21
        for step in range(101):
            panel, = draw(gl, backdrop, (384,96), bounds[:1], 1, step/100, 1,
                          (.098,.139,.215), light=True)
            row = panel.get_rowstride()*20
            pixels = panel.get_pixels()
            for x in range(5,379,3):
                i = row + 4*x
                minimum = min(minimum,1 + 20*luminance(pixels[i:i+3]))
        print(f"Minimum sampled black ink contrast {minimum:.2f} to 1")
        self.assertGreaterEqual(minimum, 4.5)


if __name__ == "__main__":
    unittest.main()
