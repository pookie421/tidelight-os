# Tidelight roadmap

The goal is a laptop desktop where you can move between writing, research and calls, unplug a monitor and resume your work without rebuilding your layout.

## Available in 2.6 Beta 4

The [Beta 4 prerelease](../releases/2.6-beta4.md) starts Prism on Hyprland and Wayland by default. Prism manages the desktop menu, Dock, notifications and removable drives. Files uses GIO for transfers and Trash. X11 remains available for recovery.

## June 2027 target

The [Prism desktop and multitasking roadmap](ui-and-multitasking.md) brings the entire desktop and Settings redesign together with three features in one release.

- **Window overview and workspace management** let you find a particular window and move it between workspaces.
- **Smart snapping** previews a layout, lets you resize a pair and offers Undo.
- **Saved workspaces** bring back named layouts and as much of each app's working state as it supports. At sign-in, a resume screen lets you choose which windows to reopen or start fresh.

The [24-week schedule](ui-and-multitasking.md#release-schedule) proposes a January start, an integrated preview in April and a June release decision after [recovery, accessibility and hardware checks](ui-and-multitasking.md#release-checks).

## Desktop independence and reliability

The [desktop independence plan](desktop-independence.md) covers the remaining Xfce preferences, services and recovery work. Keep the fallback available until those replacements have passed installed-system tests.

| Area | What would demonstrate progress |
| --- | --- |
| Installation | Install offline in UEFI mode, reboot without the ISO, sign in and verify that a second disk stayed untouched. |
| Laptop hardware | Publish results for suspend and resume, Wi-Fi, Bluetooth audio, microphones, graphics and external displays on named machines. |
| Updates and recovery | Deliver a signed Tidelight package update, recover from a failed update and preserve user files and preferences. Ubuntu repositories already supply base package updates. |
| Responsiveness | Measure startup, idle memory, battery drain and frame times over repeated runs on the same hardware. |
| Accessibility | Complete common tasks using only a keyboard, then repeat with a screen reader, large text and reduced motion. |

The [milestone checklist](milestones.md) describes the acceptance tests. To help, pick a [test case](../testing/test-matrix.md) and [share a result](https://github.com/pookie421/tidelight-os/issues/new?template=02-compatibility.yml) with the ISO checksum and setup.

## Ideas under consideration

- **Actions in search** would let you pair windows or switch audio output directly from Super+Space.
- **A temporary file collection** would let you gather files from several folders before dropping them into another app.

These are proposals without a release date. The [daily use plan](daily-use.md) explains how to evaluate them. Native ARM64 and signed boot media are [separate investigations](milestones.md#later-investigations).

[Starter tasks](starter-tasks.md) · [Design and compatibility](design-and-compatibility.md) · [Contributing](../../CONTRIBUTING.md)
