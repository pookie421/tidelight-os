<p align="center">
  <img src="overlay/usr/share/icons/hicolor/scalable/apps/tidelight-os.svg" width="72" alt="">
</p>
<h1 align="center">Tidelight OS</h1>
<p align="center">A Linux desktop for x86-64 PCs built from Ubuntu 26.04 LTS packages.<br>
Prism brings app menus, window pairing and a Dock to Xfce on X11.</p>

<p align="center">
  <strong><a href="https://github.com/pookie421/tidelight-os/releases/download/v2.6-beta3/tidelight-os-2.6-beta3-amd64.iso">Download 2.6 Beta 3 ISO · 1.75 GiB</a></strong> &nbsp;·&nbsp;
  <a href="https://github.com/pookie421/tidelight-os/releases/download/v2.6-beta3/tidelight-os-2.6-beta3-amd64.iso.sha256">SHA-256</a> &nbsp;·&nbsp;
  <a href="https://github.com/pookie421/tidelight-os/releases/tag/v2.6-beta3">Release notes</a>
</p>

[![Tidelight OS 2.6 Beta 3 after sign-in, with Hub, the Prism menu bar and Dock](docs/media/beta3/installed.png)](docs/media/README.md)

[Installation guide](docs/user/try-and-install.md) · [Desktop guide](docs/user/desktop-guide.md) · [Screenshots](docs/media/README.md) · [Roadmap](docs/roadmap/README.md) · [Documentation](docs/README.md)

## Try the live desktop

**Beta 3 is a prerelease.** Start in a virtual machine. You can explore the desktop without installing anything on the virtual disk.

1. Download the ISO and checksum above. [Verify the image](docs/user/try-and-install.md#check-the-image) on Linux, macOS or Windows.
2. Attach the ISO to an x86-64 VM with 4 GB of RAM, at least two virtual CPUs and Secure Boot off. On [Apple Silicon](docs/user/try-and-install.md#try-it-on-apple-silicon), use x86-64 emulation.
3. Choose **Try or install Tidelight OS 2.6 Beta 3**. Save anything you want to keep outside the live session before shutting down.

For a fresh installation, [use a blank virtual disk](docs/user/try-and-install.md#install-tidelight). The tested setup used a 32 GiB disk and legacy BIOS.

## A first look at Prism

Press **Super+Space** to find an app or jump straight to a Settings page. Open **Files** with **Super+E**, then open a PDF in **Preview**. Choose **Window → Pair recent windows** to put the two windows side by side. **Restore window layout** puts them back.

| Search apps and settings | Browse files |
| --- | --- |
| [![Launcher results over Files](docs/media/beta3/launcher.png)](docs/media/beta3/launcher.png) | [![Files showing the home folder](docs/media/beta3/files.png)](docs/media/beta3/files.png) |

The [seven native GTK apps](native/apps) are Files, Text Editor, Preview, Web, Terminal, Calculator and Screenshot. Press **Super+H** for Hub and offline help, or **Super+I** for Settings.

## What changed in Beta 3

- **Files** updates changed entries in place, so a new file in a busy folder no longer forces a full reload.
- **The launcher** shows the first 12 results immediately and keeps its window ready for 90 seconds after you close it.
- **Editor and Preview** load documents in the background. Preview caches PDF pages and thumbnails.
- **Prism** restarts after a crash and falls back to solid panels after repeated failures. It also uses solid panels on battery at 20% charge or less.
- **Bluetooth audio** uses BlueZ and PipeWire. Pair devices with [`bluetoothctl`](docs/user/desktop-guide.md#connect-and-update).

## Tested so far

| Check | Beta 3 result |
| --- | --- |
| Live boot in QEMU | BIOS, BIOS safe graphics and UEFI passed |
| Offline installation in QEMU | BIOS installation, boot without the ISO and first sign-in passed |
| Application and desktop checks | All seven app tests, eight desktop checks and three Settings checks passed |

UEFI installation, dual boot and upgrades remain untested. Bluetooth pairing, GPU effects and suspend still need hardware testing. The ISO is unsigned. See the [test results and performance measurements](docs/releases/2.6-beta3.md#local-image-checks).

## Where Tidelight is heading

The next priority is making Tidelight dependable on a laptop. That means testing UEFI installation and recovery, checking suspend and external displays, and building a signed update path for Tidelight packages. [Saved workspaces and actions in search](docs/roadmap/daily-use.md#saved-workspaces) are longer-term proposals.

[View the roadmap](docs/roadmap/README.md) · [Report a hardware or VM result](https://github.com/pookie421/tidelight-os/issues/new?template=02-compatibility.yml) · [Report a bug](https://github.com/pookie421/tidelight-os/issues/new?template=01-bug.yml)

## Build from source

On x86-64 Ubuntu 26.04, allow 20 GB of free space, internet access and sudo privileges. From the repository root, run `bash build.sh`. The verified ISO and checksum appear in `dist/`.

The [build guide](docs/development/build.md) covers Windows with WSL 2, Ubuntu and Mac VMs. Run `./scripts/check.sh` on Linux or macOS for offline source checks.

[Contributing](CONTRIBUTING.md) · [Architecture](docs/development/architecture.md) · [Discussions](https://github.com/pookie421/tidelight-os/discussions) · [Support](SUPPORT.md) · [Security](SECURITY.md) · [License](LICENSE) · [Upstream notices](THIRD_PARTY.md)
