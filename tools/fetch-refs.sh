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
#   refs/bbcbasic  BBC BASIC (Z80); refs/cpmtris: cpmtris; refs/ftm, refs/ks: Find That Mine!
#   refs/bdsc      BDS C 1.60, Leor Zolman's C compiler (public domain)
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

# refs/zpm3: ZPM3, Simeon Cran's Z80 BDOS for CP/M 3 (make zpm3), with the
# fixes of zpm3fix.txt. Free, but to be passed on only as found (zpm3.txt):
# not committed, and no image with it either
fetchraw zpm3 $RWBW/ZPM3 <<'EOF'
bnkbdos3.spr 00c53fb454e907f28527891e20a9589d046b0aee32d45224fa2e53bdf8b2ca35
resbdos3.spr dc43283f3087f0bd760e0f84870e74e6dd4a72e235dae42f71ed04377838c831
zpm3.txt     ddfae605dc56e85b51981db35c92b2358b01162a69ea587956aed37a24f235a9
zpm3fix.txt  4ceec941e7828ef9f755f8cc6d2a86ea5eca921b45f4d8760f149c0b9efecc73
EOF

# refs/zccp: ZCCP, his ZCPR 3.3 command processor for ZPM3: free for
# private use (read.me)
fetchraw zccp $RWBW/ZCCP <<'EOF'
ccp.com      053ced1a03e9feb77dc722ba2772ed8088439f0532898930c788095fe66d25e4
diskinfo.com 3587c5e0ea50f7cbf296f8428ed27ead8cf20321550f62b795ebdcf6777f4c05
loadseg.com  e8c05508d87ffb86e13bfc9bac74da80807ddb96a816c34c17006eecdc56694f
read.me      25e9cf981ed10a18493b4781a767b6fe17c2f7cd26972fce36f9d59b26a58416
rsxdir.com   df022a4648a729c084e1c5201c107ed431151b187193315cdbd812297374539d
startzpm.com c2c8470bebb8c68675aa6dfc54d7c5403d79f4d01d1ebd0e3dd10eca1177ece0
zccp.txt     8bb013eb7f34b8226cece84cfd65b5d70ce12a3cdd411206d78878aa70ee7f50
zinstal.zpm  ffb10d951fe939f388639a6db6ce0ae12554024ec172501525b9b6761af0dfd7
EOF

