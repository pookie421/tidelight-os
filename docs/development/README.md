# Development guide

Tidelight OS 1.1 combines a pinned Xubuntu image with a small set of Tidelight desktop files. You can review or change most of those files on a Linux or macOS host. Use an x86-64 Linux guest for interactive desktop tests.

| Guide | Use it to |
| --- | --- |
| [Architecture and source map](architecture.md) | Find the code for the image, desktop, Welcome, and app launchers. |
| [Build the ISO](build.md) | Prepare a host, check a patch, and build a bootable image. |
| [Debug the image or desktop](debugging.md) | Collect evidence for an installer, image, or first-login problem. |
| [Release operations](releasing.md) | Review the build, record evidence, and prepare distribution files. |
| [Technical decisions](decisions.md) | Understand the tradeoffs already in the source. |
| [Test the desktop](../testing/README.md) | Run a VM or hardware test and share a report. |
| [Roadmap](../roadmap/README.md) | Find the planned work and the evidence needed to ship it. |

For a first change, pick one behavior, locate its source using the map, and run the checks for that type of change. If it affects the installed desktop, test with a fresh account. If it affects how files reach the installed system, build an ISO and test a fresh installation.
