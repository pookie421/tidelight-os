# Midnight image test

The local build used the verified 2.5 image as its package base. Its input
SHA-256 was `b6d88fca2969b48152cd77e71e15ba67a997a022b8f96e15621a4c621d723e4b`.
The build replaced both Tidelight packages, added zram support, regenerated
the live initramfs and compressed the filesystem with Zstandard level 3.
The builder reused the original BIOS and EFI boot images and wrote a new
hybrid partition table. The full source builder resolves packages afresh.

## Image

`tidelight-os-2.5-midnight-amd64.iso` contains 1,838,301,184 bytes.
Its SHA-256 is
`004706bd2ba95bca22f329d1a76fff8c48a8b9ac899a50dd2fe61e5d67a34ac1`.
The copy in `dist/` matched this digest and its sidecar. Verification
checked the El Torito entries, hybrid MBR, both GPT headers, the embedded
file checksums, OS identity and package manifest. The 223 regular files
from the desktop and installer overlays matched the extracted filesystem
byte for byte and had the expected executable permissions.

## Installation tests

QEMU 11.1.3 ran on Apple Silicon with x86-64 software emulation, a Q35
machine, standard VGA and a USB tablet. Each test installation had its own new
36 GiB VirtIO disk. The only attached installation medium was the ISO.

### Final image

Both guests used four virtual CPUs and 4096 MiB of memory. The BIOS
guest booted the live desktop at 1920 × 1080. The top-bar search
opened the launcher, and selecting Files opened the home folder.

The UEFI guest booted at 3840 × 2160 with a clean firmware variable
store and blank disk. Hub launched the installer at double scale.
The test used the default English and US keyboard options and a new
local user with password login. The partition plan showed GPT, a
512 MiB FAT32 EFI partition and a 35.50 GiB ext4 root.

