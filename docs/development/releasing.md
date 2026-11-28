# Release operations

Use this checklist to turn a source revision into an image candidate and to decide which support claims go in its release notes. The 1.1 build produces an ISO and an unsigned SHA-256 sidecar. The ISO hash checks download integrity against a trusted copy of the sidecar. Project-managed package updates and signing are planned in the [roadmap](../roadmap/README.md).

## Build and record a candidate

1. Use a clean source checkout. Record the commit, build host OS and architecture, and versions of Bash, Python, xorriso, and SquashFS tools.
2. Confirm that the base filename, byte count, and digest in [the builder](../../scripts/build-iso.sh) identify the intended Xubuntu release. Record the base pin and the expected kernel.
3. Run the [source checks](build.md#check-a-source-change), build to a new output path, and verify its sidecar. Keep the build log together with the final filename, byte count, and digest.
4. Boot the exact image you plan to distribute. Record the VM and firmware, and include the ISO digest in each test report. Repeat manual checks after changing the source or base image.

## Qualify the image

| Area | Evidence to collect |
| --- | --- |
| Boot | BIOS and UEFI VM runs, working GRUB entries, and a live desktop. Run safe graphics on a separate boot. Claim Secure Boot only for a dedicated test with it enabled. |
| Live usability | App search, dock launchers, Welcome, display settings, shutdown, and any changed action. |
| Installation | Fresh virtual disks for the Minimal and Desktop profiles. Complete each install, eject the ISO, reboot from disk, and confirm the installed desktop. Exercise the offline path. |
| Installed usability | First login, Windows key or Super behavior, keyboard-only navigation, browser and software paths for each profile, and saved preferences after relogin. |
| Updates | Confirm that package sources can refresh. Apply updates on a disposable install when release notes claim an installed update path. |
| Physical hardware | Record each PC and device tested, including GPU, display, Wi-Fi, audio, and suspend. A successful VM boot is VM evidence. |

For 1.1, the recorded QEMU baseline covers both BIOS and UEFI boot menus, a live desktop, and an offline UEFI Minimal install with successful first login and a Synaptic fallback. Desktop profile installation, Secure Boot, and physical PC compatibility require separate evidence.

Use the [test matrix](../testing/test-matrix.md) for individual cases and the [report template](../testing/report-template.md) to record results.

## Prepare release notes and downloads

Record the version, source commit, upstream base, kernel, supported architecture, install choices, and known issues. Include a table of tested environments, fixes people can see, verification instructions, and any update or upgrade guidance actually exercised. Call a build a preview while essential tests are pending.

Before offering an ISO for public download, review the included component licenses, corresponding source and notice requirements, and upstream trademark terms. The 1.1 installer still displays Xubuntu branding. Record how those terms are addressed alongside the release materials. [Canonical intellectual property policy](https://canonical.com/legal/intellectual-property-policy)

Keep generated images outside ordinary Git history. The 1.1 ISO is about 5.19 GB, above the under-2-GiB GitHub Releases limit for a single asset. A release page can link to an approved external host for the whole ISO and publish its checksum. If a future release uses split assets, verify that the published assembly instructions produce the original ISO and checksum before sharing them. [GitHub repository limits](https://docs.github.com/en/repositories/creating-and-managing-repositories/repository-limits) · [GitHub release limits](https://docs.github.com/en/repositories/releasing-projects-on-github/about-releases)

After publication, download the image from the public URL and verify it against the announced digest. Treat a corrected image as a new candidate with its own versioned filename, digest, and notes so people can identify exactly which image they tested.
