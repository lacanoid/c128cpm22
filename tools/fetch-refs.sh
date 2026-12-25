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
#   refs/macbin    DRI's MAC 8080 macro assembler with Z80.LIB and its
#                  other macro libraries (cpm.z80.de, mac-b.zip)
#   refs/zsidbin   DRI's ZSID 1.4 Z80 debugger (cpm.z80.de, zsid14.zip);
#                  same licence as cpm22bin
#   refs/samarux   SamaruX 3.01, a Unix-like shell and tools for CP/M
#                  (Z80) by Miguel Garcia / FloppySoftware, GPL-2.0
#                  (copying.txt): github.com/MiguelVis/samarux
#   refs/fonts     8x8 fonts for the language sets (tools/mkfn1.py):
#                  font8x8 by Daniel Hepper (public domain,
#                  github.com/dhepper/font8x8) and three Linux console
#                  fonts of kbd 2.9.0 (GPL; sources.debian.org)
#   refs/te        TE 1.73, Miguel Garcia's text editor (GPL-2, copying.txt)
#   refs/kcalc     KCalc-CPM, refs/cpmcal cal, refs/cwordle cwordle:
#                  Kevin Boone (GPL-3)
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

# refs/zsystem/tools: the ZSDOS 1.1 distribution's programs and docs
# (RomWBW's ZSDOS disk, Source/Images/d_zsdos/u0, plus COPY and ZXD and
# the two manuals), GPL as ZSDOS; the file name is the path's last part
RWBWROOT=https://raw.githubusercontent.com/wwarthen/RomWBW/6ac9b1f9ab553b167e269ef02a7fc84b830b4075

# refs/drilink: DRI's RMAC (relocating assembler), LINK (LINK-80 1.3)
# and XREF, from RomWBW's CP/M 2.2 disk (cpm.z80.de has only their
# manuals); same licence as cpm22bin
fetchraw drilink $RWBW/Images/d_cpm22/u0 <<'EOF'
RMAC.COM    5c01292193715ab951c4863788b22b8b5dcc4a364324a2b8fe9b83b032be80c4
LINK.COM    714115910168df0900a41698551d518c921fe8329dae78378756f2445a4dc175
XREF.COM    75bb1b8cb9aa6474583b02befe6d31fb476c11109ee034a34f8eb737e13ced7a
EOF

