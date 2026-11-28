# Tidelight OS

Tidelight is an Aqua-inspired Linux desktop project for everyday use. Version 1.1 is a source preview based on Xubuntu 26.04.1 LTS, Xfce 4.20, and Linux `7.0.0-30-generic` for x86-64. It includes a launcher dock, an original theme and wallpaper, and a Welcome app with offline help.

![Tidelight OS 1.1 running after first sign-in](docs/media/tidelight-desktop-1.1.png)

## Try it

### Build from source

Build an ISO from the official Xubuntu base on a Linux or macOS host. Install Bash, Python 3.9+, xorriso, and SquashFS tools first. Add curl for automatic downloads and allow about 12 GB for the base and output together.

```sh
git clone https://github.com/pookie421/tidelight-os.git
cd tidelight-os
./scripts/build-iso.sh
(cd dist && shasum -a 256 -c tidelight-os-amd64.iso.sha256)
```

Boot the ISO in an x86-64 VM and choose **Try or Install Tidelight OS**. Apple Silicon uses x86-64 emulation. The user guide covers prerequisites, live boot, installation, and common problems. [User guide](docs/user/README.md)

## Contribute

Documentation, design, accessibility feedback, translations, and hardware tests are welcome alongside code. Start with a small task or share a reproducible report. [Contribution guide](CONTRIBUTING.md) · [First tasks](docs/contributing/first-tasks.md) · [Good first issues](https://github.com/pookie421/tidelight-os/issues?q=is%3Aissue+is%3Aopen+label%3A%22good+first+issue%22)

Run the repository checks from the root directory. They run offline with Bash and Python.

```sh
./scripts/check.sh
```

## Project status

The 1.1 image reached BIOS and UEFI boot menus in QEMU and completed a UEFI offline Minimal installation. Physical hardware and a full Desktop-profile installation still need coverage. [1.1 release notes](docs/releases/1.1.md) · [Testing guide](docs/testing/README.md)

The next milestones are Tidelight's own session and Control Center, followed by installer identity and signed package updates. [Roadmap](docs/roadmap/README.md) · [Architecture](docs/development/architecture.md)

## More information

[Documentation index](docs/README.md) · [Discussions](https://github.com/pookie421/tidelight-os/discussions) · [Support](SUPPORT.md) · [Security reporting](SECURITY.md)

Original Tidelight files use the MIT license. Upstream components in locally built images carry their own terms. [License](LICENSE) · [Upstream notices](THIRD_PARTY.md)
