# Prism session tests

The **Tidelight (X11)** login is the recovery path. The separate **Tidelight
Prism (preview)** login uses X11 and Xfwm. It starts the desktop, panel, locker,
Prism storage monitor, xfsettingsd and XDG autostart applications. The normal Xfce session
manager, panel and notification daemon do not run in that login.

## What the preview owns

- Prism owns [notification history](../roadmap/screenshots/prism-notifications.png),
  actions and quiet mode. History is in memory and clears at logout. The
  screenshot uses three sample messages submitted over D-Bus.
- The [status menu](../roadmap/screenshots/prism-status.png) uses StatusNotifier
  and D-Bus menus. Applications which only implement the legacy XEmbed tray
  still need the regular session.
- The [Dock](../roadmap/screenshots/prism-dock.png), shortcut definitions,
  per-output wallpaper paths and application theme are in Tidelight GSettings.
  Xfconf, xfsettingsd and Xfwm remain the X11 adapters for display settings,
  registering shortcuts and window operations. Old accounts retain their
  Xfconf configuration. Xfdesktop remains available for advanced backgrounds.
- The [session dialog](../roadmap/screenshots/prism-session.png) checks for
  open application windows before logout, restart or shutdown. Background
  tasks without windows may still have unsaved work. Save before signing out.
- Prism uses UPower for low-battery warnings and logind for idle hints, sleep
  inhibition and power requests. The existing power manager still handles
  buttons, display blanking and idle policy. Xfce Screensaver handles locking
  and authentication. The delay inhibitor has a system timeout.

## Verification

Run `./scripts/check.sh` from the repository. In a disposable Prism login,
run `python3 scripts/check-settings.py` and `python3 scripts/check-prism-session.py`.
The latter creates a temporary shortcut and test notifications. It tests
low-battery behavior with simulated readings.

On the amd64 live VM the two four-test suites passed. Manual checks covered
the network applet menu, notification actions, quiet mode, [pairing and
restoring windows](../roadmap/screenshots/prism-windows.png), a user autostart
entry, an authorization prompt cancelled without changing system time,
removable USB detection, forced panel failure and recovery, the open-window
logout guard, logout to LightDM and shutdown. The removable drive was blank.
Detection does not establish safe mounting and ejection of a real volume.

An incorrect test password kept the VM locked. A valid password unlocked
it. The guest reported the locker active before QEMU entered suspend, and
the unlock prompt returned after wake. The 9p test share stalled after
resume. The graphical session still accepted input. Repeat with physical
hardware, a real battery, external monitors, a persistent home directory
and a removable filesystem before switching defaults. Restart and power
loss recovery on installed hardware are still unverified.

## Files and removable storage

`./scripts/check.sh` runs the isolated Files tests when a C++17 compiler,
pkg-config and GIO development files are available. In a disposable Prism
login with GVfs and a writable test volume, run the extended test as the
desktop user. Substitute the mount point under test for the last path.

```sh
c++ -std=c++17 native/tests/file_operations.cpp $(pkg-config --cflags --libs gio-2.0) -o /tmp/test-files
TMPDIR="$HOME" G_DEBUG=fatal-criticals /tmp/test-files /run/media/tidelight/PRISMUSB --trash
```

The test uses unique temporary directories. It checks a cancelled move,
a round trip to the second volume and restoration from Trash after another
file has taken the original name. It only restores the entry whose original
path matches the test file. Check both copies and repeated suffixes.

In **Settings → Files & media**, mount and unmount a test drive. Confirm
that only the drive row updates. Enable desktop drives, automatic mounting
and opening, reconnect the drive and verify one Files window opens. Disable
those options and reconnect again. Check a long filename in **Properties**
at 1280 × 800. Also test ejection on busy, encrypted and physical drives.

## Wayland preview

