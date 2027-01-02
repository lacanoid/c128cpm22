# References

## Sources fetched into refs/ (tools/fetch-refs.sh, pinned)

These three came first; tools/fetch-refs.sh lists all sources, with their commits or
checksums.

| Dir | Repository | Commit | Use |
| --- | --- | --- | --- |
| `refs/cpm22` | https://github.com/brouhaha/cpm22 | 01018abb | DRI CP/M 2.2 CCP + BDOS for asl, verified against original binaries |
| `refs/c128cpm` | https://github.com/csoren/c128cpm | bf6a9c44 | Commodore's C128 CP/M 3 BIOS sources (cxkrnl, cxio, cx80, cxvt, cxkey, cxdisk, cxramdsk, fast8502, cxequ.lib) and a cpmfast build |
| `refs/sonido64` | https://github.com/lacanoid/sonido64 | b7aea46d | xdos64's REU partitions and EBR: docs/XDOS.md, xdos/xdos64.s |

Toolchain source: https://github.com/Macroassembler-AS/asl-releases
(branch `dev/cjs/current`, d3e06c24; Makefile.def from `main`, 8c9f87fc).

## Manuals on the web

Scans, not ours; every link worked on 2026-12-29. DRI's are at bitsavers; the links go to its mirror
at the UK Mirror Service.

### GSX (docs/GRAPHICS.md)

