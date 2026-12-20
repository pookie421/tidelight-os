# Build the ISO

Run the builder on a root-capable x86-64 Ubuntu 26.04 host or VM with internet
access to the Ubuntu package archive. Allow about 15 GB of working space,
plus space for any VM disks. On Apple Silicon, use an emulated x86-64 Linux
VM to build the ISO.

## Get the tagged source

Use Git to check out the [2.6 Beta 2 prerelease](https://github.com/pookie421/tidelight-os/releases/tag/v2.6-beta2)
or extract its source archive. Run the build commands from the repository root.

```sh
git clone --branch v2.6-beta2 --single-branch https://github.com/pookie421/tidelight-os.git
cd tidelight-os
```

## Install build tools

On an amd64 Ubuntu 26.04 build host, install the tools from the package manager.

```sh
sudo apt update
sudo apt install debootstrap ubuntu-keyring dpkg util-linux xorriso squashfs-tools \
  grub-pc-bin grub-efi-amd64-bin mtools dosfstools python3 python3-gi gir1.2-gdkpixbuf-2.0 g++
```

The builder assembles an amd64 Ubuntu package filesystem, installs the
Tidelight configuration and artwork, and creates the live and installation
media. The [architecture notes](architecture.md) describe this flow.

## Check a source change

The offline checks require Python 3, Bash and a C++17 compiler named
`c++` on Linux or macOS. They build the native library in a temporary
directory, compare it to the Python fallback and exercise Casper's mount
choices with a mock mount command. Run them from the repository root.

```sh
./scripts/check.sh
git diff --check
```

On Linux, use `desktop-file-validate` from `desktop-file-utils` for desktop
entries. Use a Tidelight guest for changes involving GTK, Xfce, PackageKit,
or Calamares.

The ISO builder compiles [desktop.cpp](../../native/desktop.cpp) on the
amd64 build host, stages it with `image/prepare.py package --native` and
tests loading it inside the image. The resulting desktop package targets
amd64. The live package stays architecture independent. Omitting `--native`
when staging a package manually gives a portable development payload.
The compiler is a host dependency only. The amd64 package also uses
GdkPixbuf on the build host to prepare smaller wallpaper copies under
`/usr/share/tidelight/hd`. At login and on theme changes, displays up
to 1920 × 1280 use these copies. Larger displays use the originals.
The portable development package falls back to the originals.

## Regenerate window decorations

The [Xfwm asset generator](../../scripts/generate-xfwm-assets.py) renders
PNG borders, title bars, and buttons. Render to a temporary directory first
to review differences.

```sh
tidelight_assets=$(mktemp -d)
python3 scripts/generate-xfwm-assets.py "$tidelight_assets"
diff -qr -x themerc overlay/usr/share/themes/Tidelight/xfwm4 "$tidelight_assets"
```

When the changes are intentional, regenerate both sets of frames.

```sh
python3 scripts/generate-xfwm-assets.py overlay/usr/share/themes/Tidelight/xfwm4
python3 scripts/generate-xfwm-assets.py --scale 2 overlay/usr/share/themes/Tidelight-HiDPI/xfwm4
```

Review active and inactive windows at each scale. The offline checks
verify both sets against the generator.

## Produce an image

```sh
sudo ./scripts/build-iso.sh
```

The default output is `dist/tidelight-os-2.6-beta2-amd64.iso` with a `.sha256`
sidecar. Use a separate output path to preserve an earlier candidate.

```sh
sudo ./scripts/build-iso.sh --output dist/tidelight-os-2.6-beta2-test.iso
```

The archive can supply newer package revisions over time. Record the
source revision, build date, and package versions from
`/casper/filesystem.manifest` when you compare builds.

To compare your package versions with the reference image, extract the
manifest from your ISO after building it. A difference can reflect archive
updates. The manifest lists binary package names and versions.

```sh
xorriso -osirrox on -indev dist/tidelight-os-2.6-beta2-amd64.iso \
  -extract /casper/filesystem.manifest dist/local.manifest
diff -u docs/releases/2.6-beta2-reference.manifest dist/local.manifest
```

## Verify and boot

```sh
(cd dist && sha256sum -c tidelight-os-2.6-beta2-amd64.iso.sha256)
```

The builder also runs [check-payload.py](../../scripts/check-payload.py)
on the filesystem extracted from the ISO. It checks the regular files in
both overlays and the generated library against the packaged contents and the executable bits.
A mismatch stops publication before checksums are written.

Use your actual filename if you passed `--output`. Boot the exact candidate
in an x86-64 VM. For builder, installer, or first-login changes, install
onto a disposable virtual disk and verify the behavior after booting from
that disk. [Test matrix](../testing/test-matrix.md) · [Debugging](debugging.md)
