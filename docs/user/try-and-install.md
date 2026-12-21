# Try or install Tidelight

Start in a virtual machine if you want to explore without changing the disk
your computer boots from. Use a live USB on an Intel or AMD PC if you want to
try its actual display, Wi-Fi, sound, and input devices.

- [Get the ISO and check it](#get-the-image)
- [Try it on an Intel or AMD computer](#try-it-on-an-intel-or-amd-computer)
- [Try it on Apple Silicon](#try-it-on-apple-silicon)
- [Install Tidelight](#install-tidelight)

## Get the image

Download the [current source ZIP](https://github.com/pookie421/tidelight-os/archive/refs/heads/main.zip)
and [build the ISO](../../README.md#build-from-source). The earlier
[v2.6-beta2 prerelease](https://github.com/pookie421/tidelight-os/releases/tag/v2.6-beta2)
predates the Windows and Ubuntu build launchers.
The builder writes `tidelight-os-2.6-beta3-amd64.iso` and the matching
`.iso.sha256` file into `dist/`. Keep them together and use that generated
checksum when verifying your own build.

## Check the image

Open a terminal in the folder containing both files. Use the filenames
provided with your build. The check takes a while for a multi-gigabyte image.

On Linux, run the following command.

```sh
sha256sum -c tidelight-os-2.6-beta3-amd64.iso.sha256
```

On macOS, run the following command.

```sh
shasum -a 256 -c tidelight-os-2.6-beta3-amd64.iso.sha256
```

On Windows, run these commands in PowerShell.

```powershell
Get-FileHash -Algorithm SHA256 .\tidelight-os-2.6-beta3-amd64.iso | Format-List
Get-Content .\tidelight-os-2.6-beta3-amd64.iso.sha256
```

Linux and macOS print `OK` when the checksum matches. In PowerShell, compare
all 64 characters of the `Hash` value with the first value in the checksum
file. Capital letters and lowercase letters represent the same hexadecimal
digits. If the check fails, get a fresh copy and repeat it before booting or
writing the image. A checksum checks the bytes against the supplied value.
Use an image and checksum from a source you trust.
[PowerShell file checksum reference](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.utility/get-filehash)

## Try it on an Intel or AMD computer

### In a virtual machine

1. Create a 64-bit Linux VM in your virtual machine app. If it asks for a
   distribution, select a generic 64-bit Linux preset.
2. Give the VM 4 GB of memory and two virtual CPUs. If you plan to install,
   create a blank virtual disk of at least 25 GB. Use UEFI if your app gives
   you the choice. Set Secure Boot to off for the unsigned image.
3. Attach the verified ISO as a virtual optical drive and start the VM.
4. Choose **Try or install Tidelight OS 2.6 Beta 3** to reach the live desktop. To
   install later, follow the [installation steps](#install-tidelight).

### From a USB drive

1. Get a USB drive of at least 8 GB. Back up anything on it, since writing
   the ISO erases the selected USB drive.
2. In an ISO image writer, select the verified ISO and confirm the USB drive
   by its name and size before writing. Wait for writing and any verification
   to finish, then safely eject the drive.
3. Restart the PC with the USB connected. Use the computer's one-time boot
   menu to choose the USB. The key varies by manufacturer, so check your
   computer's startup screen or manual.
4. Turn off Secure Boot for the unsigned image if the firmware requires it.
   Choose **Try or install Tidelight OS 2.6 Beta 3** to open the live desktop.

The live session keeps its ordinary settings and home folder changes only
until you shut it down. Save files separately if you need them after reboot.

## Try it on Apple Silicon

Use an **x86-64 emulated** VM. The `amd64` label means 64-bit Intel or AMD,
so Apple Silicon Macs run this image through CPU emulation. Allow extra time
for the boot and installer screens to load. With standard VGA, the
[motion test image](../testing/prism.md#motion-test-image) uses lighter
translucent panels automatically. On older images, try **Control Center
→ Reduce transparency** if the Dock lags.

For a graphical setup in UTM, choose **Emulate**, select Linux with the
`x86_64` architecture, and attach the ISO as the boot drive. Allocate 4 GB
of memory and an empty virtual disk of at least 25 GB if you want to install.
[UTM architecture settings](https://docs.getutm.app/settings-qemu/system/)

If you use Terminal and already have Homebrew, install QEMU with
`brew install qemu`. Run this example from the folder containing the ISO.
It opens the desktop in a macOS window and creates a VM without a hard disk.
[Homebrew QEMU package](https://formulae.brew.sh/formula/qemu)

```sh
qemu-system-x86_64 -machine q35 -accel tcg -cpu max -m 4096 -smp 2 \
  -display cocoa -nic user -boot order=d \
  -cdrom tidelight-os-2.6-beta3-amd64.iso
```

To install using Terminal, use a blank disk file and a fresh copy of the UEFI
settings. Run these commands from the ISO folder. `mkdir` creates a dedicated
folder for this test, so use a different new folder name if it already exists.

```sh
mkdir tidelight-vm && (
  set -e
  qemu_firmware="$(brew --prefix qemu)/share/qemu"
  cp "$qemu_firmware/edk2-i386-vars.fd" tidelight-vm/uefi-vars.fd
  qemu-img create -f qcow2 tidelight-vm/disk.qcow2 26G
  qemu-system-x86_64 -machine q35 -accel tcg -cpu max -m 4096 -smp 2 \
    -display cocoa -nic user -boot order=d \
    -drive "if=pflash,format=raw,readonly=on,file=$qemu_firmware/edk2-x86_64-code.fd" \
    -drive if=pflash,format=raw,file=tidelight-vm/uefi-vars.fd \
    -drive if=virtio,format=qcow2,file=tidelight-vm/disk.qcow2 \
    -cdrom tidelight-os-2.6-beta3-amd64.iso
)
```

After completing the [installation steps](#install-tidelight), shut down
the guest. Run this command from the same folder to boot the installed disk
with the same UEFI settings. For a test with no network, change `-nic user`
to `-nic none` during installation and subsequent boots.

```sh
qemu_firmware="$(brew --prefix qemu)/share/qemu"
qemu-system-x86_64 -machine q35 -accel tcg -cpu max -m 4096 -smp 2 \
  -display cocoa -nic user \
  -drive "if=pflash,format=raw,readonly=on,file=$qemu_firmware/edk2-x86_64-code.fd" \
  -drive if=pflash,format=raw,file=tidelight-vm/uefi-vars.fd \
  -drive if=virtio,format=qcow2,file=tidelight-vm/disk.qcow2
```

[QEMU command-line reference](https://www.qemu.org/docs/master/system/invocation.html)

## Install Tidelight

2.6 Beta 3 uses a fresh installation. Back up files and settings before
replacing an earlier Tidelight version or another operating system. In a
VM, use a new virtual disk for the installation.

1. Open **Install Tidelight OS** from the live desktop or application
   launcher. Follow the language and keyboard prompts.
2. Review the storage choice and the installation summary. **Erase disk**
   deletes the contents of the selected disk. In a VM, use a blank virtual
   disk. On a PC, confirm the target by its model and size before continuing.
3. Create a user and finish setup. Shut down or restart when the installer
   finishes, detach the ISO or remove the USB, and start from the installed
   disk.
4. Sign in and open **Tidelight Hub** for settings and help. Open
   **Tidelight Software → Updates** when you are ready to check for updates. [Desktop guide](desktop-guide.md)

Check the release notes and test matrix for evidence on a particular
configuration. [2.6 Beta 3 verification](../releases/2.6-beta3.md#local-image-checks) · [Test matrix](../testing/test-matrix.md)

See [troubleshooting](troubleshooting.md) if the screen stays black, the
installer cannot see the target disk, or the VM returns to the live desktop.
