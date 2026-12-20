# Technical decisions

These records describe the choices behind 2.6 Beta 2. For a new decision,
record the affected components, tradeoffs, and supporting evidence.

## 001. Assemble an archive-based image

The builder creates an amd64 Linux system from Ubuntu 26.04 LTS packages
with debootstrap, then adds Tidelight session, application, art, and
installer files from this repository. This lets Tidelight own the package
selection and desktop defaults while keeping an established package and
security update path. The build needs an x86-64 Linux environment with
root access and access to the package archive. Archive revisions and
build tools can change the output between builds.
[Build instructions](build.md) · [Architecture](architecture.md)

## 002. Use established desktop and installer services

Tidelight runs its desktop session on Xfce and supplies the everyday
launcher, preferences and help, package interface, system identity, and
artwork. Calamares performs installation. GTK, LightDM, the X11 session,
and desktop configuration files give contributors existing interfaces to
work with. Test project defaults with a fresh account and check that
ordinary changes to user preferences persist across sign-ins.
[Source map](architecture.md#where-to-make-a-change)

## 003. Keep authorization with the system services

Tidelight Software sends user-initiated package requests through PackageKit.
The configured archives and the system's package authorization apply to
those requests. A future Tidelight archive would also need a signed
publication and recovery path.
[Roadmap](../roadmap/README.md)

## 004. Qualify the live image and installed system separately

Starting the session from the ISO and installing to disk exercise separate
paths. The release process records the specific ISO, the live boot, the
target disk boot after detaching the ISO, and the first sign-in. 2.6 Beta 2
uses a fresh installation path.
[Release checks](releasing.md) · [Test matrix](../testing/test-matrix.md)

## 005. Prioritize interactive work

The desktop profile keeps Ubuntu's updated linux-generic kernel. Normal live
and installed boots request [full kernel preemption](https://docs.kernel.org/next/scheduler/sched-preemption.html).
This aims to reduce delays when a desktop task wakes up during kernel work.
It can cost throughput in CPU-bound workloads. Safe graphics and recovery
omit the request. An explicit preemption choice in the installed GRUB
configuration takes precedence.

- The [user slice](../../overlay/usr/lib/systemd/system/user.slice.d/40-tidelight.conf)
  has CPU and I/O weights of 150. These are relative shares under contention.
  I/O weighting depends on device and scheduler support.
  [systemd resource controls](https://www.freedesktop.org/software/systemd/man/latest/systemd.resource-control.html)
- [Compressed swap](../../overlay/usr/lib/systemd/zram-generator.conf.d/40-tidelight.conf)
  uses LZ4 with a logical capacity of half of RAM up to 4 GiB and priority
  100. It uses CPU cycles and RAM as pages are stored. The installer's swap
  choice still controls disk space. [zram generator](https://github.com/systemd/zram-generator)
- [Writeback thresholds](../../overlay/usr/lib/sysctl.d/40-tidelight.conf)
  start background flushing at 5% of available memory and involve writers
  at 12%. Earlier flushing can reduce large write bursts and increase
  sustained I/O. [Linux VM controls](https://docs.kernel.org/admin-guide/sysctl/vm.html)

Inspect a normal boot with these commands.

```sh
cat /proc/cmdline
sudo cat /sys/kernel/debug/sched/preempt
zramctl
swapon --show
sysctl vm.dirty_background_ratio vm.dirty_ratio
systemctl show user.slice -p CPUWeight -p IOWeight
```

To compare with upstream settings on an installed test system, remove
`preempt=full` from the GRUB entry for one boot. To disable any other
default, mask its vendor file with a same-named symlink to `/dev/null`
under the matching directory in `/etc` and reboot. Remove the symlink to
restore the default. Compare application launch time, frame stalls and
background throughput on the same device, under both idle and loaded
conditions. VM functionality checks alone cannot establish a speedup.

The [performance report](performance.md) covers parallel live reads,
scheduled package work, application changes and the measurements needed
to qualify those choices.

## 006. Limit live glass to the shell

The shell samples the primary monitor behind its menu, status controls,
switcher and Dock. Xfwm continues to manage and composite windows. The
panel stores cropped tiles in memory. It uses XDamage notifications to
refresh them on window repaints, and rebuilds the stack when windows move
or change state. A cached wallpaper supplies uncovered areas.

A small luminance sample selects black or white ink independently for
each top group. Two switching thresholds keep the ink steady as edges
pass underneath. Reduce transparency and high contrast remove the live
material. Apps retain opaque reading surfaces. This choice also means
other desktop overlays and window types beyond normal, dialog and utility
windows may be missing from the sampled image.

## 007. Keep pairing reversible

Pairing saves the two window objects, their frame geometry and their
maximization state in the shell. The layout uses the primary screen's
scale, reserves space for the bar and Dock, and compensates for GTK
client shadows. Restoring ignores closed windows. No process, URL, file
name or terminal command is saved to disk. A future saved workspace
feature needs its own explicit save, preview and delete controls.
