"""A scaled page or image, centered in the available viewport."""
from gi.repository import Gdk, Gtk

from workspace import canvas


class PreviewArea(Gtk.Box):
    def __init__(self):
        super().__init__()
        self.image = self.page = self.surface = None
        self.width = self.height = 1
        self.zoom = None
        self.area = Gtk.DrawingArea()
        self.area.connect("draw", self.paint)
        self.scroll = canvas(self.area)
        self.scroll.connect("size-allocate", lambda *_: self.resize_content())
        self.pack_start(self.scroll, True, True, 0)

    def display(self, image=None, page=None):
        self.image, self.page = image, page
        self.surface = None
        if page:
            self.width, self.height = page.get_size()
        else:
            self.width, self.height = image.get_width(), image.get_height()
        self.zoom = None
        self.resize_content()
        self.area.queue_draw()

    def fit(self):
        return max(.001, min((self.scroll.get_allocated_width() - 24) / self.width,
                             (self.scroll.get_allocated_height() - 24) / self.height,
                             4 if self.page else 1))

    def scale(self, step):
        self.zoom = min(8, max(.001, (self.zoom or self.fit()) * step)) if step else None
        self.resize_content()
        self.area.queue_draw()

    def resize_content(self):
        size = (round(self.width * self.zoom), round(self.height * self.zoom)) if self.zoom else (1, 1)
        if tuple(self.area.get_size_request()) != size:
            self.area.set_size_request(*size)

    def paint(self, area, cr):
        if not self.page and not self.image:
            return
        scale = self.zoom or self.fit()
        cr.translate((area.get_allocated_width() - self.width * scale) / 2,
                     (area.get_allocated_height() - self.height * scale) / 2)
        cr.scale(scale, scale)
        if self.page:
            cr.set_source_rgb(1, 1, 1)
            cr.rectangle(0, 0, self.width, self.height)
            cr.fill()
            self.page.render(cr)
        else:
            # Keep at most one converted image, up to 32 MiB, across redraws.
            if self.width * self.height <= 8 * 1024 * 1024:
                if self.surface is None:
                    self.surface = Gdk.cairo_surface_create_from_pixbuf(self.image, 1, None)
                cr.set_source_surface(self.surface, 0, 0)
            else:
                Gdk.cairo_set_source_pixbuf(cr, self.image, 0, 0)
            cr.paint()
