#!/bin/sh
# Build for the host CPU baseline. Only the Linux amd64 build enters the ISO.
set -eu
source_dir=$(dirname "$0")/../native
output=${1:?pass an output file}
set -- -std=c++17 -O3 -fPIC -fno-exceptions -fno-rtti -Wall -Wextra -Werror
case $(uname -s) in
    Darwin) set -- "$@" -dynamiclib ;;
    Linux) set -- "$@" -shared -Wl,-z,defs,-z,relro,-z,now,--as-needed ;;
    *) echo "Unsupported native build host" >&2; exit 1 ;;
esac
exec c++ "$@" "$source_dir/desktop.cpp" -o "$output"
