# Build the ISO

[Download the current source ZIP](https://github.com/pookie421/tidelight-os/archive/refs/heads/main.zip)
and extract the whole folder. Both launchers build that folder, including
any local edits. They install the tools in Ubuntu, run the project checks,
download the Ubuntu packages and verify the ISO. Allow 20 GB free for the
build and output, plus space for the OS. Keep the computer online.

## Windows

Use an Intel or AMD PC. If you already have **Ubuntu-26.04** running
under WSL 2, skip to step 3.

1. Open PowerShell as Administrator and run `wsl --install -d Ubuntu-26.04`.
   Restart if prompted.
2. Open **Ubuntu-26.04** and create your Linux username and password.
   [Microsoft's WSL setup guide](https://learn.microsoft.com/en-us/windows/wsl/install)
   covers installation issues.
3. Extract the current ZIP to a local folder such as `C:\Tidelight`.
   Double-click **build.bat**. Enter your Linux password when prompted.
   The password stays invisible as you type.
4. After **Build verified** appears, open **dist** beside **build.bat**.

The batch file starts the same Ubuntu builder as the Linux instructions.
It stages files in your Linux home directory so the image keeps Linux
permissions and symbolic links. The finished files are copied back
to Windows. You can repeat step 3 for a new source download.

## Ubuntu and Mac

Use an x86-64 Ubuntu 26.04 machine or VM with sudo access. On an Apple
Silicon Mac, create an emulated x86-64 Ubuntu VM. Download and extract
the source inside Ubuntu. Open a terminal in the folder with `build.sh`
and run one command.

```sh
bash build.sh
```

## Find the result

Open `dist/` in the original folder. Attach
`tidelight-os-2.6-beta3-amd64.iso` to a VM as a virtual DVD. Keep
`tidelight-os-2.6-beta3-amd64.iso.sha256` beside it.
[Try the live desktop](../user/try-and-install.md)

- **Missing launcher** — The original [v2.6-beta2 release](https://github.com/pookie421/tidelight-os/releases/tag/v2.6-beta2)
  predates these launchers. Use the current ZIP above or the manual
  commands below for the tagged source.
- **Ubuntu cannot start** — Run `wsl -l -v` in PowerShell. Confirm
  `Ubuntu-26.04` appears with version 2 and finish its first launch.
- **Output already exists** — Move the previous ISO and its checksum
  together before retrying. The launcher leaves earlier builds in place.
- **Matching a specific build** — Save the source ZIP for that commit.
  On GitHub, browse the commit and use **Code → Download ZIP**.
  Ubuntu packages can change between builds, so use the checksum
  created alongside your own ISO.

## Install build tools

Skip this section when using the launchers. For a manual build, extract
the source on a Linux filesystem and run the following commands from its
root. Git users can clone the current version with
`git clone https://github.com/pookie421/tidelight-os.git`. To reproduce
the earlier source snapshot, run `git switch --detach v2.6-beta2` in that
clone.

On an amd64 Ubuntu 26.04 build host, install the tools from the package manager.

```sh
sudo apt update
sudo apt install debootstrap ubuntu-keyring dpkg util-linux xorriso squashfs-tools \
  grub-pc-bin grub-efi-amd64-bin mtools dosfstools python3 python3-gi gir1.2-gdkpixbuf-2.0 glycin-loaders g++ \
  pkg-config libgtk-3-dev libgtksourceview-4-dev libvte-2.91-dev libwebkit2gtk-4.1-dev libpoppler-glib-dev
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

[build-apps.sh](../../scripts/build-apps.sh) compiles the seven GTK applications
directly into the staged desktop package. The ISO build checks their shared
libraries in the target root, compares WebKitGTK and JavaScriptCore with the
signed resolute-security index and verifies the final executables byte for byte.

The ISO builder compiles [desktop.cpp](../../native/desktop.cpp) on the
amd64 build host, stages it with `image/prepare.py package --native` and
tests loading it inside the image. The resulting desktop package targets
amd64. The live package stays architecture independent. Omitting `--native`
when staging a package manually gives a portable development payload.
The compiler is a host dependency only. Before packing the desktop
package, the ISO builder runs `image/prepare.py wallpapers` with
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

The default output is `dist/tidelight-os-2.6-beta3-amd64.iso` with a `.sha256`
sidecar. Use a separate output path to preserve an earlier candidate.

```sh
sudo ./scripts/build-iso.sh --output dist/tidelight-os-2.6-beta3-test.iso
```

The archive can supply newer package revisions over time. Record the
source revision, build date, and package versions from
`/casper/filesystem.manifest` when you compare builds.

To compare your package versions with the reference image, extract the
manifest from your ISO after building it. A difference can reflect archive
updates. The manifest lists binary package names and versions.

```sh
xorriso -osirrox on -indev dist/tidelight-os-2.6-beta3-amd64.iso \
  -extract /casper/filesystem.manifest dist/local.manifest
diff -u docs/releases/2.6-beta3-reference.manifest dist/local.manifest
```

## Verify and boot

```sh
(cd dist && sha256sum -c tidelight-os-2.6-beta3-amd64.iso.sha256)
```

The builder also runs [check-payload.py](../../scripts/check-payload.py)
on the filesystem extracted from the ISO. It checks the regular files in
both overlays, the native library and the smaller wallpapers against the staged files, including the executable bits.
A mismatch stops publication before checksums are written.

Use your actual filename if you passed `--output`. Boot the exact candidate
in an x86-64 VM. For builder, installer, or first-login changes, install
onto a disposable virtual disk and verify the behavior after booting from
that disk. [Test matrix](../testing/test-matrix.md) · [Debugging](debugging.md)
