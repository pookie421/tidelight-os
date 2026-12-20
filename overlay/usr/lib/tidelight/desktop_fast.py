"""Optional native loops shared by Prism and the application launcher."""
import ctypes as C
from pathlib import Path


def load(path):
    lib = C.CDLL(str(path))
    strings = C.POINTER(C.c_char_p)
    lib.tl_match.argtypes = [strings, strings, C.c_size_t, strings, C.c_size_t,
                             C.c_char_p, C.POINTER(C.c_ubyte)]
    lib.tl_match.restype = None
    lib.tl_bgra.argtypes = [C.c_void_p, C.c_size_t]
    lib.tl_bgra.restype = None
    lib.tl_light.argtypes = [C.c_void_p, C.c_size_t] + [C.c_int] * 6
    lib.tl_light.restype = C.c_int
    return lib


try:
    native = load(Path(__file__).with_name("desktop-fast.so"))
except (OSError, AttributeError):
    native = None


def strings(values):
    return (C.c_char_p * len(values))(*(value.encode() for value in values))


class SearchIndex:
    """Encode the catalog only when AppInfoMonitor reports a change."""

    def __init__(self, apps, favorites):
        self.apps = sorted(apps, key=lambda app: (not app.favorite, app.name_key))
        self.default = sorted(self.apps, key=lambda app: (
            favorites.index(app.info.get_id()) if app.favorite else len(favorites), app.name_key))
        if native:
            self.names = strings([app.name_key for app in self.apps])
            self.keys = strings([app.search_key for app in self.apps])

    def search(self, words):
        if not words:
            return self.default
        phrase = " ".join(words)
        groups = ([], [], [])
        if native:
            ranks = (C.c_ubyte * len(self.apps))()
            native.tl_match(self.names, self.keys, len(self.apps), strings(words), len(words),
                            phrase.encode(), ranks)
            for app, rank in zip(self.apps, ranks):
                if rank < 3:
                    groups[rank].append(app)
        else:
            for app in self.apps:
                if all(word in app.search_key for word in words):
                    rank = (0 if app.name_key.startswith(phrase) else
                            1 if all(word in app.name_key for word in words) else 2)
                    groups[rank].append(app)
        return groups[0] + groups[1] + groups[2]


def bgra(pixels):
    """Swap red and blue in a writable RGBA tile."""
    if len(pixels) % 4:
        raise ValueError("Incomplete pixel")
    if native and pixels:
        native.tl_bgra(C.byref(C.c_ubyte.from_buffer(pixels)), len(pixels))
    else:
        pixels[0::4], pixels[2::4] = pixels[2::4], pixels[0::4]
    return pixels


def light_plate(pixels, rect, stride, was_light):
    """Choose ink once per strip from a sparse BGRA grid, ignoring the guard band."""
    x,y,w,h,_ = rect
    if native:
        data = C.byref(C.c_ubyte.from_buffer(pixels)) if isinstance(pixels, bytearray) and pixels else pixels
        result = native.tl_light(data, len(pixels), x, y, w, h, stride, was_light)
        if result < 0:
            raise ValueError("Invalid panel geometry")
        return bool(result)
    total = count = 0
    for line in (h//3,h//2,2*h//3):
        start = ((y+line)*stride+x)*4
        end = start+w*4
        step = max(1,w//48)*4
        green = pixels[start+1:end:step]
        total += 54*sum(pixels[start+2:end:step])+183*sum(green)+19*sum(pixels[start:end:step])
        count += len(green)
    # A moving edge must cross the full deadband before reversing polarity.
    return total > count * 256 * (120 if was_light else 151)
