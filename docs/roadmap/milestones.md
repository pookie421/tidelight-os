# Milestones and acceptance tests

Record the source commit or ISO digest and the test environment for each
result used to mark a milestone ready. Consult the current image's
[test matrix](../testing/test-matrix.md) for individual checks.

## Prism desktop and multitasking

Follow the [24-week schedule](ui-and-multitasking.md#release-schedule)
for the June 2027 target. Track the overview, snapping and saved workspaces
together. Run the [release checks](ui-and-multitasking.md#release-checks)
before publishing the combined desktop and Settings release.

## Expand release coverage

| Deliverable | Acceptance |
| --- | --- |
| First login and app launch | Check Hub's first-run and opt-in behavior over two sign-ins. Verify app search, taskbar shortcuts, the default browser, and Software. |
| Installation and disk safety | Complete fresh installs on separate BIOS and UEFI VM disks. Eject the ISO, reboot, and validate the installed desktop. During disk selection and installation, verify the unselected disk stays intact. |
| Hardware evidence | Record live USB results for representative graphics, monitor, input, networking, and audio hardware. Test suspend separately. |
| Accessibility | Complete common workflows with a keyboard at narrow and scaled display sizes. Record visible focus, clipped labels, and unreachable controls. |
| Update verification | Refresh archives, apply available updates, reboot, and sign in. Exercise recovery on a disposable system. |

## Prepare project-owned packages and upgrades

| Deliverable | Acceptance |
| --- | --- |
| Package the desktop components | Build versioned Tidelight packages. Verify install, upgrade, removal, and reinstallation in a disposable guest. Document the owner of each installed project file. |
| Preserve settings | Test an upgrade for a user with a custom wallpaper, favorites, shortcuts, and Hub setting. Verify which defaults seed new accounts and which settings carry over. |
| Authenticated Tidelight updates | Publish signed repository metadata, scope the signing key, and upgrade a project package. Verify that APT rejects invalid publication and test recovery. |
| Document a version upgrade | Upgrade an installed version without reinstalling, reboot, validate the desktop, and document a tested recovery path. |

## Later investigations

Evaluate native ARM64 and signed boot media in separate prototypes.
Measure desktop behavior, device and accessibility support, and maintenance
cost before advertising additional configurations.
