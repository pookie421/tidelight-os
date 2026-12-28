#!/usr/bin/env bash
set -euo pipefail
export LC_ALL=C
umask 022

project_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd -P)
release=$(sed -n 's/^VERSION_ID="\([0-9][0-9.]*\)"$/\1/p' "$project_dir/overlay/usr/lib/os-release")
[[ -n "$release" ]] || { echo "Could not read the Tidelight version." >&2; exit 1; }
build_id=$(sed -n 's/^BUILD_ID="\([a-z0-9]*\)"$/\1/p' "$project_dir/overlay/usr/lib/os-release")
revision=$(sed -n 's/^TIDELIGHT_REVISION="\([0-9]*\)"$/\1/p' "$project_dir/overlay/usr/lib/os-release")
[[ -n "$revision" ]] || { echo "Missing package revision." >&2; exit 1; }
package_version="${release}${build_id:+~$build_id}-$revision"
output="$project_dir/dist/tidelight-os-$release${build_id:+-$build_id}-amd64.iso"
keyring=/usr/share/keyrings/ubuntu-archive-keyring.gpg
suite=resolute
mirror=https://archive.ubuntu.com/ubuntu

usage() {
    cat <<'HELP'
Usage: scripts/build-iso.sh [--output PATH] | --print-name

Build a Tidelight OS live and installation ISO from signed Ubuntu archive
packages. Run as root on an x86-64 Ubuntu 26.04 Linux build host or VM.
The default output is dist/tidelight-os-2.6-beta4-amd64.iso with a SHA-256 sidecar.
HELP
}

fail() {
    printf '%s\n' "$*" >&2
    exit 1
}

original_arguments=("$@")
while (( $# )); do
    case "$1" in
        --print-name)
            printf '%s\n' "${output##*/}"
            exit 0
            ;;
        --output)
            (( $# >= 2 )) && [[ -n "$2" ]] || fail "--output requires a path."
            output=$2
            shift 2
            ;;
        -h|--help)
            usage
            exit 0
            ;;
        *) fail "Unknown option: $1. See --help." ;;
    esac
done

[[ "$(uname -s)/$(uname -m)" = Linux/x86_64 ]] || fail "Use an x86-64 Linux build host or VM."
(( EUID == 0 )) || fail "Run this builder as root inside your Linux build environment."
for command in pkg-config c++ debootstrap dpkg-deb grub-mkrescue grub-script-check mformat mksquashfs \
    unsquashfs mount umount mountpoint unshare xorriso python3; do
    command -v "$command" >/dev/null || fail "Required build tool is missing: $command"
done
python3 -c 'import gi; gi.require_version("GdkPixbuf", "2.0"); from gi.repository import GdkPixbuf' \
    || fail "Install python3-gi and gir1.2-gdkpixbuf-2.0 on the build host."
[[ -r "$keyring" ]] || fail "Install ubuntu-keyring before building."
[[ -f /usr/share/debootstrap/scripts/$suite ]] || fail "This debootstrap does not support $suite."
for target in i386-pc x86_64-efi; do
    [[ -r "/usr/lib/grub/$target/modinfo.sh" ]] || fail "GRUB build support is missing for $target."
