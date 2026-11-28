# Desktop guide

## Find apps and files

- Click **Tidelight** at the upper left or press **Super**, then type part of
  the app name. **Ctrl+Esc** also opens the menu.
- Point to the bottom edge if the dock has tucked away behind a window. The
  dock opens Files, the browser, Software, Settings, and Welcome. It also
  has controls to show the desktop and open the Trash.
- Open **Files** to reach your home folder and common locations such as
  Downloads. When working in a live session, copy work you want to keep to
  separate storage before shutting down.
- Open **Welcome to Tidelight** from the menu or dock to find everyday
  tools, offline help, and the system version. Enable **Show at sign-in**
  if you want it every time you log in. You can reopen it from the menu
  anytime.

## Connect and update

- Use the network icon at the upper right to join Wi-Fi. Open **Welcome →
  Network Connections** to edit saved connections. Inside most VMs, the host
  provides network access through a simulated wired connection.
- Use **Welcome → Software** or the dock's **Software** launcher to add
  apps. The launcher can open App Center or Synaptic, depending on the
  tools present on the system. Package changes may ask for your password.
- **Welcome → Updates** opens Software Updater when available. On Minimal,
  it can open Synaptic. In Synaptic, click **Reload**, **Mark All Upgrades**,
  and **Apply**. Reboot if prompted. The image ships a particular Linux
  kernel build and installed systems get updates from Ubuntu's repositories.
- On Minimal, **Web Browser** and **Super+W** may show an **Install a web
  browser** prompt. Choose **Open Software** to reach the package manager.
  To switch an installed browser, search for **Default Applications** in
  Settings and select the browser you prefer.

## Accessibility

Start with **Welcome → Shortcuts & Help**. This page works offline and links
to the controls below. Inside Welcome, use **Tab** to move forward,
**Shift+Tab** to go back, and **Space** or **Enter** to activate a focused
button. **Esc** closes Welcome.

| To change | Open |
| --- | --- |
| Display resolution, screen arrangement, or scaling | **Welcome → Shortcuts & Help → Display** |
| Speaker and microphone selection | **Welcome → Shortcuts & Help → Sound** |
| Keyboard and pointer aids | **Welcome → Shortcuts & Help → Accessibility** |
| Typing layout, key repeat, and application shortcuts | **Welcome → Shortcuts & Help → Keyboard** |
| System fonts, font size, or application theme | **Settings → Appearance** |
| Window decoration style | **Settings → Window Manager** |

If the display is hard to read, try adjusting resolution or scale first.
For clearer text and controls, choose a larger font or a theme with stronger
contrast in **Appearance**. Individual applications can have their own zoom
and theme settings. If you find cropped text or get stuck using a keyboard
or assistive technology, [share what happened](../testing/report-template.md).

## Keyboard shortcuts

On a PC, **Super** is usually the Windows key. In a VM, the host can capture
some shortcuts. Use **Ctrl+Esc** for the app menu and click the VM window
to direct keyboard input to the guest.

| Shortcut | Action |
| --- | --- |
| **Super** or **Ctrl+Esc** | Open the Tidelight app menu |
| **Super+E** | Open Files |
| **Super+W** | Open the browser or its setup prompt |
| **Super+I** | Open Settings |
| **Super+P** | Open display settings |
| **Super+L** | Lock the screen |
| **Print** | Open the screenshot tool |

To review or change application shortcuts, open **Settings → Keyboard →
Application Shortcuts**. You can also find the default list in Welcome.
