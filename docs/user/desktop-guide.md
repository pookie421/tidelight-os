# Desktop guide

## Find apps and files

Beta 4 starts Prism on Hyprland. The X11 recovery session has different menus and shortcuts.

- Press **Super+Space** to launch an app, **Super+E** for Files or **Super+Comma** for Settings.
- Right-click the desktop to open a folder, Terminal, Files and Media, wallpaper, display or appearance settings.
- The top bar shows the current application and its commands. Use **Window** to switch windows, toggle tiling or maximize the active window.
- Select the sliders icon to reach network, sound, displays, storage, status items and light or dark mode.
- The wave menu opens Hub, Settings and power options. On the live desktop it also opens the installer.
- Save files you want to keep from a live session to separate storage.

## Tidelight apps

Open **Hub → Home** or press **Super+Space** to find these apps. The tools
share a command bar, a status line and Prism's light and dark themes.
Select a tool's window in the Dock or switcher to return to your work.

| App | What to try |
| --- | --- |
| **Files** | Open a tab with **Ctrl+T**, select multiple rows with Ctrl or Shift, and click column headings to sort. Use **Ctrl+F** to filter or **Ctrl+H** for hidden items. Drag to copy, or copy and paste between windows. Choose **Keep Both** to give a duplicate a new name. **Alt+Enter** shows properties and **Ctrl+R** restores a selected item from Trash. Use **Network** for a share such as `smb://server/share`. Archive and Extract open File Roller. |
| **Text Editor** | Open documents in tabs. Use **Ctrl+F** for find and replace. Select the encoding before reloading or saving. Syntax highlighting follows the filename for files up to 1 MiB. Larger than 16 MiB opens read-only in 512 KiB blocks. Edited drafts autosave every five seconds and reopen as unsaved documents after a crash. Save explicitly to update the original file. |
| **Preview** | Open a picture or PDF with **Ctrl+O**. Enter a password if prompted. Search a PDF, choose a thumbnail, or use **Page Up** and **Page Down**. **Ctrl+P** prints. Large images are decoded at up to 4096 pixels per side. Rotation affects the view and printout. |
| **Web** | Use **Ctrl+L** for a URL or search, **Ctrl+T** for a tab and the star for bookmarks. Downloads shows progress and cancellation. Private windows use temporary website storage and disable history and bookmarks. Downloaded files remain on disk. Cookie and tracking settings apply to the current window. Invalid certificates block navigation. |
| **Terminal** | Choose a profile and use **Ctrl+Shift+T** for another tab. **Ctrl+Shift+F** searches scrollback. Change the font or edit shortcuts with GTK accelerator names such as `<Ctrl><Shift>c`. |
| **Calculator** | Select a history row to reuse a result. Scientific functions use radians. Enter `(12 + 8) × 15%` and press Enter for 3. Choose two length, mass or temperature units and select **Convert**. |
| **Screenshot** | Press **Print** to open Screenshot. In X11, additional shortcuts include **Alt+Print** and **Shift+Print**. Choose a monitor and delay, then capture. Draw lines or rectangles before copying or saving. **Record screen** captures all displays to a new silent WebM file. Restore the window and stop to finish. |

## Pair two windows

On Hyprland, press **Super+T** in each of two floating windows to tile them. Press it again to float a window. The following pairing commands apply to the X11 recovery session.

Focus the window you want on the right, then the one you want on the left.
Choose **Window → Pair recent windows**. To undo the arrangement, choose
**Window → Restore window layout**. This command uses two resizable,
visible windows on the current workspace and primary screen. It appears
at 1100 × 660 logical pixels or above. Full-screen windows are excluded.
Apps can enforce minimum sizes. Restore before changing displays or
workspaces. The saved positions last for the current shell session.

## Connect and update

- Use the network applet in the system tray to join Wi-Fi. Open **Network
  Connections** from the app launcher to edit saved connections. A VM
  usually connects through a virtual wired link supplied by the host.
- On a PC with a Bluetooth adapter, run `bluetoothctl` in Terminal. Use
  `power on`, `agent on` and `scan on` to discover nearby devices. Check
  the device name and address before running `pair ADDRESS` and confirming
  the pairing request. Run `connect ADDRESS`, then `scan off` and `quit`.
- Open **Tidelight Software → Browse** to search by package name and
  install a package. Use **Refresh Catalog** with a working internet
  connection to fetch current package information.
- In **Tidelight Software → Updates**, select **Check for Updates**. Select
  **Review Updates** before choosing **Apply Updates**. System changes may require
  your password. Reboot when prompted. Apply system updates from an installed
  session.
- The Dock and **Super+W** open your preferred browser. New builds default
  to Tidelight Web. You can choose another installed browser in **Settings → Default apps**. Search for **Web** in Applications to launch Tidelight
  Web directly.

## Tidelight Settings

Press **Super+I** or select the sliders icon in the Dock. Press **Ctrl+F**
and type a setting such as “wallpaper” or “microphone”. The sidebar filters
as you type. **Esc** clears the search. **F5** reloads the current page.

