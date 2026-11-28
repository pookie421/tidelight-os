# Code and builds

The current image layers Tidelight files onto the Xubuntu installer and
desktop. Find the entry point for your change in the table below.

| Area | Where to start |
| --- | --- |
| Welcome window | [GTK 3 app](../../overlay/usr/local/bin/tidelight-welcome) and [app styles](../../overlay/usr/share/tidelight/welcome.css) |
| Opening the browser or package manager | [Desktop helpers](../../overlay/usr/lib/tidelight) |
| Menus, dock, keyboard shortcuts, and default appearance | [Xfce defaults](../../overlay/etc/skel/.config/xfce4) |
| Window decorations and GTK theme | [Tidelight theme](../../overlay/usr/share/themes/Tidelight) |
| Source image verification, build, and publication | [Build script](../../scripts/build-iso.sh) and [image preparation](../../image/prepare.py) |

Read the architecture and build documentation before changing the upstream
input, image layout, or installer profiles.
[Architecture](../development/architecture.md) · [Build guide](../development/build.md)

## Check a change locally

From the repository root, run the lightweight checks. They can run without
downloading the base ISO.

```sh
./scripts/check.sh
```

After changes to an app or desktop defaults, test the affected action on a
Tidelight VM. Use a new account or a fresh VM snapshot for new-user defaults
under `overlay/etc/skel/`, which are copied when the account is created.
Test both an offline session and the applicable install profiles when
changing a software or browser fallback.

After an image or installer change, build a new ISO and boot it in a VM.
Confirm that the target boot mode starts and visit every install path your
change affects. Include the exact build command, version, install profile,
and VM configuration in the pull request.
[Build guide](../development/build.md) · [Testing guide](testing.md)

## Make a focused change

- Keep launchers, keyboard shortcuts, and help text in sync when you change
  a visible action.
- Use existing Ubuntu and Xfce tools where they provide the needed behavior.
  Document the dependency and how the action behaves if it is absent.
- Preserve the ability to build as an ordinary user on Linux and macOS.
  Explain any new build dependency in the build guide.
- If a fix belongs to Ubuntu or Xfce, include the upstream issue or patch in
  your Tidelight report when you have one.

For a new default app, a dependency that changes the ISO, or a change that
affects user settings across upgrades, share the impact in a proposal before
implementing it. [Feature proposal](https://github.com/pookie421/tidelight-os/issues/new?template=05-proposal.yml)
