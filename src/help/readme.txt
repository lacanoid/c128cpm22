CP/M 2.2 for the Commodore 128
==============================

cpm22.d81 is a bootable 3.5" disk for a 1581 drive (or VICE's x128
with a 1581 as drive 8). It is built from https://github.com/lacanoid/c128cpm22
(make system; this copy: images/cpm22.d81). The same text is on the
disk as README.TXT: TYPE README.TXT.

zsdos.d81 is the same disk with a Z80 CCP and BDOS: ZCPR 1.0 and ZSDOS
1.1 instead of DRI's (make zsys). Same BIOS, same programs. ZSDOS is
GPL v2 or later: its source is RomWBW's Source/ZSDOS
(https://github.com/wwarthen/RomWBW, commit 6ac9b1f). ZCPR 1.0 (the
CCP-Group, 1981) was given away as user-group software; its licence
is not stated.

Starting it
-----------
- Boot: put the disk in drive 8 and switch the C128 on (or reset it).
- From BASIC: RUN"CPM" (also after FAST, also with JiffyDOS).
- VICE: x128 -80col -drive8type 1581 -8 cpm22.d81
  Add -reu -reusize 512 for the RAM disk M:.

It uses the 80-column chip (VDC) only: connect the RGBI monitor (in
VICE, the VDC window). It starts in monochrome 80 columns; MODE CO80
switches to colour, MODE CO40 to 40 columns on the same monitor.

Drives
------
A:  the disk in drive 8 (a 1581 or 1571), B: drive 9 (MODE DRIVE)
M:  a RAM disk in the REU (1700, 1750, 1764 or bigger), in the same
    layout as Commodore's CP/M 3: files put there by one are seen by
    the other after a reset. Up to 512K is used.

The disk is a CP/M disk and a normal CBM disk at once: DIRECTORY in
BASIC shows CPM, CPM22.SYS and two partitions holding the CP/M area.
Other 1581 disks for CP/M: copy this one and ERA what you don't need.
CP/M 3's own 1581 disks and its 1571 disks work in A: and B: too.
On a PC, cpmimg (tools/cpmimg.c in the repository) copies files to and
from all of these disk images.

On the disk
-----------
User area 0 holds the everyday programs, user area 1 (USER 1) the
programming tools. A program not in the current user area runs from
user 0, so PIP, STAT and HELP work in every one.

User 0:
HELP.COM, HELP.HLP   HELP lists the topics, HELP PIP shows one
PIP, STAT, ED, SUBMIT, XSUB
                     Digital Research's CP/M 2.2 programs
DUMP.COM             a file in hex and characters: DUMP name
XDIR.COM             an extended directory: sorted, sizes, attributes,
                     free space: XDIR [d:][afn] [S]
FONT.COM             loads or saves the screen font: FONT name,
                     FONT SAVE name, FONT DEFAULT (8 bytes a
                     character, 1K or 2K)
MODE.COM             console settings: MODE CO80 (colour), MODE CO40
                     (40 columns), MODE COLOR, CURSOR, KBD, DRIVE;
                     MODE VIC shows the disk cache on the VIC screen:
                     MODE ?
SOUND.COM            the console's sounds: SOUND lists, SOUND ALARMS
                     loads a table (ALARMS.SFX, GAME.SFX), SOUND PLAY n
CBM.COM              files between CP/M and Commodore DOS disks:
                     CBM DIR, CBM GET name, CBM PUT name, CBM ?
CKTERM.COM           shows the screen's features: attributes, colours,
                     cursor addressing, insert/delete character and
                     line, then each console mode
CKHELLO.COM, CKWRITE.COM, CKSPEED.COM, CKCUR.COM, CKBELL.COM
                     test programs (SYS: DIR leaves them out, XDIR S
                     shows them); CKSPEED times console output,
                     CKCUR checks ESC ? (read the cursor), CKBELL
                     the bell and the ESC D/L skip

User 1:
ASM, LOAD, DDT       Digital Research's CP/M 2.2 assembler, loader and
                     debugger
MAC.COM, Z80.LIB, RMAC.COM, LINK.COM, XREF.COM, ZSID.COM
                     Digital Research's macro assembler (Z80.LIB: Z80
                     instructions as macros), relocating assembler,
                     linker, cross-reference and Z80 debugger
SAMPLE.ASM           an example for ASM: ASM SAMPLE, LOAD SAMPLE, SAMPLE

Keys and screen
---------------
CAPS LOCK works as caps lock. The screen understands the ADM-3A/ADM-31
codes of Commodore's CP/M 3 (ESC = row col, ESC T, ESC Y, ESC E,
ESC R ...): HELP SCREEN and HELP KEYS.

Licences
--------
- This CP/M's own code (BIOS, loader, HELP, tools): MIT licence, see
  the repository's LICENSE.
- CP/M 2.2 (CCP, BDOS) and the DRI programs: Digital Research, Inc.;
  DRDOS, Inc. allows their use and redistribution
  (http://www.cpm.z80.de/license.html).

Status: work in progress. Not there yet: 1571 and 1541 disks, hard
disks, the printer, the function keys.
