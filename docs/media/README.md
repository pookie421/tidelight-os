# Tidelight artwork

## Tidelight Settings

These captures show the custom Settings app running in a 1280 × 800 QEMU
development session. [Settings guide](../user/desktop-guide.md#tidelight-settings)

| Dark | Light |
| --- | --- |
| [![Appearance](prism/settings-appearance.png)](prism/settings-appearance.png) | [![Light appearance](prism/settings-appearance-light.png)](prism/settings-appearance-light.png) |
| [![Glass](prism/settings-glass.png)](prism/settings-glass.png) | [![Light glass](prism/settings-glass-light.png)](prism/settings-glass-light.png) |
| [![Displays](prism/settings-displays.png)](prism/settings-displays.png) | [![Sound](prism/settings-sound-light.png)](prism/settings-sound-light.png) |

[Desktop](prism/settings-desktop.png) · [Wave menu](prism/prism-menu-light.png) · [Control Center](prism/prism-controls-light.png) · [Applications](prism/prism-launcher-light.png)

## Tidelight apps

The two desktop captures show the tools in a development VM at 1920 × 1080.
The live-session captures below them come from a fresh boot of the
[apps test image](../testing/prism.md#apps-test-image).

| Files, Preview and Calculator | Text Editor, Terminal and Web |
| --- | --- |
| [![Light desktop](prism/apps-light.png)](prism/apps-light.png) | [![Dark desktop](prism/apps-dark.png)](prism/apps-dark.png) |

[Hub](prism/apps-hub.png) · [Files](prism/apps-files.png) · [Screenshot](prism/apps-screenshot.png)

## Prism

These captures show Tidelight OS 2.6 Beta 2 under QEMU. Select a screenshot
for its full resolution. [ISO digest and test notes](../testing/prism.md)

| Dark mode | Light mode |
| --- | --- |
| [![Dark Hub](prism/hub.png)](prism/hub.png) | [![Light Hub](prism/light.png)](prism/light.png) |
| **Control Center** | **Application search** |
| [![Controls](prism/control.png)](prism/control.png) | [![Files search](prism/search.png)](prism/search.png) |
| **Paired windows** | **Restored windows** |
| [![Pair](prism/paired.png)](prism/paired.png) | [![Restore](prism/restored.png)](prism/restored.png) |

[Light desktop](prism/light-desktop.png) · [Files](prism/files-live.png) · [4K live desktop](prism/hub-4k.png)

### 4K installer

[Welcome](prism/installer.png) · [Partitioning](prism/partition.png) · [Plan](prism/summary.png) · [Installing](prism/installing.png)

### Development checks

A striped GTK window makes the edge displacement visible. These captures
are from the 1600 × 900 development guest. Follow the stripes through the
top bar and Dock, then compare the ink on either side of the screen.

| Bright window on the left | Bright window on the right |
| --- | --- |
| [![Black wave](prism/ink-left.png)](prism/ink-left.png) | [![Black status icons](prism/ink-right.png)](prism/ink-right.png) |

[Initial window](prism/glass-a.png) · [Repainted](prism/glass-b.png) · [Moved](prism/glass-c.png) · [Pair](prism/pair.png) · [Restore](prism/restore.png)

## Midnight

Select a QEMU capture to see it at its original resolution.
[Image test details](../testing/midnight.md)

### Live desktop

| Hub at 1920 × 1080 | Hub at 3840 × 2160 |
| --- | --- |
| [![Hub on BIOS](midnight/hub-1080p.png)](midnight/hub-1080p.png) | [![Hub on UEFI](midnight/hub.png)](midnight/hub.png) |
| **Search from the top bar** | **Files opened from Search** |
| [![Search results](midnight/search.png)](midnight/search.png) | [![Live home folder](midnight/files-1080p.png)](midnight/files-1080p.png) |

### Installation at 3840 × 2160

| [Startup](midnight/boot.png) | [Welcome](midnight/installer.png) |
| --- | --- |
| [![Boot splash](midnight/boot.png)](midnight/boot.png) | [![Installer welcome](midnight/installer.png)](midnight/installer.png) |
| **Disk selection** | **Review before installation** |
| [![Partitioning](midnight/partition.png)](midnight/partition.png) | [![Installation plan](midnight/summary.png)](midnight/summary.png) |
| **Finished** | **First sign-in** |
| [![Installation complete](midnight/complete.png)](midnight/complete.png) | [![Sign-in](midnight/login.png)](midnight/login.png) |

### Installed system at 3840 × 2160

| Desktop | Hub |
| --- | --- |
| [![Desktop](midnight/desktop.png)](midnight/desktop.png) | [![Installed Hub](midnight/installed.png)](midnight/installed.png) |
| **Preferences** | **Files** |
| [![Preferences](midnight/preferences.png)](midnight/preferences.png) | [![Home folder](midnight/files.png)](midnight/files.png) |

## Desktop preview

These captures show the revised desktop running in an x86-64 QEMU guest
with the source overlay applied to the 2.5 live system.

- [Hub and dock](aqua/hub.png)
- [Software](aqua/software.png)
- [Preferences after switching to 800×600](aqua/preferences.png)

## Update 2.5 screenshots

These screenshots show the live session booted from the Update 2.5 ISO.

- [Desktop and taskbar](2.5/desktop.png)
- [Application launcher](2.5/app-launcher.png)
- [Tidelight Hub](2.5/hub.png)
- [Tidelight Software](2.5/software.png)
- [Tidelight installer](2.5/installer.png)

## Historical screenshot

[1.1 desktop](tidelight-desktop-1.1.png) is a historical capture of the
earlier desktop after its first sign-in.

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
