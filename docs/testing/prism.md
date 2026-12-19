# Tidelight OS 2.6 Beta 2 verification

The test image is `tidelight-os-2.6-beta2-amd64.iso` (1,836,752,896 bytes).
The local artifact and its checksum file agree.

```text
5612dfee2a96f8d92d05f70cfba4d4789f4ea3947c2ff159588fd6fe45baf329
```

## Provenance

For this local build the packaging guest updated an extracted Midnight 2.5
filesystem with both Tidelight packages at version `2.6~beta2`. It regenerated
the initramfs and package manifest, compressed the root with Zstandard
level 3 and reused the existing 2.5 BIOS and EFI boot images. The source
builder resolves a fresh archive package set and uses compression level 12.
It can produce a different digest.

The media check verified the BIOS and UEFI boot records, hybrid GPT,
embedded checksums, release identity and package versions. A separate
comparison checked 253 regular files from both overlays against the extracted
SquashFS, including their executable bits. The only files under
`/usr/share/backgrounds` were the two original JPEGs.

## Live media

QEMU 11.1.3 on Apple Silicon emulated an x86-64 Q35 machine with four
virtual CPUs, 4096 MiB of RAM, standard VGA, a USB tablet and no network.
Both guests used the default boot entry.

- Legacy BIOS at 1920 × 1080 reached Hub. Control Center switched from the
  dark to the light theme and changed the wallpaper. Files opened with
  Super+E. Pairing Files with Hub and restoring the layout both worked.
  A top-bar search for Files followed by Enter opened the home folder.
- UEFI at 3840 × 2160 reached the double-scale desktop. Hub started Calamares.
  The only writable disk was a new 36 GiB VirtIO image. The test used
  US English, password sign-in, and automatic partitioning. The plan
  showed GPT with a 512 MiB FAT32 EFI system partition and 35.50 GiB ext4 root.

## Development guest checks

A separate 1600 × 900 guest ran the staged GTK and shell code. Six desktop
checks and three renderer and motion checks passed during development.
The contrast sweep covered 101 tint settings, light and dark fields, text
and saturated stripes. The lowest sampled ratios were 6.18 to 1 with
light ink and 7.81 to 1 with dark ink. These samples cover the shader
test inputs. They do not constitute a full accessibility audit.

With illumination off, a red band inside a black test image produced a red
channel of 199 at the lens rim, 0 at its center and 0 at the opposite rim.
A separate GTK window verified that moving and repainting a real window
changed the live glass and the ink of each top group. Setting a custom
image path and running the wallpaper helper preserved the path.

[Captures](../media/README.md#prism) · [Run the desktop checks](README.md#desktop-regression-checks)

## Boundaries

The shell targets the primary X11 display. Its lens samples mapped normal,
dialog and utility windows. Other overlay types and nonstandard wallpaper
fitting modes may differ. Solid mode and increased contrast turn off the
lens. The window pair remembers one arrangement in memory. Apps may impose
their own size limits.

The tests do not establish battery life, input latency, hardware acceleration,
external display behavior, Secure Boot, online updates, Wi-Fi or suspend
reliability. This run does not cover BIOS installation, manual partitioning,
encryption or upgrades. The generic kernel uses runtime tuning. No custom
kernel build or measured performance improvement is claimed.
