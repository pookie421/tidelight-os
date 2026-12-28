# Tidelight screenshots

## Beta 4 desktop

[Beta 4 BIOS boot menu](beta4/bios.png) · [Beta 4 UEFI boot menu](beta4/uefi.png) · [Release notes](../releases/2.6-beta4.md)

These [Phase 4 captures](../roadmap/desktop-independence.md#phase-4--files-and-removable-storage) show the desktop carried into Beta 4. The drive and file samples come from a disposable VM.

[![Neutral Prism desktop on Wayland](../roadmap/screenshots/phase4-desktop.png)](../roadmap/screenshots/phase4-desktop.png)

[Desktop menu](../roadmap/screenshots/phase4-menu.png) · [Files](../roadmap/screenshots/phase4-files.png) · [Properties](../roadmap/screenshots/phase4-properties.png) · [Connected drives](../roadmap/screenshots/phase4-drives.png) · [Name conflict](../roadmap/screenshots/phase4-conflict.png)

## Tidelight OS 2.6 Beta 3 screenshots

These captures come from QEMU sessions running the [published Beta 3 ISO](https://github.com/pookie421/tidelight-os/releases/tag/v2.6-beta3) and the system installed from it. Select an image to see it at full size.

[![Installed desktop with Tidelight Hub and Prism](beta3/installed.png)](beta3/installed.png)

## Live desktop

| Applications launcher | Files |
| --- | --- |
| [![Search field and application list](beta3/launcher.png)](beta3/launcher.png) | [![Home folder and Places sidebar](beta3/files.png)](beta3/files.png) |

[BIOS boot](beta3/bios.png) · [UEFI boot](beta3/efi.png) · [GRUB menu](beta3/grub.png) · [Safe graphics desktop](beta3/safe.png)

## Offline installation

The installer ran in a BIOS VM with a blank 32 GiB disk. The sign-in screen and installed desktop were captured after detaching the ISO.

| Calamares welcome | First sign-in |
| --- | --- |
| [![Beta 3 installer welcome page](beta3/welcome.png)](beta3/welcome.png) | [![Sign-in screen for the VM test account](beta3/login.png)](beta3/login.png) |

[Installation complete](beta3/finished.png) · [Installed system checks](beta3/status.png) · [Test report](../releases/2.6-beta3.md#local-image-checks)

## Legacy screenshots

[Browse the archive](legacy.md) for Beta 2, Midnight, Update 2.5 and earlier desktop designs.

## Window decorations

The Xfwm PNGs are generated from the palette and shapes in
[`scripts/generate-xfwm-assets.py`](../../scripts/generate-xfwm-assets.py).
Generate into a scratch folder to preview changes before updating the theme.
The generator uses Python's standard library. Xfwm uses device pixels for
its decorations, so generate both sets and use `--scale 2` for HiDPI.

```sh
python3 scripts/generate-xfwm-assets.py /tmp/tidelight-xfwm-preview
python3 scripts/generate-xfwm-assets.py --scale 2 /tmp/tidelight-hidpi-preview
```

GTK appearance is defined by the [Tidelight theme](../../overlay/usr/share/themes/Tidelight).
For design handoffs, record the window state, scale, session, and contrast
checks in the [design contribution guide](../contributing/design.md).

## Wallpapers

The project owner supplied both originals. The light and dark modes select
[Prism Light](../../overlay/usr/share/backgrounds/tidelight/prism-light.jpg)
and [Prism Dark](../../overlay/usr/share/backgrounds/tidelight/prism.jpg)
respectively. The images are included as supplied, with no separate license
provided. Earlier screenshots show retired backgrounds.
