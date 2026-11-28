# Try or install Tidelight

Start in a virtual machine if you want to explore without changing the disk
your computer boots from. Use a live USB on an Intel or AMD PC if you want to
try its actual display, Wi-Fi, sound, and input devices.

- [Get the ISO and check it](#get-the-image)
- [Try it on an Intel or AMD computer](#try-it-on-an-intel-or-amd-computer)
- [Try it on Apple Silicon](#try-it-on-apple-silicon)
- [Install Tidelight](#install-tidelight)

## Get the image

Use `tidelight-os-amd64.iso` and its matching `tidelight-os-amd64.iso.sha256`.
The source build writes both files into `dist/` by default. If you downloaded
a packaged image, follow the download's instructions to obtain the complete
ISO, then keep its checksum file alongside it. [Build from source](../../README.md#build-from-source)

## Check the image

Open a terminal in the folder containing both files. Use the filenames
provided with your build. The check takes a while for a multi-gigabyte image.

On Linux, run the following command.

```sh
sha256sum -c tidelight-os-amd64.iso.sha256
```

On macOS, run the following command.

```sh
shasum -a 256 -c tidelight-os-amd64.iso.sha256
```

On Windows, run these commands in PowerShell.

```powershell
Get-FileHash -Algorithm SHA256 .\tidelight-os-amd64.iso | Format-List
Get-Content .\tidelight-os-amd64.iso.sha256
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
   distribution, the Ubuntu 64-bit preset is a useful starting point.
2. Give the VM 4 GB of memory and two virtual CPUs. If you plan to install,
   create a blank virtual disk of at least 25 GB. Use UEFI if your app gives
   you the choice.
3. Attach the verified ISO as a virtual optical drive and start the VM.
4. Choose **Try or Install Tidelight OS**. If the installer shows a choice,
   select **Try Xubuntu** to reach the desktop. To install later, follow the
   [installation steps](#install-tidelight).

### From a USB drive

1. Get a USB drive of at least 8 GB. Back up anything on it, since writing
   the ISO erases the selected USB drive.
2. In an ISO image writer, select the verified ISO and confirm the USB drive
   by its name and size before writing. Wait for writing and any verification
   to finish, then safely eject the drive.
3. Restart the PC with the USB connected. Use the computer's one-time boot
   menu to choose the USB. The key varies by manufacturer, so check your
   computer's startup screen or manual.
4. Choose **Try or Install Tidelight OS**, then **Try Xubuntu** if prompted.
   The installer still uses Xubuntu wording on its welcome and launch screens.

The live session keeps its ordinary settings and home folder changes only
until you shut it down. Save files separately if you need them after reboot.
See the [Xubuntu installation guide](https://docs.xubuntu.org/user/C/installation.html)
for more about preparing a bootable drive.

## Try it on Apple Silicon

Use an **x86-64 emulated** VM. The `amd64` label means 64-bit Intel or AMD,
so Apple Silicon Macs run this image through CPU emulation. Allow extra time
for the boot and installer screens to load.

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
  -cdrom tidelight-os-amd64.iso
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
    -cdrom tidelight-os-amd64.iso
)
```

After completing the [installation steps](#install-tidelight), wait for the
guest to ask for the installation medium to be removed, then close the VM
window. Run this command from the same folder to boot the installed disk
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

1. Open **Install Xubuntu** from the live desktop. Follow the language and
   keyboard prompts. For an offline test, skip network setup and downloads
   during installation if you are offered them.
2. Choose a profile.

   | Profile | What you get |
   | --- | --- |
   | **Tidelight OS Desktop** | The desktop, Firefox, LibreOffice, file manager, and media tools. |
   | **Tidelight OS Minimal** | The desktop and everyday system tools. Use **Software** to add a browser or other apps. |

3. Read the storage summary before confirming. **Erase disk** deletes the
   contents of the selected disk. In a VM, select the blank virtual disk. On
   a PC, make an external backup first and confirm the target disk by model
   and size. If you need to preserve an existing OS, try the live session
   while you plan the partitioning and backup.
4. Create your user and finish the install. Detach the ISO in your VM or
   remove the USB when prompted, and boot from the installed disk.
5. Sign in and use **Welcome to Tidelight** to find your settings and updates.
   [Desktop guide](desktop-guide.md)

The project has verified an offline Minimal installation with UEFI in QEMU,
including booting the installed disk and using the first sign-in tools.
The full Desktop installation path and physical hardware are open test items.
[Test matrix](../testing/test-matrix.md)

See [troubleshooting](troubleshooting.md) if the screen stays black, the
installer cannot see the target disk, or the VM returns to the live desktop.
