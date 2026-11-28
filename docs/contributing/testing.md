# Contributing test results

A single test in a virtual machine or during a live boot is useful. Passing
results help document where Tidelight works, and failed results help narrow
down what needs attention. Start with one check from the test guide.
[Test guide](../testing/README.md) · [Test report template](../testing/report-template.md)

## Select a test

| What you can test | A good first check |
| --- | --- |
| A virtual machine | Boot to the desktop, open Welcome, and report the firmware mode and display setup |
| A compatible PC with a spare USB drive | Boot into the live desktop, then test display, audio, Wi-Fi, and input |
| A VM with an empty virtual disk | Test one installer profile and check the first login |
| An installed Minimal system | Open the browser fallback, Software, and Updates from the menu |
| A regression on your normal setup | Repeat the action on a known-working version when practical and compare |

Use a VM with an empty disk to test installations. To check PC hardware
without installing, use the live session and keep the installer closed.
Review the user guide before writing an image to a USB drive or choosing an
installation target. [User guide](../user/README.md)

## Share the result

- Identify the Tidelight version, source of the ISO, and SHA-256 if available.
- Include the PC model or VM app and architecture. List BIOS or UEFI, live or
  installed, Desktop or Minimal, and online or offline when they affect the test.
- Name each workflow you checked and what happened. Include both passing and
  failing checks when they help.
- Share short, relevant excerpts of errors or a screenshot. Review those
  attachments for personal data first.

Use **Compatibility report** for results on a setup and **Bug report** for a
reproducible defect in a workflow. Link related issues when there is overlap.
[Compatibility report](https://github.com/pookie421/tidelight-os/issues/new?template=02-compatibility.yml) ·
[Bug report](https://github.com/pookie421/tidelight-os/issues/new?template=01-bug.yml)
