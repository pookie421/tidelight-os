# Tidelight performance work

In an emulated x86-64 guest, the updated Dock showed hover feedback in
**97 ms** at the median. An earlier Files change cut the time to refresh
1,500 entries by **2.27 seconds**. Each comparison measures a specific
interaction. Physical hardware and battery life still need measurements.

## Dock response in QEMU

On an Apple M3, the x86-64 guest used QEMU 11.1.3 TCG and standard
VGA. Mesa reported llvmpipe (LLVM 22.1.2). The CPU was both translating
guest instructions and rendering Prism's refraction and pointer lighting.
With standard VGA and no render node, Prism now skips OpenGL initialization
on QEMU. It also checks the GL renderer for software rasterizers on other
setups. Xfwm blends a tinted surface without window capture, texture uploads
or lens shading. The tradeoff is no live blur, refraction or adaptive ink
on this path.

### Pointer sweep

In separate development guests, a USB tablet received 360 pointer updates
over six seconds across the Dock. A GTK draw handler recorded frame times
and Python's process clock measured panel CPU time across all threads.
Each sample lasted about 6.5 seconds, including a short delay before the
sweep. A single run per configuration gives a diagnostic comparison.
Draw callbacks can precede or outnumber frames that reach the display.

| Panel | CPU seconds | Dock draw callbacks | Median gap | 95th percentile gap |
| --- | ---: | ---: | ---: | ---: |
| Previous live glass | 14.68 | 35 | 186 ms | 233 ms |
| Updated translucent panel and springs | 2.05 | 169 | 18 ms | 119 ms |

### Visible response

Run the [live benchmark](../../scripts/benchmark-live.py) with a USB tablet
to include hover timings. The default benchmark keeps its original devices.
After opening Files, the test moves off the Dock for 700 ms before targeting
each of the nine buttons before Trash. It polls the framebuffer with a
15 ms delay between reads. Timing ends when the average red channel in
the left padding rises by eight levels. This includes the cost of reading
the screen. It measures the first visible highlight, before the spring settles.

```sh
python3 scripts/benchmark-live.py --legacy-colors --dock --rounds 1 \
  dist/tidelight-os-2.6-beta2-motion-amd64.iso \
  dist/tidelight-os-2.6-beta2-performance-amd64.iso
```

