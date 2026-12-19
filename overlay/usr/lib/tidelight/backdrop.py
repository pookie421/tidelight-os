"""Sample only the parts of visible X11 windows behind a Tidelight lens.

Xfwm owns redirection. No root screenshots, redirection requests, panel
feedback, network service or disk cache. Pixmaps belong to one frame.
"""
import ctypes as C
import cairo
from gi.repository import Gdk, GdkX11, GLib, Wnck

XID, Int, UInt, Ptr = C.c_ulong, C.c_int, C.c_uint, C.c_void_p
Out = C.POINTER
Filter = C.CFUNCTYPE(Int, Ptr, Ptr, Ptr)


class Image(C.Structure):
    _fields_ = [("width", Int), ("height", Int), ("offset", Int), ("format", Int),
                ("data", Ptr), ("order", Int), ("unit", Int), ("bitorder", Int),
                ("pad", Int), ("depth", Int), ("stride", Int), ("bits", Int)]


class Notify(C.Structure):
    _fields_ = [("type", Int), ("serial", XID), ("sent", Int), ("display", Ptr),
                ("window", XID), ("damage", XID), ("level", Int), ("more", Int),
                ("time", XID), ("x", C.c_short), ("y", C.c_short),
                ("width", C.c_ushort), ("height", C.c_ushort)]


def bind(lib, name, result, *args):
    fn = getattr(lib, name)
    fn.restype, fn.argtypes = result, args
    return fn


def intersection(a, b):
    x, y, w, h = a
    xx, yy, ww, hh = b
    left, top = max(x, xx), max(y, yy)
    width, height = min(x+w, xx+ww)-left, min(y+h, yy+hh)-top
    if width > 0 and height > 0:
        return left, top, width, height


