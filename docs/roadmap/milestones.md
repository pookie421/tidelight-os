# Milestones and acceptance tests

The following work is planned. Evidence can be a reviewed test run, a reproducible bug fix, a linked prototype, or a compatibility report on the release candidate. Record the source commit or ISO digest and the environment for any result used to mark a milestone ready.

## 1.2 stabilization

| Deliverable | Acceptance |
| --- | --- |
| Fast repository checks | Syntax, XML, desktop entries, links, and executable bits can be checked from a fresh checkout without an ISO download. |
| Installer baseline | Complete an offline Minimal install and a Desktop install on disposable VM disks. Remove the ISO, reboot, and validate the expected apps and Tidelight files. Record which firmware was used. |
| Boot media checks | Record BIOS and UEFI live boots and a safe graphics boot. Verify the image and GPT at build time. Record a USB boot from a physical PC when one is available. |
| First login and app launch | Check Welcome's first-run and opt-in behavior across two sign-ins. Test dock, app search, settings shortcuts, a default browser, and the missing-browser path. |
| Accessibility baseline | Complete an everyday flow with the keyboard at narrow display sizes. Record focus order, visible focus, clipped labels, and any controls unreachable by keyboard. |
| Repeatable support reports | Provide a short test matrix and report template for exact build, boot mode, install profile, expected result, and actual result. |

## 1.3 platform preview

| Deliverable | Acceptance |
| --- | --- |
| Package project-owned files | Build Tidelight `.deb` packages from a clean checkout. Verify install, upgrade, removal, and reinstallation in a disposable guest. Report which package owns each installed project file. |
| Preserve settings | Test a clean install and an upgrade of a user with a custom wallpaper, dock favorites, keyboard shortcuts, and Welcome setting. Verify which defaults seed new accounts and which existing values stay as chosen. |
| Prototype system identity | Expose `ID=tidelight` and an appropriate Ubuntu and Debian compatibility declaration on the live and installed preview. Validate tools and repositories that inspect OS identity before adopting it. |
| Authenticated testing updates | Serve signed repository metadata and scope the key to that repository. Upgrade a Tidelight package against an otherwise unchanged Ubuntu base. Verify that APT rejects an untrusted or broken publication. |
| Image composition spike | Compare the current overlay to a package-driven image build. Document image size, offline install behavior, dependency ownership, provenance, and which path can support release maintenance. |

## 2.0 desktop preview

| Deliverable | Acceptance |
| --- | --- |
| Tidelight shell | Sign in, search for an app, launch and switch windows, pin an app, open quick settings, and sign out using keyboard and pointer. Preserve pinned apps and handle a monitor disconnect. Recover a usable session after a shell crash. |
| Control Center | From one place, complete a Wi-Fi connection, audio device change, display scaling or resolution change, keyboard accessibility change, and an update check. Show usable feedback when a service is offline, a device is absent, or the user cancels an authorization prompt. |
| Installer and identity | Present Tidelight from boot through installation and first login and show the same release identity in the live and installed desktop. Walk through storage confirmation and backup guidance. Test both install profiles and disk layouts advertised in the notes. |
| Release and maintenance | Publish documented, verified artifacts and signed Tidelight package updates. Update an installed preview without reinstalling the OS. Recover the desktop from a failed project update using the documented procedure. |
| Compatibility evidence | Publish results per machine or VM for display, suspend and resume, Wi-Fi, audio, USB, and core apps, including what still needs volunteers. Keep the advertised support scope aligned with these results. |

Promote a preview after the relevant security, compatibility, and support tests have evidence. Treat boot and sign-in failures, installation paths that can erase an unexpected disk, and authenticated updates that leave the desktop unusable as release blockers.

## Later investigations

Evaluate Wayland and native ARM64 support in separate prototypes. Use each prototype to measure desktop behavior, graphics and accessibility, hardware reports, and the maintenance cost of a second supported environment. Keep routine x86-64 improvements moving while gathering that evidence.
