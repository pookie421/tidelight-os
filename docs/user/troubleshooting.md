# Troubleshooting and recovery

Start with the section that describes what you can see. If you are trying
Tidelight in a VM, note the virtual machine app and whether it uses BIOS or
UEFI before changing anything. Changing one setting at a time makes it
easier to identify what helped.

## The boot menu never appears

1. Run the [SHA-256 check](try-and-install.md#check-the-image).
2. In a VM, confirm that the ISO is connected to its virtual optical
   drive and selected as the startup device. Apple Silicon needs an x86-64
   emulated machine. [Apple Silicon instructions](try-and-install.md#try-it-on-apple-silicon)
3. On a PC, use the one-time boot menu to select the USB drive. Recreate
   the USB with an image writer or try a different drive or port if the
   firmware never lists it. Save the firmware message in your report if the
   machine rejects the image. The image uses unsigned boot media. If Secure
   Boot is enabled, try a VM with it turned off.

## The screen goes black or unreadable after the boot menu

1. Restart and select **Try or install Tidelight OS 2.6 Beta 2 (safe graphics)**. It starts with basic
   display settings and prints startup messages while booting.
2. Wait for the live desktop to start. An emulated PC on Apple
   Silicon can take longer. If the display stays black, note how long you
   waited and the last text it displayed, if any.
3. If safe graphics reaches the desktop, open **Displays** via **Tidelight Hub → Preferences**
   to find available resolutions. Tell us which mode booted, the
   monitor and graphics model, and whether you changed the resolution.

## The installer cannot find my disk

In a VM, power it off and check that a blank virtual hard disk of at least
25 GB is attached alongside the ISO. On a PC, check whether your firmware
can see the drive. Record any storage-controller mode shown there if you
report the issue. Changing a storage setting can make an existing OS
unbootable, so plan recovery before changing it. Stop at the storage screen
if you are unsure which disk the installer will modify.

If the installer reports a failure, note the step, error, and whether the
network was connected. Check the [developer debugging guide](../development/debugging.md)
for installer diagnostics. Review any files for private information before
sharing them.

## The machine returns to the installer after a successful install

Remove the USB or disconnect the virtual optical drive, then start the
computer or VM again from the installed disk. Keep the same firmware mode
used during installation. In QEMU UEFI, keep the same writable variables
file, which stores the guest's boot entries. If the firmware reports that
no boot device is available, check the drive and boot order. Record what
the firmware lists before attempting another install.

## The installed desktop stopped booting after an update

If the installed boot menu offers **Advanced options**, try a previous
kernel or a recovery entry. If you need to recover personal files, boot
the verified ISO and open the live desktop. Before copying to an external
drive, identify the installed volume by label and size. Encrypted drives
require their unlock credentials. If the disk is failing or you are unsure
which volume is yours, pause recovery until you have help identifying it.

## A shortcut, taskbar control, or Hub action does not work

- Open the same app from **Applications**. If a shortcut fails, check
  **Keyboard → Application Shortcuts** and whether your host captured the
  key. Use **Ctrl+Esc** if the VM does not receive **Super+Space**.
- If the taskbar is missing after sign-in, note which screen is set as
  primary. Press **Super+I** and try **Reduce transparency**. If the bar
  is still missing, sign out and back in. The **Panel** app configures
  the separate tray on the right edge.
- If Tidelight Hub closed on first run, reopen it from the launcher and use
  **Show Tidelight Hub at sign-in** to open it on later sign-ins.
- If Web offers to install a browser, choose **Open Software**. If Software
  cannot find packages, check your connection and refresh its package data.

## Wi-Fi, audio, or input is missing

Try each device in the live desktop. Use the taskbar's network menu for
Wi-Fi and open **Sound** from **Applications** to choose an output or input.
For a VM, check that the host provided a network or audio device. On a PC,
include the affected device model and whether it works in another OS or
another live Linux image. A wired Ethernet link is useful for getting online
when Wi-Fi is unavailable.

## Collect enough information to get help

If you can open Terminal in the affected session, these commands are optional.
Copy the relevant lines into your report instead of attaching the full output.

```sh
cat /etc/os-release
uname -r
printf 'Session type: %s\n' "$XDG_SESSION_TYPE"
test -d /sys/firmware/efi && echo 'Boot mode: UEFI' || echo 'Boot mode: legacy BIOS'
journalctl -b -p warning --no-pager
```

If the desktop never starts, record what appears on screen or take a cropped
photo. Leave out passwords, Wi-Fi names and keys, disk serials, personal
paths, and unrelated logs. [Report a result](../testing/report-template.md)
