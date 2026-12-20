#!/usr/bin/env bash
# Build from this checkout or extracted archive, including Windows ZIPs.
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
source_dir=$PWD

fail() {
    printf '%s\n' "$*" >&2
    exit 1
}

[[ $(uname -s)/$(uname -m) == Linux/x86_64 ]] ||
    fail "Use an x86-64 Ubuntu 26.04 host or VM. See docs/development/build.md."
source /etc/os-release
[[ $ID == ubuntu && ${VERSION_ID:-} == 26.04 ]] ||
    fail "This builder requires Ubuntu 26.04."
if grep -qi microsoft /proc/sys/kernel/osrelease && ! grep -qi wsl2 /proc/sys/kernel/osrelease; then
    fail "Switch Ubuntu-26.04 to WSL 2 before building."
fi
name=$(bash scripts/build-iso.sh --print-name)
mkdir -p dist
for path in "dist/$name" "dist/$name.sha256"; do
    [[ ! -e $path && ! -L $path ]] || fail "Move $path aside before rebuilding."
done

admin=()
if (( EUID != 0 )); then admin=(sudo); fi
printf 'Installing build tools in Ubuntu. Enter your Linux password if prompted.\n'
"${admin[@]}" apt-get update
"${admin[@]}" apt-get install -y --no-install-recommends ca-certificates debootstrap ubuntu-keyring \
    dpkg util-linux xorriso squashfs-tools grub-pc-bin grub-efi-amd64-bin mtools dosfstools \
    python3 python3-gi gir1.2-gdkpixbuf-2.0 glycin-loaders g++ pkg-config libgtk-3-dev libgtksourceview-4-dev \
    libvte-2.91-dev libwebkit2gtk-4.1-dev libpoppler-glib-dev

# Keep the mount tree, Unix permissions and hard links on a Linux filesystem.
work=$(mktemp -d "$HOME/.tidelight.XXXXXXXX")
trap 'rm -rf -- "$work"' EXIT
python3 scripts/stage-source.py "$work/source"
cd "$work/source"
./scripts/check.sh
mkdir dist
"${admin[@]}" ./scripts/build-iso.sh
(cd dist && sha256sum -c "$name.sha256")
cp -n -- "dist/$name" "dist/$name.sha256" "$source_dir/dist/"
cmp "dist/$name.sha256" "$source_dir/dist/$name.sha256"
cd "$source_dir/dist"
sha256sum -c "$name.sha256"
printf 'Verified %s/%s\n' "$PWD" "$name"