| Manual | Date | Size |
| --- | --- | --- |
| [GSX-80 Graphics Extension Programmer's Guide](https://www.mirrorservice.org/sites/www.bitsavers.org/pdf/digitalResearch/gsx/GSX-80_Graphics_Extension_Programmers_Guide_Nov82.pdf) | Nov 1982 | 3.8 MB |
| [GSX Graphics Extension Programmer's Guide, second edition](https://www.mirrorservice.org/sites/www.bitsavers.org/pdf/digitalResearch/gsx/5000-2024_GSX_Graphics_Extension_Programmers_Guide_Sep83.pdf) | Sep 1983 | 2.4 MB |
| [GSX Handbook](https://www.mirrorservice.org/sites/www.bitsavers.org/pdf/digitalResearch/gsx/GSX_Handbook_1984.pdf) | 1984 | 59 MB |
| [GSX-86 User's Guide for the IBM PC](https://www.mirrorservice.org/sites/www.bitsavers.org/pdf/digitalResearch/gsx/GSX-86_Graphics_Extension_Users_Guide_for_the_IBM_PC_Jul83.pdf) | Jul 1983 | 1.2 MB |
| [CBASIC Compiler Graphics Guide](https://www.mirrorservice.org/sites/www.bitsavers.org/pdf/digitalResearch/cb80/CBASIC_Compiler_Graphics_Guide_May83.pdf) | May 1983 | 2.0 MB |
| [DR Draw User's Guide](https://www.mirrorservice.org/sites/www.bitsavers.org/pdf/digitalResearch/gsx/DR_Draw_Users_Guide_Mar84.pdf) | Mar 1984 | 7.4 MB |
| [DR Graph User's Guide](https://www.mirrorservice.org/sites/www.bitsavers.org/pdf/digitalResearch/gsx/DR_Graph_Users_Guide_Jun83.pdf) | Jun 1983 | 7.0 MB |

- [The Graphics System eXtension](https://seasip.info/Cpm/gsx.html) (John Elliott): the calls one
  by one, with the mistakes programs and drivers make.
- [gsx80_86_src.zip](https://www.mirrorservice.org/sites/www.bitsavers.org/bits/DigitalResearch/gsx80_86_src.zip)
  (1.4 MB): DRI's and Graphic Software Systems' sources, as SCCS histories: GSX-80 and GENGRAF (8080
  assembler), GSX-86, about 40 drivers (most in RATFOR, the Epson MX-80's in assembler), DR Graph
  (`graph`), GSS-KERNEL and GSS-PLOT, ACCESS 10 (a Tektronix terminal). DR Draw is not in it.
- [GSXTEST and the Epson drivers' source](https://seasip.info/Cpm/software/gsx80.html) (75K and 126K).
- [DR Graph](https://winworldpc.com/product/dr-graph) and
  [DR Draw](https://winworldpc.com/product/dr-draw) on WinWorld, CP/M-80 versions among them. DR Graph works
  with our driver (GRAPHICS.md); DR Draw was not tried. Nothing says they may be passed on.

### CP/M

| Manual | Date | Size |
| --- | --- | --- |
| [CP/M 2.2 Operating System Manual](https://www.mirrorservice.org/sites/www.bitsavers.org/pdf/digitalResearch/cpm/CPM_Operating_System_Manual_Jul82.pdf) | Jul 1982 | 9.3 MB |
| [CP/M Plus User's Guide](https://www.mirrorservice.org/sites/www.bitsavers.org/pdf/digitalResearch/cpm_plus/CPM_Plus_Users_Guide_Mar83.pdf) | Mar 1983 | 6.9 MB |
| [CP/M Plus Programmer's Guide](https://www.mirrorservice.org/sites/www.bitsavers.org/pdf/digitalResearch/cpm_plus/CPM_Plus_Programmers_Guide_Apr83.pdf) | Apr 1983 | 6.6 MB |
| [CP/M Plus System Guide](https://www.mirrorservice.org/sites/www.bitsavers.org/pdf/digitalResearch/cpm_plus/CPM_Plus_System_Guide_Jan83.pdf) | Jan 1983 | 5.4 MB |
| [Programmer's Utilities Guide](https://www.mirrorservice.org/sites/www.bitsavers.org/pdf/digitalResearch/cpm_plus/CPM_Programmers_Utilities_Guide_Sep82.pdf) | Sep 1982 | 8.7 MB |
| [MAC Macro Assembler](https://www.mirrorservice.org/sites/www.bitsavers.org/pdf/digitalResearch/cpm/CPM_MAC_Macro_Assembler_Nov80.pdf) | Nov 1980 | 9.2 MB |
| [LINK-80 Operator's Guide](https://www.mirrorservice.org/sites/www.bitsavers.org/pdf/digitalResearch/cpm/LINK-80_Operators_Guide_Dec80.pdf) | Dec 1980 | 4.4 MB |
| [SID Symbolic Instruction Debugger](https://www.mirrorservice.org/sites/www.bitsavers.org/pdf/digitalResearch/cpm/SID_Symbolic_Instruction_Debugger_Jan82.pdf) | Jan 1982 | 3.8 MB |

### The C128, its drives, the terminal

- *Commodore 128 Programmer's Reference Guide*, 1986:
  [archive.org](https://archive.org/details/C128_Programmers_Reference_Guide_1986_Bamtam_Books),
  [pagetable.com](https://www.pagetable.com/?p=620) (with a table of contents, searchable).
- [1581 User's Guide](https://archive.org/download/1581UsersGuide/1581_Users_Guide.pdf) (8.6 MB) and
  [1570/1571 User's Guide](https://ftp.funet.fi/pub/cbm/manuals/drives/1570-1571_Disk_Drive_Users_Guide.pdf)
  (9.7 MB): the burst commands.
- [ADM 31 User's Manual](https://www.mirrorservice.org/sites/www.bitsavers.org/pdf/learSiegler/ADM_31/DP-211_ADM_31_Users_Manual_May80.pdf),
  Lear Siegler, May 1980 (6.5 MB): our terminal's escape sequences.

No data sheet of the 8563 VDC was found.

For the VDC's interlaced modes (docs/VDCMODES.md):
[Fred Bowen's 640 x 480 program](https://www.commodore-128.org/index.php?msg=2623) on the commodore-128.org forum, and how VICE draws them,
[vdc.c](https://raw.githubusercontent.com/VICE-Team/svn-mirror/main/vice/src/vdc/vdc.c).

## Reading

- *Commodore 128 Programmer's Reference Guide*: the MMU, the
  boot sector and BOOT_CALL (KERNAL $FF53), CP/M 3 on the C128 (chapter
  14), Appendix K (BIOS and 8502 BIOS calls).
- c128lib reference pages: https://c128lib.github.io/Reference/D500 (MMU,
  $D505, the FFEE resume point), .../StartupSequence, .../E000 (BOOT_CALL),
  .../0B00 (boot buffer).
- *CP/M 2.2 Alteration Guide* (DRI): BIOS entry points, DPB/DPH, the
  DEBLOCK algorithm; in the CP/M 2.2 manuals at http://www.cpm.z80.de/
  (The Unofficial CP/M Web Site).
- CP/M 2.2 sources and licence: http://www.cpm.z80.de/source.html;
  Unix builds: https://seasip.info/Cpm/software/dri.html
- C64 CP/M cartridge: a CP/M 2.2 where the 6510 does all I/O, a useful
  model for the 8502 mailbox.
- Z80 + 8502 switching examples: VICE bug #1987 (sourceforge.net/p/vice-emu/bugs/1987),
  commodore-128.org forum "Z80 program I've written" (JP at FFEE, bank 2 to
  avoid the Z80 ROM).
- D64/D71/D81 formats: https://ist.uwaterloo.ca/~schepers/formats/D64.TXT, D71.TXT and D81.TXT

## Terminals

Compared in docs/CONSOLE.md "Other terminals, compared".

- VT52: https://gunkies.org/wiki/VT52
- Heathkit H19: https://sebhc.github.io/sebhc/project8080/pgs/h19esc.html
- Amstrad (the Spectrum +3's CP/M manual): https://k1.spdns.de/Vintage/Sinclair/86/ZX%20Spectrum+3/ZX%20Spectrum+3%20CP:M%20Manual/appendix3.html
- MSX: https://konamiman.github.io/MSX2-Technical-Handbook/md/Appendices8and10.html
- Televideo: https://vt100.net/shuford/terminal/televideo_codes_news.txt
- VT100 and VT102: https://vt100.net/docs/vt100-ug/chapter3.html, https://vt100.net/docs/vt102-ug/appendixc.html

## User interfaces

- Bruce Tognazzini, [The Ten Most Wanted Design Bugs](https://www.asktog.com/Bughouse/10MostWantedDesignBugs.html) and
  [Pandemic Bugs](https://www.asktog.com/Bughouse/bhPandemic.html): what programs do wrong everywhere; our rules from them are in TWIN.md "Answering at once"

## GEM

What we could use of it: docs/GEM.md.

- The .GEM file: https://www.seasip.info/Gem/ff_gem.html, https://www.fileformat.info/format/gemvector/egff.htm; the calls in it:
  https://www.seasip.info/Gem/vdi.html and, for curves and what is newer, https://www.seasip.info/Gem/vdi5.html
- The desktop's source (GPL): https://www.seasip.info/Gem/desktops.html

## Colours on a black and white screen

- The classic Mac's QuickDraw: https://developer.apple.com/library/archive/documentation/mac/pdf/ImagingWithQuickDraw.pdf; its eight old colours in black and white:
  https://github.com/darlinghq/darling/pull/4528

## BLOKI's second look

- The PC version 3.12, by one of its authors, with pictures: https://vadim.oversigma.com/Tetris.htm; its screen on CGA to VGA cards: https://www.classicdosgames.com/game/Tetris.html
- How its pieces turn and what they count: https://tetris.fandom.com/wiki/Tetris_(IBM_PC)

## The pictures C128 and AMIGA

Measured, not copied, on photos at Wikimedia Commons (tools/mkdrw.py):
- [the 128D with a 1084S](https://commons.wikimedia.org/wiki/File:Commodore_128D-IMG_1726.jpg)
- [its front, close](https://commons.wikimedia.org/wiki/File:Commodore_128D_computer_2.jpg)
- [its keyboard from above](https://commons.wikimedia.org/wiki/File:C128D_keyboard_GER.JPG)
- [the Amiga 1000](https://commons.wikimedia.org/wiki/File:Amiga_A1000_IMG_4275.jpg)
- [its front, close](https://commons.wikimedia.org/wiki/File:Amiga_A1000_IMG_4280.jpg)
- [its keyboard from above](https://commons.wikimedia.org/wiki/File:Amiga_1000_Mitsumi_keyboard_top.jpg)

## The SD2IEC, JiffyDOS's protocol, the CMD HD

For docs/SD2IEC.md:
- The protocol in words: https://github.com/MEGA65/open-roms/blob/master/doc/Protocol-JiffyDOS.md; the serial bus it is built on: https://www.pagetable.com/?p=1135
- Its times, in the SD2IEC's firmware (GPL 2; only the numbers were taken): https://github.com/rkrajnc/sd2iec/blob/master/src/lpc17xx/fastloader-ll.c and
  https://github.com/rkrajnc/sd2iec/blob/master/src/iec.c
- The fork with the C128's fast serial bus: https://github.com/iszell/sd2iec (its README has the commands)
- The CMD HD's manual: https://portcommodore.com/rcarlsen/cbm/CMD%20HARDWARE/HARD%20DRIVES/CMD_Hard_Drive_Users_Manual.pdf; one in VICE:
  https://c64os.com/c64os/usersguide/viceconfiguration_advanced_cmdhd
