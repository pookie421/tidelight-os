# Tidelight roadmap

The goal is a laptop desktop where you can move between writing, research and calls, unplug a monitor and resume your work without rebuilding your layout.

## Available in 2.6 Beta 3

The [published prerelease](https://github.com/pookie421/tidelight-os/releases/tag/v2.6-beta3) includes Prism on Xfce, seven native GTK apps, Settings, Hub, Software and the Calamares installer. You can search apps and Settings pages, pair two windows and restore their positions in the same session.

[Beta 3 verification](../releases/2.6-beta3.md#local-image-checks) covers live boot under BIOS and UEFI, a fresh offline BIOS installation and first sign-in in QEMU. The panel also recovered from two forced failures in the build guest.

## Next priorities

| Area | What would demonstrate progress |
| --- | --- |
| Installation | Install offline in UEFI mode, reboot without the ISO, sign in and verify that a second disk stayed untouched. |
| Laptop hardware | Publish results for suspend and resume, Wi-Fi, Bluetooth audio, microphones, graphics and external displays on named machines. |
| Updates and recovery | Deliver a signed Tidelight package update, recover from a failed update and preserve user files and preferences. Ubuntu repositories already supply base package updates. |
| Responsiveness | Measure startup, idle memory, battery drain and frame times over repeated runs on the same hardware. |
| Accessibility | Complete common tasks using only a keyboard, then repeat with a screen reader, large text and reduced motion. |

The [milestone checklist](milestones.md) describes the acceptance tests. To help, pick a [test case](../testing/test-matrix.md) and [share a result](https://github.com/pookie421/tidelight-os/issues/new?template=02-compatibility.yml) with the ISO checksum and setup.

## Ideas under consideration

- **Saved workspaces** would reopen a named group of applications and adapt their layout to the connected displays.
- **Actions in search** would let you pair windows or switch audio output directly from Super+Space.
- **A temporary file collection** would let you gather files from several folders before dropping them into another app.

These are proposals without a release date. The [daily use plan](daily-use.md) explains how to evaluate them. Wayland, native ARM64 and signed boot media are [separate investigations](milestones.md#later-investigations).

[Starter tasks](starter-tasks.md) · [Design and compatibility](design-and-compatibility.md) · [Contributing](../../CONTRIBUTING.md)
