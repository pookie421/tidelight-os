#!/bin/sh
# Exercise the first-login policy without changing a real X11 profile.
set -eu
work=$(mktemp -d)
trap 'rm -f "$work/xfce4/xfconf/xfce-perchannel-xml/xfwm4.xml" "$work/xrandr" "$work/xfconf-query" "$work/changes" "$work/xfce4/xfconf/xfce-perchannel-xml/xsettings.xml" "$work/scale-greeter" "$work/use-hidpi" "$work/session"; rmdir "$work/xfce4/xfconf/xfce-perchannel-xml" "$work/xfce4/xfconf" "$work/xfce4" "$work"' EXIT
mkdir -p "$work/xfce4/xfconf/xfce-perchannel-xml"
cat > "$work/xrandr" <<'MOCK'
#!/bin/sh
printf '%s\n' "$OUTPUTS"
MOCK
cat > "$work/xfconf-query" <<'MOCK'
#!/bin/sh
echo "$*" >> "$XDG_CONFIG_HOME/changes"
MOCK
chmod +x "$work/xrandr" "$work/xfconf-query"
export PATH="$work:$PATH" DISPLAY=:0 XDG_SESSION_TYPE=x11 XDG_CONFIG_HOME="$work"
seed=overlay/usr/lib/tidelight/seed-display
large=' 0: +*eDP-1 3840/600x2160/340+0+0 eDP-1'
small=' 1: +DP-2 1920/520x1080/290+3840+0 DP-2'
# Exercise the session chain without invoking the host's D-Bus wrapper.
greeter="$work/scale-greeter"
cp overlay/usr/lib/tidelight/use-hidpi "$work/"
sed 's|/usr/lib/lightdm/lightdm-greeter-session|"${0%/*}/session"|g' \
    overlay/usr/lib/tidelight/scale-greeter > "$greeter"
printf '%s\n' '#!/bin/sh' 'printf "session "' 'exec "$@"' > "$work/session"
chmod +x "$greeter" "$work/session"
grep -qx "greeter-wrapper=/usr/lib/tidelight/scale-greeter" \
    overlay/etc/lightdm/lightdm.conf.d/90-tidelight-display.conf
unset GDK_SCALE XCURSOR_SIZE
probe='printf "%s %s %s" "${GDK_SCALE:-1}" "${XCURSOR_SIZE:-default}" "$1"'
[ "$(OUTPUTS="$large" "$greeter" sh -c "$probe" test 'one argument')" = "session 2 48 one argument" ]
chmod -x "$work/session"
[ "$(OUTPUTS="$small" "$greeter" sh -c "$probe" test ok)" = "1 default ok" ]
[ "$(OUTPUTS="$large
$small" "$greeter" sh -c "$probe" test ok)" = "1 default ok" ]
[ "$(OUTPUTS="" "$greeter" sh -c "$probe" test ok)" = "1 default ok" ]
[ "$(GDK_SCALE=1 OUTPUTS="$large" "$greeter" sh -c "$probe" test ok)" = "1 default ok" ]
OUTPUTS="$small" "$seed"
OUTPUTS="$large
$small" "$seed"
[ ! -e "$work/changes" ]
OUTPUTS="$large" "$seed"
grep -q '/Gdk/WindowScalingFactor .* -s 2$' "$work/changes"
grep -q '/general/theme .* -s Tidelight-HiDPI$' "$work/changes"
grep -q '/general/margin_top .* -s 116$' "$work/changes"
: > "$work/xfce4/xfconf/xfce-perchannel-xml/xfwm4.xml"
: > "$work/changes"
OUTPUTS="$large" "$seed"
if grep -q '/general/theme' "$work/changes"; then exit 1; fi
: > "$work/xfce4/xfconf/xfce-perchannel-xml/xsettings.xml"
: > "$work/changes"
OUTPUTS="$large" "$seed"
[ ! -s "$work/changes" ]

# Exercise the mode switch using a mock display and a disposable settings store.
cat > "$work/xfconf-query" <<'MOCK'
#!/bin/sh
case "$2" in
    xsettings) printf '%s\n' "$THEME" ;;
    xfce4-desktop)
        case "$4" in
            /backdrop/screen0/monitoreDP-1/workspace0/last-image) ;;
            *) exit 2 ;;
        esac
        if [ "$#" -eq 4 ]; then
            [ -n "$CURRENT" ] || exit 1
            printf '%s\n' "$CURRENT"
        else
            printf '%s\n' "$*" >> "$XDG_CONFIG_HOME/changes"
        fi ;;
    *) exit 2 ;;
esac
MOCK
wallpapers="$PWD/overlay/usr/share/backgrounds/tidelight"
wallpaper_seed() {
    sed -e 's|=/usr/share/backgrounds/tidelight/|="$WALLPAPERS"/|' \
        -e 's|^hd=.*|hd="$HD"|' overlay/usr/lib/tidelight/seed-wallpaper |
        WALLPAPERS="$wallpapers" HD="${4:-$wallpapers/../tidelight}" THEME="$1" CURRENT="$2" OUTPUTS="${3:-$large}" sh
}
wallpaper_seed Tidelight ""
grep -Fq -- "-n -t string -s $wallpapers/prism.jpg" "$work/changes"
: > "$work/changes"
wallpaper_seed Tidelight-Light "$wallpapers/prism.jpg"
grep -Fq -- "-s $wallpapers/prism-light.jpg" "$work/changes"
: > "$work/changes"
wallpaper_seed Tidelight "$wallpapers/prism-light.jpg"
grep -Fq -- "-s $wallpapers/prism.jpg" "$work/changes"
: > "$work/changes"
wallpaper_seed Tidelight-Light "/home/test/Custom Image.jpg"
wallpaper_seed Tidelight "$wallpapers/prism.jpg"
[ ! -s "$work/changes" ]

# Use distinct paths to the same fixtures for the package's smaller copies.
hd="$wallpapers/../tidelight"
standard=' 0: +*eDP-1 1280/300x800/190+0+0 eDP-1'
wallpaper_seed Tidelight-Light "$wallpapers/prism.jpg" "$standard"
grep -Fq -- "-s $hd/prism-light.jpg" "$work/changes"
: > "$work/changes"
wallpaper_seed Tidelight "$hd/prism-light.jpg" "$standard"
grep -Fq -- "-s $hd/prism.jpg" "$work/changes"
: > "$work/changes"
wallpaper_seed Tidelight "$hd/prism.jpg" "$large"
grep -Fq -- "-s $wallpapers/prism.jpg" "$work/changes"
: > "$work/changes"
wallpaper_seed Tidelight-Light "$wallpapers/prism.jpg" "$standard" "$work/missing"
grep -Fq -- "-s $wallpapers/prism-light.jpg" "$work/changes"
: > "$work/changes"
wallpaper_seed Tidelight-Light "/home/test/Custom Image.jpg" "$standard"
wallpaper_seed Tidelight-Light "$hd/prism-light.jpg" "$standard"
[ ! -s "$work/changes" ]
