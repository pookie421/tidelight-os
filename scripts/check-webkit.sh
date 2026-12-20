#!/bin/sh
# Run after apt-get update in the target root, before APT lists are cleaned.
set -eu
export LC_ALL=C
for pkg in libwebkit2gtk-4.1-0 libjavascriptcoregtk-4.1-0; do
    installed=$(dpkg-query -W -f='${Version}' "$pkg")
    candidate=$(apt-cache policy "$pkg" | awk '/Candidate:/ {print $2}')
    security=$(apt-cache madison "$pkg" | awk '/resolute-security\// {print $3; exit}')
    if [ -z "$security" ] || [ "$candidate" != "$installed" ] ||
        ! dpkg --compare-versions "$installed" ge "$security"; then
        echo "$pkg: installed $installed, candidate $candidate, security $security" >&2
        exit 1
    fi
    echo "$pkg $installed covers security archive $security"
done
