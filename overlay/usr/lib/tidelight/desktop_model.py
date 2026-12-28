"""Desktop choices shared by Prism's X11 surfaces and offline policy tests."""
from pathlib import Path

CHANNEL = "xfce4-desktop"
DEFAULT = "/usr/share/backgrounds/tidelight/prism.jpg"


def backdrop_key(model):
    return f"/backdrop/screen0/monitor{model}/workspace0/"


def needs_xfdesktop(values):
    # Never hide a slideshow or workspace-specific image.
    return (values.get("/desktop-icons/style", 0) not in (0, 1, 2)
            or not values.get("/backdrop/single-workspace-mode", True)
            or values.get("/backdrop/single-workspace-number", 0) != 0
            or any((key.endswith("/image-style") and value not in range(6))
                   or (key.endswith("/backdrop-cycle-enable") and value)
                   for key, value in values.items()))


def image_size(style, width, height, source_width, source_height):
    if style in (1, 2):
        return source_width, source_height
    if style == 3:
        return width, height
    ratio = (min if style == 4 else max)(width / source_width, height / source_height)
    return max(1, round(source_width * ratio)), max(1, round(source_height * ratio))


def create_item(directory, name, folder):
    if not name.strip() or name in (".", "..") or "/" in name or "\x00" in name:
        raise ValueError("Enter a name without a slash.")
    path = Path(directory) / name
    if folder:
        path.mkdir()
    else:
        path.touch(exist_ok=False)
    return path


def sort_items(items, mode):
    def key(item):
        name, _, kind, _, size, modified = item
        value = {"size": -size, "date": -modified, "type": Path(name).suffix.casefold()}.get(mode, 0)
        return kind != "folder", value, name.casefold(), name
    return sorted(items, key=key)


def unpack_clipboard(data):
    lines = data.decode("utf-8").splitlines()
    if len(lines) < 2 or lines[0] not in ("copy", "cut") or any(
            "://" not in uri or "\x00" in uri for uri in lines[1:]):
        raise ValueError("Copy a file or folder first.")
    return lines[0] == "cut", lines[1:]
