# A Z80 system: ZSDOS, ZCPR, ZPM3 and better tools

Research only (2026-12-19): nothing is downloaded or built yet. The idea
is an optional build with Z80 replacements for DRI's CCP and BDOS and
better programs than DRI's. Licence claims have their sources; "unclear"
means no licence text was found.

## ZPM3 needs CP/M 3

ZPM3 (Simeon Cran) is a Z80 rewrite of the **CP/M 3** BDOS: it comes as
BNKBDOS3.SPR / RESBDOS3.SPR for GENCPM and a banked CP/M 3 BIOS ("Z80
based computers with banked memory",
https://raw.githubusercontent.com/wwarthen/RomWBW/master/Source/ZPM3/zpm3.txt).
It cannot replace the BDOS of our CP/M 2.2.

- No source: RomWBW has only the .SPR files.
- Licence (zpm3.txt): free if not used to make money, "distributed in
  the form that you found it": a pinned fetch of the original archive
  (zpm3n10.arc, https://seasip.info/Cpm/files.html) would fit.
- It has run on a C128 under Commodore's CP/M 3
  (https://www.commodore-128.org/index.php/topic,1020.0.html).

**More TPA comes from CP/M 3, not from ZPM3 itself.** A banked CP/M 3
keeps most of the BDOS and BIOS in bank 0, so the TPA is about 59K
(Commodore's CP/M 3 has 59K; ours is 52.25K). On our non-banked 2.2,
ZSDOS takes the BDOS's 3.5 KB and ZCPR 1.0 the CCP's 2 KB: no TPA gained.
ZCPR3 costs TPA (its environment, paths and buffers go below the BIOS).
So "ZPM3 with more TPA" means a second system: a banked CP/M 3 with our
BIOS drivers (VDC, keyboard, 1581, REU), GENCPM and ZPM3.

## For our CP/M 2.2: ZSDOS + ZCPR 1.0

The pair RomWBW uses on bare CP/M 2.2; both fit our fixed slots (CCP
D200, 2 KB; BDOS DA00, 3.5 KB) and need nothing below the BIOS.

| Part | What | Source | Licence | Work |
| --- | --- | --- | --- | --- |
| ZSDOS 1.1 / ZDDOS | Z80 BDOS, DRI compatible; date stamps | https://github.com/wwarthen/RomWBW/tree/master/Source/ZSDOS (zsdos.z80, zsdos.pdf, license.txt) | **GPL v2+** since 1998 (its readme) | SLR/ZMAC syntax: port to asl (square brackets, no REL/COMMON, ORG DA00h), or a pinned ZMAC |
| ZCPR 1.0 | Z80 CCP, 2 KB, no Z3ENV | https://github.com/wwarthen/RomWBW/tree/master/Source/ZCPR | unclear: CCP-Group 1981, user-group software, treated as public domain | 8080-syntax ASM with Z80 opcodes as DB: should go through asl much as DRI's CCP |

ZSDOS needs a clock driver and a stamp module for dates; ZDDOS has
DateStamper built in. The C128's CIA TOD clock could drive either later.

Others looked at: Z80DOS 2.3/2.4, P2DOS 2.3, DOS+ 2.5, NovaDOS (licences
unclear); ZCPR 3.3/3.4 (Richard Conn, Echelon, Jay Sage: licence unclear,
needs Z3ENV and memory below the BIOS); NZCOM (auto-installing Z-System
loaded at run time: sold in 1988, RomWBW's catalogue says it was later
placed in the public domain, no primary statement found).

## Better programs

| Program | What | Licence | Where |
| --- | --- | --- | --- |
| ZSDOS tools (FILEDATE, ZXD, LDTIM...) | dates, directory | GPL, with ZSDOS | RomWBW Source/ZSDOS |
| BDS C 1.6 | C compiler | public domain since 2002 (https://www.bdsoft.com/resources/bdsc.html) | same page |
| ZDE 1.6 | WordStar-like editor (from VDE) | Carson Wilson: free, no commercial use, only unmodified copies | Walnut Creek CP/M CD, jsage/znode3 |
| NULU 1.5 | .LBR librarian | Martin Murray, freely distributed | Walnut Creek CD, lambda/utils |
| CRUNCH/UNCR, LBREXT | compression, .LBR extraction | unclear, traditionally free | RomWBW, Walnut Creek CD |
| VDE 2.66 | editor | unclear | Walnut Creek CD |
| QTERM 4.3 | terminal | unclear (a maintained fork: https://git.imzadi.de/acn/qterm) | |

Left out: Turbo Pascal 3, MBASIC, SLR Z80ASM: their redistribution is not
granted anywhere found.

## Next, if wanted

1. Fetch ZSDOS and ZCPR 1.0 sources (pinned, as refs/cpm22), tell the
   user the files and sizes first.
2. Port them to asl, build a `CPU=Z80` variant of the system disk
   (config.mk option), run `make shots` on it.
3. A banked CP/M 3 + ZPM3 system is a much bigger, separate step.