The local development ISO boots **Tidelight (Hyprland)**. Select **X11 safe
graphics** in the live boot menu for recovery. On an installed system choose
**Tidelight (X11)** at LightDM. The local build keeps the existing X11
packages and adds [the Wayland package list](../../image/wayland.packages).
The configuration targets [Resolute Hyprland](https://packages.ubuntu.com/resolute/amd64/hyprland)
0.53.3. Test new compositor versions before widening the package bounds.

### Controls

| Task | Shortcut |
| --- | --- |
| Applications, Files, Settings | Super+Space, Super+E, Super+Comma |
| Open Terminal | Ctrl+Alt+T |
| Float or tile, maximize or restore | Super+T, Super+F |
| Move or resize | Super with left or right drag |
| Change workspace, send a window | Super+1 or 2, add Shift to move |
| Restore preferred modes | Super+Shift+R |
| Screenshot | Print |
| Lock, request logout | Super+L, Ctrl+Alt+Delete |

The [shell](../../image/wayland/usr/lib/tidelight/wayland-shell) uses GTK
layer surfaces, Hyprland events and native app menus over D-Bus. Compare
[light mode](../roadmap/screenshots/wayland-menu.png) and
[dark mode](../roadmap/screenshots/wayland-files.png).
The [Displays page](../roadmap/screenshots/wayland-settings.png) applies
changes for the session with a 15-second confirmation. The Dock follows
shared pins and size preferences. Right-click opens Prism commands.
Middle-click lists windows.

### Checks on the amd64 VM

- Run `Hyprland --verify-config --config /usr/share/tidelight/hyprland.conf`
  and `hyprctl configerrors`. Both accepted the configuration.
- Inspect `hyprctl -j clients`. Files, Calculator, Editor, Terminal, Preview,
  Web and Screenshot opened as native Wayland clients. Calculator also
  opened through XWayland with `GDK_BACKEND=x11`. Its fallback theme differed.
  Test each workflow, including web content, separately.
- Switch workspaces and [tile two windows](../roadmap/screenshots/wayland-tiled.png).
  Check that the top controls and Dock remain reachable. The development VM
  used a single 1280 × 800 display with software rendering.
- The capture helper produced PNG and WebM files. Run
  `python3 scripts/check-wayland-session.py --chooser` in a disposable
  Hyprland session with quiet mode off. Click Cancel in the test dialog.
  The VM displayed a notification, served status items, opened and closed
  a ScreenCast session, cancelled a file chooser and captured the output.
  The virtual GPU
  lacked a render node. A successful PipeWire sharing stream remains unverified.
- The installer reached its welcome page using Qt Wayland. The test VM had
  no installation disk. Check partitioning, first login and live-package
  removal on a disposable target before installing on a daily-use machine.

### Display recovery

On the QEMU standard VGA device, switching from 1280 × 800 to 1024 × 768
worked. The driver rejected a return to 1280 × 800 in that session even
when Hyprland accepted the command. The reset helper checks the resulting
mode and warns if it differs from the first advertised mode. Save your
work and sign out to discard session changes. Use X11 safe graphics if
the Wayland session cannot display the desktop.

### Remaining validation

Verify driver acceleration, multi-monitor geometry, scale rollback, hardware
input, battery policy, authentication, suspend and recovery. Test a user
profile across upgrades. X11 retains the full desktop file grid and shortcut
editor. The Wayland desktop opens the Desktop folder and uses compositor
shortcuts. Port those features before retiring the X11 session.

### Booting the rebuilt image

The [UEFI desktop](../roadmap/screenshots/wayland-iso.png) opened without
manual session selection. The [live terminal](../roadmap/screenshots/wayland-version.png)
confirmed Wayland and Hyprland 0.53.3. Check the [right-click menu](../roadmap/screenshots/wayland-iso-menu.png)
and [Files](../roadmap/screenshots/wayland-files.png) against these captures.
Selecting [X11 safe graphics](../roadmap/screenshots/wayland-boot.png) under
BIOS opened [the recovery desktop](../roadmap/screenshots/wayland-recovery.png).
Both tests used the actual ISO in diskless QEMU guests.

### Phase 4 live image

The local `tidelight-os-2.6-beta3-phase4-amd64.iso` rebuild used the
read-only Hyprland development image as its base. It replaced the desktop
and Wayland packages and retained the earlier package versions. The media
checks covered the BIOS and UEFI boot entries, both GPT headers, embedded
checksums and 477 installed files. In a diskless BIOS VM the default entry
opened the [Hyprland desktop](../roadmap/screenshots/phase4-desktop.png).
The [right-click menu](../roadmap/screenshots/phase4-menu.png) opened the
[Files & media defaults](../roadmap/screenshots/phase4-defaults.png).
The virtual drive tests used a separate development VM. Repeat the UEFI
boot and installed-system tests before releasing this build.
