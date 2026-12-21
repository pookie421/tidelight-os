# Code and builds

The 2.6 Beta 3 image combines Ubuntu archive packages with Tidelight's
installer, desktop apps, configuration, and artwork.

| Area | Where to start |
| --- | --- |
| Hub, Software, and application launcher | [Desktop app entry points](../../overlay/usr/bin/) |
| Browser and other runtime helpers | [Desktop helpers](../../overlay/usr/lib/tidelight/) |
| Taskbar, shortcuts, and default appearance | [Tidelight desktop settings](../../overlay/etc/xdg/xdg-tidelight/) |
| Window decorations and GTK theme | [Tidelight theme](../../overlay/usr/share/themes/Tidelight/) |
| Archive input, installer, and ISO output | [Build script](../../scripts/build-iso.sh) and [image tools](../../image/) |

[Architecture](../development/architecture.md) · [Build guide](../development/build.md)

## Check a change locally

Run the checks from the repository root. They need neither an image build
nor access to Ubuntu's archive.

```sh
./scripts/check.sh
```

Test desktop changes in a Tidelight VM. Use a new account or restore a fresh
snapshot to test the defaults. For Software and browser changes, exercise
the online, offline, and cancellation paths where they apply.

After an image or installer change, build a new ISO and boot it in a VM.
Run the affected live and fresh installation paths. Include the build
command, version, ISO digest, firmware, and VM configuration in the pull
request. [Build guide](../development/build.md) · [Testing guide](testing.md)

## Make a focused change

- Keep launcher labels, shortcuts, and help text in sync when changing
  a visible action.
- Use the system's existing interfaces for privileged work. Document
  dependencies and how a feature handles a missing service.
- Record new build dependencies in the build guide.
- Link an upstream issue or patch when a fix belongs in an included package.

For a new default app, a dependency that changes the ISO, or a change that
affects existing user settings, describe the impact in the proposal.
[Feature proposal](https://github.com/pookie421/tidelight-os/issues/new?template=05-proposal.yml)
