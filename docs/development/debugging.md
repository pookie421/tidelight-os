# Debug an image or desktop change

Start with the failed stage and collect the smallest evidence that identifies it. For guest-side commands, use a Tidelight VM and retain a snapshot if you might change its settings.

## Image build and boot

| Symptom | What to check |
| --- | --- |
| `Required build tool is missing` | Check that the reported executable is on your PATH. Homebrew's `squashfs` and Debian's `squashfs-tools` both provide `mksquashfs` and `unsquashfs`. |
| The base ISO fails verification | Compare its exact filename, size, and SHA-256 with the [pinned build values](../../scripts/build-iso.sh). A different Xubuntu point release will fail the check. |
| Output ISO or checksum already exists | Choose a new path with `--output`. Keep the failed command and output name in the report. |
| The upstream layout is unexpected | Extract the relevant file using xorriso and compare it with the expectations in [prepare.py](../../image/prepare.py). The installer relies on the layer names and inherited source IDs. |
| The screen goes blank after GRUB | Try the **Tidelight OS (safe graphics)** boot entry. Record the VM display adapter or physical GPU, boot mode, and last message from safe graphics. |
| Boot stalls only with USB media | Check the downloaded ISO's SHA-256 and verify the image was written as a disk image. Record the image writer and firmware mode. |

Use these commands from the repository to inspect a completed image:

```sh
xorriso -indev dist/tidelight-os-amd64.iso \
  -report_el_torito plain -report_system_area plain
python3 image/prepare.py verify-disk-geometry dist/tidelight-os-amd64.iso
python3 image/prepare.py upstream-files
```

The GRUB entries should include the regular and safe graphics boot paths. To inspect the installer catalog without mounting the image, extract it to a new temporary directory:

```sh
tidelight_inspect=$(mktemp -d)
xorriso -indev dist/tidelight-os-amd64.iso -osirrox on \
  -extract /casper/install-sources.yaml "$tidelight_inspect/install-sources.yaml"
cat "$tidelight_inspect/install-sources.yaml"
```

For a desktop file that appears only in the live session, inspect the chosen install profile and the matching Tidelight SquashFS. Compare [the three layer names](architecture.md#how-files-reach-the-desktop). On the installed system, check whether the file is under `/etc/skel` or a global directory. An account created before the change keeps its existing configuration.

## First login, launchers, and preferences

```sh
uname -r
printf '%s\n' "$XDG_CURRENT_DESKTOP" "$XDG_SESSION_TYPE"
command -v tidelight-welcome update-manager synaptic-pkexec
xfconf-query -c xfce4-panel -l
xfconf-query -c xsettings -p /Net/ThemeName
xrandr --listactivemonitors
```

Run these commands from a terminal inside the graphical guest. Start Welcome manually with `tidelight-welcome`. To reproduce first-login behavior, create a fresh test user, or sign in to a fresh VM installation. `tidelight-welcome --first-run` obeys the configuration markers, so it can exit immediately for a user who has already seen Welcome.

For a browser problem, run `xdg-mime query default x-scheme-handler/https` and then invoke `/usr/lib/tidelight/open-browser` from a graphical terminal. For a Software launcher problem, try `/usr/lib/tidelight/open-software` and note which app opens or which error appears. Include whether you used the live desktop, Minimal, or Desktop option.

For a wallpaper problem, compare `xfconf-query -c xfce4-desktop -lv` with the output of `xrandr --listactivemonitors`. Record whether the issue affects a new monitor or a saved wallpaper. The helper seeds paths only for X11 and leaves a configured `last-image` in place.

## Include a useful failure report

- The exact ISO SHA-256 or source commit, the environment, and whether the issue is reproducible.
- The path through the live desktop or installer and the steps from a fresh test user if relevant.
- What you expected, what appeared, and any focused log excerpt or screenshot.
- Firmware mode and display adapter for boot issues. Include the install profile and whether the guest was offline for installer issues.

If journal access is available, `journalctl -b -p warning` shows warnings from the current boot. For installation failures, inspect `/var/log/installer/` when the installer has written logs there. Review any output before sharing it and remove account names, hostnames, network names, and credentials.
