#!/usr/bin/env bash
set -euo pipefail
export LC_ALL=C

project_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd -P)
base_name=xubuntu-26.04.1-desktop-amd64.iso
base_size=5186390016
base_hash=0cd5160f72ae6b7a26be7a29248b60cbd579b9e6aa8fbd274e95264da0ade43d
base_url="https://cdimage.ubuntu.com/xubuntu/releases/26.04/release/$base_name"
base_iso=""
output="$project_dir/dist/tidelight-os-amd64.iso"
volume_label=TIDELIGHT_OS
overlay="$project_dir/overlay"
prepare="$project_dir/image/prepare.py"

usage() {
    cat <<'EOF'
Usage: scripts/build-iso.sh [--base PATH] [--output PATH]

Build the bootable x86-64 Tidelight OS ISO. The original Xubuntu 26.04.1
desktop ISO is downloaded and cached when --base is omitted. Interrupted
downloads resume when you run the same command again.

The default output is dist/tidelight-os-amd64.iso with a SHA-256 sidecar.
Requirements: Bash, Python 3.9+, xorriso, SquashFS tools, and curl for download.
EOF
}

fail() {
    printf '%s\n' "$*" >&2
    exit 1
}

while (( $# )); do
    case "$1" in
        --base)
            (( $# >= 2 )) && [[ -n "$2" ]] || fail "--base requires a path."
            base_iso=$2
            shift 2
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

for command in python3 xorriso mksquashfs unsquashfs; do
    command -v "$command" >/dev/null || fail "Required build tool is missing: $command"
done
[[ -d "$overlay" ]] && [[ -n "$(find "$overlay" -type f -print -quit)" ]] || fail "The desktop overlay is empty."
[[ "$output" = *.iso ]] || fail "The output path needs an .iso extension."
case "$output" in
    /*) ;;
    *) output="$PWD/$output" ;;
esac
[[ ! -e "$output" && ! -L "$output" && ! -e "$output.sha256" && ! -L "$output.sha256" ]] \
    || fail "The output ISO or checksum already exists. Choose a new --output path."

mkdir -p -- "$(dirname -- "$output")"
work=$(mktemp -d "$(dirname -- "$output")/.tidelight.XXXXXXXX")
cleanup() {
    # Remove our sidecar if publication was interrupted before the ISO link.
    if [[ "$work/image.sha256" -ef "$output.sha256" && ! "$work/image.iso" -ef "$output" ]]; then
        rm -f -- "$output.sha256"
    fi
    rm -rf -- "$work"
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

if [[ -z "$base_iso" ]]; then
    cache=${XDG_CACHE_HOME:-"$HOME/.cache"}/tidelight-os
    base_iso="$cache/$base_name"
    python3 "$prepare" verify-base "$base_iso" "$base_size" "$base_hash" --url "$base_url"
else
    python3 "$prepare" verify-base "$base_iso" "$base_size" "$base_hash"
fi
case "$base_iso" in
    /*) ;;
    *) base_iso="$PWD/$base_iso" ;;
esac

volume_uuid=$(python3 "$prepare" volume-date "$base_iso")
upstream_files=$(python3 "$prepare" upstream-files)
extract=()
while IFS= read -r path; do
    mkdir -p -- "$work/upstream/$(dirname -- "$path")"
    extract+=(-extract "/$path" "$work/upstream/$path")
done <<< "$upstream_files"
xorriso -abort_on FAILURE -indev "$base_iso" -osirrox on "${extract[@]}"

printf 'Packing the desktop overlay.\n'
mksquashfs "$overlay" "$work/desktop.squashfs" \
    -noappend -comp gzip -all-root -no-xattrs -root-mode 0755 -exit-on-error -no-progress \
    -wildcards -e '... .DS_Store'
unsquashfs -stat "$work/desktop.squashfs" >/dev/null
python3 "$prepare" prepare "$work/upstream" "$work/patches" "$overlay" "$work/desktop.squashfs"

map=()
verify=(-extract /casper/vmlinuz "$work/verified/vmlinuz")
patch_files=$(cd "$work/patches" && find . -type f -print | sort)
while IFS= read -r path; do
    path=${path#./}
    map+=(-map "$work/patches/$path" "/$path")
    mkdir -p -- "$work/verified/$(dirname -- "$path")"
    verify+=(-extract "/$path" "$work/verified/$path")
done <<< "$patch_files"

printf 'Writing the hybrid BIOS and UEFI ISO.\n'
xorriso -abort_on FAILURE -compliance no_emul_toc -padding 0 \
    -indev "$base_iso" -outdev "stdio:$work/image.iso" \
    -overwrite on -volume_date uuid "$volume_uuid" "${map[@]}" -boot_image any replay -volid "$volume_label"

boot_report=$(xorriso -abort_on FAILURE -indev "$work/image.iso" \
    -report_el_torito plain -report_system_area plain -osirrox on "${verify[@]}")
[[ "$boot_report" =~ El[[:space:]]Torito[[:space:]]boot[[:space:]]img[^[:alnum:]]+1[[:space:]]+BIOS[[:space:]]+y ]] \
    || fail "The generated ISO is missing a BIOS boot entry."
[[ "$boot_report" =~ El[[:space:]]Torito[[:space:]]boot[[:space:]]img[^[:alnum:]]+2[[:space:]]+UEFI[[:space:]]+y ]] \
    || fail "The generated ISO is missing a UEFI boot entry."
[[ "$boot_report" =~ System[[:space:]]area[[:space:]]summary[^[:alnum:]]+.*grub2-mbr.*GPT ]] \
    || fail "The generated ISO is missing its USB boot structures."
[[ "$boot_report" != *"GPT backup problems"* ]] || fail "The generated ISO has an invalid backup GPT."
python3 "$prepare" verify-disk-geometry "$work/image.iso"
[[ "$(python3 "$prepare" volume-date "$work/image.iso")" = "$volume_uuid" ]] \
    || fail "The generated ISO filesystem ID does not match its boot configuration."
cmp -s "$work/upstream/casper/vmlinuz" "$work/verified/vmlinuz" \
    || fail "The generated ISO does not contain the verified Linux kernel."

while IFS= read -r path; do
    cmp -s "$work/patches/$path" "$work/verified/$path" || fail "The generated ISO has an invalid file: $path"
done <<< "$patch_files"

python3 "$prepare" publish "$work/image.iso" "$output"
printf 'Built %s\nSHA-256: %s\n' "$output" "$output.sha256"
