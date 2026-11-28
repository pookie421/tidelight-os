# Tidelight artwork

[1.1 desktop](tidelight-desktop-1.1.png) shows the Welcome app after first
sign-in on the Minimal profile. [1.0 desktop](tidelight-desktop-1.0.png)
records the earlier live desktop.

## Window decorations

The Xfwm PNGs are generated from the palette and shapes in
[`scripts/generate-xfwm-assets.py`](../../scripts/generate-xfwm-assets.py).
Generate into a scratch folder to preview changes before updating the theme.
The generator uses Python's standard library.

```sh
python3 scripts/generate-xfwm-assets.py /tmp/tidelight-xfwm-preview
```

GTK appearance is defined by the [Tidelight theme](../../overlay/usr/share/themes/Tidelight).
For design handoffs, record the window state, scale, session, and contrast
checks in the [design contribution guide](../contributing/design.md).

## Wallpaper

The original coastal wallpaper is
[`tidelight.jpg`](../../overlay/usr/share/backgrounds/tidelight/tidelight.jpg).
It was created with the built-in ImageGen tool and is included in the
[project license](../../LICENSE).

<details>
<summary>Generation prompt</summary>

> Generate an original widescreen (16:9 if possible, otherwise widest) desktop wallpaper for Tidelight OS. Premium landscape photograph of a quiet Pacific coastal headland just after sunrise, viewed from high above, with a layered dark basalt peninsula entering from the lower right and curving toward the middle distance. Deep indigo and teal open water occupies most of the lower left, with a single elegant turquoise line of foam tracing the coast. Pale misty periwinkle sky and softly glowing apricot horizon occupy the top half. Calm broad low-detail areas on the left and across the top and bottom edges, suitable behind desktop panels and readable icons. Distinctive coast, restrained colors, natural atmospheric depth and realistic photographic detail, no hard clipping, no excessive sharpness. Full bleed. No people, buildings, brands, lettering, logos, UI, borders, watermarks, or imitation of any existing desktop wallpaper.

</details>
