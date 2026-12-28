# Prism UI/UX master specification

[Read the 32-page PDF](output/pdf/Tidelight-Prism-UI-UX.pdf) · [Edit the Word master](output/documents/Tidelight-Prism-UI-UX.docx) · [Browse the offline gallery](index.html)

Edition 1.1 documents the local Prism Artwork rebuild of [Tidelight OS 2.6 Beta 3](../releases/2.6-beta3.md). The master identifies the published Beta 3 baseline separately. Page 11 covers the artwork, pages 24–25 compare Settings in both modes, and page 27 describes the adaptive [Files layout](../../native/apps/files.cpp).

| Pages | Coverage |
| --- | --- |
| 3–6 | Beta 3 audit and primary references for macOS, Windows, GNOME, KDE, elementary OS, Android and Ubuntu |
| 7–12 | Color, typography, layout, icons, motion and materials |
| 13–18 | Controls, states, forms, navigation, feedback and recovery |
| 19–26 | Boot through sign-in, Prism, window management, search, Settings, Hub and Software |
| 27–32 | Seven native tools, accessibility, localization, verification and implementation |

## Hyprland development build

The [Phase 3 desktop](../roadmap/desktop-independence.md#phase-3--wayland-and-window-management)
uses the existing Prism artwork. Keep the active app and its available commands
on the left, status and session controls on the right, and the Dock centered.
A running app has a line under its icon. The focused icon has a tinted background.
Floating windows should leave the controls clear on a 1280 × 800 display.
Super+T switches the focused window between floating and tiled layouts.

In [Phase 4](../roadmap/desktop-independence.md#phase-4--files-and-removable-storage)
the [dark desktop](../roadmap/screenshots/phase4-desktop.png) uses the same
header colors for the top bar and Dock as the applications,
from `#323232` to `#242424`, with a `#494949` edge. Keep the supplied dark
wallpaper neutral and preserve the colors of personal wallpapers. Use blue
for selections, focus and primary actions. The [duplicate-name prompt](../roadmap/screenshots/phase4-conflict.png)
keeps both files by default. Keep [Properties](../roadmap/screenshots/phase4-properties.png)
within the display and put [connected drives](../roadmap/screenshots/phase4-drives.png)
above their preferences so the actions remain visible when a drive mounts.

[Right-click menu](../roadmap/screenshots/phase4-menu.png) · [Files](../roadmap/screenshots/phase4-files.png) · [Display settings](../roadmap/screenshots/wayland-settings.png) · [Tiled windows](../roadmap/screenshots/wayland-tiled.png)

The [session test notes](../testing/prism-session.md#wayland-preview) cover
recovery and hardware validation. The linked Edition 1.1 PDF and Word master
remain the Prism Artwork reference.

## Prism Artwork ISO

In **Settings → Appearance → Icons**, choose **Tidelight** in both modes. The application theme changes to **Tidelight-Light** in light mode. The icon theme keeps the same name.

| Surface | Artwork |
| --- | --- |
| Apps, folders, devices and file types | Colloid |
| Top bar, Settings, toolbars, status messages and window buttons | Microsoft Fluent System Icons |
| Pointer at sign-in and on the desktop | Bibata Modern Ice 2.0.7 |
| Wave, OS mark and orb | Original Tidelight artwork |

See the [artwork sources and licenses](../../THIRD_PARTY.md#desktop-icons-and-cursors) and [Fluent control examples](specimens/controls.svg).

These captures come from a 1280 × 800 QEMU session booted directly from `tidelight-os-2.6-beta3-prism-artwork-amd64.iso`. The rebuild uses the Beta 3 base and kernel with the current desktop and seven rebuilt native apps.

| Settings in dark mode | Settings in light mode |
| --- | --- |
| [![Dark Appearance page with Fluent sidebar icons](screenshots/iso/dark.png)](screenshots/iso/dark.png) | [![Light Appearance page with the Tidelight icon theme](screenshots/iso/light.png)](screenshots/iso/light.png) |

[Hub and Dock](screenshots/iso/hub.png) · [Applications](screenshots/iso/launcher.png) · [Control Center](screenshots/iso/control.png) · [Files in dark mode](screenshots/iso/files.png) · [Files in light mode](screenshots/iso/files-light.png)

The ISO passed its checksum and boot metadata checks. The payload check matched 448 desktop and installer files and verified the cursor files and aliases. BIOS boot reached the live desktop. UEFI boot reached the GRUB menu. Full UEFI startup and installation remain unverified.

## Earlier desktop artwork preview

These captures show the [Colloid, Fluent and Bibata artwork](../../THIRD_PARTY.md#desktop-icons-and-cursors)
in a disposable 1280 × 800 Beta 3 session. The live preview uses the current
GTK styles and Python desktop with the released native binaries. Documents
contains sample files. The earlier layout studies below predate this icon set.

| Settings in dark mode | Settings in light mode |
| --- | --- |
| [![Dark Settings](screenshots/artwork/settings-dark.png)](screenshots/artwork/settings-dark.png) | [![Light Settings](screenshots/artwork/settings-light.png)](screenshots/artwork/settings-light.png) |

[Control Center](screenshots/artwork/control-center.png) · [Hub and Dock](screenshots/artwork/hub.png) · [Home folders](screenshots/artwork/files-dark.png) · [Documents and file types](screenshots/artwork/files-light.png)

## Earlier prototype screenshots

### Files

[Browse all 20 Files screenshots](screenshots/files/index.html) from the revised GTK app running with sample folders in a Beta 3 live session. Open any image to step through the gallery with the arrow keys.

| Light mode | Compact dark mode |
| --- | --- |
| [![Documents and the Places sidebar](screenshots/files/16-light.png)](screenshots/files/16-light.png) | [![Filtered results after returning from Places](screenshots/files/11-resume.png)](screenshots/files/11-resume.png) |

Below 760 logical pixels, use **Places** or **F9** to switch panes. The same tab keeps its folder, filter, selection and sort order. The Modified column hides below 500 pixels and Size hides below 380. If the active sort column is hidden, the status line describes the order.

Use **Ctrl+L** to edit the path, **Ctrl+F** to filter, **Ctrl+H** to show hidden files and **Shift+F10** to open the selection menu. The [native GUI tests](../../native/tests/gui.cpp) cover the compact layout, sorting, selection during refresh, search, recursive copy and recovery from a missing folder.

### Settings

| Light mode with Reduce motion | Dark mode |
| --- | --- |
| [![Light Settings with Reduce motion enabled](screenshots/prototype-light.png)](screenshots/prototype-light.png) | [![Dark Settings with tint and immediate switches](screenshots/prototype-dark.png)](screenshots/prototype-dark.png) |

These 1280 × 800 captures show the revised Prism glass page in a disposable QEMU live session. The GTK themes, status icons and Python controls were staged over the existing Beta 3 ISO. For the released desktop see the [Beta 3 gallery](../media/README.md).

## Using the components

Open the local [gallery](index.html) from the checkout to try the controls, switch themes, inspect color values and download icons or [editable diagrams](specimens/). The gallery simulates the controls without changing system preferences.

- Start with [shared Python widgets](../../overlay/usr/lib/tidelight/desktop_ui.py), [Settings rows](../../overlay/usr/lib/tidelight/settings_ui.py) or the [native C++ helpers](../../native/apps/ui.hpp).
- Edit [tokens.json](tokens.json) and run `python3 scripts/design.py` from the repository root. This writes both GTK color blocks and [browser variables](tokens.css). The other GTK measurements are applied explicitly in the theme and widgets.
- Use `python3 scripts/design.py --check` for contrast and generated file checks. Run `./scripts/check.sh` for the full offline suite. The [graphical checks](../../scripts/check-desktop.py) need a Tidelight session with the revised files installed.
- Keep the editable Word master, PDF, gallery and tokens aligned when changing a standard. Regenerate any affected illustration and capture the changed screen in both modes.

Original Tidelight SVGs use the project [license](../../LICENSE). See [artwork provenance](../../THIRD_PARTY.md) for Colloid, Fluent, Bibata and the supplied wallpapers.

## Edition 1.0 gallery previews

[Gallery overview](screenshots/gallery-overview.png) · [Button states and GTK example](screenshots/gallery-components.png)
