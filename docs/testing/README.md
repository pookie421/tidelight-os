# Test Tidelight

A single result helps if it says which image and setup you used, what you
tried, and what you saw. You can test from the live desktop with no install
or contribute an accessibility, localization, or hardware result.

## Pick a test

| Time and equipment | Where to start |
| --- | --- |
| A few minutes and a terminal | [Verify the image checksum](../user/try-and-install.md#check-the-image) and report a mismatch if you find one. |
| Around 15 minutes and a VM | [Boot the live desktop and try the everyday smoke checks](test-matrix.md#live-desktop-and-everyday-controls). Boot may take longer under emulation. |
| A keyboard or an assistive technology setup | [Check keyboard navigation, text, and focus](test-matrix.md#accessibility-and-display). Include the steps that caused any obstacle. |
| A disposable VM disk | [Install to the virtual disk and check first sign-in](test-matrix.md#install-and-first-sign-in). |
| An Intel or AMD PC and spare USB drive | [Try the live USB and check specific devices](test-matrix.md#physical-hardware). |
| A change to the builder or overlay | [Check the build and boot paths](test-matrix.md#image-and-boot). |

Use a new disposable disk for a VM install. A clean VM snapshot can help you
repeat a test. Before recording an installed-system result, detach the ISO
and boot from the target disk.

## Share what happened

Use the [compatibility or bug report template](report-template.md). Record
successful checks too, especially for a machine or setup that someone else
could reproduce. One report per distinct problem lets reviewers reproduce and
track each fix. Use the test ID in a report if you followed the matrix.

[User guides](../user/README.md) · [Project README](../../README.md)

## Desktop regression checks

From a graphical Tidelight session with the updated packages installed,
run `python3 scripts/check-desktop.py -v` from the source checkout.
The checks use the installed apps and GTK themes. Run them on a fresh
profile with the default icon theme. Also inspect the
[kernel and memory settings](../development/decisions.md#005-prioritize-interactive-work)
on both the live and installed systems.

Run `python3 scripts/check-settings.py -v` to open every Settings page,
check search, parse display and network data and test preference changes
in a disposable Xfconf channel. In a VM, use **Super+P** to try a different
resolution. Leave it unconfirmed and verify that it reverts after 15 seconds.

With the [native build dependencies](../development/build.md) installed, run
`python3 scripts/check-tools.py -v` from the checkout in a disposable X11
session. The harness compiles the actual app entry points, drives the GTK
widgets and uses temporary files. It captures the screen, so close sensitive
windows first. Web checks local HTML, CSS Grid, JavaScript modules, fetch and
WebAssembly. Files tests filtering, selection and a recursive clipboard copy
through the GIO engine. See [the two-volume and Trash tests](prism-session.md#files-and-removable-storage).
The editor test includes external changes and a large file.

Before releasing, test a mounted network share, duplicate-name conflicts,
cancellation, drag and drop between windows, archives and Trash restore.
Check a PDF with a password and print to a real printer. Force-close an editor
with an unsaved draft after five seconds and reopen it. Use two displays to
check delayed capture, annotations and WebM playback. Exercise a real HTTPS
site, permission prompts, cookie blocking, private browsing, download
cancellation and a site with an invalid certificate. After refreshing APT
metadata, run `scripts/check-webkit.sh` on the installed system.

Run `python3 scripts/check-glass.py -v` in the same session to exercise
the OpenGL shader and the navigation spring. The test uses Python Cairo
to draw a 12 pt text sample. It checks label contrast across the tint
range for white and black text. It also tests switching thresholds, edge
brightness and optical displacement. For a live check, run
`python3 scripts/test-panel-window.py`. Press **Space** to repaint the
window, **L** for the pale background, **M** to move it and **Esc** to exit.
On QEMU standard VGA, verify that tint changes the panel opacity and
that **Reduce transparency** makes the panels solid. With accelerated
graphics, verify that the window refracts at the rim. Sweep across the
Dock and reverse direction, then hold a button, drag off and release.
Only the artwork should move. Check that the running dot and click
target stay fixed. Switch Hub tabs quickly, open Control Center and
Calendar, then repeat with **Reduce motion** enabled. The selection
should still update and controls should respond without bouncing.

With **Settings → Appearance** visible, switch modes twice in Control
Center. Keep the drawer open while switching. Check its text, the
selected card, sidebar, dropdowns and Dock indicators. Open the wave,
active app, Go, Window and Help menus in both modes. Verify regular
command text, clear hover highlights, visible shortcuts and a gap below
the bar. Confirm that **Esc** clears the active highlight. The
`test_shell_menu_type_and_theme` check exercises both palettes in one
process without changing the user's desktop preferences.

The [Prism report](prism.md) records the image checks and their limits.
