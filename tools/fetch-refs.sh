#!/usr/bin/env bash
# fetch-refs.sh - reference sources into refs/, at pinned commits.
# refs/ is not committed (see .gitignore); run this after cloning.
#
#   refs/cpm22     DRI CP/M 2.2 CCP + BDOS, reformatted for AS (asl);
#                  verified to assemble to the original binaries
#   refs/c128cpm   Commodore's C128 CP/M 3 BIOS sources (cx*.asm,
#                  cxequ.lib, fast8502.asm): the hardware reference
#   refs/sonido64  xdos64's docs and code: the REU's EBR (docs/XDOS.md)
#   refs/cpm22bin  DRI's CP/M 2.2 distribution disk (cpm.z80.de,
#                  cpm22-b.zip, the Xerox 1800 one): PIP, STAT, ED, ASM,
#                  LOAD, DDT, SUBMIT, XSUB, DUMP for the system disk.
#                  DRDOS, Inc. allows use and redistribution (2022:
#                  http://www.cpm.z80.de/license.html)
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p refs

fetch() {  # name url commit
    local name=$1 url=$2 rev=$3 dir=refs/$1
    if [ -d "$dir/.git" ] && [ "$(git -C "$dir" rev-parse HEAD)" = "$rev" ]; then
        echo "refs/$name: up to date ($rev)"
        return
    fi
    rm -rf "$dir"
    git init -q "$dir"
    git -C "$dir" remote add origin "$url"
    git -C "$dir" fetch -q --depth 1 origin "$rev"
    git -C "$dir" checkout -q FETCH_HEAD
    echo "refs/$name: $rev"
}

fetchzip() {  # name url sha256
    local name=$1 url=$2 sum=$3 dir=refs/$1 zip=refs/$1.zip
    if [ -f "$dir/.sha256" ] && [ "$(cat "$dir/.sha256")" = "$sum" ]; then
        echo "refs/$name: up to date ($sum)"
        return
    fi
    curl -fsS -m 120 -o "$zip" "$url"
    if [ "$(shasum -a 256 "$zip" | cut -d' ' -f1)" != "$sum" ]; then
        echo "refs/$name: $url: checksum mismatch" >&2
        exit 1
    fi
    rm -rf "$dir"
    mkdir -p "$dir"
    unzip -q -o "$zip" -d "$dir"
    rm "$zip"
    echo "$sum" > "$dir/.sha256"
    echo "refs/$name: $sum"
}

fetch cpm22    https://github.com/brouhaha/cpm22.git     01018abbccce0bdf4874b0b2ed1a048c5fcc2987
fetch c128cpm  https://github.com/csoren/c128cpm.git     bf6a9c4498afe5ef50dce6ee124b65a02b75c117
fetch sonido64 https://github.com/lacanoid/sonido64.git  b7aea46d43bdaea3d1873bc5bfe2421900c52dc9
fetchzip cpm22bin http://www.cpm.z80.de/download/cpm22-b.zip 88735cca77e786505f53a63746ddbc5ca221eda79fd822fde5dc9f00a5bfba6f
