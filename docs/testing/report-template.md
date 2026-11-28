# Share a test result or bug

Search the repository's existing issues for the same symptom. If you find a
matching issue, add your hardware and test result there. For a new issue,
use the closest issue template or paste the relevant block below. Give the
issue a specific title such as `UEFI Minimal boots but the dock is missing`.

Include only details needed to reproduce the result. Remove passwords,
network names and credentials, hostnames, personal file paths, and serial
numbers from screenshots and logs. Review the visible edges of screenshots,
including the clock panel and notifications.

## Compatibility or test result

```markdown
## Image and setup

- Tidelight version or source commit:
- ISO SHA-256 and checksum result:
- Session (live, installed Minimal, installed Desktop):
- Linux version (`uname -r` if available):
- Physical computer or VM (model or host OS, app and version):
- CPU or guest architecture, RAM, GPU or virtual display:
- Firmware (BIOS or UEFI), Secure Boot status if known:
- Boot medium (USB, virtual optical drive, installed disk):
- Network (offline, wired, Wi-Fi, VM NAT):

## Checks

| Test ID or feature | Pass / Fail / Blocked / Not run | Details |
| --- | --- | --- |
| | | |

## Additional observations

Include devices, display settings, keyboard layout, assistive technology,
or any settings you changed that affect the result.
```

## Bug report

```markdown
## What happened

Describe the first visible problem and how often it happens.

## Steps to reproduce

1. Start in a fresh live session or describe your installed session.
2. Name the menu, button, shortcut, or installer step you used.
3. Include the last action before the problem.

## Expected result


## Actual result

Include the exact error text if available.

## Setup

- Tidelight version or source commit, ISO SHA-256, Linux version if available:
- Live, installed Minimal, or installed Desktop:
- PC model or VM app and version, host OS, CPU architecture, memory and GPU:
- BIOS or UEFI, boot medium, Secure Boot status if known:
- Relevant display scale, input language, assistive technology, or devices:
- Default boot, safe graphics, or both:

## Evidence and workarounds

Add a cropped screenshot or relevant log lines if useful. Describe what you
tried and whether it changed the outcome.
```

See [troubleshooting](../user/troubleshooting.md#collect-enough-information-to-get-help)
for optional commands and [the test matrix](test-matrix.md) for check IDs.
