"""Time default live boots and Super+E in fresh, diskless QEMU guests."""
from argparse import ArgumentParser
import json
from pathlib import Path
from statistics import median
from subprocess import PIPE, Popen
from tempfile import TemporaryDirectory
from time import monotonic, sleep


def command(vm, name, **arguments):
    vm.stdin.write(json.dumps({"execute": name, "arguments": arguments}) + "\n")
    vm.stdin.flush()
    for line in vm.stdout:
        response = json.loads(line)
        if "error" in response:
            raise RuntimeError(response["error"])
        if "return" in response:
            return
    raise RuntimeError("QEMU stopped before the measurement completed")


def legacy_desktop(pixels):
    # The live Hub install button and the purple Applications icon in the Dock.
    return (pixels.count(bytes.fromhex("e8fdff")) > 1500 and
            pixels[-100 * 1280 * 3:].count(bytes.fromhex("aa6aff")) > 40)


def legacy_files(pixels):
    # Files has a larger continuous work surface than Hub and a blue Places row.
    return (pixels.count(bytes.fromhex("262626")) > 235000 and
            pixels.count(bytes.fromhex("165eb7")) > 1000)


def region(frame, left, top, width, height, step=6):
    """Sample RGB triples in a 1280 × 800 QEMU PPM without decoding the full image."""
    offset = len(frame) - 1280 * 800 * 3
    for y in range(top, top + height, step):
        for x in range(left, left + width, step):
            i = offset + (1280 * y + x) * 3
            yield frame[i:i+3]


def colorful(samples):
    return sum(max(rgb) - min(rgb) > 65 for rgb in samples)


def desktop(pixels):
    # Require a visible banner and icons across the Dock. A blank display,
    # splash logo, wallpaper or the Files window alone cannot satisfy both.
    return (colorful(region(pixels, 265, 145, 735, 90)) > 400 and
            colorful(region(pixels, 340, 730, 585, 42)) > 110)


def files(pixels):
    # The selected Places row, folder icons and large flat empty canvas are
    # stable across accent and theme changes. Avoid pinning exact RGB values.
    if colorful(region(pixels, 145, 174, 150, 30)) < 45:
        return False
    canvas = list(region(pixels, 410, 470, 640, 120, 12))
    return (colorful(region(pixels, 316, 160, 45, 280, 4)) > 60 and
            canvas.count(canvas[0]) > len(canvas) * .90)


def wait_for(vm, path, visible, timeout, interval):
    start = monotonic()
    while monotonic() - start < timeout:
        command(vm, "screendump", filename=str(path))
        frame = path.read_bytes()
        if frame.startswith(b"P6\n1280 800\n255\n") and visible(frame):
            return monotonic() - start
        sleep(interval)
    raise TimeoutError(f"Did not see {visible.__name__} in {timeout}s. Check the theme and resolution.")


def hover_times(vm, frame):
    """Time pointer input to a visible highlight in the default 1280 × 800 Dock."""
    def move(x, y):
        command(vm, "input-send-event", events=[
            {"type": "abs", "data": {"axis": axis, "value": round(32767 * pos / extent)}}
            for axis, pos, extent in (("x", x, 1280), ("y", y, 800))
        ])

    def edge_red(x):
        # Sample the button's left padding, clear of the cursor and icon.
        command(vm, "screendump", filename=str(frame))
        header = b"P6\n1280 800\n255\n"
        pixels = frame.read_bytes()
        if not pixels.startswith(header):
            raise ValueError("Dock timing requires the default 1280 × 800 desktop")
        stride = 1280 * 3
        offset = len(header) + 740 * stride + (x - 26) * 3
        return sum(pixels[offset:offset + 22 * stride:stride]) / 22

    samples = []
    # Let the pointer leave the Dock and the glass settle before each trial.
    # The separator before Trash breaks the otherwise uniform button spacing.
    for center in range(361, 842, 60):
        move(center, 680)
        sleep(.7)
        resting = edge_red(center)
        start = monotonic()
        move(center, 751)
        while edge_red(center) < resting + 8:
            if monotonic() - start > 4:
                raise TimeoutError(f"No Dock highlight at x={center}. Check the theme and pointer.")
            sleep(.015)
        samples.append(round((monotonic() - start) * 1000))
    return samples


def measure(iso, frame, dock=False, legacy=False):
    args = ["qemu-system-x86_64", "-machine", "q35", "-accel", "tcg,thread=multi",
            "-cpu", "max", "-smp", "4", "-m", "3800", "-nic", "none", "-vga", "std",
            "-display", "none", "-monitor", "none", "-serial", "none", "-qmp", "stdio",
            "-no-reboot", "-cdrom", str(iso)]
    if dock:
        args.extend(["-device", "qemu-xhci", "-device", "usb-tablet"])
    start = monotonic()
    with Popen(args, stdin=PIPE, stdout=PIPE, text=True) as vm:
        try:
            command(vm, "qmp_capabilities")
            wait_for(vm, frame, legacy_desktop if legacy else desktop, 240, .5)
            boot = monotonic() - start
            print(f"{iso.name}  Hub + Dock {boot:.2f} s", flush=True)
            sleep(5)
            start = monotonic()
            command(vm, "send-key", keys=[{"type": "qcode", "data": key} for key in ("meta_l", "e")])
            wait_for(vm, frame, legacy_files if legacy else files, 45, .1)
            launch = monotonic() - start
            print(f"{iso.name}  Files {launch:.2f} s", flush=True)
            if dock:
                sleep(5)
                samples = hover_times(vm, frame)
                print(f"{iso.name}  Dock highlight {samples} ms, median {median(samples)} ms", flush=True)
            return boot, launch
        finally:
            if vm.poll() is None:
                vm.terminate()


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("images", nargs="+", type=Path)
    parser.add_argument("--rounds", type=int, default=3)
    parser.add_argument("--dock", action="store_true",
                        help="Add a USB tablet and measure visible Dock hover response after Files")
    parser.add_argument("--legacy-colors", action="store_true",
                        help="Use the original exact-color checks for older images and comparisons")
    args = parser.parse_args()
    if args.rounds < 1 or any(not iso.is_file() for iso in args.images):
        parser.error("Provide existing ISOs and at least one round")
    results = {iso: [] for iso in args.images}
    with TemporaryDirectory() as tmp:
        for i in range(args.rounds):
            for iso in (args.images if i % 2 == 0 else reversed(args.images)):
                results[iso].append(measure(iso, Path(tmp) / "frame.ppm", args.dock, args.legacy_colors))
    for iso, runs in results.items():
        boot, launch = map(median, zip(*runs))
        print(f"{iso.name}  medians: Hub + Dock {boot:.2f} s, Files {launch:.2f} s")


if __name__ == "__main__":
    main()
