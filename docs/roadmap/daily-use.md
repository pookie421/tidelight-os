# Tidelight for everyday use

The first goal is a reliable laptop desktop for someone who switches
between writing, research and calls. The test is whether they can stop
mid-task, unplug a monitor, return tomorrow and keep working without
rebuilding their layout or hunting through settings.

## What works today

Beta 3 runs a GTK shell over Xfce. Open two resizable windows and choose
**Window → Pair recent windows**. The active window goes on the left and
the previous one goes on the right. **Restore window layout** returns them
to their old positions in this session. The switcher and Dock follow focus,
and the menu text and symbols adapt to the surface beneath them.

Beta 3 also delivers bounded panel restarts and a solid fallback after
repeated crashes. See the [test report](../releases/2.6-beta3.md#local-image-checks)
for what has been verified. The goals below guide further testing and design.

## 1. Make the desktop safe to depend on

Treat these as release criteria. Fix reliability problems before adding more
background services or visual effects.

| Priority | Work | Evidence needed |
| --- | --- | --- |
| P0 | Verify panel recovery during active work and graphics failures. | Stop the panel during a file copy. The panel returns once, focus stays in Files and the copy continues. Simulate unavailable GL and repeat. |
| P0 | Give Software a single update review showing source, download size and restart needs. Provide a tested recovery path for a broken desktop package. | Verify a signed Tidelight update, a failed download, low disk space, a reboot and a rollback. Preserve user data and settings. |
| P0 | Qualify suspend, Wi-Fi, Bluetooth audio, microphone selection, screen sharing and external displays. | Run a work week on an Intel laptop and an AMD laptop. Publish a device matrix, ten suspend cycles per machine, a dock/undock log and every unresolved failure. |
| P0 | Set a resource budget. Keep static glass idle. | Compare with the same Xfce session and the same kernel on hardware. Publish idle wakeups, resident memory, battery drain, login duration and 95th percentile frame times when dragging windows at 1080p and 4K. |
| P0 | Make core tasks keyboard accessible. | Complete launch, pairing, volume, Wi-Fi, updates and logout with keyboard alone. Repeat with a screen reader, large text, solid panels and reduced motion. |

## 2. Extend one useful idea across the desktop

### Saved workspaces

Turn a good pair into a reusable arrangement. A writer pairs their editor
and browser, chooses **Window → Save workspace**, names it Research, and
gets a single entry in search. Opening it reuses windows where possible,
shows any missing app and offers **Undo**. On a smaller screen the two
windows become a switchable group.

Start with explicitly selected apps and layout proportions. Keep the data
local. Exclude private windows, terminal commands, clipboard data and
document paths by default. Provide a preview and a delete action. Test
unplugging the external display, moving a window and relaunching twice.
No duplicates or unreachable windows should remain.

### Search that acts on the current task

Extend **Super+Space** with a small action registry shared by the menu,
Hub and search. Searching for “pair” should name the two windows before
acting. “Sound” should show the active output and let the user select a
different one without leaving the keyboard. Every action declares its
availability, label, shortcut and undo behavior in one place.

Ship pairing, output selection and opening Downloads first. Avoid indexing
private file contents. Test matching by keyboard, stale targets, an empty
result and an unavailable device.

### A temporary place for files

Let a person collect documents from different folders, switch workspaces
and drop the group into an email or project folder. Show a small count
only while the collection has items. Use references and leave the original
files untouched. Clear the list at logout. Explain a missing file or an
ejected drive before starting a transfer.

Prototype this after workspace recovery and keyboard navigation are solid.
Keep it only if users complete a multi-folder transfer with fewer window
switches and no accidental moves.

## 3. Decide when to recommend it

Ask five people to use the same machine for a normal work week. Record
where they leave Tidelight to finish a task, which controls they cannot
find and every lost session. Prioritize those failures. Publish the
supported hardware, update and recovery instructions and known limitations
with each image. Revisit Wayland and alternate kernels separately with
measured results.