fetchtools() {
    local dir=refs/zsystem/tools p sum f
    mkdir -p "$dir"
    while read -r p sum; do
        [ -n "$p" ] || continue
        f=$dir/$(basename "$p" | sed 's/%20/ /g')
        if [ -f "$f" ] && [ "$(shasum -a 256 "$f" | cut -d' ' -f1)" = "$sum" ]; then
            continue
        fi
        curl -fsS -m 120 -o "$f" "$RWBWROOT/$p"
        if [ "$(shasum -a 256 "$f" | cut -d' ' -f1)" != "$sum" ]; then
            echo "$f: checksum mismatch" >&2
            exit 1
        fi
    done
    echo "$dir: ok"
}
fetchtools <<'EOF'
Doc/CPM/ZSDOS%20Manual.pdf dbd7290143827f021d1f72316bf1500ed3d3133587e046445d02d3bf2bceab3e
Doc/CPM/ZSDOS%20Programmers%20Manual.pdf b00a20044f0718a3c2ba1b735415d7d54d29d33d9791937b4511e0ed0dacc311
Source/Images/Common/Z/u14/COPY.CFG 8ef4b1004098efd3ffd4de64085ba711b347023465cf6269b9c3bc6116fc47c0
Source/Images/Common/Z/u14/ZXD.CFG fb627471cf5d3b9110da207c5574eb19ff2d13d972c6fcd5f5f871a7693786e2
Source/Images/Common/Z/u15/COPY.COM 0bb5217a4178ac4eba1689b0c2549b2fa44de2be1dbe147f0dbaf35232f1a122
Source/Images/Common/Z/u15/ZXD.COM 43199cc54d0c7ec0011cbf6ce8806e7d1a3dbcdea3ddc04deadd0de2ec24a4d0
Source/Images/d_zsdos/ReadMe.txt 7d70ff62ece52b869f8eff9e1d69f89237a4a7f66eabfacc93f21aa0edda6a4c
Source/Images/d_zsdos/u0/-README.0 4b890b5fe356233e06e229e0e5500f8bd41caf7a8eab1f2696433255c5591944
Source/Images/d_zsdos/u0/BGPATCH.HEX d56dee55088069e5baf99e1e3dd18ad61498919ab936226a9c89c29ea566c7ae
Source/Images/d_zsdos/u0/CLOCKS.DAT ddd2e5fee7d5688e38facf41b8bebb5bc7de101a9aefa59dd3e4d970ef10adff
Source/Images/d_zsdos/u0/COPY.UPD ea5798235edd2e3e6de56331a8a6c889048b5c6797913d23e4c974798e7dd2d0
Source/Images/d_zsdos/u0/DATSWEEP.COM 88fd13435a1a4c6184d7031a448c1bc78e4bd687e1b0f9ce1dfcde9d6e571544
Source/Images/d_zsdos/u0/DSCONFIG.COM d950a784b5848f7703ac4bf08e74f918bcb56adf7c7b12d1570ac9d7002b5de1
Source/Images/d_zsdos/u0/FA16.CFG ea8990b6077cd1ae4db4e99ceb181d7458b824fffb53c3e7f105d7bf5b2ee9a7
Source/Images/d_zsdos/u0/FA16.DOC 7d08bc9a8e5a611e5f55dc4854b59bcc6e9861ee26efe292fafdc603cb4e73aa
Source/Images/d_zsdos/u0/FA16A.FOR fdb3e02162c6b53f0625b4bb66ee687eb78d686148b56cd8cb54d09e0420028d
Source/Images/d_zsdos/u0/FA16CFG.TXT 4f2971e0bbbab5187ceafa59cf464f7441c8c6eb5b5c6227a591e18d8a28849d
Source/Images/d_zsdos/u0/FILEATTR.COM e868531d3ae403d7475ec2f94cc61b894b78938b4fc866b7bf63d04efe7e869d
Source/Images/d_zsdos/u0/FILEDATE.CFG 0fdfbf0710fe4a6512516023a3783534ae67a0cbe883c766286d2ab2db6ce1b8
Source/Images/d_zsdos/u0/FILEDATE.COM 20e658ec852b06b4c16c699de124f2cf068aee26816fdf66edbadffba4b678f2
Source/Images/d_zsdos/u0/INITDIR.CFG fadc79d62a7b19075d0b07fef09a9d0026ca12981426239a15980737edb3614c
Source/Images/d_zsdos/u0/INITDIR.COM f58c38738d6509429354edf11dcddb142288459319e8be78afabb07b5057bab8
Source/Images/d_zsdos/u0/LDDS.COM 6381ee8194e219933e78402641217b5e87a7cdc127cfa201cc9dba0a16a95b97
Source/Images/d_zsdos/u0/LDNZT.COM 115c8073b8f07fb2d985626805b92d2c27badfe04c63f5387103cba602786980
Source/Images/d_zsdos/u0/LDP2D.COM 90216afe24472e925d10c415633d10471b0fb82d7c8cf170b718284f371c8c03
Source/Images/d_zsdos/u0/LICENSE.TXT dffa9644cabd7f7e54057a0aa27edf90cba4c1a8688536dd2dc38442cb5b9053
Source/Images/d_zsdos/u0/PUTBG.COM f2af1ac2182af5d1fa863d69348e94fa6add96dfffa5bad0404406562b7d90b1
Source/Images/d_zsdos/u0/PUTDS.COM c4d97c528affb208d59497a3cae4883f94fcb37a75818cc4f86e6d3e7a83cd5c
Source/Images/d_zsdos/u0/README.1ST 4777793f4e1ee0e361c2596566f62f5815f15a02bcc4f9859526a6e08c6b2b50
Source/Images/d_zsdos/u0/RELOG.COM 9d8733f3cad22d86e1783bd75cd74cfc564b6d750a6b28be6e4094d66d6299e4
Source/Images/d_zsdos/u0/SETTERM.COM 0c9101bbc391b4f506307c77f62419b80a2c988660f62b5d8560e41d8691911e
Source/Images/d_zsdos/u0/SETUPZST.COM d3ac2f57e19dd125c0025f8c76794a932218a9776ea32b374742e1f158b3581d
Source/Images/d_zsdos/u0/STAMPS.DAT abcfb639b78ff5c017e1e05feb35bc7de050f12fd4ea81ff07e9606f8b1958c7
Source/Images/d_zsdos/u0/TD.CFG 0e76676aa28cdd08689267a18482249e9e60a3939026308252dbd98e3cd417c4
Source/Images/d_zsdos/u0/TD.COM d6f662b7ef8f294cb3a64a141e2590507c5e1b725c94a7b7f73f47c2a6e2804e
Source/Images/d_zsdos/u0/TERMBASE.DAT 6b741986a19859fa9ef5f6860d45e93c87dea7b27eb4365f016fa4ecac272774
Source/Images/d_zsdos/u0/TESTCLOK.COM cc0664e40382ecd6656021ab3e50915530df793beb93e5570af879d4aa2fbc1c
Source/Images/d_zsdos/u0/ZCAL.COM f44bacb8f83e87e92b7253f48b67197df6efba3e8b5924fd5ff09b8037bd9464
Source/Images/d_zsdos/u0/ZPATH.COM a747ede62207687462cd5a3cd5784ebb48f6262cb4bf512331505736fcedceb0
Source/Images/d_zsdos/u0/ZSCONFIG.COM c274ca3112bde39835c9f430c772aa657e60f30ad9114a32d26573411dd5159b
Source/Images/d_zsdos/u0/ZSVSTAMP.COM 82abc591bc785a2ab1cff1d118401c5c9c2fbc617ecb13e2aca67adb3a7e6e04
Source/Images/d_zsdos/u0/ZSVSTAMP.DOC 61ca75cd1d0998e6cfd9146024d3f19558952d5e61e5e91d5c9b7d631b9187d2
EOF

