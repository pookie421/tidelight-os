# Prism desktop and multitasking roadmap

**June 2027 target** · **24 weeks** · **One combined UI release**

Find the right windows, arrange them once and choose what to reopen tomorrow.
The next major Prism release brings together a redesigned desktop and Settings,
a window overview, smart snapping and saved workspaces with session recovery.
The default session stays on Hyprland and Wayland.

**An example to build and test.** A writer has two browser windows, an editor
and a terminal open on two screens. They pick the browser window with their
sources, pair it with Editor in a 60/40 split and save the pair as **Research**.
The next morning they sign in on the laptop alone. They select Research on the
resume screen and leave Terminal closed. The same draft and browser tabs
return side by side, with both windows inside the laptop display.

[Schedule](#release-schedule) · [Desktop and Settings](#desktop-and-settings) ·
[Window management](#window-management) · [Session recovery](#session-recovery) ·
[Xfce migration](#xfce-migration) · [Release checks](#release-checks)

## Release schedule

These are proposed checkpoints for 2027. The schedule assumes work begins on
Monday 4 January. The target for the release decision is Friday 18 June.
Review the estimates at the end of January after testing whether Editor and
Web can save and recover work across sign-out. The checkpoints lead to a
single release.

| Weeks | Dates | What becomes usable | Evidence to move on |
| --- | --- | --- | --- |
| 1–4 | 4–29 Jan | Top bar, Dock window picker, overview and moving windows between workspaces. First recovery test with Editor and Web. | Pick the right one of two browser windows by keyboard. Cancel sign-out with an unsaved draft. The draft and previous session both survive. |
| 5–8 | 1–26 Feb | Snap previews, adjustable pairs, Undo, compact Settings and editable shortcuts. | Undo a 60/40 split, unplug the second display and reach every window. Reject a conflicting shortcut and keep the valid one after login. |
| 9–12 | 1–26 Mar | Named workspaces in the launcher and desktop menus. Editor and Web reopen their content and layout. | Open Research twice without duplicates. Change the default browser and verify the original app is still used. Report a missing app. |
| 13–16 | 29 Mar–23 Apr | Combined preview with the resume screen, Files and Terminal recovery, Control Center and notifications. | Select only part of a session. Disconnect a drive, interrupt recovery and retry. Check that private windows stay excluded and no commands replay. |
| 17–20 | 26 Apr–21 May | Refined controls, small-screen layouts and consistent appearance across apps. | Test both themes, keyboard access, screen readers and mixed displays on physical laptops. Record what each app can restore. |
| 21–24 | 24 May–18 Jun | Release candidate, fixes and repeat testing. | Verify fresh installs, upgraded accounts, suspend, recovery and rollback. Publish the results, limitations and release decision. |

## Desktop and Settings

Redesign the entire Prism desktop and Settings. In the built-in apps, focus
on shared controls, narrow layouts and getting back to work after sign-in.
Keep each app's own menus under its control.

| Surface | Planned behavior | What to try |
| --- | --- | --- |
| Top bar and Dock | Show the active app and workspace. Distinguish pinned, running and focused apps. Offer a picker for multiple windows. | Choose a browser window on another workspace. Close the picker with Escape and check that focus returns to the original window. |
| Launcher and desktop menus | Find saved workspaces alongside apps. Offer workspace actions in the Prism right-click menu and keep shortcuts to Files, Terminal, displays and appearance. | Find Research with **Super+Space**. Open it by keyboard and repeat through the desktop menu. |
| Control Center | Adjust volume directly, switch appearance and reach display and quiet mode controls. | Change volume during a call without leaving the current workspace. Unplug the audio device and check that the control updates. |
| Notifications | Group related messages, keep their actions accessible and hide private content while locked. | Turn on quiet mode, receive two messages, then open the intended one from history. |
| Settings | Make workspace, snapping, session recovery and shortcut preferences searchable. Explain conflicts and offer a reset. | Change a shortcut, dismiss a conflict and sign in again. Verify existing customizations survive. |
| Built-in apps | Share toolbar spacing, focus indicators, icon states and compact controls. | Work with Files beside Editor, Web or Terminal. Increase text size and reach every action by keyboard. |

### Split-screen layouts

Half of a 1280-pixel display leaves at most 640 pixels per window before
gaps and borders. [Files](../../native/apps/files.cpp) already switches to
compact navigation below 760 pixels. [Settings](../../overlay/usr/bin/tidelight-settings)
requests 904 pixels and keeps its sidebar visible. Let people collapse that
sidebar, search, change a setting and widen the window again without losing
the page, focus or pending edits.

### Appearance and accessibility

Keep the [Prism design rules](../design/README.md#hyprland-development-build)
and [artwork credits](../../THIRD_PARTY.md#desktop-icons-and-cursors) in sync.
Use Colloid for apps and files, Microsoft Fluent for system controls and
Bibata Modern Ice for the pointer.

- Keep the dark top bar and Dock neutral, from `#323232` to `#242424` with a
  `#494949` edge. Reserve blue for focus, selections and primary actions.
  Preserve the colors of personal wallpapers.
- Compare light and dark captures of the desktop, Settings, overview, snap
  preview and resume screen. Switch themes during a selection and check that
  the selected window and keyboard focus survive.
- Repeat core tasks at 1024 × 768 and 1280 × 800, with large text, reduced
  motion and a screen reader. Check mixed display scales and visible focus
  on both solid and translucent surfaces.

## Window management

In [Beta 4](../releases/2.6-beta4.md), windows float by default and
**Super+T** toggles tiling. The [Wayland shell](../../image/wayland/usr/lib/tidelight/wayland-shell)
already tracks Hyprland events, but the Dock focuses the first matching
window. The [X11 pairing example](screenshots/prism-windows.png) shows the
earlier interaction. The following work targets the default Wayland session.

1. **Find a window.** Share Prism's live window list across the Dock,
   overview and layout picker. Show the workspace and display for each
   window. If the highlighted window closes, refresh the list and move
   focus to the nearest valid choice.
2. **Manage workspaces.** Switch, name and reorder workspaces. Move windows
   using the pointer or keyboard. Preserve the existing
   [window shortcuts](../testing/prism-session.md#controls) and show conflicts
   before applying new bindings.
3. **Arrange a pair.** Show the target area before placing a window. Offer a
   second window for the remaining space and let the user drag the divider.
   Escape cancels a preview. Undo restores the previous arrangement. If an
   output disappears, move both windows onto an available screen. If their
   minimum sizes no longer fit, present them as a switchable group.
4. **Save the workspace.** Choose **Window → Save workspace**, give the
   group a name and find it in the launcher. Preview, rename or delete a
   saved layout without closing its documents. Keep layout proportions and
   a reference from each app that identifies the work to reopen.

Hyprland handles window placement and focus. Prism presents the choices
and requests the changes. Use a live window identifier during the current
login. After sign-in, match the app and its saved reference. A title or
process ID alone cannot reliably identify the right document.

## Session recovery

Aim for **full session restoration wherever the app supports it**. A window
in the right place with the wrong document counts as a partial restore.
Prism owns the layout and launch order. Each app manages its own content
and tells Prism what it can reopen.

### What the resume screen offers

On an installed Hyprland session, show a preview once after authentication
when there is recoverable work. Wait for the user to select workspaces or
individual windows. A first login with no saved state goes straight to the
desktop. Unlock, wake, reconnecting a screen and restarting Prism must
leave the current session alone. Keep live boot and X11 recovery independent.

| Previous session | Example selection | Result of **Open selected** |
| --- | --- | --- |
| Research · Editor | Selected | Reopen the draft on the left and let Editor handle any recovery prompt. |
| Research · Browser | Selected | Reopen the matching window with its ordinary tabs on the right. |
| Terminal | Unselected | Leave it closed. |
| Files · Disconnected drive | Unavailable | Offer to retry when the drive returns. Continue with the other windows. |

**Start fresh** leaves named workspaces and recoverable drafts intact.
Before launching anything, check windows that startup apps already opened.
Ask the user to choose if several matches look equally likely. Report which
items reopened, which were skipped and which need attention. Retry only the
missing items.

### App recovery targets

| App | What to restore | Limits and failure handling |
| --- | --- | --- |
| [Files](../../native/apps/files.cpp) | Folder tabs and the active tab. | Offer to reconnect an unavailable drive. Never replay file operations. |
| [Editor](../../native/apps/editor.cpp) | Documents, active tab, cursor positions and recoverable drafts. | Use Editor's draft recovery. Protect newer versions on disk. |
| [Web](../../native/apps/web.cpp) | Ordinary tabs and the active page in the original browser. | Exclude private browsing and sensitive form data. Respect a browser's own recovery prompts. |
| [Terminal](../../native/apps/terminal.cpp) | Reconnect to a surviving session where supported. Otherwise start a fresh shell in the saved folder. | Never replay commands or claim a stopped process is running. |
| Other apps | Use the app's own recovery support when available. | Explain when only the app or layout can return. Offer a retry for a missing app. |

### Capture, cancellation and privacy

Beta 4 waits for windows to close before it allows sign-out. Capturing the
session at that point would save an empty desktop. Route the session menu,
[Settings](../../image/wayland/usr/lib/tidelight/wayland_settings.py) and
[keyboard shortcut](../../image/wayland/usr/share/tidelight/hyprland.conf)
through the same sign-out flow.

1. Record the open windows and ask each app for recoverable state before
   windows close. Respect save prompts, busy apps and cancelled sign-out.
2. Keep named workspaces, the last completed sign-out and crash recovery
   separate. Replace the last good session only after a successful sign-out.
   If restoration stops halfway, keep that copy and offer a manual retry.
3. Store recovery data locally for each user. Allow clearing recovery history.
   Keep private windows, credentials, clipboard contents and command history
   out of previews and saved state. Never restart a screenshot, recording,
   transfer, installation or update just because its window was open.

## Xfce migration

Continue the [desktop independence plan](desktop-independence.md#remaining-phases)
alongside the UI work. June is the target for the redesign. Removing the last
Xfce packages depends on independent recovery and compatibility results.

| Phase | Work and dependencies | Before moving on |
| --- | --- | --- |
| 5 · Settings and preferences | Inventory remaining Xfconf keys. Import choices once into Tidelight settings where the user has no newer value. Preserve the old profile. | Change the wallpaper, Dock pins and shortcuts. Switch sessions twice and verify the latest choices survive. |
| 6 · Session services | Replace power, accessibility, locking and recovery services one at a time. Give each event one handler. | Test lid close, locking before sleep, rejected and successful authentication, keyboard access and recovery from a failed shell update. |
| 7 · Package removal | Check which packages and fallback sessions still need Xfce or Thunar. Try removal in a disposable image first. | Keep X11 recovery available until a replacement passes fresh installation, upgrade, fallback login and rollback tests. |

## Release checks

[Beta 4 verification](../releases/2.6-beta4.md#verification) covered live VM
boots. Installed upgrades and physical hardware still need validation.
Run these checks on the candidate and record the source commit, image
checksum, hardware, session type and outcome in a [test report](../testing/report-template.md).

- **Recovery.** Open Research twice with two browser windows already running.
  Remove a display and a drive. Cancel sign-out with an edited draft. Interrupt
  restoration and retry. Check for duplicates, missing work and private data.
- **Installation.** Use disposable BIOS and UEFI disks. Reboot without the
  ISO. Test a customized account through upgrade and rollback, then sign in
  through X11 recovery and return to Hyprland.
- **Hardware and performance.** Follow the [laptop tests](daily-use.md#1-make-the-desktop-safe-to-depend-on)
  for sleep, wake, external displays, calls and screen sharing. Compare login
  time, memory, battery drain and frame times with Beta 4 on the same machines.
- **Evidence.** Run the [session tests](../testing/prism-session.md#wayland-preview)
  and [test matrix](../testing/test-matrix.md). Publish captures in both
  themes, the device list, app recovery results and unresolved limitations.
  Use sample documents and remove personal details from all reports.

**Hold the release** for lost work, private data exposure, unintended repeat
actions, unreachable windows or blocked login. Fix the cause and repeat the
affected checks before publishing. Document partial app support explicitly.
