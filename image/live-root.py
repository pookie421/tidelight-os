"""Prepare a build-only Casper override for the live initramfs."""
from pathlib import Path
import sys

MOUNT = 'mount -t "${fstype}" -o ro,noatime "${backdev}" "${croot}${imagename}"'
HELPER = """
tidelight_mount_layer() {
    case " $(cat /proc/cmdline) " in
        *" tidelight.parallel=1 "*)
            if [ "$1" = squashfs ] && [ "$3" = /filesystem.squashfs ]; then
                mount -t squashfs -o ro,noatime,threads=multi "$2" "$3" && return 0
            fi
            ;;
    esac
    mount -t "$1" -o ro,noatime "$2" "$3"
}
"""


def prepare(root):
    source = root / "usr/share/initramfs-tools/scripts/casper"
    override = root / "etc/initramfs-tools/scripts/casper"
    text = source.read_text()
    # Both Casper layer paths use this command. Keep error handling and
    # overlay bookkeeping in the original script. Review any upstream drift.
    if text.count(MOUNT) != 2 or text.count("\nsetup_overlay() {") != 1:
        raise ValueError("Review the changed Casper layer mounts before building")
    text = text.replace(MOUNT, 'tidelight_mount_layer "${fstype}" "${backdev}" "${croot}${imagename}"')
    text = text.replace("\nsetup_overlay() {", HELPER + "\nsetup_overlay() {")
    override.parent.mkdir(parents=True, exist_ok=True)
    with override.open("x") as script:
        script.write(text)
    override.chmod(0o755)


if __name__ == "__main__":
    prepare(Path(sys.argv[1]))
