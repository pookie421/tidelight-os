# Test matrix

Use `Pass`, `Fail`, `Blocked`, or `Not run` for each check you select. A
failed test reached the steps and produced the wrong outcome. A blocked
test could not be attempted, for example because the VM never booted. Give
the reason for either result. Include the ISO SHA-256, live or installed
mode, profile, Linux version, and hardware or VM settings. The matrix is
meant to be split across volunteers and machines.

## What the project has checked for 1.1

| Area | Evidence so far |
| --- | --- |
| Image structure | The builder checked the pinned base image, Linux `7.0.0-30-generic`, modified files read back from the ISO, and BIOS, UEFI, and hybrid USB boot structures. |
| BIOS and UEFI menus in QEMU | Both menus appeared when the ISO was presented as an emulated USB mass-storage device. |
| Live desktop | An x86-64 QEMU guest on Apple Silicon reached the Tidelight desktop. The project also exercised the startup media check, Welcome's Help tab and Files launcher, and **Super+I** during live testing. |
| Offline Minimal installation | QEMU UEFI with a fresh 26 GiB virtual disk. The installed disk booted with the installer media removed. The themed login and Welcome appeared, **Super+W** offered to install a browser, and **Open Software** launched Synaptic after authentication. |
| Open coverage | A complete Desktop-profile install, physical hardware and devices, Secure Boot combinations, resume behavior, release upgrades, and broader accessibility coverage. |

These observations apply to the tested configurations. For a new image or
an updated installation, record the actual artifact and kernel you used.

## Image and boot

| ID | Steps | Expected result |
| --- | --- | --- |
| IMG-01 | [Verify SHA-256](../user/try-and-install.md#check-the-image). | The ISO matches the checksum distributed with the build. |
| IMG-02 | If you built from source, record the build output and check the generated sidecar. | The build completes, reports both profile layers and a Linux 7.x kernel, and publishes the ISO and matching checksum. |
| BOOT-01 | Boot a fresh VM using UEFI. If testing USB boot, present the image as USB storage. | The menu shows **Try or Install Tidelight OS** and **Tidelight OS (safe graphics)**. Record whether each tested entry reaches the live desktop. |
| BOOT-02 | Repeat with a legacy BIOS VM. Record the boot medium seen by the guest. | The Tidelight menu opens. Record which tested entries reach the live desktop. |
| BOOT-03 | Boot the safe graphics entry and let the media check run. | Startup provides visible logs. The startup media check completes without a checksum error and the live desktop opens. |

## Live desktop and everyday controls

| ID | Steps | Expected result |
| --- | --- | --- |
| UI-01 | Start a fresh live session. Open a window over the dock, then move the pointer to the bottom edge. | The Tidelight top bar, dock, and wallpaper are visible. The dock becomes usable when revealed. |
| UI-02 | Open the menu with the pointer and **Ctrl+Esc**. Search for Files and open it. | Search finds the file manager and launches it. Report the **Super** result separately when the host may capture the key. |
| UI-03 | Open Welcome from menu and dock. Use **Get Started → Files** and **Shortcuts & Help**. | Only one Welcome window is active. Files opens and help is readable offline. |
| UI-04 | Try **Super+E**, **Super+I**, **Super+P**, **Super+W**, and **Print**. Compare with the [shortcut list](../user/desktop-guide.md#keyboard-shortcuts). | Each key triggers the documented action when delivered to the guest. Test **Super+L** in an installed session with a known password. |
| UI-05 | Create, rename, and move an expendable file to Trash using Files. Restore it if available. | Files reflects each action and restores the test file to its original location. |
| NET-01 | Use the network menu, then open **Network Connections**. Report wired, Wi-Fi, or VM NAT. | The available connection is shown and its editor opens. With an internet connection, verify that an installed browser can load a known site. |

## Install and first sign-in

Run the applicable checks on separate blank virtual disks for **Minimal** and
**Desktop**. Start with UEFI. In a VM, use the [install guide](../user/try-and-install.md#install-tidelight).
For an offline run, disconnect the virtual network and leave downloads off
during setup. Record the first failure and its installer stage if the install
stops before reboot.

| ID | Steps | Expected result |
| --- | --- | --- |
| INST-01 | Start the installer from the live desktop. Check the profile list. Complete Minimal offline on a blank disk. | Both profile names say Tidelight. Minimal completes without requiring a network. The installed disk starts with the ISO detached. |
| INST-02 | Use a new disk to install Desktop. Boot the installed system and open Firefox and LibreOffice. Record offline or online. | A clean installation boots, opens the Tidelight desktop, and launches both bundled apps. |
| LOGIN-01 | Sign into a fresh user on the installed system. Close Welcome and sign out and back in. Then reopen it and enable **Show at sign-in** and repeat. | The themed sign-in screen appears. Welcome opens on first sign-in and follows the saved checkbox setting thereafter. |
| APPS-01 | On a fresh Minimal guest, open the browser from the dock and with **Super+W**. Select **Open Software**, then authenticate. | The browser prompt offers installation and opens the available package manager. |
| UPD-01 | On an installed guest with network access, open **Welcome → Updates**. In Synaptic reload the indexes, or check for updates in Software Updater. If updates are available in a disposable guest, apply them and reboot. | The update tool opens, finishes refreshing package data, and reports an outcome. An updated guest still boots and shows the desktop. Record the resulting kernel and whether there were upgrades to test. |

## Accessibility and display

| ID | Steps | Expected result |
| --- | --- | --- |
| A11Y-01 | Navigate Welcome using only Tab, Shift+Tab, Enter, Space, and Esc. Try both tabs, a settings action, and the **Show at sign-in** control. | Focus is visible and follows a clear order. Each focused control can be used and exited by keyboard. |
| A11Y-02 | At 1024×768 or the smallest size your setup supports, switch between Welcome tabs and scroll. Increase font size or scale and repeat. | Actions stay readable and reachable. Welcome can scroll to the last action without hiding essential controls. |
| A11Y-03 | Change application theme or contrast through **Appearance**. If you use a screen reader, navigate Welcome and open an action. | Content remains readable in the selected theme. Record which labels, roles, and state the assistive technology announces. |
| A11Y-04 | Set a different display or input language in a disposable session. Check the menu search, first-run text, and key legends or shortcuts. | Existing interface text remains legible and functional. Record untranslated strings, overlaps, or shortcuts affected by the keyboard layout. |
| DISP-01 | Connect a second display or resize a VM display. Configure layout and switch the primary display if supported. | The top bar and dock follow the primary display and apps remain reachable. Report display sizes and scaling. |

## Physical hardware

Try live mode first. Record CPU, GPU, wireless hardware, firmware mode,
and whether Secure Boot is enabled when you have that information. Report
each device independently and use `Not run` for devices you skipped or that
the machine lacks.

| ID | Steps | Expected result |
| --- | --- | --- |
| HW-01 | Start the PC from a verified USB image. Note firmware mode and whether the default or safe graphics entry works. | The selected entry reaches the live desktop and the built-in or connected displays show a readable image. |
| HW-02 | Try the keyboard, touchpad or mouse, Wi-Fi or Ethernet, speakers, microphone, and Bluetooth if present. | Each selected device is visible and performs a simple everyday task. List individual results. |
| HW-03 | Save any test work, suspend a disposable or live session, and resume. Try monitor, keyboard, and network after resume. | The session resumes and the selected devices work again. Record whether a second suspend behaves differently. |