done
[[ "$output" = *.iso ]] || fail "The output path needs an .iso extension."
case "$output" in
    /*) ;;
    *) output="$PWD/$output" ;;
esac
[[ ! -e "$output" && ! -L "$output" && ! -e "$output.sha256" && ! -L "$output.sha256" ]] \
    || fail "The output ISO or checksum already exists. Choose a new --output path."

# Package scripts run in a fresh mount namespace so their mounts cannot escape.
if [[ "${TIDELIGHT_PRIVATE_MOUNTS:-}" != "$$" ]]; then
    export TIDELIGHT_PRIVATE_MOUNTS=$$
    exec unshare --mount --propagation private -- "$project_dir/scripts/build-iso.sh" "${original_arguments[@]}"
fi
unset TIDELIGHT_PRIVATE_MOUNTS

mkdir -p -- "$(dirname -- "$output")"
work=$(mktemp -d "$(dirname -- "$output")/.tidelight.XXXXXXXX")
root="$work/root"
tree="$work/media"
prepare="$project_dir/image/prepare.py"

unmount_root() {
    local mount_path
    for mount_path in "$root/sys" "$root/proc" "$root/dev"; do
        if mountpoint -q -- "$mount_path"; then
            umount --recursive -- "$mount_path" || return 1
        fi
    done
}

cleanup() {
    # If any mount remains busy, keep the workspace rather than traverse it.
    if ! unmount_root; then
        printf 'Could not unmount the temporary root. Inspect %s before removing it.\n' "$work" >&2
        return 1
    fi
    if [[ "$work/image.sha256" -ef "$output.sha256" && ! "$work/image.iso" -ef "$output" ]]; then
        rm -f -- "$output.sha256"
    fi
    rm -rf -- "$work"
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

mkdir -p "$tree/.disk" "$tree/boot/grub" "$tree/casper"
printf 'Bootstrapping Ubuntu archive packages for Tidelight OS %s.\n' "$release"
debootstrap --variant=minbase --arch=amd64 --force-check-sig --keyring="$keyring" \
    --include=ca-certificates "$suite" "$root" "$mirror"

mount --rbind /dev "$root/dev"
mount --make-rslave "$root/dev"
mount -t proc -o nosuid,nodev,noexec proc "$root/proc"
mount -t sysfs -o ro,nosuid,nodev,noexec sysfs "$root/sys"

chroot_run() {
    chroot "$root" /usr/bin/env -i HOME=/root PATH=/usr/sbin:/usr/bin:/sbin:/bin \
        LC_ALL=C DEBIAN_FRONTEND=noninteractive "$@"
}

# Keep services idle during assembly; build DNS is replaced before packing.
printf '#!/bin/sh\nexit 101\n' > "$root/usr/sbin/policy-rc.d"
chmod 0755 "$root/usr/sbin/policy-rc.d"
cp -L --remove-destination /etc/resolv.conf "$root/etc/resolv.conf"
cat > "$root/etc/apt/sources.list.d/tidelight.sources" <<SOURCES
Types: deb
URIs: $mirror
Suites: $suite $suite-updates
Components: main restricted universe multiverse
Signed-By: $keyring

Types: deb
URIs: https://security.ubuntu.com/ubuntu
Suites: $suite-security
Components: main restricted universe multiverse
Signed-By: $keyring
SOURCES
rm -f "$root/etc/apt/sources.list" "$root/etc/apt/sources.list.d/ubuntu.sources"
printf 'en_US.UTF-8 UTF-8\n' > "$root/etc/locale.gen"

native="$work/desktop-fast.so"
"$project_dir/scripts/build-native.sh" "$native"
python3 "$prepare" package "$project_dir" "$work/tidelight-desktop" tidelight-desktop "$package_version" --native "$native"
apps="$work/tidelight-desktop/usr/bin"
"$project_dir/scripts/build-apps.sh" "$apps"
python3 "$prepare" wallpapers "$work/tidelight-desktop"
python3 "$prepare" package "$project_dir" "$work/tidelight-live" tidelight-live "$package_version"
python3 "$prepare" package "$project_dir" "$work/tidelight-wayland" tidelight-wayland "$package_version"
for package in tidelight-desktop tidelight-live tidelight-wayland; do
    dpkg-deb --root-owner-group --build "$work/$package" "$root/tmp/$package.deb"
done

chroot_run apt-get -o APT::Update::Error-Mode=any update
# Resolve and install the packages through the normal APT dependency solver.
chroot_run apt-get -y --no-install-recommends install /tmp/tidelight-desktop.deb /tmp/tidelight-live.deb /tmp/tidelight-wayland.deb
chroot_run /bin/sh -s < "$project_dir/scripts/check-webkit.sh"
for app in files editor terminal preview web calculator screenshot; do
    libs=$(chroot_run ldd "/usr/bin/tidelight-$app")
    [[ $libs != *"not found"* ]] || fail "$app has unresolved dependencies: $libs"
done
chroot_run python3 -I -B -c '
import sys
sys.path.insert(0, "/usr/lib/tidelight")
import desktop_fast
if desktop_fast.native is None:
    raise SystemExit("Cannot load the packaged native desktop library")
'
# xfdesktop4-data can unpack before the Tidelight dpkg exclusions take effect.
rm -f "$root"/usr/share/backgrounds/xfce/xfce-*
chroot_run locale-gen en_US.UTF-8
chroot_run update-locale LANG=en_US.UTF-8
chroot_run systemctl enable NetworkManager.service systemd-resolved.service
ln -sfn /usr/lib/systemd/system/lightdm.service "$root/etc/systemd/system/display-manager.service"
chroot_run systemctl set-default graphical.target
printf '/usr/sbin/lightdm\n' > "$root/etc/X11/default-display-manager"
ln -sfn ../usr/lib/os-release "$root/etc/os-release"

# Casper picks the boot configuration from the initramfs. Plymouth's default
# alternative also survives on disk after the live-only package is removed.
chroot_run update-alternatives --install /usr/share/plymouth/themes/default.plymouth \
    default.plymouth /usr/share/plymouth/themes/tidelight/tidelight.plymouth 90
chroot_run update-alternatives --set default.plymouth /usr/share/plymouth/themes/tidelight/tidelight.plymouth
sh "$project_dir/image/brand-live.sh" "$root"
# initramfs-tools gives local scripts precedence. Keep the override out
# of the installed root and leave the packaged Casper source untouched.
python3 "$project_dir/image/live-root.py" "$root"
sh -n "$root/etc/initramfs-tools/scripts/casper"
chroot_run update-initramfs -u -k all
rm -- "$root/etc/initramfs-tools/scripts/casper"
dpkg_audit=$(chroot_run dpkg --audit)
[[ -z "$dpkg_audit" ]] || fail "The image package database is incomplete: $dpkg_audit"
chroot_run apt-get clean
rm -f "$root/tmp/"*.deb "$root/usr/sbin/policy-rc.d" \
    "$root/var/lib/systemd/random-seed" "$root/var/lib/dbus/machine-id"
ln -sfn /etc/machine-id "$root/var/lib/dbus/machine-id"
: > "$root/etc/machine-id"
find "$root/var/log" -type f -exec truncate -s 0 {} +
ln -sfn /run/systemd/resolve/stub-resolv.conf "$root/etc/resolv.conf"

# Freeze the root only after all generated configuration and the live kernel
# agree on the package set.
chroot_run dpkg-query -W -f='${Package} ${Version}\n' > "$tree/casper/filesystem.manifest"
kernels=("$root"/boot/vmlinuz-*)
(( ${#kernels[@]} == 1 )) && [[ -f "${kernels[0]}" ]] \
    || fail "Expected one configured Linux kernel in the new root."
kernel=${kernels[0]##*/}
config="$root/boot/config-${kernel#vmlinuz-}"
for option in PREEMPT_DYNAMIC ZRAM ZRAM_BACKEND_LZ4 SQUASHFS_DECOMP_MULTI SQUASHFS_CHOICE_DECOMP_BY_MOUNT; do
    grep -Eq "^CONFIG_${option}=(y|m)$" "$config" \
        || fail "The selected kernel lacks CONFIG_$option for the desktop profile."
