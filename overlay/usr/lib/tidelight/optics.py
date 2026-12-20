"""OpenGL 3.3 material shared by the live GTK surfaces and offscreen tests."""
import ctypes as C
from pathlib import Path
from desktop_fast import light_plate
from gi.repository import Gdk, GdkPixbuf, GLib, Gtk

SHADER = Path("/usr/share/tidelight/glass.frag")
VERTEX = b"""#version 330 core
void main() {
    vec2 point = vec2((gl_VertexID << 1) & 2, gl_VertexID & 2);
    gl_Position = vec4(point * 2.0 - 1.0, 0.0, 1.0);
}"""
TEXTURE, RGB, RGBA, BYTE = 0x0DE1, 0x1907, 0x1908, 0x1401
FRAMEBUFFER, COLOR = 0x8D40, 0x8CE0
FLOAT = C.c_float


def shader(gl, kind, source):
    handle = gl.glCreateShader(kind)
    gl.glShaderSource(handle, 1, C.byref(C.c_char_p(source)), None)
    gl.glCompileShader(handle)
    status = C.c_int()
    gl.glGetShaderiv(handle, 0x8B81, C.byref(status))
    if not status.value:
        log = C.create_string_buffer(2048)
        gl.glGetShaderInfoLog(handle, len(log), None, log)
        raise RuntimeError(log.value.decode())
    return handle


def objects(generate, count=1):
    result = (C.c_uint * count)()
    generate(count, result)
    return result


class Lens:
    def __init__(self, gl):
        self.gl = gl
        self.vao = objects(gl.glGenVertexArrays)
        self.texture = objects(gl.glGenTextures)
        self.program = gl.glCreateProgram()
        self.locations = {}
        for kind, source in ((0x8B31, VERTEX), (0x8B30, SHADER.read_bytes())):
            handle = shader(gl, kind, source)
            gl.glAttachShader(self.program, handle)
            gl.glDeleteShader(handle)
        gl.glLinkProgram(self.program)
        status = C.c_int()
        gl.glGetProgramiv(self.program, 0x8B82, C.byref(status))
        if not status.value:
            raise RuntimeError("Cannot link the panel material")
        self.bind()
        for axis in (0x2802, 0x2803):
            gl.glTexParameteri(TEXTURE, axis, 0x812F)
        gl.glTexParameteri(TEXTURE, 0x2801, 0x2703)
        self.size = None

    def bind(self):
        gl = self.gl
        gl.glUseProgram(self.program)
        gl.glBindVertexArray(self.vao[0])
        gl.glActiveTexture(0x84C0)
        gl.glBindTexture(TEXTURE, self.texture[0])

    def close(self):
        gl = self.gl
        gl.glUseProgram(0)
        gl.glDeleteProgram(self.program)
        gl.glDeleteVertexArrays(1, self.vao)
        gl.glDeleteTextures(1, self.texture)

    def uniform(self, name, *values):
        if name not in self.locations:
            self.locations[name] = self.gl.glGetUniformLocation(self.program, name.encode())
        getattr(self.gl, f"glUniform{len(values)}f")(self.locations[name], *map(FLOAT, values))

    def upload(self, w, h, data, fmt=0x80E1, stride=0):
        self.bind()
        gl = self.gl
        gl.glPixelStorei(0x0CF5, 4)
        gl.glPixelStorei(0x0CF2, stride)
        if self.size != (w,h):
            gl.glTexImage2D(TEXTURE, 0, RGBA, w, h, 0, fmt, BYTE, data)
            self.size = w,h
        else:
            gl.glTexSubImage2D(TEXTURE, 0, 0, 0, w, h, fmt, BYTE, data)
        gl.glPixelStorei(0x0CF2, 0)
        gl.glGenerateMipmap(TEXTURE)
        self.uniform("desktop", w,h)

    def paint(self, rect, scale, tint, bright, surface, screen=False, pointer=(0,0), energy=0,
              dock=False, light=False):
        self.bind()
        x,y,w,h,r = rect
        self.uniform("origin",x,y)
        self.uniform("panel",w,h)
        self.uniform("radius",r)
        self.uniform("scale",scale)
        self.uniform("tint",tint)
        self.uniform("bright",bright)
        self.uniform("dock",int(dock))
        self.uniform("lightPlate",int(light))
        self.uniform("surface",*surface)
        self.uniform("pointer",*pointer)
        self.uniform("energy",energy)
        self.uniform("screenPass",int(screen))
        self.uniform("inset",4*scale if screen else 0)
        self.gl.glViewport(0,0,w,h)
        self.gl.glDrawArrays(4,0,3)


