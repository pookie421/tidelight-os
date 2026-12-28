"""Generate the PNG window decorations used by the Tidelight Xfwm theme."""

from argparse import ArgumentParser
import json
import math
import struct
import zlib
from pathlib import Path

parser = ArgumentParser(description=__doc__)
parser.add_argument("destination", type=Path, help="directory for the generated PNG files")
parser.add_argument("--scale", type=int, choices=(1, 2), default=1, help="physical pixels per logical pixel")
options = parser.parse_args()
DESTINATION = options.destination
SCALE = options.scale
DESTINATION.mkdir(parents=True, exist_ok=True)
TITLE_HEIGHT = 40
TOP_RADIUS = 15
BOTTOM_RADIUS = 9
SIDE_WIDTH = 4
BOTTOM_HEIGHT = 5
BUTTON_SIZE = 22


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
    # Evaluate the same curves at device resolution. Xfwm uses PNG pixel
    # dimensions for its frame and hit areas, independently of GTK scaling.
    width *= SCALE
    height *= SCALE
    rows = []
    for y in range(height):
        row = bytearray([0])
        for x in range(width):
            row.extend(pixel((x + 0.5) / SCALE, (y + 0.5) / SCALE))
        rows.append(row)
    image = b"\x89PNG\r\n\x1a\n"
    image += png_packet(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
    image += png_packet(b"IDAT", zlib.compress(b"".join(rows), 9))
    image += png_packet(b"IEND", b"")
    (DESTINATION / f"{name}.png").write_bytes(image)


def coverage(distance):
    return max(0.0, min(1.0, 0.5 - distance * SCALE))


# Rasterized from Fluent at both device scales by import-artwork.py.
MASKS = json.loads(Path(__file__).with_name("fluent-masks.json").read_text())
SYMBOLS = {key.split("@")[0]: [bytes.fromhex(row) for row in rows]
           for key, rows in MASKS.items() if key.endswith(f"@{SCALE}")}


def palette(highlight, middle, bottom, outline):
    return (
        ((0.0, color(highlight)), (0.51, color(middle)), (1.0, color(bottom))),
        color(outline),
    )


TITLE_PALETTES = {
    "active": palette("323232", "292929", "242424", "565656"),
    "inactive": palette("262626", "202020", "212121", "404040"),
}


def title_pixel(state, y):
    stops, outline = TITLE_PALETTES[state]
    if y >= TITLE_HEIGHT - 1:
        return mix(outline, stops[-1][1], 0.32)
    paint = gradient(stops, y / (TITLE_HEIGHT - 1))
    if y < 1:
        return mix(paint, color("ffffff"), 0.18)
    return paint


def top_corner_pixel(state, x, y):
    distance = math.hypot(max(TOP_RADIUS - x, 0), max(TOP_RADIUS - y, 0)) - TOP_RADIUS
    paint = mix(title_pixel(state, y), TITLE_PALETTES[state][1], coverage(-distance - 0.8) * 0.36)
    alpha = round(255 * coverage(distance))
    return (*paint, alpha)


def border_pixel(state, depth):
    _, outline = TITLE_PALETTES[state]
    inner = color("202020") if state == "active" else color("191919")
    return mix(outline, inner, min(1.0, depth * 0.57))


def bottom_corner_pixel(state, x, y, height):
    remaining = height - y
    distance = math.hypot(max(BOTTOM_RADIUS - x, 0), max(BOTTOM_RADIUS - remaining, 0)) - BOTTOM_RADIUS
    paint = border_pixel(state, max(0, -distance - 0.45))
    return (*paint, round(255 * coverage(distance)))


BUTTON_STATES = ("active", "inactive", "prelight", "pressed")
# Unambiguous symbols are visible at rest. A soft inset appears on hover.
LIGHTS = ("close", "hide", "maximize")


def button_pixel(action, toggled, state, x, y, transparent=False):
    title_state = "inactive" if state == "inactive" else "active"
    ground = title_pixel(title_state, y + (TITLE_HEIGHT - BUTTON_SIZE) / 2)
    dx, dy = x - BUTTON_SIZE / 2, y - BUTTON_SIZE / 2
    name = f"{action}-toggled" if toggled else action
    mask = 0.0
    if -8 <= dx < 8 and -8 <= dy < 8:
        mask = SYMBOLS[name][int((dy + 8) * SCALE)][int((dx + 8) * SCALE)] / 255
    close = action == "close"
    ink = color("ff9b92" if close else "e6e6e6")
    if state == "inactive":
        ink = color("a3a3a3")
    if transparent:
        return (*ink,round(mask * 255))
    if state in ("prelight", "pressed"):
        face = color("b13c57" if close else "484848")
        if state == "pressed":
            face = mix(face, color("151515"), .3)
        ground = mix(ground,face,coverage(math.hypot(dx,dy)-9.5))
        ink = color("ffffff")
    return (*mix(ground, ink, mask),255)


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
    for state in BUTTON_STATES:
        write_png(f"{action}-{state}", BUTTON_SIZE, BUTTON_SIZE,
                  lambda x, y: button_pixel(action, False, state, x, y))
        if f"{action}-toggled" in SYMBOLS:
            write_png(f"{action}-toggled-{state}", BUTTON_SIZE, BUTTON_SIZE,
                      lambda x, y: button_pixel(action, True, state, x, y))

# GTK supplies its own scaling for client-side title bars.
if SCALE == 1:
    # The GTK header uses the same strokes on a transparent background.
    for action in LIGHTS:
        write_png(f"light-{action}", BUTTON_SIZE, BUTTON_SIZE,
                  lambda x, y: button_pixel(action, False, "active", x, y, transparent=True))
    write_png("light-inactive", BUTTON_SIZE, BUTTON_SIZE,
              lambda x, y: button_pixel("close", False, "inactive", x, y, transparent=True))
