# Upstream components and artwork

The [MIT license](LICENSE) applies to the original Tidelight code,
documentation, and artwork in this repository.

2.6 Beta 4 is composed from the Ubuntu 26.04 LTS package archive. The image
includes Linux, GNU and Debian-derived system tools, Hyprland, Xfce, GTK, LightDM,
Calamares, and PackageKit. Each upstream component retains its own license.
Package copyright notices are available in the live or installed system at
`/usr/share/doc/<package>/copyright`. Use the Ubuntu archive's source
package metadata to find the corresponding sources for the packages
included in an image.

[Ubuntu source packages](https://launchpad.net/ubuntu) · [Hyprland source](https://github.com/hyprwm/Hyprland) · [Xfce source projects](https://gitlab.xfce.org/xfce) · [GTK source](https://gitlab.gnome.org/GNOME/gtk) · [Calamares source](https://github.com/calamares/calamares) · [PackageKit source](https://github.com/PackageKit/PackageKit)

Ubuntu is a Canonical trademark. Review the applicable license, source,
notice, and trademark terms when distributing a modified binary image.
[Canonical intellectual property policy](https://canonical.com/legal/intellectual-property-policy)

For the project's earlier image and base provenance, see the notices at the
original source revision. [1.1 upstream notices](https://github.com/pookie421/tidelight-os/blob/3d3d4bfed0f35d24f4199ad6b46ae2535fab7770/THIRD_PARTY.md)

The [artwork notes](docs/media/README.md) record the sources for Tidelight's
icons, theme, window decorations, and wallpaper.

The two Prism JPEG wallpapers were supplied for this build. Their inclusion
does not assign a separate reuse license to the images. Confirm permission
before redistributing the artwork independently.

## Desktop icons and cursors

The desktop package ships [artwork notices](overlay/usr/share/doc/tidelight-desktop/artwork),
the [GPL](overlay/usr/share/doc/tidelight-desktop/GPL-3) and the
[Fluent license](overlay/usr/share/doc/tidelight-desktop/Fluent-MIT). These
assets retain their own licenses in the source tree, ISO and design gallery.

* [Colloid](https://github.com/vinceliuice/Colloid-icon-theme/tree/ceac6608ecd0e40025cbc2ebbd32bf0e0f4ebc6a)
  supplies the generic app, device, place and file type SVGs under GPL-3.0.
  The OS logo, panel wave and orb remain Tidelight artwork.
* [Microsoft Fluent System Icons](https://github.com/microsoft/fluentui-system-icons/tree/953b27cf2619d09f10a700ab48f11f423140e1aa)
  supplies MIT-licensed controls, status symbols and window glyphs. The
  [importer](scripts/import-artwork.py) records the desktop name mappings
  and generates alpha masks for both Xfwm scales.
* [Bibata Modern Ice](https://github.com/ful1e5/Bibata_Cursor/releases/tag/v2.0.7)
  is the GPL-3.0 Xcursor theme. The package step checks and expands the
  [upstream archive](image/artwork/Bibata-Modern-Ice.tar.xz) with its Linux
  aliases intact. The matching [source archive](overlay/usr/share/doc/tidelight-desktop/Bibata_Cursor-2.0.7.tar.gz)
  ships with the desktop notices.

Normal builds use the checked-in artwork offline. To refresh the SVGs and
masks, download the pinned [Colloid archive](https://codeload.github.com/vinceliuice/Colloid-icon-theme/tar.gz/ceac6608ecd0e40025cbc2ebbd32bf0e0f4ebc6a)
and [Fluent SVG package](https://registry.npmjs.org/@fluentui/svg-icons/-/svg-icons-1.1.348.tgz).
Use a development environment with Pillow and resvg-py 0.6.0. Run
`python3 scripts/import-artwork.py colloid.tar.gz fluent.tgz` with those
archives, then [regenerate both Xfwm scales](docs/development/build.md#regenerate-window-decorations).