Both images booted under BIOS at 1280 × 800 with four virtual CPUs,
3,800 MiB of memory and no network. The [motion image](../testing/prism.md#motion-test-image)
ran first. The median time to a visible highlight fell by **254 ms (72%)**.
One boot per image is insufficient to draw conclusions about startup or
application launch times.

| Image | Hover samples in ms, Files through Settings | Median | Desktop | Files launch |
| --- | --- | ---: | ---: | ---: |
| Performance | 351, 380, 340, 339, 320, 396, 452, 319, 418 | 351 ms | 71.70 s | 5.45 s |
| Motion | 97, 75, 97, 95, 112, 121, 101, 80, 79 | 97 ms | 69.76 s | 4.93 s |

## Files results

| Operation | Original | Updated | Time saved |
| --- | ---: | ---: | ---: |
| Refresh and order 1,500 entries | 3,639.6 ms | 1,366.3 ms | 62.5% |
| Refilter those rows | 171.8 ms | 126.5 ms | 26.4% |

The [Files benchmark](../../scripts/benchmark-files.py) ran in one offline
QEMU 11.1.3 TCG guest on Apple Silicon, with four virtual CPUs, 3,800 MiB
of memory and a 1280 × 800 X11 desktop. The original executable came from
the read-only Settings image. The revised one ran from the live overlay.
Both used the same running kernel and mount options. The timed comparison
ran after image packing finished, updated version first.

Each run created the same names in a temporary directory, warmed the
listing once and took the median of five refreshes. Timing ran through
the final item count and excluded the subsequent check of the sorted rows.
The original refreshes ranged from 3,346.5 to 3,728.3 ms, the updated ones
from 1,321.1 to 1,455.7 ms. Ten filter calls alternated between two queries.
These times exclude GTK's typing delay and final screen presentation.
The results describe this guest and workload. File contents, cold media,
network directories and the time to first paint need separate testing.

The current native fixture verifies selection across a creation and deletion,
then copies a nested folder. It reports three filter times. Run it in a
graphical Tidelight session with a fresh profile and the build dependencies.

```sh
python3 scripts/benchmark-files.py
```

## Beta 3 live checks

The default 1280 × 800 benchmark detects the Hub banner, Dock, Places row,
folder icons and Files canvas using sampled contrast and uniformity. The
Files check waits for folder icons. Keep `--legacy-colors` for previous
desktop layouts or when repeating historical measurements. Avoid comparing
results collected with different detectors.

## Live desktop and first launch

Median time to the desktop fell by **3.04 seconds (3.8%)**. The ranges
overlap and the older image was quicker in the first round. Three boots
per image provide too little evidence to claim a consistent improvement.
The 0.09-second difference in median Files launch time is smaller than
one polling interval. Treat first launch as unchanged.

All times are in seconds. Round one started with Settings, round two with
Performance and round three with Settings.

| Image | Measurement | Round 1 | Round 2 | Round 3 | Median |
| --- | --- | ---: | ---: | ---: | ---: |
| Settings | Desktop | 73.77 | 79.89 | 98.58 | **79.89** |
| Settings | Files launch | 4.76 | 5.07 | 5.39 | **5.07** |
| Performance | Desktop | 76.85 | 73.76 | 81.61 | **76.85** |
| Performance | Files launch | 4.98 | 5.10 | 4.76 | **4.98** |

The [live benchmark](../../scripts/benchmark-live.py) launches one fresh
QEMU 11.1.3 guest at a time on Apple Silicon. Each uses x86-64 TCG, Q35,
four virtual CPUs, 3,800 MiB of RAM, standard VGA, a 1280 × 800 display,
legacy BIOS, no network and no writable system disk. The inputs are the
[Settings](../testing/prism.md#settings-test-image) and
[performance](../testing/prism.md#performance-test-image) test ISOs.

Host wall time starts at QEMU launch and includes the default GRUB timeout.
The benchmark polls the frame buffer every 500 ms for the live Hub install
button and the Applications icon in the Dock. Five seconds later it sends
**Super+E** and polls every 100 ms for the Files window's content area and
selected sidebar row. This second measurement ends at window appearance.
It does not time a folder refresh or wait for every directory entry.

Each round reverses the preceding round's order. The guest starts fresh
each time, while the host's file cache is left alone. These are comparisons
of complete live images under emulation. The images differ in more than
the SquashFS option, so this test cannot isolate the kernel change.

```sh
python3 scripts/benchmark-live.py --legacy-colors --rounds 3 \
  dist/tidelight-os-2.6-beta2-settings-amd64.iso \
  dist/tidelight-os-2.6-beta2-performance-amd64.iso
```

## Kernel and background services

The project packages Ubuntu's `linux-generic`. The changes use runtime
kernel controls and the live boot environment. There is no kernel fork.
The test kernel was `7.0.0-48-generic`. Its full preemption, LZ4 zram,
priority 100 swap, 5% and 12% writeback settings and user slice weights
remain as described in [decision 005](decisions.md#005-prioritize-interactive-work).

- **Live image** — The old root mounted with `threads=single`. Normal
  [GRUB startup](../../image/grub.cfg) passes `tidelight.parallel=1`.
  A [build-only Casper override](../../image/live-root.py) requests
  `threads=multi` for the main read-only SquashFS layer. This lets concurrent
  reads decompress different blocks at once. Extra decompressors consume
  memory on demand. The kernel reported `threads=8` on four virtual CPUs.
  This is a capacity limit, not a throughput multiplier.
  [Linux SquashFS mount options](https://docs.kernel.org/filesystems/squashfs.html)
- **Fallback** — Removing that option for one boot, using safe graphics or
  failing the first mount leaves the ordinary Casper mount path available.
  The builder checks kernel capabilities and stops if the expected Casper
  commands change. It removes the temporary override after creating the
  initramfs. Installed disk filesystems do not use this setting.
- **Scheduled APT work** — The [download](../../overlay/usr/lib/systemd/system/apt-daily.service.d/40-tidelight.conf)
  and [upgrade](../../overlay/usr/lib/systemd/system/apt-daily-upgrade.service.d/40-tidelight.conf)
  services receive CPU and I/O weights of 50 relative to siblings in
  `system.slice`. The existing `user.slice` weight of 150 operates one level
  higher. The changes preserve timers, update policy and manual PackageKit
  actions. Scheduled jobs can take longer when other services are busy.
  I/O weighting depends on the device and scheduler. Confirm both values
  with `systemctl show`. The guest reported 50 for each.
  [systemd resource controls](https://man7.org/linux/man-pages/man5/systemd.resource-control.5.html)

```sh
findmnt -nt squashfs
cat /proc/cmdline
systemctl show apt-daily.service apt-daily-upgrade.service -p Id -p CPUWeight -p IOWeight
```

For a reversible APT comparison, mask each vendor drop-in with a same-named
symlink to `/dev/null` under the corresponding `/etc/systemd/system/<unit>.d/`
directory and reload systemd. Remove only those test symlinks and reload to
restore the image policy. Preserve any existing local overrides.

## Application changes

The timings above describe the earlier Python applications. The native Files fixture now reports individual filter samples and checks recursive copying. Measure fresh images before drawing performance conclusions.

| Area | Work removed | Tradeoff |
| --- | --- | --- |
| [Files](../../native/apps/files.cpp) | Fold each filename once and reorder the model once after the last asynchronous batch. Reuse hidden flags and the folded query during filtering. | Keeps one key per row. Directory enumeration finishes on a worker before rows appear. |
| [Launcher](../../overlay/usr/bin/tidelight-launcher) | Build a reusable search index when the application catalog changes. Match title and metadata in C++, preserving favorites, accents, keyword ranking and Settings routes. Skip GTK sorting when a narrower query preserves order. | The index retains UTF-8 copies of normalized keys. |
| [Prism](../../overlay/usr/lib/tidelight/panel-glass) | Use C++ for wallpaper channel conversion and sparse brightness sampling. Skip captures when a strip's intersecting window stack is unchanged. XDamage still handles repaints. | X11 round trips, compositing and the OpenGL shader remain. |
| [Settings](../../overlay/usr/lib/tidelight/settings_backend.py) | Read typed Xfconf dictionary entries in one pass. Split search terms once per query. | Calls to Xfconf still run on the calling thread. |
| [Preview](../../native/apps/preview.cpp) and [Screenshot](../../native/apps/screenshot.cpp) | Decode images at up to 4096 pixels per side and reuse one capture while selecting an area. | Preview may downsample large pictures. Screenshot holds the capture during a drag. |

### Native code measurements

[The C++17 library](../../native/desktop.cpp) keeps Python and GTK in
charge of application state. [Its wrapper](../../overlay/usr/lib/tidelight/desktop_fast.py)
keeps an equivalent Python path for source development and missing libraries.
The [builder](build.md) checks the amd64 library loads in the image and
compares its installed bytes with the build output.

The following microbenchmarks used Apple Silicon, Apple Clang 21 and
the same inputs with the Python fallback and the native backend.
Times are medians of five batches, averaged per call, including the
Python-to-C++ call. They exclude catalog construction, GTK updates,
X11 capture and GPU work.

| Operation | Python fallback | C++ |
| --- | ---: | ---: |
| Search 1,000 synthetic entries for two words | 207.76 µs | 103.21 µs |
| Swap color channels on a 1,200 × 128 tile | 195.42 µs | 55.06 µs |
| Choose panel ink from a sparse grid | 2.57 µs | 1.40 µs |

```sh
./scripts/check.sh
python3 -B scripts/check-performance.py --benchmark
```

## Next measurements

1. Compare the same ISO with and without `tidelight.parallel=1` across
   repeated cold boots on USB and optical media. Record time to a usable
   desktop, time to launch the first three apps, peak RAM and memory pressure.
2. Install onto a disposable disk, detach the ISO and verify package updates,
   recovery and a kernel update. Test scheduled APT activity with and without
   the drop-ins. Measure application latency and update completion time together.
3. Collect frame times during window movement, typing and 4K area capture on
   integrated and discrete graphics. Track the 95th percentile and memory use.
   Compare Prism transparency on and off. Check mixed-DPI and reduced-motion modes.
4. Profile larger folders, slow mounts, big PDFs and large documents. If GTK row
   creation dominates, test a lazy model. If file I/O dominates, move reads off
   the UI thread with cancellation. Keep the distribution's WebKitGTK, Poppler,
   VTE and GtkSourceView update paths in place.

See the [test image record](../testing/prism.md#performance-test-image)
and [desktop regression checks](../testing/README.md#desktop-regression-checks).