| To change | Open in Settings |
| --- | --- |
| Light or dark mode, icons and fonts | Appearance |
| Wallpaper and desktop icons | Desktop |
| Tint, transparency, contrast and motion | Prism glass |
| Resolution, orientation, positions and scale | Displays, also available with **Super+P** |
| Brightness and gamma for this session | Display color |
| Wi-Fi, saved connections and IPv4 | Network |
| Output device, microphone, mute and volume | Sound |
| Alerts, Do Not Disturb and history | Notifications |
| Screen blanking, suspend and lock | Power & lock |
| Layout, repeat rate and key bindings | Keyboard and Shortcuts |
| Pointer speed, scrolling and tapping | Mouse & touchpad |
| Focus, tiling, effects and virtual desktops | Windows and Workspaces |
| Keyboard aids and assistive technology | Accessibility |
| Browser, file associations and terminal | Default apps |
| File activation and removable storage | Files & media |
| Startup apps and sign-in behavior | Session & startup |
| Calendar date, clock format and time zone | Date & time |
| Account display name and device name | System |

Most changes take effect immediately. In **Displays**, select **Apply
display changes** and confirm within 15 seconds to keep the new layout.
Some system changes require administrator approval. Updates open in
Tidelight Software.

Use **Advanced** for individual Xfconf properties. Choose a channel,
filter by property name and double-click a value to edit it. **Reset**
removes your override. Record the old value before editing. Use **Displays**
for layout changes so you have the timed recovery option.

## Display and glass

Choose **Control Center → Light mode** for light windows and the blue and
orange wallpaper. Turn it off to return to the dark theme and black wallpaper.
You can also select **Light** or **Dark** in **Settings → Appearance**.
The selected card follows Control Center while Settings is open.
A custom image selected under **Settings → Desktop** stays
in place when you change modes.

On the X11 desktop with accelerated graphics, each group in the top bar chooses white or
black icons and text to suit what is behind it. The Dock follows the
selected theme and keeps its full-color icons. On QEMU standard VGA
and software renderers such as llvmpipe, both the bar and Dock use
translucent panels in the selected theme. This keeps the Dock
responsive without running the refraction shader on the CPU.
While discharging at 20% battery or less, Prism uses solid panels.
Charging restores the previous appearance. If Prism crashes twice in quick
succession, it also switches to solid panels until the next session.
For privacy over sensitive windows, use **Reduce transparency**.

Open **Settings → Prism glass**. Move the slider to
change the tint of the top bar and Dock. Reduce transparency makes the
panels solid. Increase contrast darkens them further and outlines controls
in Tidelight apps. **Reduce motion** keeps Dock icons still, opens
Control Center and Calendar immediately, and snaps the navigation
mark into place in Hub and Software. Reduce bright effects softens
the edge lighting.

The sign-in screen and new profiles start at double scale if all active
screens are at least 3200 × 1800. Tidelight preserves existing desktop
settings. The sign-in screen checks the displays before you log in
and doesn't read individual users' preferences. With mixed
resolutions, choose a shared scale and adjust font size in **Appearance**.
If you change the scale later, **Appearance → Window borders** lets you choose
**Tidelight** for normal density or **Tidelight-HiDPI** for double size.

## Accessibility

Open **Tidelight Hub → Help** for offline guidance. In Hub, use **Tab**
and **Shift+Tab** to move between controls and **Space** or **Enter** to
activate a control.

| To change | Open |
| --- | --- |
| Display resolution, arrangement, or scaling | **Displays** |
| Speaker and microphone selection | **Sound** |
| Keyboard and pointer aids | **Accessibility** |
| Typing layout, key repeat, and application shortcuts | **Keyboard** and **Shortcuts** |
| System fonts, font size, or application theme | **Appearance** |
| Window decoration style | **Appearance → Window borders** |

Search for these controls in **Applications**, or open **Settings**. For clearer text or controls, try a larger font or a theme
with stronger contrast in **Appearance**. Individual apps can have their
own zoom controls. [Report an access barrier](../testing/report-template.md)

## Keyboard shortcuts

On a PC, **Super** is usually the Windows key. A VM host can capture
shortcuts. Click the VM window to send keyboard input to the guest, or use
the Dock if **Super+Space** is captured.

### Hyprland (default)

| Shortcut | Action |
| --- | --- |
| **Super+Space** | Open Applications |
| **Super+E**, **Super+W**, **Super+H** | Open Files, Web or Hub |
| **Super+Comma** | Open Settings |
| **Super+T**, **Super+F** | Toggle tiling or maximize the focused window |
| **Super+1** or **Super+2** | Switch workspace. Add Shift to move a window there. |
| **Ctrl+Alt+T** | Open Terminal |
| **Print** | Open Screenshot |
| **Super+L** | Lock an installed session |

### X11 recovery

| Shortcut | Action |
| --- | --- |
| **Super+Space**, **Ctrl+Esc**, or **Alt+F2** | Open Applications |
| **Super+E** | Open Files |
| **Super+W** | Open Web |
| **Super+H** | Open Tidelight Hub |
| **Super+I** | Open Tidelight Settings |
| **Super+P** | Open display settings |
| **Super+L** | Lock the screen |
| **Ctrl+Alt+T** | Open a terminal |
| **Print** | Capture the full screen |
| **Alt+Print** | Capture the active window |
| **Shift+Print** | Capture a selected area |

To review or change application shortcuts, open **Keyboard → Application
Shortcuts**.
