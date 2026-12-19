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
# X128 picks the binary (default: x128 on PATH). VICE_TIMEOUT (seconds,
# default 180) kills an x128 that has not quit by then.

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

# x128 exits with status 1 when the cycle limit ends it: that is success.
# Watchdog: if it is still running after VICE_TIMEOUT seconds (default
# 180), it is killed, so no background x128 is ever left behind.
timeout=${VICE_TIMEOUT:-180}
# VICE_OPTS: more x128 options (e.g. -dos1581 ROM, -drive8type 1541),
# word-split, after ours so they win
# shellcheck disable=SC2086
SDL_MAC_BACKGROUND_APP=1 "$x128" -default -80col -warp \
    -drive8type 1581 $VICE_OPTS -8 "$img" \
    -limitcycles "$cycles" -exitscreenshot "$out" >/dev/null 2>&1 &
pid=$!
# bin/x128 may be a wrapper that starts the real x128 detached (VICE.app
# on macOS): find it by this run's screenshot path, which only it has
stop() { pkill -$1 -f -- "-exitscreenshot $out" 2>/dev/null; kill -$1 $pid 2>/dev/null; }
trap 'stop TERM' EXIT INT TERM
n=0
while kill -0 $pid 2>/dev/null; do
    if [ $n -ge "$timeout" ]; then
        echo "$0: x128 still running after ${timeout}s: killed" >&2
        stop TERM; sleep 1; stop KILL || true
        break
    fi
    sleep 1; n=$((n + 1))
done
wait $pid 2>/dev/null || true
# the wrapper may return before the real x128 ends: wait for that too
while pgrep -f -- "-exitscreenshot $out" >/dev/null; do
    if [ $n -ge "$timeout" ]; then
        echo "$0: x128 still running after ${timeout}s: killed" >&2
        stop TERM; sleep 1; stop KILL || true
        break
    fi
    sleep 1; n=$((n + 1))
done
trap - EXIT INT TERM

[ -s "$out" ] || { echo "$0: no screenshot from $x128" >&2; exit 1; }
echo "$out"
