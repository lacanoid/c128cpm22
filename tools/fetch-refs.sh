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

# fetchraw dir base-url, then "file sha256" lines on stdin: single files
# (RomWBW is too big to clone for two folders)
fetchraw() {
    local dir=refs/$1 base=$2 f sum
    mkdir -p "$dir"
    while read -r f sum; do
        [ -n "$f" ] || continue
        if [ -f "$dir/$f" ] && [ "$(shasum -a 256 "$dir/$f" | cut -d' ' -f1)" = "$sum" ]; then
            continue
        fi
        curl -fsS -m 120 -o "$dir/$f" "$base/$f"
        if [ "$(shasum -a 256 "$dir/$f" | cut -d' ' -f1)" != "$sum" ]; then
            echo "$dir/$f: checksum mismatch" >&2
            exit 1
        fi
    done
    echo "$dir: ok"
}

# refs/zsystem: ZSDOS 1.1 (GPL v2+, its readme and license.txt) and ZCPR
# 1.0, from RomWBW at a pinned commit, for the Z80 build (docs/ZSYSTEM.md)
RWBW=https://raw.githubusercontent.com/wwarthen/RomWBW/6ac9b1f9ab553b167e269ef02a7fc84b830b4075/Source
fetchraw zsystem/zsdos $RWBW/ZSDOS <<'EOF'
zsdos.z80   7c6310055d76db5a1e415507a7c90bba008c5eeee81010d1fdeecc68efd0b1a4
zsdos.lib   3ec1fd24034a2f68984588f9450f43c1134faf07c6c85ef10f3a796fdf082a3b
license.txt 1b2a567f289f66a143c56353e7b3d4fa5862514a5e3c5cfdf8b02ee5e5aaa953
readme      049c2ab1369aff790796e39184e3134aaf1a811aec31ce3108a71f25076f1c34
Makefile    f6606f55d2a8ab9d92741ba8d13e591c4bf88b3db3b77de20959461529715c71
Build.cmd   dba02f1c5314865537e7062d141b313c81f522ae9ad95897e7abd1de387d2c38
EOF
fetchraw zsystem/zcpr $RWBW/ZCPR <<'EOF'
zcpr.asm    82ffd92be626fc21de6cc3db58c7fc27b0682adc5fefa8993ed56afe741d014c
zcpr.doc    ddc282c185d1d72f71d7261e3ef9e40b7c97382f119218bcb0adc07c8c06cdd4
bdloc.asm   c4c92ec33dce4aa9f7cef838e507666f267918b836e719db01418c7848ad7469
Makefile    bd4bdb1650b8e7b7e3a7b85d92eac73ba2041cfe7b45bf7ca9f3f189bd9e5393
Build.cmd   95b5835104e27931df72a2f70a406f2c18996b60b7012219320519d784ff9fb2
EOF

fetch cpm22    https://github.com/brouhaha/cpm22.git     01018abbccce0bdf4874b0b2ed1a048c5fcc2987
fetch c128cpm  https://github.com/csoren/c128cpm.git     bf6a9c4498afe5ef50dce6ee124b65a02b75c117
fetch sonido64 https://github.com/lacanoid/sonido64.git  b7aea46d43bdaea3d1873bc5bfe2421900c52dc9
fetchzip cpm22bin http://www.cpm.z80.de/download/cpm22-b.zip 88735cca77e786505f53a63746ddbc5ca221eda79fd822fde5dc9f00a5bfba6f
