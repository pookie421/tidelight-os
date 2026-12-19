#!/bin/sh
# Apply after Casper is configured, before building the live initramfs.
set -eu
# Leave BUILD_SYSTEM intact. Casper uses it to set modprobe options.
sed -i -e 's/^export USERNAME=.*/export USERNAME="tidelight"/' \
       -e 's/^export USERFULLNAME=.*/export USERFULLNAME="Tidelight"/' \
       -e 's/^export HOST=.*/export HOST="tidelight"/' \
       -e 's/^# export FLAVOUR=.*/export FLAVOUR="tidelight"/' "$1/etc/casper.conf"
