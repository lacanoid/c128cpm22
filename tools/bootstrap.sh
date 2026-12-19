#!/usr/bin/env bash
# bootstrap.sh - install or build the toolchain (macOS with Homebrew, or Linux).
#
#   asl, p2bin   Macroassembler AS: Z80 BIOS, and the DRI 8080 sources
#                (built from source into tools/bin: no Homebrew formula)
#   ca65, ld65   cc65: the 8502 side (boot sector, later BIOS8502)
#   x128, c1541  VICE: run and inspect disk images
#   python3      tools/mkd64.py and the tests (standard library only)
set -euo pipefail
cd "$(dirname "$0")/.."
ROOT=$PWD

# asl from the asl-releases mirror, pinned (dev/cjs/current is the branch
# its maintainer tests on Linux; the Makefile.def comes from main)
ASL_URL=https://github.com/Macroassembler-AS/asl-releases.git
ASL_SRC_REV=d3e06c2473a87bba1daa7110953a03cc7ab9a395     # dev/cjs/current
ASL_DEF_REV=8c9f87fc8e478ba256235453a03a52de92af8915     # main

say() { printf '\n== %s\n' "$*"; }

os=$(uname -s)
if [ "$os" = Darwin ]; then
    command -v brew >/dev/null || { echo "Homebrew is needed: https://brew.sh"; exit 1; }
    say "Homebrew packages: cc65, make (GNU make for building asl)"
    brew list cc65 >/dev/null 2>&1 || brew install cc65
    brew list make >/dev/null 2>&1 || brew install make
    MAKE_CMD=gmake
    if ! command -v x128 >/dev/null; then
        say "VICE not found on PATH"
        echo "Install it with:  brew install --cask vice"
        echo "then put its tools on PATH, e.g. (path depends on the version):"
        echo "  export PATH=\"/Applications/vice-arm64-gtk3-3.9/bin:\$PATH\""
        echo "or run make with X128=/path/to/x128 C1541=/path/to/c1541"
    fi
else
    MAKE_CMD=make
    for t in ca65 ld65 x128 c1541 python3 gcc; do
        command -v $t >/dev/null || echo "missing: $t  (Debian/Ubuntu: apt install cc65 vice python3 build-essential)"
    done
fi

if [ -x tools/bin/asl ] && [ -x tools/bin/p2bin ]; then
    say "asl already built: $(tools/bin/asl -version 2>/dev/null | head -1 || echo tools/bin/asl)"
    exit 0
fi

say "Building asl (Macroassembler AS) into tools/bin"
rm -rf tools/asl-src
git init -q tools/asl-src
git -C tools/asl-src remote add origin "$ASL_URL"
git -C tools/asl-src fetch -q --depth 1 origin "$ASL_SRC_REV"
git -C tools/asl-src checkout -q FETCH_HEAD
if [ ! -f tools/asl-src/Makefile.def ]; then
    git -C tools/asl-src fetch -q --depth 1 origin "$ASL_DEF_REV"
    git -C tools/asl-src show FETCH_HEAD:Makefile.def > tools/asl-src/Makefile.def
fi
if [ "$os" = Darwin ]; then
    # clang answers to gcc on macOS, but say so plainly
    sed -i.bak 's/^CC = gcc/CC = cc/' tools/asl-src/Makefile.def
fi

jobs=$(getconf _NPROCESSORS_ONLN 2>/dev/null || echo 2)
( cd tools/asl-src && { $MAKE_CMD -j"$jobs" binaries || $MAKE_CMD -j"$jobs"; } )

mkdir -p tools/bin
for b in asl p2bin plist p2hex; do
    [ -x tools/asl-src/$b ] && cp tools/asl-src/$b tools/bin/
done
# message files, if this asl has them (newer ones compile them in)
for m in tools/asl-src/*.msg; do
    [ -e "$m" ] && cp "$m" tools/bin/
done
[ -x tools/bin/asl ] || { echo "asl did not build: see tools/asl-src"; exit 1; }

say "Done. Check with:  make && make test"
echo "AS_MSGPATH is set by the Makefile; to use asl by hand:"
echo "  export AS_MSGPATH=$ROOT/tools/bin"
