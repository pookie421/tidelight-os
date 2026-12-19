# Architecture and source map

2.6 Beta 2 assembles an amd64 Tidelight system from Ubuntu 26.04 LTS archive
packages. Tidelight supplies the session defaults, desktop layout, app
launcher, Hub, Software interface, installer configuration, and original
artwork. Xfce supplies session services, the system tray, and window management.
LightDM runs the sign-in screen, Casper starts the live environment, and
Calamares installs the system. Ubuntu repositories provide base package
and kernel updates.

## How files reach the desktop

```text
Ubuntu package archive          Tidelight overlay
         |                               |
    debootstrap                 distro configuration
         |                       session, apps, artwork
         +--------- staged filesystem ---+
                         |
                 Casper live filesystem
                         |
                      boot ISO
                         |
           live session or Calamares install
```

The [build entry point](../../scripts/build-iso.sh) stages the base packages
and project files, writes a compressed live filesystem, and builds a GRUB
ISO for BIOS and UEFI. It builds a `tidelight-desktop` package for the
desktop and a `tidelight-live` package for the live installer. Calamares
transfers the system to the selected disk, sets up the installed account
and bootloader, and removes the live-only package.

The Tidelight session selects the project defaults under
`/etc/xdg/xdg-tidelight`. Users can still save their own appearance and
settings. Use a fresh user when testing changes to defaults.

## Where to make a change

| Area | Source | What it controls |
| --- | --- | --- |
| Image and archive inputs | [Builder](../../scripts/build-iso.sh), [desktop packages](../../image/desktop.packages), and [live packages](../../image/live.packages) | Archive bootstrap, package selection, live filesystem, GRUB, ISO, and checksum. |
| Installer, boot and live assets | [GRUB menu](../../image/grub.cfg) and [live files](../../image/live/) | Startup menu, live-only content, and installer configuration. |
| System identity | [Release metadata](../../overlay/usr/lib/os-release) | Project and version shown by the live and installed systems. |
| Login screen | [LightDM greeter settings](../../overlay/etc/lightdm/lightdm-gtk-greeter.conf.d/90-tidelight.conf) and [greeter wrapper](../../overlay/usr/lib/tidelight/scale-greeter) | Background, theme, icons, font, profile image and the same [display check](../../overlay/usr/lib/tidelight/use-hidpi) as the desktop. |
| Panel and desktop defaults | [Tidelight session defaults](../../overlay/etc/xdg/xdg-tidelight/) | Tray plugins, quick actions, keyboard shortcuts, theme, and Xfwm defaults. |
| Panel materials | [Panel service](../../overlay/usr/lib/tidelight/panel-glass), [X11 capture](../../overlay/usr/lib/tidelight/backdrop.py), [renderer](../../overlay/usr/lib/tidelight/optics.py) and [shader](../../overlay/usr/share/tidelight/glass.frag) | GTK menus, window switcher and Dock. The shader refracts live window tiles over the wallpaper and falls back to a solid surface when unavailable. |
| Appearance | [Schema](../../overlay/usr/share/glib-2.0/schemas/org.tidelight.glass.gschema.xml), [preferences](../../overlay/usr/lib/tidelight/glass_settings.py) and [navigation](../../overlay/usr/lib/tidelight/navigation.py) | Per-user tint, contrast, motion and brightness controls. |
| Theme | [Tidelight theme](../../overlay/usr/share/themes/Tidelight/) and [Xfwm asset generator](../../scripts/generate-xfwm-assets.py) | GTK widget styles and window decorations. |
| Desktop apps and shortcuts | [App entry points](../../overlay/usr/bin/), [desktop entries](../../overlay/usr/share/applications/), and [runtime helpers](../../overlay/usr/lib/tidelight/) | Application launcher, Hub, Software, and browser fallback. |
| Artwork | [Backgrounds](../../overlay/usr/share/backgrounds/tidelight/) and [icons](../../overlay/usr/share/icons/) | Tidelight icons and the two supplied wallpapers. |

## Desktop behavior to preserve

- Tidelight Hub can open once at first sign-in and offers a separate
  preference to open at later sign-ins. Help and preferences remain
  available from the launcher.
- Web opens a configured browser and offers Tidelight Software when a browser
  is unavailable.
- Tidelight Software uses PackageKit for package operations. The system
  package services handle repository authentication and authorization.
- The wallpaper helper seeds a default when an X11 monitor needs one and
  preserves an existing choice.
