# Tidelight OS 2.6 Beta 2 · Prism

Tidelight is an x86-64 Linux desktop with an Xfce session, its own GTK
shell and a Calamares installer. Prism adds a live glass menu bar, a
window switcher and a Dock. The wave opens system commands. Select the
sliders on the right to change light mode or transparency.

![Tidelight Hub, top bar and Dock](docs/media/prism/settings-hub.png)

Press **Super+Space** to search, **Super+H** to open Hub, or **Super+I**
to open [Tidelight Settings](docs/user/desktop-guide.md#tidelight-settings).
Search its 21 pages for a device or preference. **Super+P** goes directly
to Displays. [See Settings in both themes](docs/media/README.md#tidelight-settings).
**Software** handles package searches, installation and updates.

The [Tidelight app suite](docs/user/desktop-guide.md#tidelight-apps)
includes Files, Text Editor, Preview, Web, Terminal, Calculator and
Screenshot. Open them from Hub or search by name. They follow the same
Prism theme and accessibility settings as the desktop.

[Desktop guide](docs/user/desktop-guide.md) · [Screenshots](docs/media/README.md#tidelight-apps) · [ISO and QEMU results](docs/testing/prism.md)

The desktop uses Xfce and X11 with a Calamares installer.
[Architecture](docs/development/architecture.md) · [Performance work and measurements](docs/development/performance.md) · [Upstream notices](THIRD_PARTY.md)

## Build from source

Use the x86-64 Linux environment listed in the build guide. The builder downloads packages and
creates a bootable ISO and a SHA-256 sidecar. Install the build dependencies
before running these commands. [Build instructions](docs/development/build.md)

```sh
git clone --branch 2.6-beta-2 https://github.com/pookie421/tidelight-os.git
cd tidelight-os
sudo ./scripts/build-iso.sh
(cd dist && sha256sum -c tidelight-os-2.6-beta2-amd64.iso.sha256)
```

Try the live image in an x86-64 VM. 2.6 Beta 2 uses a fresh installation path.
[Boot and installation guide](docs/user/try-and-install.md) · [Desktop guide](docs/user/desktop-guide.md)

## Release status

Use a VM or a spare machine. The [daily use plan](docs/roadmap/daily-use.md)
lists the hardware, recovery and update tests still needed.

The 2.6 Beta 2 notes describe the changes and verification status. Use the
test matrix to report additional results against a specific ISO digest.
[2.6 Beta 2 notes](docs/releases/2.6-beta2.md) · [Testing guide](docs/testing/README.md)

## Contribute

Run the offline repository checks after editing the source. They use Python 3, Bash and a C++17 compiler.

```sh
./scripts/check.sh
```

Contributions include code, documentation, design, accessibility feedback,
translations, and hardware tests. [Contribution guide](CONTRIBUTING.md) · [First tasks](docs/contributing/first-tasks.md) · [Roadmap](docs/roadmap/README.md)

## More information

[Documentation](docs/README.md) · [Discussions](https://github.com/pookie421/tidelight-os/discussions) · [Support](SUPPORT.md) · [Security reporting](SECURITY.md) · [License](LICENSE)