done
chroot_run modinfo -k "${kernel#vmlinuz-}" zram >/dev/null \
    || fail "Missing zram driver for the selected kernel."
cp -- "${kernels[0]}" "$tree/casper/vmlinuz"
initrd="/boot/initrd.img-${kernel#vmlinuz-}"
cp -- "$root$initrd" "$tree/casper/initrd"
initrd_files=$(chroot_run lsinitramfs "$initrd")
grep -Fxq "scripts/casper" <<< "$initrd_files" || fail "The live initramfs is missing Casper."
grep -Fq "lib/modules/${kernel#vmlinuz-}/" <<< "$initrd_files" \
    || fail "The live initramfs does not contain modules for the selected kernel."
unmount_root || fail "Could not unmount the build root."

printf 'Packing the desktop and installer filesystem.\n'
mksquashfs "$root" "$tree/casper/filesystem.squashfs" -noappend -comp zstd \
    -Xcompression-level 12 -no-progress -exit-on-error
du -sx --apparent-size --block-size=1 "$root" | cut -f1 > "$tree/casper/filesystem.size"
rm -rf -- "$root"
install -m 0644 "$project_dir/image/grub.cfg" "$tree/boot/grub/grub.cfg"
printf '%s amd64\n' "$(sed -n 's/^PRETTY_NAME="\(.*\)"$/\1/p' "$project_dir/overlay/usr/lib/os-release")" > "$tree/.disk/info"
grub-script-check "$tree/boot/grub/grub.cfg"
python3 "$prepare" media "$tree"

printf 'Writing the hybrid BIOS and UEFI ISO.\n'
grub-mkrescue -o "$work/image.iso" "$tree" -- -volid TIDELIGHT_OS -padding 0
python3 "$prepare" verify "$work/image.iso" "$tree" "$work/verified"
python3 "$project_dir/scripts/check-payload.py" "$work/verified/casper/filesystem.squashfs" --native "$native" --apps "$apps" \
    --display-wallpapers "$work/tidelight-desktop/usr/share/tidelight/hd"
python3 "$prepare" publish "$work/image.iso" "$output"
printf 'Built %s\nSHA-256: %s.sha256\n' "$output" "$output"
