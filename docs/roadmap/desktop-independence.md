# Desktop independence

Tidelight should control what happens when someone right-clicks the desktop,
switches windows or changes a preference. Replace one component at a time.
Keep the current desktop usable at each step and preserve existing accounts.
The [Prism specification](../design/README.md) defines the shared interaction
and visual rules. This plan covers the transition from the 2.6 Beta 3 base.

## Phase 1 — Desktop and context menu

**Implemented in the development session.** The [default menu](screenshots/prism-default.png) appears with icons hidden.
See [View in dark mode](screenshots/prism-view.png) and
[Sort By in light mode](screenshots/prism-sort.png).
Keep X11, Xfwm and the existing sign-in session. Give Prism ownership of the
background and pointer events on empty desktop space. Leave application
menus, including the one inside Files, under each app’s control.

1. Draw the wallpaper on each display. Follow light and dark mode, respect
   custom images and recover from unreadable files. Keep the current
   wallpaper settings readable by both desktops during the transition.
2. Open a Prism menu at the pointer with right-click. Support keyboard
   navigation, Escape, direct links to desktop, display and appearance
   settings, Files, Terminal and Applications. Keep the middle-click window list.
3. Connect folder and document creation, paste and drag and drop to the
   user’s Desktop folder. Show the destination when icons are hidden. Test
   duplicate names, read-only locations, cancellation and clipboard actions.
4. Add the icon view, selection, sorting, size, device icons and minimized
   windows. Retain Xfdesktop for profiles that need unsupported features
   until Prism can honor those choices. Never delete files when hiding icons.

The VM test covered a desktop restart, repeat sign-ins, a resolution change,
keyboard menus, creating a folder, rejecting a duplicate name, restoring
Calculator, pasting and dragging files. Icons
use a sorted grid on the primary display. The old layout stays in the
profile for rollback. Spanning, slideshows and workspace-specific images
still use Xfdesktop. See [recovery instructions](../development/architecture.md#prism-desktop-preview).

**Ready to retire Xfdesktop when** a new account and an upgraded account
both retain their wallpaper, files and icon preferences through two logins,
monitor changes, a desktop restart and a switch back to the old session.
Check keyboard-only use and screen reader labels in both themes.

## Phase 2 — Shell and session services

**Implemented as an optional X11 preview.** Select Tidelight Prism at login.
[Notifications](screenshots/prism-notifications.png), [status items](screenshots/prism-status.png)
and [session controls](screenshots/prism-session.png) now run in Prism.
The regular Tidelight login stays available for recovery. See the
[session tests and limitations](../testing/prism-session.md).

Move one responsibility per change. Each step needs an owner for startup,
a way to recover after failure and a test that the old and new services
cannot both handle the same event.

1. Extend the existing Tidelight GSettings schemas to own theme, wallpaper,
   shortcuts and Dock preferences. Import existing values once. Keep an
   Xfconf adapter for Xfce and leave the original profile intact.
2. Move window actions, keyboard shortcuts and tray items into Prism. Keep
   application-specific menus on D-Bus. Verify focus, pairing, restore and
   shortcut conflicts. Replace the notification service with one that
   handles actions, history, timeouts and quiet mode.
3. Integrate power and idle behavior with UPower and logind. Use a tested
   locker and authentication service. Verify lock before suspend, resume,
   failed authentication and low battery before changing the default.
4. Take over session startup, restart, logout and shutdown. Keep unsaved
   work recoverable. Test autostart, removable media, authorization prompts
   and a failed shell update before removing the corresponding Xfce service.

**Ready for a second session when** desktop controls use shared Tidelight
interfaces, X11-specific code is isolated and users can recover a working
desktop without editing configuration files.

## Phase 3 — Wayland and window management

**Default in 2.6 Beta 4.** The published Beta 3
image is unchanged. This build moves the default ahead of the full release
test matrix. Keep the X11 boot choice and both X11 sessions available.

Prism owns the [desktop menu](screenshots/wayland-menu.png), active app
commands, notification service, status items and Dock. Hyprland manages
[floating windows](screenshots/wayland-files.png), optional [tiling](screenshots/wayland-tiled.png)
and workspaces. [Display settings](screenshots/wayland-settings.png) use
compositor output data. Input and window preferences persist in GSettings.
The installed session uses swaylock and swayidle. The live session has
a passwordless account and skips the idle timer.

**Before a release**, run the [session tests](../testing/prism-session.md#wayland-preview)
and the [test matrix](../testing/test-matrix.md). Verify BIOS and UEFI
disk installations, upgrades, authentication, suspend, and fallback on
physical hardware. Compare power, startup time, memory and frame pacing.
Test hotplug, fractional scaling on mixed displays, screen readers and a
real portal screen-sharing stream. Continue porting desktop files, custom
shortcuts and session services. Check reverse dependencies before removing
any Xfce packages.

## Phase 4 — Files and removable storage

**Included in 2.6 Beta 4.** Files now handles creating
folders, renaming, recursive copies and moves, Trash, restoration and
[properties](screenshots/phase4-properties.png) with GIO. The Prism X11
desktop uses the same engine for paste, drop and Trash. Hyprland retains
its own desktop menu. General file icons on the Wayland desktop remain
separate work.

- A [name conflict](screenshots/phase4-conflict.png) offers Keep Both,
  Skip or Cancel. Keep Both chooses an unused name. Local copies publish
  the destination after the data transfers. Cancelling leaves completed
  items in place. If Trash is unavailable, Files reports the error and
  leaves the original in place.
- [Files & media](screenshots/phase4-drives.png) shows connected removable
  drives and their available actions. Automatic mounting, opening mounted
  drives and Hyprland desktop drive buttons are opt-in. GIO handles device
  access and authentication. No program on a drive runs on insertion.
- Prism draws the dark top bar and Dock with the theme's neutral header
  colors. The built-in dark wallpaper is desaturated when displayed.
  Personal wallpapers and the light wallpaper retain their colors.

**Evidence.** With Thunar disabled in a disposable Hyprland VM, the
[file tests](../testing/prism-session.md#files-and-removable-storage)
covered cancellation, symlinks, conflicting names and restoration. A folder
made a round trip to a virtual FAT USB drive. Reconnecting the drive with
automatic mounting and opening enabled brought up Files. The screenshots
above use this test session with a sample document and drive.

**Before removing packages**, repeat the drive tests on physical hardware,
including encrypted media, safe ejection while busy and low free space.
Test network shares and the Prism X11 desktop separately. The Xfce recovery
login still uses Thunar and thunar-volman.

## Remaining phases

The [June 2027 UI roadmap](ui-and-multitasking.md#xfce-migration) starts
with the preferences needed for the desktop and Settings redesign.
Retiring the remaining Xfce packages depends on the checks below. Keep
X11 recovery available throughout the transition.

5. Move the remaining Xfconf preferences to Tidelight settings. Import
   existing choices once and verify that switching sessions preserves them.
6. Replace Xfce power, accessibility, locking and recovery services. Check
   idle policy, lid close, suspend, resume, authentication, keyboard access
   and recovery on machines with different graphics hardware.
7. Audit reverse dependencies and remove Xfce packages from a test image.
   Verify fresh installs, upgrades, fallback login and rollback before
   changing the release image.