def software_renderer(window):
    """Check once before adding a GLArea, which changes how GTK paints the window."""
    # QEMU standard VGA has no render node. Avoid initializing LLVM in TCG.
    if not any(Path("/dev/dri").glob("renderD*")):
        try:
            if Path("/sys/class/dmi/id/sys_vendor").read_text().strip() == "QEMU":
                return True
        except OSError:
            pass
    previous = Gdk.GLContext.get_current()
    try:
        context = window.create_gl_context()
        context.set_use_es(False)
        context.realize()
        context.make_current()
        gl = C.CDLL("libGL.so.1")
        gl.glGetString.restype = C.c_char_p
        renderer = (gl.glGetString(0x1F01) or b"").lower()  # GL_RENDERER
        return any(name in renderer for name in (b"llvmpipe", b"softpipe", b"swrast"))
    except (GLib.Error, OSError):
        return True
    finally:
        if previous:
            previous.make_current()
        else:
            Gdk.GLContext.clear_current()


class Material(Gtk.GLArea):
    """Retain the small texture on the GPU between damage events."""
    def __init__(self, fallback):
        super().__init__()
        self.set_has_alpha(True)
        self.set_required_version(3, 3)
        self.set_use_es(False)
        self.set_auto_render(False)
        self.fallback = fallback
        self.lens = self.pixels = self.args = None
        self.connect("render", self.render_frame)
        self.connect("realize", self.ready)
        self.connect("unrealize", self.dispose)

    def ready(self, *_):
        self.make_current()
        if self.get_error():
            self.fallback(self.get_error())

    def dispose(self, *_):
        if self.lens:
            self.make_current()
            if not self.get_error():
                self.lens.close()
            self.lens = None

    def render_frame(self, area, context):
        try:
            if not self.lens:
                self.lens = Lens(C.CDLL("libGL.so.1"))
            if self.pixels:
                width,height,pixels = self.pixels
                self.lens.upload(width,height,(C.c_ubyte*len(pixels)).from_buffer(pixels))
                self.pixels = None
            if self.args and self.lens.size:
                self.lens.paint(*self.args)
        except (OSError, RuntimeError, ValueError) as exc:
            self.fallback(exc)
        return True


def draw(gl, wallpaper, desktop, panels, scale, tint, bright, surface, dock_indices=(), light=False):
    """Read pixels only in the offline optical verification harness."""
    lens = Lens(gl)
    texture = objects(gl.glGenTextures)
    fbo = objects(gl.glGenFramebuffers)
    try:
        fmt = RGBA if wallpaper.get_has_alpha() else RGB
        lens.upload(*desktop, C.c_char_p(wallpaper.get_pixels()), fmt,
                    wallpaper.get_rowstride()//wallpaper.get_n_channels())
        gl.glBindFramebuffer(FRAMEBUFFER, fbo[0])
        for index,rect in enumerate(panels):
            width,height = rect[2:4]
            gl.glBindTexture(TEXTURE, texture[0])
            gl.glTexImage2D(TEXTURE, 0, RGBA, width, height, 0, RGBA, BYTE, None)
            gl.glFramebufferTexture2D(FRAMEBUFFER, COLOR, TEXTURE, texture[0], 0)
            if gl.glCheckFramebufferStatus(FRAMEBUFFER) != 0x8CD5:
                raise RuntimeError("Panel framebuffer unavailable")
            lens.paint(rect,scale,tint,bright,surface,dock=index in dock_indices,light=light)
            pixels = C.create_string_buffer(width*height*4)
            gl.glReadPixels(0,0,width,height,RGBA,BYTE,pixels)
            if gl.glGetError():
                raise RuntimeError("Could not render the panel material")
            yield GdkPixbuf.Pixbuf.new_from_bytes(GLib.Bytes.new(pixels.raw),
                GdkPixbuf.Colorspace.RGB,True,8,width,height,width*4)
    finally:
        lens.close()
        gl.glDeleteTextures(1,texture)
        gl.glDeleteFramebuffers(1,fbo)
