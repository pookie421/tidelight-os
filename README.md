# Tidelight OS 2.6 Beta 3 · Prism

Tidelight is an x86-64 Linux desktop built from Ubuntu 26.04 LTS packages.
Its Prism shell adds a glass menu bar, window switcher and Dock to an
Xfce session on X11.

[Try the live desktop](docs/user/try-and-install.md) · [Build the ISO](#build-from-source) · [Desktop guide](docs/user/desktop-guide.md) · [Screenshots](docs/media/README.md) · [Release notes](docs/releases/2.6-beta3.md)

![Tidelight Hub with app shortcuts, the Prism menu bar and Dock](docs/media/prism/settings-hub.png)

## Try the beta

**[Download the current source ZIP](https://github.com/pookie421/tidelight-os/archive/refs/heads/main.zip)**
for the updated menus, light and dark themes, spring animations and build
launchers. The [v2.6-beta2 prerelease](https://github.com/pookie421/tidelight-os/releases/tag/v2.6-beta2)
contains an earlier source snapshot, a reference checksum and a package
manifest. There is no ISO attached to that release.

The [Beta 3 test image](docs/releases/2.6-beta3.md#local-image-checks)
reached the live desktop in BIOS and UEFI QEMU guests. A fresh offline
BIOS installation booted and signed in from disk. UEFI installation and
in-place upgrades remain unverified.

1. [Build the ISO](#build-from-source) or [verify an existing image](docs/user/try-and-install.md#check-the-image).
2. Attach the ISO to an x86-64 VM with two virtual CPUs and 4 GB of RAM.
   On [Apple Silicon](docs/user/try-and-install.md#try-it-on-apple-silicon),
   use x86-64 emulation.
3. Choose **Try or install Tidelight OS 2.6 Beta 3**. The live session
   discards changes at shutdown, so save anything you want to keep elsewhere.

To test a fresh installation with Calamares, use a blank virtual disk of
at least 25 GB and follow the [installation guide](docs/user/try-and-install.md#install-tidelight).

## Explore the desktop

| Shortcut | Action |
| --- | --- |
| **Super+Space** | Search apps and Settings pages |
| **Super+H** | Open Hub for app shortcuts and offline help |
| **Super+E** | Browse folders in Files |
| **Super+I** | Open [Tidelight Settings](docs/user/desktop-guide.md#tidelight-settings) |
| **Super+P** | Go directly to Displays |

The [app suite](docs/user/desktop-guide.md#tidelight-apps) includes Files,
Text Editor, Preview, Web, Terminal, Calculator and Screenshot.
The current source builds all seven as [C++17 GTK applications](native/apps).
Use **Software** to find packages and install updates. Select the sliders
in the menu bar to switch themes or reduce transparency.

## Performance

Files loads folders in batches and updates changed entries in place.
The launcher reuses its window for 90 seconds after dismissal. Prism switches
to solid panels when discharging at 20% or less.
A C++17 library handles launcher matching and panel pixel processing.
The live image also enables parallel SquashFS decompression using Ubuntu's
standard kernel.

The following measurements predate the seven-app rewrite.

| Median time in QEMU | Earlier build | Performance build |
| --- | ---: | ---: |
| Refresh a folder with 1,500 entries | 3.64 s | 1.37 s |
| Filter the same entries | 172 ms | 127 ms |
| Boot to a visible Hub and Dock | 79.89 s | 76.85 s |
| Open Files with Super+E | 5.07 s | 4.98 s |

**Folder refresh took 62.5% less time** in the test guest. Boot times
overlapped across three runs per image, and the Files launch difference
was smaller than the measurement interval. See the
[benchmark methods and individual runs](docs/development/performance.md)
for the test setup and limits.

## Build from source

Extract the [current source ZIP](https://github.com/pookie421/tidelight-os/archive/refs/heads/main.zip).
Allow 20 GB free, internet access and a Linux account with sudo privileges.

| Platform | How to build |
| --- | --- |
| Windows on Intel or AMD | [Set up Ubuntu 26.04 in WSL 2 once](docs/development/build.md#windows), then double-click **build.bat** in the extracted folder. |
| Ubuntu 26.04 on x86-64 | Open a terminal in the extracted folder and run `bash build.sh`. |
| Mac | Use an x86-64 Ubuntu 26.04 VM. On Apple Silicon, choose x86-64 emulation. Run `bash build.sh` inside Ubuntu. |

The launcher installs the build tools, downloads Ubuntu packages, checks
the source and verifies the finished image. Open `dist/` for
`tidelight-os-2.6-beta3-amd64.iso` and its `.sha256` file.
[Build guide and troubleshooting](docs/development/build.md)

## Contribute

Run `./scripts/check.sh` on Linux or macOS with Bash, Python 3 and a
C++17 compiler available as `c++`. The checks run offline. For desktop
or installer changes, follow the [testing guide](docs/testing/README.md)
and record the ISO checksum with your results.

[Contributing](CONTRIBUTING.md) · [First tasks](docs/contributing/first-tasks.md) · [Architecture](docs/development/architecture.md) · [Roadmap](docs/roadmap/README.md) · [Daily use plan](docs/roadmap/daily-use.md)

[Documentation](docs/README.md) · [Discussions](https://github.com/pookie421/tidelight-os/discussions) · [Support](SUPPORT.md) · [Security reporting](SECURITY.md) · [Upstream notices](THIRD_PARTY.md) · [License](LICENSE)
