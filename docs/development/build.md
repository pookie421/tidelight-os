# Build the Tidelight OS 2.6 Beta 4 ISO

**Beta 4 ships as source.** The build creates a bootable x86-64 live and
installation image with Hyprland and an X11 recovery option. GitHub supplies
the code, artwork and packaging files. The builder fetches Ubuntu packages
and compiles the native apps on your machine. No previous Tidelight ISO is required.

[Source ZIP](https://github.com/pookie421/tidelight-os/archive/refs/tags/v2.6-beta4.zip) · [Source tarball](https://github.com/pookie421/tidelight-os/archive/refs/tags/v2.6-beta4.tar.gz) · [Browse the tag](https://github.com/pookie421/tidelight-os/tree/v2.6-beta4) · [Release and test notes](../releases/2.6-beta4.md)

| Starting point | Path to follow |
| --- | --- |
| Ubuntu 26.04 LTS on an Intel or AMD PC | [Quick build](#quick-build-on-ubuntu) |
| Windows on an Intel or AMD PC | [WSL 2 and build.bat](#windows) |
| Apple Silicon or Intel Mac | [Create an Ubuntu VM](#ubuntu-and-mac) |
| Another Linux release or a restricted container | Use a full Ubuntu 26.04 amd64 VM, then the [quick build](#quick-build-on-ubuntu) |
| Existing development checkout | [Manual tools](#install-build-tools) and [custom output](#produce-an-image) |

## Plan the build

- **Build system** — [Ubuntu 26.04 LTS](https://releases.ubuntu.com/26.04/), codename
  `resolute`, on `x86_64`. Choose the **AMD64** installer for either Intel or
  AMD processors. Ubuntu Server works for building. A graphical Ubuntu
  Desktop guest is convenient for first-time users.
- **Space** — Allow at least 20 GB free *in addition to Ubuntu*. For a new
  VM, a practical starting point is a 50 GB virtual disk, four virtual CPUs
  and 8 GB RAM. These are suggested allocations. If the source is on a
  shared drive, the build also needs space in the Linux home directory
  and room for the final ISO on the shared drive.
- **Access** — Use a regular user with sudo and an internet connection.
  The launcher installs packages and creates a temporary Linux filesystem.
  The image builder needs private mounts, a chroot and access to device
  files. A disposable VM keeps these operations separate from your main OS.
- **Inputs** — Start with the tag `v2.6-beta4`. The default branch can change.
  The launchers include local edits in the selected folder. Start from a
  fresh extraction when comparing with the tagged version.

## Quick build on Ubuntu

**Choose one source method.** If you already extracted the ZIP, open a
terminal in the folder containing `build.sh`, `image/`, `overlay/` and
`scripts/`. Keep the hidden `.github/` directory. Skip the Git commands.

For a new Git checkout, run the following in Ubuntu.

```bash
sudo apt-get update
sudo apt-get install -y git ca-certificates
git clone --depth 1 --branch v2.6-beta4 https://github.com/pookie421/tidelight-os.git
cd tidelight-os
git describe --tags --exact-match
```

Git should print `v2.6-beta4`. A detached HEAD is expected when cloning a tag.
To use a source tarball instead, extract it with `tar -xzf tidelight-os-2.6-beta4.tar.gz`
and enter the extracted directory.

### Check the host and source

Run these checks in Ubuntu from the project root, including when using a VM or WSL.

```bash
uname -m
dpkg --print-architecture
grep -E '^(ID|VERSION_ID|VERSION_CODENAME)=' /etc/os-release
df -h "$HOME" .
bash scripts/build-iso.sh --print-name
```

Look for `x86_64`, `amd64`, `ubuntu`, `26.04` and `resolute`. The last
command reads the project version without starting a build. It should print
`tidelight-os-2.6-beta4-amd64.iso`. If it names another beta, check the
folder you opened before continuing.

### Run the launcher

```bash
bash build.sh
```

Enter your Ubuntu password at the sudo prompt. The terminal does not echo
password characters. Run the launcher as your normal user. It requests
elevated access for the parts that need it. Leave the terminal open until
it prints `Verified` followed by the full output path.

To capture a log, use this **instead of** the previous command in Bash.
The log stays outside the project, and `pipefail` preserves a build failure
when output is also written by `tee`.

```bash
set -o pipefail
bash build.sh 2>&1 | tee "$HOME/tidelight-beta4-build.log"
```

Continue with [Find the result](#find-the-result).

## Windows

The [Windows launcher](../../build.bat) targets a WSL 2 distribution named
`Ubuntu-26.04`. Check the available names in PowerShell first.

```powershell
wsl --list --online
wsl --list --verbose
```

1. If `Ubuntu-26.04` is available and you have not installed it, run
   `wsl --install -d Ubuntu-26.04` in an administrator PowerShell window.
   Restart if Windows asks. Open Ubuntu and finish creating a Linux user.
2. Confirm `wsl --list --verbose` shows version `2` for that distribution.
   If the name is missing from the online list, follow [Ubuntu's WSL 2
   installation guide](https://documentation.ubuntu.com/wsl/latest/howto/install-ubuntu-wsl2/)
   using the [26.04 AMD64 WSL image](https://releases.ubuntu.com/26.04/).
   If the resulting distribution has a different name, open its Linux
   terminal and use the [Ubuntu steps](#quick-build-on-ubuntu) in your home directory.
3. Download and extract the entire [Beta 4 ZIP](https://github.com/pookie421/tidelight-os/archive/refs/tags/v2.6-beta4.zip)
   to a local folder. Double-click `build.bat`. It invokes `build.sh` inside
   WSL and stages a private copy under the Linux home directory. The staging
   step restores the executable bits and the installer icon link.
4. After **Build verified**, open `dist` beside `build.bat`. Keep the ISO
   and checksum together. Use [PowerShell to verify both files](../user/try-and-install.md#check-the-image).

For WSL configuration and version checks, see [Microsoft's WSL commands](https://learn.microsoft.com/en-us/windows/wsl/basic-commands).
If the environment denies mount namespaces, use a full Ubuntu VM.

## Ubuntu and Mac

Use an existing x86-64 Ubuntu 26.04 installation or create one in a VM.
On a Mac the build commands run **inside Ubuntu**. The ISO you build can
then be tested in a separate, empty VM.

1. Download the [Ubuntu 26.04 LTS AMD64 installer](https://releases.ubuntu.com/26.04/).
   Follow [Ubuntu's verification guide](https://ubuntu.com/tutorials/how-to-verify-ubuntu)
   for the installer download.
2. In [UTM](https://docs.getutm.app/settings-qemu/system/) on Apple Silicon,
   choose **Emulate**, select Linux and set the architecture to **x86_64**.
   An Intel Mac can virtualize x86-64. The Tidelight launcher checks the
   guest architecture, so an ARM64 Ubuntu guest will stop at the first check.
3. Attach the Ubuntu installer, create a new virtual disk and install Ubuntu
   onto that disk. Eject the Ubuntu installer and reboot into Ubuntu.
4. Download the source or clone the tag inside the guest. Use a folder below
   your Linux home directory. Follow [Quick build on Ubuntu](#quick-build-on-ubuntu).
5. If testing from macOS, copy the two output files to the Mac. Check the
   checksum again after copying. Follow [the Apple Silicon boot example](../user/try-and-install.md#try-it-on-apple-silicon).
   Expect CPU emulation to take longer than native execution.

## Find the result

The launcher copies these files into the original project folder.

```text
dist/
├── tidelight-os-2.6-beta4-amd64.iso
└── tidelight-os-2.6-beta4-amd64.iso.sha256
```

On Ubuntu, run this from the project root.

```bash
(cd dist && sha256sum -c tidelight-os-2.6-beta4-amd64.iso.sha256)
```

The expected result is `tidelight-os-2.6-beta4-amd64.iso: OK`. When moving the
files to another computer, [verify them there](../user/try-and-install.md#check-the-image)
as well. Use the checksum generated by **your own build**. The reference
manifest and checksum in the repository describe one local test. Ubuntu
updates, package selection and build timestamps can change the bytes.

The ISO is the bootable file. The ZIP, source tarball and checksum serve
different purposes. Keep generated images in `dist/`, which Git ignores.
[Boot the live system](#verify-and-boot) or continue below to inspect the build.

## What the builder does

| Stage | Inputs and checks |
| --- | --- |
| Prepare | [build.sh](../../build.sh) checks the OS, CPU and output names, installs tools, stages files under `$HOME` and runs [source checks](../../scripts/check.sh). |
| Bootstrap | [build-iso.sh](../../scripts/build-iso.sh) uses a private mount namespace, debootstrap and the Ubuntu archive keyring. The target root uses the Resolute release, updates and security archives. |
| Assemble | [prepare.py](../../image/prepare.py) stages the [desktop](../../image/desktop.packages), [Wayland session](../../image/wayland.packages) and [live installer](../../image/live.packages) packages. Beta 4 uses `2.6~beta4-1` for all three. |
| Validate | The builder checks shared libraries, WebKitGTK and JavaScriptCore package versions, kernel options and Casper in the initramfs. |
| Package | SquashFS compresses the root, GRUB builds BIOS and UEFI boot entries, and xorriso inspects the media. The builder reads the files back and checks the installed payload before writing the output and checksum. |

The default session expects [Ubuntu's Hyprland package](https://packages.ubuntu.com/resolute/hyprland)
at least 0.53.3 and below 0.54. The repository includes the artwork and
[license notices](../../THIRD_PARTY.md#desktop-icons-and-cursors). The build
requires no separate icon downloads. See the [architecture map](architecture.md)
for the desktop and installer layout.

## Install build tools

**Manual route for developers.** The quick build installs these tools for you.
Use a Git checkout on a Linux filesystem for this route, so permissions and
symbolic links are intact. On amd64 Ubuntu 26.04 run the following from the
project root.

```bash
sudo apt-get update
sudo apt-get install -y --no-install-recommends \
  ca-certificates debootstrap ubuntu-keyring dpkg util-linux xorriso squashfs-tools \
  grub-pc-bin grub-efi-amd64-bin mtools dosfstools python3 python3-gi \
  gir1.2-gdkpixbuf-2.0 glycin-loaders g++ pkg-config libgtk-3-dev \
  libgtksourceview-4-dev libvte-2.91-dev libwebkit2gtk-4.1-dev libpoppler-glib-dev
```

For package source configuration, see [Ubuntu package management](https://documentation.ubuntu.com/server/how-to/software/package-management/).
Run the checks below, then [produce an image](#produce-an-image).
The decoration generator is optional.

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

Skip this section for a normal ISO build. It is only for artwork changes.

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

The manual builder needs elevated privileges and skips the launcher's
dependency installation, source staging and offline tests. Run this from a
clean checkout after completing the manual steps above.

```bash
sudo ./scripts/build-iso.sh
```

The builder refuses to overwrite either output file. To keep an existing
build, choose a different filename **instead**. Ensure the destination
is on a Linux filesystem with space for the temporary build tree.

```bash
sudo ./scripts/build-iso.sh --output dist/tidelight-os-2.6-beta4-test.iso
```

## Verify and boot

The following examples use the default filename. Substitute your actual
filename if you used `--output`. Verify the [checksum](#find-the-result)
first. From a graphical Ubuntu desktop, install QEMU if needed and start
a diskless guest with networking disabled.

```bash
sudo apt-get install -y qemu-system-x86 qemu-system-gui
qemu-system-x86_64 -machine q35 -accel tcg,thread=multi -cpu max \
  -smp 4 -m 4096 -vga std -nic none -boot d \
  -device qemu-xhci -device usb-tablet \
  -cdrom dist/tidelight-os-2.6-beta4-amd64.iso
```

If the build guest has no graphical display, copy both files to the host
and attach the ISO to an x86-64 VM there. Keep Secure Boot off for this
unsigned image. See the [QEMU command reference](https://www.qemu.org/docs/master/system/invocation.html)
and [VM setup guide](../user/try-and-install.md#in-a-virtual-machine).

1. Choose **Try or install Tidelight OS 2.6 Beta 4 (Hyprland)**. Expect the
   Prism top bar and Dock. Press **Super+E** for Files and **Super+H** for Hub.
2. In the live guest, open Terminal with **Ctrl+Alt+T** and check the
   running system. Expect `BUILD_ID="beta4"`, session type `wayland` and
   `2.6~beta4-1` for each Tidelight package.

   ```bash
   grep -E '^(PRETTY_NAME|BUILD_ID)=' /etc/os-release
   printf '%s\n' "$XDG_SESSION_TYPE"
   dpkg-query -W tidelight-desktop tidelight-live tidelight-wayland hyprland
   ```

3. Restart the VM from the ISO and choose **X11 safe graphics**. Expect
   `x11` for the session type. If testing UEFI, choose UEFI firmware in
   your VM settings and repeat the default boot. A successful BIOS boot
   alone does not verify UEFI.
4. For installer testing, attach a separate blank virtual disk. Follow
   the [installation guide](../user/try-and-install.md#install-tidelight),
   detach the ISO after shutdown and boot the installed disk. Installation
   can erase the selected disk. Keep personal drives out of the test VM.

## Inspect and compare builds

Run the following on the build host. The inspection reads the ISO without
mounting it. Look for both BIOS and UEFI boot entries. The last command
prints any changes from the [reference package list](../releases/2.6-beta4-reference.manifest).
A `diff` exit status of 1 means the lists differ.

```bash
iso=dist/tidelight-os-2.6-beta4-amd64.iso
xorriso -indev "$iso" -report_el_torito plain -report_system_area plain
inspect=$(mktemp -d)
xorriso -osirrox on -indev "$iso" \
  -extract /casper/filesystem.manifest "$inspect/local.manifest"
grep -E '^(tidelight-|hyprland |linux-image-)' "$inspect/local.manifest"
diff -u docs/releases/2.6-beta4-reference.manifest "$inspect/local.manifest"
```

For a useful build record, save the Git tag and commit (`git rev-parse HEAD`
in a clone), host OS, build date, ISO size, checksum, manifest and VM
firmware. The [payload verifier](../../scripts/check-payload.py) compares
the staged apps, library, three overlays, display wallpapers and cursor
files against the packaged filesystem.

## Troubleshooting

| Symptom | Next step |
| --- | --- |
| Wrong host or architecture | Run the [host checks](#check-the-host-and-source). The launcher expects Ubuntu 26.04 on x86-64, including inside a VM. |
| ZIP extraction lost executable bits or links | Extract the entire archive and use `bash build.sh`. The launcher restores Linux metadata. Use a fresh Git clone for the manual route. |
| WSL starts the wrong Ubuntu | Run `wsl --list --verbose`. Open the correct version 2 distribution and run the Ubuntu commands in its Linux home directory. |
| Output already exists | Keep both previous files together in another folder or [use a new output name](#produce-an-image). |
| Out of space | Check `df -h "$HOME" .` and `df -i "$HOME" .`. The launcher stages in the Linux home directory. A manual build uses the output filesystem. |
| Unknown Resolute suite or unavailable package | Confirm the Ubuntu release, run `sudo apt-get update` and check `apt-cache policy debootstrap hyprland`. Check that Ubuntu Universe is enabled. |
| Archive signature, WebKit or download check fails | Check the guest clock, DNS, network and the first APT error. Keep signature and version checks enabled. Compare the reported candidate with the security archive before retrying. |
| `unshare` or `mount` reports permission denied | Use the supported Ubuntu host or a full VM with sudo. For a busy mount, inspect the path printed by the builder with `findmnt` before cleanup. |
| Checksum mismatch | Run the check in the directory containing the matching pair. Recopy both from the successful build. If the original output also fails, rebuild to a fresh path before booting. |
| Blank screen after GRUB | Choose **X11 safe graphics** and record the firmware, graphics adapter and any startup message. See [boot troubleshooting](../user/troubleshooting.md). |

If you need help, include the first failing command and relevant log lines
in a [build issue](https://github.com/pookie421/tidelight-os/issues/new?template=01-bug.yml).
Remove credentials and private paths before sharing. See the
[debugging guide](debugging.md), [test matrix](../testing/test-matrix.md)
and [report template](../testing/report-template.md).
