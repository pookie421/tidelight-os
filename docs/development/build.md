# Build the ISO

Run these commands from a local copy of the Tidelight repository. The build runs as a regular user on Linux or macOS and always produces an x86-64 image, regardless of the build host's processor.

## Install build tools

| Requirement | Used for |
| --- | --- |
| Bash | Runs `scripts/build-iso.sh`. Invoke the file directly or through Bash. |
| Python 3.9 or newer | Runs the image preparation and verification steps. |
| xorriso | Reads and writes the ISO and replays the hybrid boot layout. |
| mksquashfs and unsquashfs | Build and inspect the desktop layer. |
| curl | Downloads the base ISO when you let the builder fetch it. |
| At least 12 GB free | Holds the input, output, and temporary files. Allow additional space for old builds and virtual disks. |

On Ubuntu or Debian, install the tools with the distribution's package manager:

```sh
sudo apt update
sudo apt install bash python3 xorriso squashfs-tools curl
```

On macOS with Homebrew, install xorriso and SquashFS tools. Check the version of Python picked up by the shell. [xorriso formula](https://formulae.brew.sh/formula/xorriso) · [SquashFS formula](https://formulae.brew.sh/formula/squashfs)

```sh
brew install xorriso squashfs
python3 --version
```

If the active Python is older than 3.9, install a newer Python, for example with `brew install python`, and verify the version again. macOS can build the image with its Bash and standard command-line tools. To run the resulting image on Apple Silicon, select an emulator configured for an x86-64 guest. The GTK application itself runs inside Linux.

## Check a source change

Run `./scripts/check.sh` for the repository's fast checks. They require no ISO download. When investigating a failure, you can run the syntax checks individually on either build host:

```sh
bash -n scripts/build-iso.sh
sh -n overlay/usr/lib/tidelight/open-software
sh -n overlay/usr/lib/tidelight/seed-wallpaper
python3 - <<'PY'
import ast
from pathlib import Path
from xml.etree import ElementTree

for name in (
    "image/prepare.py",
    "overlay/usr/lib/tidelight/open-browser",
    "overlay/usr/local/bin/tidelight-welcome",
):
    ast.parse(Path(name).read_bytes(), filename=name)
for xml in Path("overlay/etc/skel/.config/xfce4").rglob("*.xml"):
    ElementTree.parse(xml)
PY
git diff --check
```

On Linux, `desktop-file-validate` from the `desktop-file-utils` package can check modified desktop entries. The shell builder, Welcome app, and all three runtime helpers need executable permissions. Keep the current shebang when editing an existing executable. Run the changed behavior in a Tidelight guest to test it.

## Regenerate window decorations

[The Xfwm asset generator](../../scripts/generate-xfwm-assets.py) renders the PNG borders, title bars, and buttons from their source shapes and colors. Render to a temporary directory first to review differences:

```sh
tidelight_assets=$(mktemp -d)
python3 scripts/generate-xfwm-assets.py "$tidelight_assets"
diff -qr -x themerc overlay/usr/share/themes/Tidelight/xfwm4 "$tidelight_assets"
```

When the changes are intentional, generate into `overlay/usr/share/themes/Tidelight/xfwm4` and review the resulting PNG changes alongside the generator. The separate `themerc` file controls the theme's Xfwm options. Review active and inactive windows in a Tidelight session.

## Produce an image

```sh
./scripts/build-iso.sh
```

The default output is `dist/tidelight-os-amd64.iso` with a `.sha256` file alongside it. The builder uses the pinned `xubuntu-26.04.1-desktop-amd64.iso`. Its byte count and SHA-256 are defined in [build-iso.sh](../../scripts/build-iso.sh). The pin matches the published Xubuntu checksum. [Upstream images](https://cdimage.ubuntu.com/xubuntu/releases/26.04/release/) · [Upstream checksums](https://cdimage.ubuntu.com/xubuntu/releases/26.04/release/SHA256SUMS)

Let the build fetch the pinned image or supply an existing copy. A local copy allows the build to run offline and still goes through the same verification. Use another output name for each candidate if you want to keep prior builds.

```sh
./scripts/build-iso.sh \
  --base /path/to/xubuntu-26.04.1-desktop-amd64.iso \
  --output dist/tidelight-review.iso
```

The download cache is `${XDG_CACHE_HOME:-$HOME/.cache}/tidelight-os`. An interrupted download leaves an `.iso.part` file, and rerunning the same command resumes it. The output path must end in `.iso`, and both that path and its `.sha256` sidecar must be unused. Choose a destination on a filesystem that supports hard links and files over 5 GB.

## Verify and boot

```sh
cd dist
shasum -a 256 -c tidelight-os-amd64.iso.sha256
```

On Linux, `sha256sum -c tidelight-os-amd64.iso.sha256` provides the same check. Substitute your own filename if you used `--output`. Start with a live VM boot. When touching image layering, installer paths, or first-login defaults, install a fresh copy in a disposable virtual disk and check the behavior after reboot. See [debugging](debugging.md) for ways to locate a failed step.

## Update the pinned base

A new point release can change the GRUB menu structure, installer source catalog, or package manifests. Update the filename, byte count, and SHA-256 together. Verify the new digest against upstream's signed checksum list and review changes to every upstream file named by `python3 image/prepare.py upstream-files`. Run the [release checks](releasing.md) before publishing an image with the new pin.
