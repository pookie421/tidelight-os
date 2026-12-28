"""Compile Prism's role colors into GTK 3 and export tokens for offline previews."""
from argparse import ArgumentParser
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
DESIGN = ROOT / "docs/design"
THEMES = ROOT / "overlay/usr/share/themes"
MODES = {"dark": "Tidelight", "light": "Tidelight-Light"}
UNITS = {"space": "px", "radius": "px", "size": "px", "type_pt": "pt",
         "weight": "", "motion_ms": "ms", "line": "px"}
NOTICE = "/* Generated from docs/design/tokens.json by scripts/design.py */"


def luminance(value):
    def linear(b):
        c = b / 255
        return c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4
    return sum(weight * linear(b) for weight, b in
               zip((.2126, .7152, .0722), bytes.fromhex(value[1:])))


def check_palette(mode, palette):
    checks = [
        ("ink muted", "paper sidebar surface field hover pressed button button_hover", 4.5),
        ("glow success warning error", "paper sidebar surface field", 4.5),
        ("on_accent", "accent accent_hover deep danger danger_hover danger_press", 4.5),
        ("glow", "hover pressed button button_hover", 3),
        ("edge", "field paper sidebar surface", 3),
        ("accent", "paper sidebar surface field", 3),
    ]
    count = 0
    for foregrounds, backgrounds, minimum in checks:
        for fg in foregrounds.split():
            for bg in backgrounds.split():
                lo, hi = sorted(luminance(palette[k]) for k in (fg, bg))
                ratio = (hi + .05) / (lo + .05)
                if ratio < minimum:
                    raise SystemExit(f"{mode} {fg} on {bg} = {ratio:.3f}, needs {minimum}")
                count += 1
    print(f"Prism {mode} · {count} contrast pairs passed")


def outputs(tokens):
    colors = tokens["color"]
    for key, variants in colors.items():
        if set(variants) != set(MODES) or not all(re.fullmatch("#[0-9a-f]{6}", v) for v in variants.values()):
            raise SystemExit(f"Expected dark and light sRGB hex values for {key}")
    css = [NOTICE, ":root {"]
    for group, unit in UNITS.items():
        for key, value in tokens[group].items():
            css.append(f"  --{group}-{key}: {value}{unit};")
    css.append("}")
    for mode, theme in MODES.items():
        palette = {name: variants[mode] for name, variants in colors.items()}
        check_palette(mode, palette)
        path = THEMES / theme / "gtk-3.0/gtk.css"
        before, start, rest = path.read_text().partition("/* Prism colors */\n")
        _, end, after = rest.partition("/* End Prism colors */")
        if not start or not end:
            raise SystemExit(f"Missing palette delimiters in {path}")
        gtk = [NOTICE, *(f"@define-color tide_{k} {v};" for k, v in palette.items())]
        yield path, before + start + "\n".join(gtk) + "\n" + end + after
        css.append(f'[data-mode="{mode}"] {{')
        css.extend(f"  --{name}: {value};" for name, value in palette.items())
        css.append("}")
    yield DESIGN / "tokens.css", "\n".join(css) + "\n"


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="fail on drift without writing files")
    args = parser.parse_args()
    for path, content in list(outputs(json.loads((DESIGN / "tokens.json").read_text()))):
        if path.is_file() and path.read_text() == content:
            continue
        if args.check:
            raise SystemExit(f"{path} is stale. Run python3 scripts/design.py")
        path.write_text(content)
