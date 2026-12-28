# Release operations

Increment `TIDELIGHT_REVISION` in `overlay/usr/lib/os-release` for each new package build of the same release. Reset it to 1 when changing the upstream version or beta number. The desktop, live and Wayland packages must use the same revision.

Use this checklist to qualify an image and decide which support claims go
in its notes. A SHA-256 sidecar verifies the image against the recorded
digest. Keep a trusted copy of the sidecar alongside the candidate.

## Build and record a candidate

1. Use a clean source checkout. Record the commit, build host, build-tool
   versions, archive release, and resulting package manifest.
2. Run the [source checks](build.md#check-a-source-change), build to a new
   output path, and verify the sidecar. Keep the build log, byte count, and
   digest with the candidate.
3. Boot the same ISO you plan to distribute. Record the VM, firmware, and
   digest in each test result. Repeat the relevant checks when the source
   or build inputs change.

## Qualify the image

| Area | Evidence to collect |
| --- | --- |
| Boot | BIOS and UEFI VM runs, the default and safe graphics entries, and a usable live desktop. The 2.6 Beta 4 image uses unsigned boot media. |
| Live usability | Application search, pinned apps, Hub, Software, display settings, network controls, and shutdown. |
| Installation | Complete a fresh install on a blank virtual disk, detach the ISO, and start from the installed disk. Test the install with networking disabled. Confirm the installer only alters the selected disk. |
| Installed usability | Sign in, open the named Tidelight session and apps, navigate with the keyboard, and verify that settings persist across sign-ins. |
| Updates | Refresh package sources. If updates are available, apply them on a disposable install, record the outcome and reboot, and confirm sign-in still works. |
| Release identity | Review the boot menu, live desktop, installer, login screen, About page, and installed OS metadata. Preserve upstream package copyright notices. |
| Physical hardware | Record the tested PC and individual devices, including GPU, display, Wi-Fi, audio, and suspend. |

Use the [test matrix](../testing/test-matrix.md) and [report template](../testing/report-template.md).
Record blocked checks as blocked. Boot, installation, first sign-in, and
update failures affect stable release readiness.

## Prepare release notes and downloads

Record the version, source commit, archive base, kernel, supported
architecture, fresh installation procedure, verified environments, and
known issues. When distributing a binary image, include the applicable
licenses, corresponding sources, and notices and review upstream trademark
terms. [Upstream notices](../../THIRD_PARTY.md)

Keep generated images outside ordinary Git history. If an ISO exceeds the
release host's asset limit, use a release page with a link to an approved
external host and the matching checksum.
[GitHub release limits](https://docs.github.com/en/repositories/releasing-projects-on-github/about-releases)

After publication, download the published candidate and verify its digest.
Use a fresh filename, digest, and notes for a replacement image.
