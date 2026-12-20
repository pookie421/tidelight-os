#!/usr/bin/env bash
set -euo pipefail
src=$(cd "$(dirname "$0")/../native/apps" && pwd)
out=${1:?pass an output directory}
mkdir -p "$out"
apps=(files editor terminal preview web calculator screenshot)
if [[ ${2:-} == --tests ]]; then
    apps=("${@:3}")
fi
for app in "${apps[@]}"; do
    source=("$src/$app.cpp")
    if [[ ${2:-} == --tests ]]; then
        source=("-DTEST_$app" "$src/../tests/gui.cpp")
    fi
    modules=(gtk+-3.0)
    case $app in
        editor) modules+=(gtksourceview-4) ;;
        terminal) modules+=(vte-2.91) ;;
        preview) modules+=(poppler-glib) ;;
        web) modules+=(webkit2gtk-4.1) ;;
    esac
    flags=$(pkg-config --cflags --libs "${modules[@]}")
    # pkg-config emits individual compiler and linker arguments.
    # shellcheck disable=SC2086
    c++ -std=c++17 -O2 -Wall -Wextra -Wno-deprecated-declarations -fPIE -pie \
        -fstack-protector-strong -D_FORTIFY_SOURCE=2 -Wl,-z,relro,-z,now,--as-needed \
        "${source[@]}" $flags -o "$out/tidelight-$app"
done
