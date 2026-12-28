# 2.6 Beta 4 test matrix

Record `Pass`, `Fail`, `Blocked`, or `Not run` for each selected check.
Include the ISO SHA-256, source revision, Linux version, firmware, and
hardware or VM settings. A failed test reached the steps and produced the
wrong outcome. A blocked test could not reach the step. Record the reason
for either result. [Report template](report-template.md)

[The 1.1 release notes](../releases/1.1.md#verification) preserve the earlier
image's test results.

## Image and boot

| ID | Steps | Expected result |
| --- | --- | --- |
| IMG-01 | [Verify SHA-256](../user/try-and-install.md#check-the-image). | The ISO matches the provided digest. |
| IMG-02 | Build from a clean checkout and inspect the resulting ISO. | The builder produces the ISO and sidecar. The layout includes GRUB BIOS and UEFI entries and a Casper live filesystem. |
| BOOT-01 | Boot a fresh UEFI VM with Secure Boot off. Select **Try or install Tidelight OS 2.6 Beta 4 (Hyprland)**. | Tidelight starts to its live desktop. Record the virtual boot medium. |
| BOOT-02 | Repeat with a legacy BIOS VM. | The Tidelight menu and live desktop open. |
| BOOT-03 | Select **Try or install Tidelight OS 2.6 Beta 4 (X11 safe graphics)**. | Startup gives visible progress and the live desktop opens. |
| ID-01 | Check the boot menu, live desktop, installer, sign-in screen, and Hub About page. Read `/etc/os-release` in the live and installed sessions. | Each surface identifies the system as Tidelight OS. Live and installed metadata identify 2.6 Beta 4. |

## Live desktop and everyday controls

| ID | Steps | Expected result |
| --- | --- | --- |
| UI-01 | Open Files and Hub, switch between them, and change workspace. | The wallpaper and dock appear. The top bar switches apps and workspaces. |
| UI-02 | Open **Applications** from the dock, then use **Super+Space**. Search for Files and open it. | Search finds and launches the file manager. Record any host shortcut interception separately. |
| UI-03 | Launch Hub twice. Disconnect networking and open **Help** and **Settings**. | Hub opens a single window and its help is available offline. |
| UI-04 | Try the [documented shortcuts](../user/desktop-guide.md#keyboard-shortcuts). | Each key combination triggers its action when delivered to the guest. Test locking on an installed session with a known password. |
| UI-05 | Create and rename an expendable file and move it to Trash. Restore it. | Files tracks each change and restores the item to its original location. |
| UI-06 | Toggle Light mode in Control Center twice, then repeat with a custom image. | Both default wallpapers follow the selected theme. A custom image stays in place. |
| UI-07 | In the X11 recovery session, run `python3 scripts/test-panel-window.py`. Press Space, L and M. Press Esc to close. | The glass tracks the repaint and move. The wave, clock and status controls switch ink independently by group. |
| UI-08 | On Hyprland, right-click the desktop, open Files and Media and attach a test drive. | The drive row updates. Mounting and opening are opt-in. |
| NET-01 | Connect through the tray network menu and open **Network Connections**. | The network menu shows the available connection and the connection editor opens. |

## Install and first sign-in

Start on a blank virtual disk and use the [install guide](../user/try-and-install.md#install-tidelight).
For an offline test, disconnect the VM's network. Use an expendable second
disk with a recognizable test file to check which disk changes.

| ID | Steps | Expected result |
| --- | --- | --- |
| INST-01 | Launch **Install Tidelight OS**. Review the summary and cancel before confirming changes. | The installer closes or returns to its starting page. Both disposable disks stay intact. |
| INST-02 | Install to the selected disk in UEFI with networking disconnected. Remove the ISO and boot the disk. | Installation completes and the desktop reaches the sign-in screen. The second disk stays intact. |
| INST-03 | Repeat on a blank, separate disk with legacy BIOS firmware. | The installed system boots from its disk and signs in. |
| LOGIN-01 | Sign in with a new local user. Close Hub and sign out and back in. Reopen Hub, enable **Show Tidelight Hub at sign-in**, and repeat. | The Tidelight sign-in screen and session appear. Hub opens once by default and follows the saved preference thereafter. |
| APPS-01 | Open Web and then open Software. Test the installed browser or follow the prompt if a browser is unavailable. | Web opens a browser or offers a path to Software. Software opens from the launcher. |
| UPD-01 | With the VM online, search for a package under **Browse** and select **Check for Updates** in **Updates**. Cancel one authorization prompt if available. | Software reports a result for each operation. Canceling authorization leaves the package state intact. |
| UPD-02 | On a disposable installed system, install an available package and apply available updates. Reboot when appropriate. | The installed package is available, Software reports the outcome, and the updated disk boots and signs in. Record the resulting kernel and any operation you could not exercise. |
| UPD-03 | Disconnect the network and try refreshing package data in Software. | Software reports completion from local data or a clear failure and remains responsive. Reconnect and verify that retrying works. |

## Accessibility and display

| ID | Steps | Expected result |
| --- | --- | --- |
| A11Y-01 | Navigate Applications, Hub, and Software with Tab, Shift+Tab, Enter, Space, and arrow keys. | Focus is visible and follows a clear order. Each focused control is operable by keyboard. |
| A11Y-02 | At 1024×768 or the smallest supported size, open each Hub and Software page. Increase font size or display scaling and repeat. | Text stays readable and essential controls remain reachable. |
| A11Y-03 | Switch theme in **Appearance**. Navigate the Tidelight apps with a screen reader if available. | Content remains readable. Record announced labels, roles, and state. |
| A11Y-04 | Change the display or input language in a disposable session. Check the app launcher, sign-in, and keyboard shortcuts. | Existing text remains legible. Record missing translations, overlaps, or layout-dependent shortcuts. |
| DISP-01 | Connect a second display or resize the display. Change the primary monitor and sign out and back in. | The top bar, dock and apps remain accessible and saved appearance choices persist. |

## Physical hardware

Try live mode first. Record CPU, GPU, wireless hardware, firmware mode,
and boot media. Report each device independently.

| ID | Steps | Expected result |
| --- | --- | --- |
| HW-01 | Boot a PC from the verified USB. Note the firmware mode and tested boot option. | The selected option reaches the live desktop and displays readable output. |
| HW-02 | Try the keyboard, pointer, network, speakers, microphone, webcam, and Bluetooth where present. | Each tested device is visible and works for an everyday task. Record each device's result. |
| HW-03 | Save test work, suspend a disposable or live session, and resume. Try the display, input, and network. | The session and devices return to a usable state. Record any difference on a second suspend. |
