# Upstream components and artwork

The [MIT license](LICENSE) applies to the original Tidelight code, documentation,
and artwork in this repository.

Tidelight OS 1.1 is an independent derivative of Xubuntu 26.04.1 LTS. The
builder downloads or accepts the official Xubuntu image, verifies its pinned
SHA-256, and uses it as the source of the Linux kernel, Ubuntu packages,
Xfce, GTK, and the installer. Each upstream component is governed by its own
license. Package copyright notices are available under
`/usr/share/doc/<package>/copyright` in the live or installed system. Use the
Ubuntu archive for sources and package metadata.

[Xubuntu image and checksums](https://cdimage.ubuntu.com/xubuntu/releases/26.04/release/)
· [Ubuntu source packages](https://launchpad.net/ubuntu)
· [Xfce source projects](https://gitlab.xfce.org/xfce)
· [GTK source](https://gitlab.gnome.org/GNOME/gtk)

A locally built image retains Xubuntu installer branding. Before publishing
a modified binary image, a release owner needs to check the applicable
component licenses, source and notice requirements, and trademark permissions.
Ubuntu and Xubuntu are Canonical trademarks.

[Canonical intellectual property policy](https://canonical.com/legal/intellectual-property-policy)

The original Tidelight icon, theme, window decorations, and wallpaper are
described in the [artwork notes](docs/media/README.md).
