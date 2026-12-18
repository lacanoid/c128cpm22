#!/bin/sh
# vicetest.sh - boot a disk image in VICE x128 unattended, save the screen
#
#   tools/vicetest.sh IMAGE.d81 OUT.png [CYCLES]
#
# Runs x128 (a 1581 on drive 8, 80 columns, warp) for CYCLES 8502 cycles
# (default 40000000, about 40 s of C128 time), then x128 quits and saves
# the VDC screen to OUT.png. On macOS it runs as a background app
# (SDL_MAC_BACKGROUND_APP), so its window does not take the focus.
#
# The VDC cursor blinks: a screenshot may catch it off.
# X128 picks the binary (default: x128 on PATH).

set -e
[ $# -ge 2 ] || { echo "usage: $0 IMAGE OUT.png [CYCLES]" >&2; exit 2; }
img=$1
out=$2
cycles=${3:-40000000}
x128=${X128:-x128}

abs() { case $1 in /*) echo "$1" ;; *) echo "$PWD/$1" ;; esac; }
img=$(abs "$img")
out=$(abs "$out")
rm -f "$out"

# x128 exits with status 1 when the cycle limit ends it: that is success
SDL_MAC_BACKGROUND_APP=1 "$x128" -default -80col -warp \
    -drive8type 1581 -8 "$img" \
    -limitcycles "$cycles" -exitscreenshot "$out" >/dev/null 2>&1 || true

[ -s "$out" ] || { echo "$0: no screenshot from $x128" >&2; exit 1; }
echo "$out"