The installer reached the finish screen. With the ISO detached, the
installed disk booted to a double-scale sign-in panel at 3840 × 2160.
The new account accepted its password and opened Hub without the
installer button. Preferences and Files both opened at double scale.
[Screenshots from this image](../media/README.md#midnight)

The [installed boot and storage checks](../media/midnight/runtime.png)
showed Linux 7.0.0-48-generic with `preempt=full`, 1.9 GiB of LZ4 zram
and `/dev/vda1` mounted at `/boot/efi`. Calamares, Casper and tidelight-live
were absent. The [system status check](../media/midnight/status.png) showed
CPU and I/O weights of 150 for the user slice, background and foreground
writeback thresholds of 5% and 12% and zero failed system units at the
time of testing. The BIOS test of this final build covered the live
desktop. The full BIOS installation below used an earlier candidate.

### Sign-in investigation

This intermediate build had SHA-256
`450f3306967cf769177fb0e9a20d2513c3b5cba54ab0b8e8219e0d7c1dd55a38`.

Both guests had four virtual CPUs and 4096 MiB of memory. The BIOS
live boot reached Hub at 1920 × 1080. The UEFI guest reached Hub
at 3840 × 2160 and ran the installer at double scale. Automatic
partitioning used a 512 MiB EFI partition and a 35.50 GiB ext4 root.
The installer accepted a new local account and reached the finish
screen. The test used a fresh disk and a fresh firmware variable store.
The disk booted and the new user signed in. The sign-in dialog was
still at single scale. The LightDM log showed that the packaged settings
in `/etc` overrode the wrapper in `/usr/share`. Moving the setting to
a later file in `/etc` and chaining the existing D-Bus wrapper restored
double scale on restarting LightDM. The final image includes that change.

### First 4K installation

This run used the image with SHA-256
`79aac79fc49ee9d3f1dc544bc9a7fbbebfca859bdaea80de8401e99f1f8d6af5`.

Both guests used four virtual CPUs and 4096 MiB of memory. The BIOS
guest booted from the ISO alone at 1920 × 1080. The top bar's search
button opened the launcher. Entering "files" and pressing Return opened
the live user's home folder.

The UEFI guest booted at 3840 × 2160. Hub opened the installer, which
ran at double scale. The automatic plan showed a GPT partition table,
a 512 MiB FAT32 EFI partition and a 35.50 GiB ext4 root partition on
the empty virtual disk. The installer requested confirmation before
writing the changes. The installation completed, booted with the ISO
detached and accepted the new user's password. We verified the EFI
mount, removal of live packages, LZ4 zram, preemption, resource weights
and writeback settings. The desktop and file manager used double scale,
but the sign-in window stayed at single scale. This led to the shared
display check in the LightDM wrapper.

The [screenshots](../media/README.md#midnight) were captured from the
QEMU framebuffer. The top bar measured 40 pixels high at 1080p and 80
pixels at 4K. The Dock's upper highlight began at row 1002 and 2004
respectively, measured from the top of each frame starting at zero.

### Earlier candidate

The two installation paths below used the candidate with SHA-256
`cada77fb7f6a383821434a289954eb18b653e4315de2fbcfdcc83d470bfb811d`.
During a third live boot at 3840 × 2160, GTK used double scale but
the file manager retained small Xfwm borders. The final build adds
a second set of Xfwm decorations for high density and selects them
when setting up an eligible new profile. The installer launcher also
forwards the double-scale setting to Qt on these profiles.

| Firmware | CPUs | RAM | Display | Automatic partition plan |
| --- | ---: | ---: | --- | --- |
| EDK II UEFI | 3 | 3072 MiB | 1280 × 800 | GPT, 512 MiB FAT32 EFI partition and ext4 root |
| Legacy BIOS | 4 | 4096 MiB | 1920 × 1080 | MBR and ext4 root |

Both live sessions reached Hub with the default boot entry. The installer
opened from Hub, accepted a local user and showed the expected disk
changes before requesting confirmation. The virtual disks were blank.
The tests used English, the US keyboard, no disk swap and no automatic
sign-in. Each installation finished. Both disks booted without an attached
ISO and accepted the newly created user's password. Hub opened without
its live-session install button.

Both systems booted Linux 7.0.0-48-generic with `preempt=full` and LZ4
swap on `/dev/zram0`. Its capacity was 1.4 GiB on the UEFI guest and 1.9
GiB on BIOS. The BIOS guest reported CPUWeight and IOWeight of 150 for
`user.slice` and dirty memory thresholds of 5% and 12%. UEFI mounted
`/dev/vda1` at `/boot/efi`. Neither installed system retained Calamares,
Casper or tidelight-live.

## Coverage

- The project checks cover source syntax, package staging, regenerated
  decorations, panel assignments, branding, boot options and display defaults.
- Six GTK checks covered CSS parsing, navigation, icons, keyboard search,
  package results and a local PackageKit query.
- The optical tests exercised the renderer under software OpenGL. The
  lowest sampled contrast for the primary label color was **8.47 to 1**
  across 101 tint settings on white, black, 12 pt text and saturated color
  stripes. This measures the text zone, excluding decorative edges.
- The spring test covers an interrupted movement at two damping settings.
  A separate check verifies both opaque fills and the dimensions of dimmed
  and normal panels.

## Design validation

| Area | Evidence and boundary |
| --- | --- |
| Layers | Only the top bar and Dock receive generated material images. GTK action rows, results and selected tabs have solid fills. |
| Geometry | The Dock uses a 25 px outer radius and 19 px button radius at 6 px inset. The menu bar meets the screen at its upper edge. No system-wide shape audit was performed. |
| Contrast | The render test samples both panels over synthetic backgrounds. It does not cover every third-party control or photographic background. |
| Scrolling | Hub, Software and launcher content scroll below stationary headers. No translucent controls overlap scrolling text. |
| Accessibility | The renderer has solid, higher-contrast and subdued highlight paths. The navigation indicator honors reduced motion. Screen readers and alternate input devices require further testing. |
| Performance | Changes are coalesced for 320 ms. Both panel images share a texture and shader program. No per-frame capture runs at idle. Hardware frame times remain unmeasured. |

## Scope

The desktop uses XFCE's native X11 panel with a wallpaper-backed OpenGL
material. It redraws up to two panel textures on geometry, wallpaper or
preference changes. It uses mipmap filtering, a Kawase upsample, curved
edge displacement and directional lighting. Other windows remain under
Xfwm's compositor. Live refraction of arbitrary windows, HDR compositing,
shape fusion, and 60–120 Hz hardware timing remain unverified or outside
this implementation. Tidelight uses layered SVG icons and native GTK and
Qt controls. Third-party applications can supply their own styles.

The QEMU checks use no network adapter. They do not qualify hardware,
online updates, Secure Boot, mixed-density monitors, encryption, dual boot,
or manual partitioning. The generic kernel has tuned boot and runtime
settings. This test does not measure a performance improvement.
