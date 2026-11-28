"""Generate the PNG window decorations used by the Tidelight Xfwm theme."""

from argparse import ArgumentParser
import math
import struct
import zlib
from pathlib import Path

parser = ArgumentParser(description=__doc__)
parser.add_argument("destination", type=Path, help="directory for the generated PNG files")
DESTINATION = parser.parse_args().destination
DESTINATION.mkdir(parents=True, exist_ok=True)
TITLE_HEIGHT = 40
TOP_RADIUS = 10
BOTTOM_RADIUS = 6
SIDE_WIDTH = 4
BOTTOM_HEIGHT = 5
BUTTON_SIZE = 28


def color(hexadecimal):
    return bytes.fromhex(hexadecimal)[:3]


def mix(first, second, fraction):
    return tuple(round(a + (b - a) * fraction) for a, b in zip(first, second))


def gradient(stops, amount):
    for (start, first), (end, second) in zip(stops, stops[1:]):
        if amount <= end:
            return mix(first, second, max(0.0, (amount - start) / (end - start)))
    return stops[-1][1]


def png_packet(name, content):
    return struct.pack(">I", len(content)) + name + content + struct.pack(">I", zlib.crc32(name + content))


def write_png(name, width, height, pixel):
    rows = []
    for y in range(height):
        row = bytearray([0])
        for x in range(width):
            row.extend(pixel(x + 0.5, y + 0.5))
        rows.append(row)
    image = b"\x89PNG\r\n\x1a\n"
    image += png_packet(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
    image += png_packet(b"IDAT", zlib.compress(b"".join(rows), 9))
    image += png_packet(b"IEND", b"")
    (DESTINATION / f"{name}.png").write_bytes(image)


def rounded_distance(x, y, width, height, radius):
    edge_x = x - min(max(x, radius), width - radius)
    edge_y = y - min(max(y, radius), height - radius)
    return math.hypot(edge_x, edge_y) - radius


def coverage(distance):
    return max(0.0, min(1.0, 0.5 - distance))


def line_distance(x, y, start, end):
    start_x, start_y = start
    end_x, end_y = end
    delta_x = end_x - start_x
    delta_y = end_y - start_y
    length_squared = delta_x * delta_x + delta_y * delta_y
    along = ((x - start_x) * delta_x + (y - start_y) * delta_y) / length_squared
    along = min(max(along, 0), 1)
    return math.hypot(x - start_x - delta_x * along, y - start_y - delta_y * along)


def rectangle(left, top, right, bottom):
    return (
        ((left, top), (right, top)),
        ((right, top), (right, bottom)),
        ((right, bottom), (left, bottom)),
        ((left, bottom), (left, top)),
    )


def glyph(*points):
    return tuple(zip(points, points[1:]))


SYMBOLS = {
    "menu": glyph((10.2, 12.6), (14, 16.4), (17.8, 12.6)),
    "hide": glyph((10.1, 15.2), (17.9, 15.2)),
    "close": glyph((10.8, 10.8), (17.2, 17.2)) + glyph((17.2, 10.8), (10.8, 17.2)),
    "maximize": rectangle(10.4, 10.4, 17.6, 17.6),
    "maximize-toggled": glyph((12.2, 10.0), (18.0, 10.0), (18.0, 15.8))
    + rectangle(10.0, 12.3, 15.7, 18.0),
    "stick": glyph((11, 10.8), (17, 10.8))
    + glyph((14, 10.8), (14, 18.5))
    + glyph((10.4, 15.0), (17.6, 15.0)),
    "stick-toggled": glyph((10.5, 10.8), (17.5, 10.8), (16.0, 14.7), (12.0, 14.7), (10.5, 10.8))
    + glyph((14, 14.7), (14, 18.5)),
    "shade": glyph((10.4, 14.9), (14, 11.3), (17.6, 14.9))
    + glyph((10.4, 18.0), (17.6, 18.0)),
    "shade-toggled": glyph((10.4, 13.1), (14, 16.7), (17.6, 13.1))
    + glyph((10.4, 10.0), (17.6, 10.0)),
}


def palette(highlight, middle, bottom, outline):
    return (
        ((0.0, color(highlight)), (0.51, color(middle)), (1.0, color(bottom))),
        color(outline),
    )


TITLE_PALETTES = {
    "active": palette("fcfeff", "edf7fa", "dcedf4", "9db8c6"),
    "inactive": palette("f7f9fa", "f1f4f6", "e7edf0", "b4c1c8"),
}


def title_pixel(state, y):
    stops, outline = TITLE_PALETTES[state]
    if y >= TITLE_HEIGHT - 1:
        return mix(outline, stops[-1][1], 0.32)
    return gradient(stops, y / (TITLE_HEIGHT - 1))


def top_corner_pixel(state, x, y):
    distance = math.hypot(max(TOP_RADIUS - x, 0), max(TOP_RADIUS - y, 0)) - TOP_RADIUS
    paint = mix(title_pixel(state, y), TITLE_PALETTES[state][1], coverage(-distance - 0.8) * 0.36)
    alpha = round(255 * coverage(distance))
    return (*paint, alpha)


def border_pixel(state, depth):
    _, outline = TITLE_PALETTES[state]
    inner = color("edf7fb") if state == "active" else color("eff2f4")
    return mix(outline, inner, min(1.0, depth * 0.57))


def bottom_corner_pixel(state, x, y, height):
    remaining = height - y
    distance = math.hypot(max(BOTTOM_RADIUS - x, 0), max(BOTTOM_RADIUS - remaining, 0)) - BOTTOM_RADIUS
    paint = border_pixel(state, max(0, -distance - 0.45))
    return (*paint, round(255 * coverage(distance)))


BUTTON_PALETTES = {
    "active": ("ffffff", "dfeff4", "a8c3ce", "244e60"),
    "inactive": ("f8fafb", "e9eef0", "c6d0d5", "60717a"),
    "prelight": ("ebfbff", "b8e3ed", "71afbe", "174c61"),
    "pressed": ("9bcbd8", "c9e9f1", "5d9aac", "123c50"),
}
CLOSE_PALETTES = {
    "active": ("fff7f3", "f3e5df", "d3b4a7", "7b463b"),
    "prelight": ("ffece5", "f5beae", "c7806d", "722f24"),
    "pressed": ("eaa28e", "f2b5a3", "b97662", "612b22"),
}
MAXIMIZE_PALETTES = {
    "active": ("f6fcff", "d9eef8", "9fbed1", "285b70"),
    "prelight": ("eff9ff", "a9d7ed", "70aac6", "16465d"),
    "pressed": ("9bc8e0", "b4ddec", "6098b3", "163e53"),
}


def button_pixel(action, toggled, state, x, y):
    title_state = "inactive" if state == "inactive" else "active"
    button_top = (TITLE_HEIGHT - BUTTON_SIZE + 1) // 2
    ground = title_pixel(title_state, y + button_top)
    variants = {"close": CLOSE_PALETTES, "maximize": MAXIMIZE_PALETTES}.get(action, {})
    light, dark, edge, ink = map(color, variants.get(state, BUTTON_PALETTES[state]))
    inset = 2
    side = BUTTON_SIZE - inset * 2
    distance = rounded_distance(x - inset, y - inset, side, side, 8)
    body = mix(light, dark, (y - inset) / side)
    paint = mix(ground, edge, coverage(distance))
    paint = mix(paint, body, coverage(distance + 0.90))
    name = f"{action}-toggled" if toggled else action
    glyph_distance = min(line_distance(x, y, *segment) for segment in SYMBOLS[name])
    paint = mix(paint, ink, coverage(glyph_distance - 0.82))
    return (*paint, 255)


for state in TITLE_PALETTES:
    for index in range(1, 6):
        write_png(f"title-{index}-{state}", 1, TITLE_HEIGHT, lambda _, y: (*title_pixel(state, y), 255))
    write_png(f"top-left-{state}", TOP_RADIUS, TITLE_HEIGHT, lambda x, y: top_corner_pixel(state, x, y))
    write_png(f"top-right-{state}", TOP_RADIUS, TITLE_HEIGHT, lambda x, y: top_corner_pixel(state, TOP_RADIUS - x, y))
    write_png(f"left-{state}", SIDE_WIDTH, 1, lambda x, _: (*border_pixel(state, x), 255))
    write_png(f"right-{state}", SIDE_WIDTH, 1, lambda x, _: (*border_pixel(state, SIDE_WIDTH - x), 255))
    write_png(f"bottom-{state}", 1, BOTTOM_HEIGHT, lambda _, y: (*border_pixel(state, BOTTOM_HEIGHT - y), 255))
    write_png(f"bottom-left-{state}", BOTTOM_RADIUS, BOTTOM_HEIGHT,
              lambda x, y: bottom_corner_pixel(state, x, y, BOTTOM_HEIGHT))
    write_png(f"bottom-right-{state}", BOTTOM_RADIUS, BOTTOM_HEIGHT,
              lambda x, y: bottom_corner_pixel(state, BOTTOM_RADIUS - x, y, BOTTOM_HEIGHT))

for action in ("close", "hide", "maximize", "menu", "shade", "stick"):
    for state in BUTTON_PALETTES:
        write_png(f"{action}-{state}", BUTTON_SIZE, BUTTON_SIZE,
                  lambda x, y: button_pixel(action, False, state, x, y))
        if f"{action}-toggled" in SYMBOLS:
            write_png(f"{action}-toggled-{state}", BUTTON_SIZE, BUTTON_SIZE,
                      lambda x, y: button_pixel(action, True, state, x, y))