fetch cpm22    https://github.com/brouhaha/cpm22.git     01018abbccce0bdf4874b0b2ed1a048c5fcc2987
fetch c128cpm  https://github.com/csoren/c128cpm.git     bf6a9c4498afe5ef50dce6ee124b65a02b75c117
fetch sonido64 https://github.com/lacanoid/sonido64.git  b7aea46d43bdaea3d1873bc5bfe2421900c52dc9
fetchzip cpm22bin http://www.cpm.z80.de/download/cpm22-b.zip 88735cca77e786505f53a63746ddbc5ca221eda79fd822fde5dc9f00a5bfba6f
fetchzip macbin   http://www.cpm.z80.de/download/mac-b.zip   1318a9a18edef63467ceb1dfa61d4fe3a2d9d308d16f5e8bf53d29ed0668ff0e
fetchzip zsidbin  http://www.cpm.z80.de/download/zsid14.zip  518757bd51faac030891a6ee4de7e7ddde9b562f4f26a9de794f334c29c2896a

# refs/samarux: the repository archive at commit 4ce8d5f812fa (v3.01)
fetchzip samarux https://codeload.github.com/MiguelVis/samarux/zip/4ce8d5f812faa023cced0595b38e8970bd130340 \
    a3f935545b4ba56e245acd61123fc3a69c6564cc9aa987f58943d82afe94a1f4

# refs/fonts: font8x8 at commit 8e279d2 and kbd 2.9.0's 8x8 fonts
fetchfile() {  # path url sha256
    local f=$1 url=$2 sum=$3
    if [ -f "$f" ] && [ "$(shasum -a 256 "$f" | cut -d' ' -f1)" = "$sum" ]; then
        return
    fi
    mkdir -p "$(dirname "$f")"
    curl -fsSL -m 120 -o "$f" "$url"
    if [ "$(shasum -a 256 "$f" | cut -d' ' -f1)" != "$sum" ]; then
        echo "$f: checksum mismatch" >&2
        exit 1
    fi
}
KBD=https://sources.debian.org/data/main/k/kbd/2.9.0-1/data/consolefonts
fetchfile refs/fonts/font8x8.zip https://github.com/dhepper/font8x8/archive/8e279d2d864e79128e96188a6b9526cfa3fbfef9.zip \
    e7128b457748f570fb2af1999f8cda8f6852017d8c5fc2bfba45ce339eb1b8a6
[ -d refs/fonts/font8x8 ] || unzip -q refs/fonts/font8x8.zip -d refs/fonts/font8x8
fetchfile refs/fonts/kbd/lat2-08.psfu $KBD/lat2-08.psfu 0d7f9d455d2f9e30a77bb6e9fa747e44d1e978567839fbbbc3f844c1e56f4568
fetchfile refs/fonts/kbd/lat9-08.psf $KBD/lat9-08.psf cdd424bdd0e3f84f1e21cd63e92099a99ab4c41b14e75900ca09580f20d8a61b
fetchfile refs/fonts/kbd/LatArCyrHeb-08.psfu $KBD/LatArCyrHeb-08.psfu d29a57b7c81b83df302719fa214362adc6568d8c13a810d4b656761f8141814a
fetchfile refs/fonts/kbd/README.lat9 $KBD/README.lat9 63c3c55da3d88e43e1ef0d8085cd53296586ced716c7c43aeef0093700055d15
fetchfile refs/fonts/kbd/README.Arabic $KBD/README.Arabic 53685ec6bd24e1b077519fcfbff2b321bb4d537422f5606492ed3cc69a80ee1c
echo "refs/fonts: ok"

# free programs for user areas 2 and 3 (docs: src/help/readme.txt)
fetchzip te https://codeload.github.com/MiguelVis/te/zip/95d1d33be82513825bd7d455f0f5af06539a6b9f \
    43e12a10a02c61cd069a89f6c59f20420d08b5049ce521eef7909dca12b052a9
fetchzip kcalc https://codeload.github.com/kevinboone/KCalc-CPM/zip/dd486707b43e14a4a7ded2f2c3b62a4c2b6bbe6c \
    4350c7416ca1feb4a86bdaa6786290cf8ede8dbabdf9f7be6074bd578c45b5c3
fetchzip cpmcal https://codeload.github.com/kevinboone/cpm-cal/zip/62615a6b1fc05aeb181ba7001ff7bd441dba2333 \
    5aba008575e0d70082d64ab1f66249a0efc186196ff2983b2d907c33906e16c2
fetchzip cwordle https://codeload.github.com/kevinboone/cwordle/zip/6a2a404fadc4337473f33d56021a00cf9657e543 \
    9209796c455ddb5d35e144b0ea0a00bd5f531549d24f61726a10ad100a89db44
