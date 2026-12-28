<p align="center">
  <img src="overlay/usr/share/icons/hicolor/scalable/apps/tidelight-os.svg" width="72" alt="">
</p>
<h1 align="center">Tidelight OS</h1>
<p align="center">A Linux desktop for x86-64 PCs built from Ubuntu 26.04 LTS packages.<br>
Prism runs on Hyprland and Wayland by default, with X11 available for recovery.</p>

<p align="center">
  <strong><a href="https://github.com/pookie421/tidelight-os/archive/refs/tags/v2.6-beta4.zip">Download Beta 4 source ZIP</a></strong> &nbsp;·&nbsp;
  <a href="docs/development/build.md">Build the ISO</a> &nbsp;·&nbsp;
  <a href="https://github.com/pookie421/tidelight-os/releases/tag/v2.6-beta4">GitHub prerelease</a>
</p>

[![Prism on Hyprland in dark mode](docs/roadmap/screenshots/phase4-desktop.png)](docs/media/README.md)

[Installation guide](docs/user/try-and-install.md) · [Desktop guide](docs/user/desktop-guide.md) · [Screenshots](docs/media/README.md) · [Roadmap](docs/roadmap/README.md) · [Documentation](docs/README.md)

## Try the live desktop

**Beta 4 is a source-only prerelease.** Build the ISO locally, then try it in a disposable virtual machine. The live desktop works without a virtual hard disk.

1. Follow the [build guide](docs/development/build.md) for Ubuntu, Windows or macOS. [Verify the image](docs/user/try-and-install.md#check-the-image) using the checksum your build creates.
2. Attach it to an x86-64 VM with 4 GB of RAM, at least two virtual CPUs and Secure Boot off. On [Apple Silicon](docs/user/try-and-install.md#try-it-on-apple-silicon), use x86-64 emulation.
3. Choose **Try or install Tidelight OS 2.6 Beta 4 (Hyprland)**. If the display fails, reboot and choose **X11 safe graphics**. Save files outside the live session before shutting down.

## What changed in Beta 4

- **Prism on Wayland** provides the desktop menu, top bar, Dock and notifications. Windows float by default. Use **Super+T** to tile the active window.
- **Files** handles recursive transfers, conflicts, Trash, restore and properties through GIO. Right-click the desktop and open **Files and Media** to manage removable drives.
- **Dark mode** uses neutral gray surfaces with blue selections. Colloid, Microsoft Fluent and Bibata Modern Ice supply the icons and pointer.

| Desktop menu | Files |
| --- | --- |
| [![Desktop menu on Wayland](docs/roadmap/screenshots/phase4-menu.png)](docs/roadmap/screenshots/phase4-menu.png) | [![Tidelight Files showing the home folder](docs/roadmap/screenshots/phase4-files.png)](docs/roadmap/screenshots/phase4-files.png) |

Press **Super+Space** for Applications, **Super+E** for Files, **Super+H** for Hub and **Super+Comma** for Settings.

## Tested so far

See the [Beta 4 release notes and test results](docs/releases/2.6-beta4.md). The image is unsigned. Installation, upgrades, suspend and physical hardware need further testing. Use a [blank virtual disk](docs/user/try-and-install.md#install-tidelight) for installation tests.

## Where Tidelight is heading

The [24-week Prism roadmap](docs/roadmap/ui-and-multitasking.md) targets **June 2027** for one release combining a redesigned desktop and Settings, a window overview, smart snapping and saved workspaces. A resume screen will let you choose what to reopen after signing in. Apps will restore as much of your work as they support.

Laptop testing, recovery and a signed update path remain priorities. [Removing the remaining Xfce components](docs/roadmap/desktop-independence.md#remaining-phases) depends on testing their replacements on installed systems.

[View the roadmap](docs/roadmap/README.md) · [Report a hardware or VM result](https://github.com/pookie421/tidelight-os/issues/new?template=02-compatibility.yml) · [Report a bug](https://github.com/pookie421/tidelight-os/issues/new?template=01-bug.yml)

## Build from source

On x86-64 Ubuntu 26.04 LTS, allow at least 20 GB of free space in addition to the OS, internet access and sudo privileges. If you already extracted the Beta 4 ZIP, open its folder and run `bash build.sh`. With Git, use these commands to build the tagged release.

```bash
git clone --branch v2.6-beta4 --depth 1 https://github.com/pookie421/tidelight-os.git
cd tidelight-os
bash build.sh
```

The launcher installs dependencies and creates `dist/tidelight-os-2.6-beta4-amd64.iso` and its matching `.iso.sha256` file. Both stay on your computer.

The [build guide](docs/development/build.md) covers Windows with WSL 2, Ubuntu and Mac VMs. Run `./scripts/check.sh` on Linux or macOS for offline source checks.

[Contributing](CONTRIBUTING.md) · [Architecture](docs/development/architecture.md) · [Discussions](https://github.com/pookie421/tidelight-os/discussions) · [Support](SUPPORT.md) · [Security](SECURITY.md) · [License](LICENSE) · [Upstream notices](THIRD_PARTY.md)