# refs/zutils: ZCPR 3 programs, help and settings files from RomWBW's ZPM3
# disk, for ours (make zpm3; not committed); ZPM3's AUTOTOG, CLRHIST and
# SETZ3 as source
fetchraw zutils/u10 $RWBW/Images/d_zpm3/u10 <<'EOF'
IF.HLP       a5db77cc0715b40943951b7f3b167daa347b0d189cc23a9539afbcf2cc74ec4c
MENU.HLP     92aa509dc790ff2a8520b2c02853a2e620c978765c3f146ed2bdbdcaa0926d60
VLU.HLP      7066e9c7a49d7e9ff44666cd63af0caa388f2bb3838dd6c7b92e370ab657fa30
ZFHIST.HLP   3c62471ec103e92bf31aec9f8f365a6160993849f0bfdffec7565473e0fbd85c
ZFILER.HLP   a4ab7eb85bbfeb5c62a8868bab84f350210dff3be0949112ad7e4b7460cb280c
ZFMACRO.HLP  f6fd948c80e54eab69e072145bb61aa62159ca5cfcacbd387047fe4d9b8557e6
EOF
fetchraw zutils/u14 $RWBW/Images/d_zpm3/u14 <<'EOF'
ERASE.CFG    a03fa84ea81b63c70e2bbba00da763ee91f070187fa1e93a3197380d40fd4158
HELPC15.CFG  ff4ff2829274a781df92fef5e1d16860082874cd5847af4c188d8d53a228f2ae
ZF11.CFG     efc4e19594d759db16b38c9f010bb781eca6c0f0ff2c4cde9d91c4d721394ac2
EOF
fetchraw zutils/u15 $RWBW/Images/d_zpm3/u15 <<'EOF'
arunz.com    c11d258aee9c43f35e542067abdca43ae940f3733ea0cadeaa0b34ab2d2f789a
dev.com      b6ccacefa43d31101805ad675749e604c6c885235b1736a480aa9b597b110bd3
du.com       0cd9446b4f6d94bcd6f88e14f6ea555d7271dfa1067fbe57eb062d260bdf173c
goto.com     7b60112be16ccbd24c3092e434be5ac5b67b8d2264f016c9600d6cc24f5d7a7e
if.com       b5e958cf419d2ae90ef05c6d2428e88758fba36df060f61889edb112294ab541
names.ndr    ce6b969f5a1e996d85458eaf689e206e1fdc5fd66e751b69cfe07ec05124deee
remove.com   f0a1af214ffb452fa6d359e6b56b908173b34bf4f979ba2515c77a16087a7910
setpath.com  79cec4c16ed0d76b9f0329c37a5ca9c5cb04efa3ee4e712d75ae218ca7e276f6
verror.com   ef1dcf1d074c2c8a9deed42db56ddaf6b55f830beed5a01617875fe7b1de198a
vlu.com      2eebb822f6090ebd7fdf36a3bd201bd885655c18fafb7b346aba796227bac10d
zerase.com   45b146a26f598ef0af9cf0b11037a60779715558c10a2a0c6326075c63f8d649
zfiler.com   3c85ae5678c97a4a2f76f39d3c955f16c65474d0b1d0983aadfe450ea07b48be
zhelp.com    fcbc52cf6659bd9ad3bee5b0b64c02d241c60be98934ed9375617587d98c2407
zshow.com    788c7ff66b50e8d6acbdc4532b4e33cc19da7558cc20aea9201d8d85bfc0c202
EOF
fetchraw zutils/u14 $RWBW/Images/Common/Z/u14 <<'EOF'
ZXD.CFG      fb627471cf5d3b9110da207c5574eb19ff2d13d972c6fcd5f5f871a7693786e2
EOF
fetchraw zutils/u15 $RWBW/Images/Common/Z/u15 <<'EOF'
LBREXT.COM   8aa54bb932900d7a39aedbac6cb5f667b6010da2826cc29625c5dc00fd708c08
ZCNFG.COM    efa310da61de1b2a051c1d7d83aa3a33f19483472131722ec401b3697f83e7bc
ZXD.COM      43199cc54d0c7ec0011cbf6ce8806e7d1a3dbcdea3ddc04deadd0de2ec24a4d0
EOF
fetchraw zutils/u10 $RWBW/Images/Common/Z3/u10 <<'EOF'
ALIAS.HLP    6185dd194a1314ed4067dffba4c409317a6080929127e40a277fb77ff4a7df2d
SALIAS.HLP   bfc773c46f72cfa211b8106c5e17582b34003cb06a79650796905f2205c131eb
ZP.HLP       053207a6446208b335187c73d0b1952bbb69fc183e6df103be657cd2dfd17f45
EOF
fetchraw zutils/u14 $RWBW/Images/Common/Z3/u14 <<'EOF'
ZEX.CFG      7ddbbafd5d0f4236bc56521de320c1f3571464412c0100b4433c273eadf7c1af
EOF
fetchraw zutils/u15 $RWBW/Images/Common/Z3/u15 <<'EOF'
ALIAS.COM    0acd7800fd77da9deabb1b2d25f47cc6aeeb9b59dcc6ed9e008eed6fd6a8161c
EDITNDR.COM  3805d952db5cf84c8dde771080e10ca6f0f67fe2b964150fccc8f9d2466c28c4
SALIAS.COM   be6abeb82ff2e7cdf6b2e51060558ea5535b559c672a0bef82620d331c17f2f0
SAVENDR.COM  2dc1e13f6b014318f6a5e0e37a6d4c0d86079d069563da149c2dbba3fc2776e5
SDZ.COM      5598e80566efa1329e6aefcaa7c96ef1f6871b767c0b72b75e10a2c4a6201e22
TCAP.Z3T     ca6292b42317b2e7a059a37ef5858283b2e0ce303a1f3e49ebb4a62d09a1f2bf
TCSELECT.COM 851d4ffa4c6069ee90fa55448675cafa00761aa34b1465a5900fcf4be12cd356
ZEX.COM      fa42805ec24f435bcdb33b7f866d56ce4a86a8e715d0c32cd103ed01e483efc3
zp.com       569b066c38146dca96b8b6a3ede63e87f436d5f60dfd5c1db07794ae816d9839
EOF
fetchraw zutils/ZPM3 $RWBW/ZPM3 <<'EOF'
autotog.z80  5b386fd0ebf929417a3b2718a9c95e94b503412de8e49f5034ccaceec1b46b0b
clrhist.z80  5028d6002d655b7a6db3b713baef5e43af82c03a798709d7fe035807daa35775
setz3.z80    1657758e45424947a0b8534efa260f0f76d0841e41f03003bc1fa85f5cae8815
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
# BDS C 1.60 and its sources, Leor Zolman, public domain (README.txt)
fetchzip bdsc https://www.bdsoft.com/dist/bdsc-all.zip \
    bf5ab207081acb50729471fd29bf40ee63b3800e7617144e358e7533da558c0c
# BBC BASIC (Z80), R. T. Russell, zlib licence (user area 1)
fetchzip bbcbasic https://codeload.github.com/rtrussell/BBCZ80/zip/1e932b5ad88e13edda54c785d0ce26ff6fa42089 \
    c7afb44310ec1177adc1d04c3a1dac182696bf1715e2eb92d75feae320e03421
# Find That Mine!, Miguel Garcia, GPL v3+ (user area 3; tools/mkftm.py)
fetchraw ftm https://raw.githubusercontent.com/MiguelVis/ftm/9971bb8b0ce16c7ffe581579dc69702a068e4261 <<'END'
FTM.COM ffca55fd60f45e5f891189aad27bc467ef84fd3566bcedfb54535c0a293a27b3
ftm.c 8c0d7ba63b2e145132ae7cdb1312a2ae0ded77e6d81ec80a2af261810964addc
END
# and its screen library KS (GPL v3): the rest of its source, for images/free-src.zip
fetchzip ks https://codeload.github.com/MiguelVis/ks/zip/570dcee9db8665d337bf5d5f584afc771acfc8c8 \
    2b43d05a3a8d14500dd4fdfd85f1b005ed77fc436a521c9b5bb31e2990fb7489
# cpmtris, Russell Marks, GPL v2+ (user area 3; tools/mktris.py), without
# the assembler that lies beside it there
fetchraw cpmtris https://git.imzadi.de/acn/vt100-games/raw/commit/12e2e2c263/cpmtris <<'END'
README.md 53d9e71edaa79e4e1e8fda156ec4d467fb705b133d3ee04a56172f7230f62537
README.org 5a6c2f1059333b3565c9ce2f88a1a20572d6b43eb34073829075b4b9759b0c04
cpmtris.z 2624c884a1a39dc632610a7ac644a20864e991a38a922d1877c31689f12ff2e3
conio.z 0b3d846ebd045af2bae27ef18ba7b3fa7b71f69b02d4b9dd6486f50818a0b331
rand.z a974d679d28ffc6ffb4e409bc15f9c59d99d1100326245cfd02c406f6f4160b4
cpmtris.com 1eab1dd79958fbbae2ba6bf55f170df6d1f9ebc0b337ffd00b10f8542e1f445f
END
