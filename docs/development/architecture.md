# Architecture and source map

Tidelight OS 1.1 starts with Xubuntu 26.04.1 LTS desktop media for amd64. That image supplies Linux `7.0.0-30-generic`, the Xfce 4.20 X11 session, LightDM, the installer, and the base package repositories. Tidelight adds a desktop theme and layout, launchers, wallpaper, and a GTK Welcome app. The installer retains parts of the upstream branding and Ubuntu repositories supply system and kernel updates.

## What runs when you build

```text
Pinned Xubuntu ISO                 Source overlay/
       |                                 |
       | upstream configs, kernel        | mksquashfs
       | and package manifests           |
       +------------ image/prepare.py ---+
                           |
                    ISO replacements
                           |
             xorriso replays boot layout
                           |
             verify image and write SHA-256
```

[The Bash entry point](../../scripts/build-iso.sh) verifies the upstream byte count and SHA-256 before extraction, and stages output beside the destination. It compresses the overlay as a root-owned SquashFS layer and has xorriso replay the original hybrid BIOS and UEFI boot layout. It verifies both boot entries, the hybrid MBR and GPT structures, the ISO filesystem ID, the kernel, and the replacement files in the output.

[The Python helper](../../image/prepare.py) reads the kernel release from the x86 boot header and checks the same kernel in the three inherited package manifests. It applies targeted changes to the upstream GRUB and Subiquity configurations and updates Casper's media-check manifest. The local ISO and its SHA-256 sidecar are published after the build checks pass.

## How files reach the desktop

SquashFS names encode the inherited layers. The builder adds the same Tidelight content on top of each of these upstream paths:

| Boot or install path | Tidelight SquashFS |
| --- | --- |
| Live desktop, including safe graphics | `casper/minimal.standard.live.tidelight.squashfs` |
| Tidelight OS Minimal install | `casper/minimal.tidelight.squashfs` |
| Tidelight OS Desktop install | `casper/minimal.standard.tidelight.squashfs` |

The two GRUB configurations select the live layer with `layerfs-path`. The safe graphics entry keeps `nomodeset` and removes `quiet` and `splash`. The installer source catalog points the inherited source IDs at the two installed layers and adds the uncompressed overlay size to each estimate. The builder copies the inherited full package manifest for each layer and writes an empty layer manifest because the overlay adds files directly.

The files under `/etc/skel` provide settings when a user home is created. This matters when testing a panel or keyboard change. Fresh users receive the changed defaults and existing homes continue to use their own Xfce settings.

## Where to make a change

| Area | Source | What it controls |
| --- | --- | --- |
| ISO build and publication | [scripts/build-iso.sh](../../scripts/build-iso.sh) | Tool discovery, image pin, workspace and xorriso commands. |
| Boot and installer configuration | [image/prepare.py](../../image/prepare.py) | GRUB labels and arguments, install profile paths, manifests, and verification. |
| Login screen | [LightDM greeter configuration](../../overlay/etc/lightdm/lightdm-gtk-greeter.conf.d/90-tidelight.conf) | Background, theme, icon, font, and profile image. |
| Panel and dock | [Xfce panel configuration](../../overlay/etc/skel/.config/xfce4/xfconf/xfce-perchannel-xml/xfce4-panel.xml) and [panel launcher entries](../../overlay/etc/skel/.config/xfce4/panel/) | Panel positions, plugin IDs, icons, dock shortcuts, and menu favorites. |
| Desktop defaults and shortcuts | [Xfconf XML](../../overlay/etc/skel/.config/xfce4/xfconf/xfce-perchannel-xml/) | File manager, desktop, Xfce shortcuts, theme selection, and window decoration. |
| GTK and window manager theme | [Tidelight theme](../../overlay/usr/share/themes/Tidelight/) and [Xfwm asset generator](../../scripts/generate-xfwm-assets.py) | GTK 2 and 3 widget styles and original Xfwm4 window decorations. |
| Welcome | [Python GTK 3 app](../../overlay/usr/local/bin/tidelight-welcome) and [CSS](../../overlay/usr/share/tidelight/welcome.css) | Everyday actions, help, shortcuts, accessibility labels, and preference markers. |
| Login behavior | [Welcome autostart](../../overlay/etc/xdg/autostart/tidelight-welcome.desktop) and [wallpaper autostart](../../overlay/etc/skel/.config/autostart/tidelight-wallpaper.desktop) | Start Welcome in Xfce and seed a default per-monitor background. |
| Apps and fallbacks | [Runtime helpers](../../overlay/usr/lib/tidelight/) and [application menu entries](../../overlay/usr/share/applications/) | Open the browser or offer to install one, open Software, and expose launchers to the desktop. |
| Artwork | [Wallpaper](../../overlay/usr/share/backgrounds/tidelight/tidelight.jpg) and [app icon](../../overlay/usr/share/icons/hicolor/scalable/apps/tidelight-os.svg) | Original Tidelight artwork and identity. |

## Desktop behavior worth preserving

- Welcome is a single-instance GTK application. Its first-run launch creates `welcome-seen` in the Tidelight user configuration directory. **Show at sign-in** toggles a separate `welcome-at-login` marker. Direct launches remain available from the menu and dock. The Welcome stylesheet follows the active GTK theme so switching away from Tidelight also switches off its app-specific styling.
- The browser helper tries an HTTPS default, the Xfce preferred browser, and visible recommended browsers. It skips Xfce's own generic browser launcher as a Gio candidate to avoid calling itself. With no usable browser it offers the Software shortcut.
- The Software helper tries the Snap Store if installed and falls back to Synaptic. Welcome's Updates action uses Update Manager when present and gives Synaptic instructions otherwise.
- The wallpaper helper runs in the X11 session and reads the active monitor names from XRandR. It adds a wallpaper path for a monitor only when the corresponding Xfconf value is absent. This preserves a user's choice across subsequent logins.
- The upper panel, dock, Whisker Menu, and window manager are supplied by Xfce. A project-owned desktop shell and settings app are [planned work](../roadmap/README.md).