class Desktop:
    def __init__(self, screen, changed):
        self.screen, self.changed = screen, changed
        self.display = Gdk.Display.get_default()
        x = C.CDLL("libX11.so.6")
        gdk = C.CDLL("libgdk-3.so.0")
        damage = C.CDLL("libXdamage.so.1")
        composite = C.CDLL("libXcomposite.so.1")
        self.d = bind(gdk, "gdk_x11_display_get_xdisplay", Ptr, Ptr)(hash(self.display))
        self.tree = bind(x, "XQueryTree", Int, Ptr, XID, Out(XID), Out(XID), Out(Out(XID)), Out(UInt))
        self.free = bind(x, "XFree", Int, Ptr)
        self.atom = bind(x, "XInternAtom", XID, Ptr, C.c_char_p, Int)
        self.prop = bind(x, "XChangeProperty", Int, Ptr, XID, XID, XID, Int, Int, Ptr, Int)
        self.read_prop = bind(x, "XGetWindowProperty", Int, Ptr, XID, XID, C.c_long, C.c_long,
                              Int, XID, Out(XID), Out(Int), Out(XID), Out(XID), Out(Ptr))
        self.pixmap = bind(composite, "XCompositeNameWindowPixmap", XID, Ptr, XID)
        self.free_pixmap = bind(x, "XFreePixmap", Int, Ptr, XID)
        self.get = bind(x, "XGetImage", Out(Image), Ptr, XID, Int, Int, UInt, UInt, XID, Int)
        self.release = bind(x, "XDestroyImage", Int, Out(Image))
        self.create = bind(damage, "XDamageCreate", XID, Ptr, XID, Int)
        self.destroy = bind(damage, "XDamageDestroy", None, Ptr, XID)
        event, error = Int(), Int()
        self.available = (bind(damage, "XDamageQueryExtension", Int, Ptr, Out(Int), Out(Int))(
            self.d, C.byref(event), C.byref(error)) and
            bind(composite, "XCompositeQueryVersion", Int, Ptr, Out(Int), Out(Int))(
                self.d, C.byref(Int()), C.byref(Int())))
        self.event = event.value
        self.monitors = {}
        self.callback = Filter(self.notice)
        bind(gdk, "gdk_window_add_filter", None, Ptr, Filter, Ptr)(None, self.callback, None)

    def notice(self, event, _gdk_event, _data):
        if C.cast(event, Out(Int))[0] == self.event:
            record = C.cast(event, Out(Notify)).contents
            if record.window in self.monitors and self.monitors[record.window][0] == record.damage:
                _, x, y = self.monitors[record.window]
                self.changed((x+record.x, y+record.y, record.width, record.height))
        return 0  # GDK_FILTER_CONTINUE

    def reserve(self, window, top, left, right, amount):
        # CARDINAL/32 is represented by unsigned long on the Xlib side.
        values = (XID*12)()
        values[2 if top else 3] = amount
        start = 8 if top else 10
        values[start], values[start+1] = left, right
        for name, count in ((b"_NET_WM_STRUT_PARTIAL", 12), (b"_NET_WM_STRUT", 4)):
            self.prop(self.d, window.get_xid(), self.atom(self.d, name, 0), 6, 32, 0, values, count)

    def shadows(self, client):
        """GTK client-side shadows sit inside the window geometry reported by Wnck."""
        key = self.atom(self.d,b"_GTK_FRAME_EXTENTS",0)
        kind,fmt,count,remaining,data = XID(),Int(),XID(),XID(),Ptr()
        self.display.error_trap_push()
        try:
            result = self.read_prop(self.d,client,key,0,4,0,6,C.byref(kind),C.byref(fmt),
                                    C.byref(count),C.byref(remaining),C.byref(data))
            if not result and data and kind.value==6 and fmt.value==32 and count.value==4:
                return tuple(min(96,n) for n in C.cast(data,Out(XID))[:4])
            return (0,0,0,0)
        finally:
            if data:
                self.free(data)
            self.display.error_trap_pop_ignored()

    def frame(self, client):
        root, parent, children, count = XID(), XID(), Out(XID)(), UInt()
        for _ in range(4):
            if not self.tree(self.d, client, C.byref(root), C.byref(parent), C.byref(children), C.byref(count)):
                return 0
            if children:
                self.free(children)
            if not parent.value or root.value == parent.value:
                return client
            client = parent.value
        return 0

    def stack(self, tiles):
        """Only track mapped windows intersecting a padded material surface."""
        space = self.screen.get_active_workspace()
        layers, watched = [], {}
        if self.available and tiles and Gdk.Screen.get_default().is_composited():
            for win in self.screen.get_windows_stacked():
                if win.get_window_type() not in (Wnck.WindowType.NORMAL, Wnck.WindowType.DIALOG,
                                                  Wnck.WindowType.UTILITY):
                    continue
                if win.is_minimized() or (space and not win.is_visible_on_workspace(space)):
                    continue
                box = tuple(win.get_geometry())
                if not any(intersection(tile, box) for tile in tiles):
                    continue
                self.display.error_trap_push()
                frame = self.frame(win.get_xid())
                self.display.error_trap_pop_ignored()
                if frame:
                    layers.append((frame, box))
                    watched[frame] = box[:2]
                    watched[win.get_xid()] = tuple(win.get_client_window_geometry())[:2]
        self.display.error_trap_push()
        try:
            for xid in self.monitors.keys() - watched.keys():
                self.destroy(self.d, self.monitors.pop(xid)[0])
            for xid, origin in watched.items():
                old = self.monitors.get(xid)
                # Raw rectangles, folded into a single refresh per frame.
                self.monitors[xid] = (old[0] if old else self.create(self.d, xid, 0), *origin)
        finally:
            self.display.error_trap_pop_ignored()
        return layers

    def compose(self, tile, base, layers):
        """Start with the wallpaper, then composite client frames bottom to top."""
        output = bytearray(base)
        tx, ty, w, h = tile
        target = cairo.ImageSurface.create_for_data(output, cairo.FORMAT_ARGB32, w, h)
        ctx = cairo.Context(target)
        for frame, box in layers:
            clip = intersection(tile, box)
            if not clip:
                continue
            x, y, width, height = clip
            # Windows may disappear or resize between Wnck and XGetImage.
            self.display.error_trap_push()
            try:
                drawable = self.pixmap(self.d, frame)
                buf = self.get(self.d, drawable, x-box[0], y-box[1], width, height, XID(-1), 2)
                self.free_pixmap(self.d, drawable)
            finally:
                self.display.error_trap_pop_ignored()
            if not buf:
                continue
            try:
                img = buf.contents
                if img.bits != 32 or img.depth not in (24, 32):
                    continue
                pixels = (C.c_ubyte * (img.stride * height)).from_address(img.data)
                fmt = cairo.FORMAT_ARGB32 if img.depth == 32 else cairo.FORMAT_RGB24
                src = cairo.ImageSurface.create_for_data(pixels, fmt, width, height, img.stride)
                ctx.save()
                ctx.set_source_surface(src, x-tx, y-ty)
                ctx.paint()
                ctx.restore()
                src.finish()
            finally:
                self.release(buf)
        target.flush()
        return output
