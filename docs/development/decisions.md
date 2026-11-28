# Technical decisions

These records explain the choices present in Tidelight OS 1.1. Changes to those choices can start with an issue and a small test case.

## 001. Pin a known base image

**Status** Implemented in 1.1

The builder pins an exact Xubuntu Desktop ISO by filename, byte count, and SHA-256. It checks the x86 kernel header and the package manifests for Linux 7.x. This gives contributors a shared input and an early failure when an upstream file changes. Updating the pin deliberately adds review work because GRUB, Casper, and the installer can change between point releases. Tool versions and timestamps also affect build outputs, so shared inputs alone do not establish bit-for-bit reproduction.

See [build-iso.sh](../../scripts/build-iso.sh) and [build instructions](build.md).

## 002. Layer the desktop files on each profile

**Status** Implemented in 1.1

The project puts the overlay on the live, Minimal, and Desktop filesystems. This keeps existing upstream packages, their sources, and the installer source IDs available. It also adds the same desktop files to all three paths with a small extension to the media. In this version, those files are deployed directly and lack package ownership for subsequent desktop updates. The [roadmap](../roadmap/README.md) proposes packaging the project-owned components.

See [prepare.py](../../image/prepare.py) and [the layer map](architecture.md#how-files-reach-the-desktop).

## 003. Preserve the hybrid boot image layout

**Status** Implemented in 1.1

The builder replays the upstream xorriso boot layout, preserves the filesystem UUID used by embedded GRUB logic, and checks the output GPT against the physical image length. That carries forward the BIOS and UEFI entries and matters when the ISO is written to a USB drive as a raw disk image. Boot metadata is one kind of evidence. Firmware and USB compatibility still need a live test.

See [build-iso.sh](../../scripts/build-iso.sh) and [the boot checks](debugging.md#image-build-and-boot).

## 004. Start from Xfce and seed defaults at account creation

**Status** Implemented in 1.1

Xfce and its default X11 session supply the desktop, window management, and session plumbing. The Tidelight theme and panel layout live in portable source files, with initial user settings placed under `/etc/skel`. This keeps the first version small and leaves existing account settings in those homes. A future update needs to preserve user preference when it changes project-owned settings.

See [desktop paths](architecture.md#where-to-make-a-change) and [planned compatibility tests](../roadmap/design-and-compatibility.md).

## Record a new decision

Use a short title, date, status, the choice you made, and the tradeoffs it creates. Name the parts of the system it affects and link the issue, prototype, or test evidence. For a larger change, explain the alternatives considered and what would justify revisiting the decision.
