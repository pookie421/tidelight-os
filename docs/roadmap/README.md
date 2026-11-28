# Tidelight roadmap

Tidelight aims to be a Linux desktop people can use for everyday work, with original artwork, a consistent interface, and clear ways to get help. Linux 7.x is the current image baseline. The project plans to keep Ubuntu compatibility while taking responsibility for its desktop, installer experience, and Tidelight component updates.

## Where the project stands

| Area | Available in 1.1 | Planned project-owned work |
| --- | --- | --- |
| Desktop | Xfce 4.20/X11 with a themed panel, dock, search menu, wallpaper, and window controls | Panel, dock, app search, and quick settings that share interaction and accessibility rules |
| Settings and onboarding | Tidelight Welcome and direct links to Xfce or existing system tools | A Control Center for common settings and a shared first-run and help experience |
| Identity and installer | Tidelight boot entries and install profile names on a Xubuntu base, with upstream branding in the installer | Tidelight system identity and a cohesive installer from boot to first login |
| Updates | Ubuntu supplies base packages and kernel updates. The image overlay adds the Tidelight files. | Versioned Tidelight desktop packages, authenticated updates, and a tested recovery path |
| Quality | BIOS and UEFI boot menus, live desktop, and an offline Minimal install tested in QEMU | Published test results for both install profiles, common PC hardware, accessibility, and updates |

## Milestones

- **1.2 stabilization** covers repeatable builds and VM checks, both installer profiles, desktop launchers, keyboard navigation, and better bug reporting.
- **1.3 platform preview** introduces package ownership, migration tests, a project identity prototype, and an authenticated testing repository.
- **2.0 desktop preview** brings together the Tidelight shell, Control Center, installer experience, and release process on an Ubuntu-compatible base. The published test evidence determines whether the milestone is ready to move beyond a preview.

These milestones express order and scope. The versions are planning names. Smaller prototypes can start in parallel and should have a clear path to integration and testing.

## Join the work

Start with a [starter task](starter-tasks.md) or give feedback on the [design and compatibility plan](design-and-compatibility.md). The [milestone checklist](milestones.md) shows the expected evidence for each larger change. The [development guide](../development/README.md) maps those plans back to the current source.
