# Debug an image or desktop change

Start with the failing stage. Use a disposable Tidelight VM for boot,
installer, and desktop debugging.

## Image build and boot

| Symptom | What to check |
| --- | --- |
| The builder rejects its host | Use an amd64 Ubuntu 26.04 guest or host with root access and install the [build tools](build.md#install-build-tools). |
| Archive bootstrap or a package install fails | Check the first failing package or download and confirm that the build host can reach the archive. Keep the failing command output. |
| Output ISO or checksum already exists | Choose a new path with `--output` and retain both the old ISO and its sidecar. |
| The display goes blank after GRUB | Select **Try or install Tidelight OS 2.6 Beta 4 (X11 safe graphics)**. Record the display adapter, firmware mode, and last visible message. |
| Boot fails only with USB media | Verify the ISO checksum and confirm that your writer copied it as a disk image. Record the writer, firmware mode, and Secure Boot setting. |

Inspect a completed image without mounting it.

```sh
xorriso -indev dist/tidelight-os-2.6-beta2-amd64.iso \
  -report_el_torito plain -report_system_area plain
```

In the live session, run `lsblk` to see disks before starting an installation.
Record the exact Calamares stage and message on failure. Check the current
boot journal and any log provided by the installer. Use a second virtual
disk with expendable data when verifying the installer leaves unselected
disks intact.

## Session, apps, and settings

Run these commands in the affected VM or desktop session.

```sh
cat /etc/os-release
uname -r
printf '%s\n' "$XDG_CURRENT_DESKTOP" "$XDG_SESSION_TYPE"
xfconf-query -c xfce4-panel -l
xfconf-query -c xsettings -p /Net/ThemeName
xrandr --listactivemonitors
```

- Use a fresh user to test the Hub's first-run launch and Tidelight
  session defaults. Launch it again from **Applications** to test later use.
- For a browser problem, run `xdg-mime query default x-scheme-handler/https`
  and invoke `/usr/lib/tidelight/open-browser` from a graphical terminal.
- For a Software problem, reproduce it with the relevant network state
  and note whether package search, authorization, or the transaction
  failed. Inspect the PackageKit service log with
  `journalctl -b -u packagekit` when journal access is available.
- For a wallpaper problem, compare `xfconf-query -c xfce4-desktop -lv`
  and `xrandr --listactivemonitors`. Record whether the failure involves a
  newly attached monitor or an existing background.

## Include a useful failure report

Write down the ISO digest or commit, whether you booted live or from the
installed disk, your firmware and display setup, and the smallest exact steps
to repeat the problem. Include a screenshot or a focused excerpt from
`journalctl -b -p warning --no-pager` when it helps. Remove account names,
hostnames, network names, and credentials before posting.
[Report template](../testing/report-template.md)
