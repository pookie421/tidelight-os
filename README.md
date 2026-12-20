# Tidelight OS 2.6 Beta 2 · Prism

Tidelight is an x86-64 Linux desktop built from Ubuntu 26.04 LTS packages.
Its Prism shell adds a glass menu bar, window switcher and Dock to an
Xfce session on X11.

[Try the live desktop](docs/user/try-and-install.md) · [Build the ISO](#build-from-source) · [Desktop guide](docs/user/desktop-guide.md) · [Screenshots](docs/media/README.md) · [Release notes](docs/releases/2.6-beta2.md)

![Tidelight Hub with app shortcuts, the Prism menu bar and Dock](docs/media/prism/settings-hub.png)

## Try the beta

The [v2.6-beta2 prerelease](https://github.com/pookie421/tidelight-os/releases/tag/v2.6-beta2)
includes source code, a reference ISO checksum and a package manifest.
[Build the bootable ISO locally](#build-from-source) to try it in a VM or
on a spare computer.

The latest
[performance test image](docs/testing/prism.md#performance-test-image)
reached the live desktop in both BIOS and UEFI virtual machines.
Installation on that image and upgrades from 2.5 remain unverified.

1. [Build the ISO](#build-from-source) or [verify an existing image](docs/user/try-and-install.md#check-the-image).
2. Attach the ISO to an x86-64 VM with two virtual CPUs and 4 GB of RAM.
   On [Apple Silicon](docs/user/try-and-install.md#try-it-on-apple-silicon),
   use x86-64 emulation.
3. Choose **Try or install Tidelight OS 2.6 Beta 2**. The live session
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
Use **Software** to find packages and install updates. Select the sliders
in the menu bar to switch themes or reduce transparency.

## Performance

Files now sorts each folder once and reuses search keys while filtering.
A C++17 library handles launcher matching and panel pixel processing.
The live image also enables parallel SquashFS decompression using Ubuntu's
standard kernel.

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

Use an x86-64 Ubuntu 26.04 host or VM with root access, an internet
connection and about 15 GB of free working space. Install Git and the
[build dependencies](docs/development/build.md#install-build-tools),
including `g++`, then run the following commands.

```sh
git clone --branch v2.6-beta2 --single-branch https://github.com/pookie421/tidelight-os.git
cd tidelight-os
./scripts/check.sh
sudo ./scripts/build-iso.sh
(cd dist && sha256sum -c tidelight-os-2.6-beta2-amd64.iso.sha256)
```

The builder writes the ISO and its SHA-256 checksum to `dist/`.
Use that checksum for your build. The release checksum identifies the
specific image tested in QEMU, and package versions can change between builds.
If an earlier build already exists, choose a [different output path](docs/development/build.md#produce-an-image)
and verify the matching checksum file.

## Contribute

Run `./scripts/check.sh` on Linux or macOS with Bash, Python 3 and a
C++17 compiler available as `c++`. The checks run offline. For desktop
or installer changes, follow the [testing guide](docs/testing/README.md)
and record the ISO checksum with your results.

[Contributing](CONTRIBUTING.md) · [First tasks](docs/contributing/first-tasks.md) · [Architecture](docs/development/architecture.md) · [Roadmap](docs/roadmap/README.md) · [Daily use plan](docs/roadmap/daily-use.md)

[Documentation](docs/README.md) · [Discussions](https://github.com/pookie421/tidelight-os/discussions) · [Support](SUPPORT.md) · [Security reporting](SECURITY.md) · [Upstream notices](THIRD_PARTY.md) · [License](LICENSE)
