"""Exercise the live mount policy without a kernel, mounts or root access."""
from pathlib import Path
import runpy
from subprocess import check_output, run
from tempfile import TemporaryDirectory

project = Path(__file__).resolve().parents[1]
boot = (project / "image/grub.cfg").read_text()
normal, safe = (line for line in boot.splitlines() if "linux /casper/vmlinuz" in line)
assert "tidelight.parallel=1" in normal and "tidelight.parallel" not in safe
module = runpy.run_path(str(project / "image/live-root.py"))
with TemporaryDirectory() as tmp:
    root = Path(tmp)
    source = root / "usr/share/initramfs-tools/scripts/casper"
    source.parent.mkdir(parents=True)
    original = "#!/bin/sh\nsetup_overlay() {\n" + (module["MOUNT"] + " || exit 1\n") * 2 + "}\n"
    source.write_text(original)
    module["prepare"](root)
    assert source.read_text() == original
    generated = root / "etc/initramfs-tools/scripts/casper"
    run(["sh", "-n", generated], check=True)
    assert generated.read_text().count('tidelight_mount_layer "$') == 2
    probe = """
    . "$1"
    cat() { echo "$cmdline"; }
    mount() { echo "$*"; case "$*" in *threads=multi*) return "$fail";; esac; }
    cmdline=$2 fail=$3
    tidelight_mount_layer "$4" /dev/loop0 "$5"
    """

    def mounts(line, fail=0, kind="squashfs", target="/filesystem.squashfs"):
        return check_output(["sh", "-ec", probe, "probe", generated, line, str(fail),
                             kind, target], text=True).splitlines()

    default = "-t squashfs -o ro,noatime /dev/loop0 /filesystem.squashfs"
    parallel = default.replace("noatime", "noatime,threads=multi")
    assert mounts(normal) == [parallel]
    assert mounts(normal, fail=1) == [parallel, default]
    assert mounts(safe) == [default]
    assert mounts(normal, kind="ext2") == [default.replace("-t squashfs", "-t ext2")]
    assert mounts(normal, target="/other") == [default.replace("/filesystem.squashfs", "/other")]
    source.write_text("# changed upstream\n")
    try:
        module["prepare"](root)
    except ValueError:
        pass
    else:
        raise AssertionError("Unexpected Casper layout accepted")
print("Verified normal, safe, fallback and unrelated live mounts.")
