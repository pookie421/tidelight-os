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

## Apps test image

The separate local build `tidelight-os-2.6-beta2-apps-amd64.iso` has SHA-256
`3586ac10786763397f433785c145302bcffda31afcfaeef07dbad40d067e9f8e`.
It updates the extracted Beta 2 root with the new Tidelight packages and
matching archive bindings. It removes the replaced desktop applications,
reuses the Beta 2 kernel, initramfs and boot images, and uses Zstandard level 3.

Package consistency, BIOS and UEFI metadata, embedded checksums, and the
278 packaged files passed verification. In an offline QEMU BIOS guest,
the default entry reached Hub, **Super+E** opened Files, and **Print**
captured the screen. [Captures](../media/README.md#tidelight-apps)

The development guest passed all seven tool checks and six desktop checks.
Web loaded local HTML. Network browsing, installation, hardware and a UEFI
boot of this separate image remain untested.

## Settings test image

The local build `tidelight-os-2.6-beta2-settings-amd64.iso` has SHA-256
`93e7583a3778d1eaf8212a28c0b81876ffd12866b06d5ccd7ee05732b0b87390`.
It updates both Tidelight packages on the extracted apps image and reuses
its kernel, initramfs and boot images. The package checks, BIOS and UEFI
metadata, embedded checksums and comparison with 286 source files passed.

The offline QEMU development guest passed the three Settings checks,
six desktop checks and seven tool checks. All 21 pages opened. Changing
Do Not Disturb updated Xfconf. A 1024 × 768 display preview timed out
and restored 1280 × 800. [Screenshots in both themes](../media/README.md#tidelight-settings)

Wi-Fi association, physical audio devices, multi-monitor layouts, privileged
account and clock changes and installation remain untested on this image.

A fresh diskless BIOS boot reached [Hub](../media/prism/settings-hub.png).
**Super+I** launched Tidelight Settings and **Super+P** opened Displays
in the same window.

## Performance test image

The local candidate `tidelight-os-2.6-beta2-performance-amd64.iso`
(1,871,769,600 bytes) has SHA-256
`75bf093a20e7b2fc9c2e25793c50ab97631597ec7ebd52f8e3c5f4f4c8caa578`.

An offline amd64 packaging guest updated both Tidelight packages on the
extracted Settings image, retained its generic kernel, regenerated the
live initramfs and packed the filesystem with Zstandard level 3. The
candidate reuses the earlier BIOS and EFI boot images. The library was
cross-compiled with Clang for x86-64 Linux and linked with LLD. The
[normal source build](../development/build.md) compiles on an amd64 Linux
host and resolves fresh packages. That full build remains to be run.

Package audit, native library loading, the generated Casper script comparison,
GRUB syntax, BIOS and EFI metadata, hybrid GPT, embedded checksums, 290
packaged files and the final SHA-256 check passed. QEMU 11.1.3 booted the
ISO from its default entry on both legacy BIOS and UEFI with three virtual
CPUs, 3 GiB of RAM, no network and no writable system disk. Both reached
Hub. Searching for Files and pressing Enter opened the home directory on
BIOS. On UEFI, Terminal showed `threads=6` for the SquashFS root.

On a separate four-CPU development guest, eight app checks, six desktop
checks, three Settings checks and three glass checks passed. A diagnostic
boot with the parallel option omitted used `threads=single`. The development
guests logged live-media unmount warnings at shutdown. The packaging guest
also logged read errors after media ejection during shutdown, after export
and sync. A separate full decompression of the exported SquashFS passed.
Installation, physical hardware, clean shutdown, update performance
and cold boots from physical media remain unqualified. See the
[performance measurements and follow-up plan](../development/performance.md).
