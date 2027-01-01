CP/M 2.2 for the Commodore 128
==============================

cpm22.d81 is a bootable 3.5" disk for a 1581 drive (or VICE's x128
with a 1581 as drive 8). It is built from https://github.com/lacanoid/c128cpm22
(make system; this copy: images/cpm22.d81). The same text is on the
disk as README.TXT: TYPE README.TXT.

The other disks and programs in images/: README.md there.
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
- From another drive: BOOT U9, or RUN"CPM",U9. It is A: then.
- cpm22.prg (images/) is all of CP/M in one program: LOAD and RUN it.
  After REU INSTALL it needs no disk: the RAM disk is A:, the disk drive M:.
- VICE: x128 -80col -drive8type 1581 -8 cpm22.d81
  Add -reu -reusize 2048 for the RAM disk M:.

It uses the 80-column chip (VDC) only: connect the RGBI monitor (in
VICE, the VDC window). It starts in monochrome 80 columns; MODE CO80
switches to colour, MODE CO40 to 40 columns on the same monitor.

Drives
------
A:  the drive CP/M was started from, usually 8 (a 1581 or 1571)
B:  drive 9, or 8 if A: is another (MODE DRIVE)
M:  a RAM disk in the REU (1700, 1750, 1764 or bigger). A new one has
    1024K if the REU has the room; REU SIZE n changes it, 64 to 4096K.
    Up to 512K it is Commodore's CP/M 3's RAM disk too: files put there
    by one are seen by the other after a reset. A larger one only this
    system can read: REU SIZE 512 ERASE makes one for both.

The disk is a CP/M disk and a normal CBM disk at once: DIRECTORY in
BASIC shows CPM, CPM22.SYS and two partitions holding the CP/M area.
Other 1581 disks for CP/M: copy this one and ERA what you don't need.
1571 disks work too, in CP/M 3's double-sided format.
CP/M 3's own 1581 disks and its 1571 disks work in A: and B: too.
On a PC, cpmimg (tools/cpmimg.c in the repository) copies files to and
from all of these disk images.

On the disk
-----------
User area 0 holds the everyday programs, user area 1 (USER 1) the
assemblers, user area 2 applications, user area 5 BBC BASIC's samples. A
program not in the current user area runs from user 0, so PIP, STAT,
HELP and BASIC work in every one.
HELP USERS lists them.

User 0:
HELP.COM, HELP.HLP   HELP lists the topics, HELP PIP shows one
PIP, STAT, SUBMIT, XSUB
                     Digital Research's CP/M 2.2 programs
VI.COM               a small vi, the Unix text editor: VI name, HELP VI
DUMP.COM             a file in hex and characters: DUMP name
XDIR.COM             an extended directory: sorted, sizes, attributes,
                     free space: XDIR [d:][afn] [S]
FONT.COM             loads or saves the screen font: FONT name,
                     FONT SAVE name, FONT DEFAULT, FONT CHARS (shows
                     them all); 8 bytes a character, 1K or 2K
REU.COM              the REU's partitions and M:'s size; REU INSTALL
                     copies A: to M: and starts CP/M there from then on
                     (all of this disk needs a REU over 512K)
BASIC.COM            BBC BASIC (Z80) 5.00: BASIC [name]. HELP BASIC
CLS.COM              clears the screen, back from low-res graphics too
REBOOT.COM           starts the C128 again, as its reset button
MODE.COM             console settings: MODE CO80 (colour), MODE CO40
                     (40 columns), MODE COLOR, CURSOR, KBD, DRIVE,
                     SMOOTH (scrolling), LIGHTS (drives);
                     MODE VIC shows the disk cache on the VIC screen:
                     MODE ?
SETUP.COM            the settings for each start, in 14:CONFIG.INI: screen,
                     colours, keys, sounds, mouse, font, first drive,
                     and what TWDESK opens files with: HELP SETUP
CONFIG.COM           does what CONFIG.INI says, at each start
SOUND.COM            the console's sounds: SOUND lists, SOUND ALARMS
                     loads a table (ALARMS.SFX, SYSTEM.SFX), SOUND PLAY n
SCREEN.COM           pictures of the screen: C= P takes one, SCREEN
                     saves it, SCREEN name shows it, SCREEN PRINT prints
                     it. HELP SCREEN
DUP.COM              copies, formats and checks whole disks. HELP DUP
TERM.COM             runs programs made for an Amstrad, MSX, H19, VT52
                     VT100 or Tektronix. HELP TERM
CBM.COM              files between CP/M and Commodore DOS disks:
                     CBM DIR, CBM GET name, CBM PUT name, CBM ?
NET.COM              the Internet with a WiC64: NET GET address for a
                     file, NET BBS for boards from a list. HELP NET
TWWW.COM             a web browser, with a WiC64 and a proxy on another
                     computer. HELP TWWW
OPEN.COM             opens a file with its program, or starts a program
                     from any user area: OPEN README.TXT, OPEN BLOKI
COMPILE.COM          makes a program from its source: COMPILE HELLO.ASM
SET.COM, SHOW.COM    the settings, one word for each thing: SET SCREEN
                     CO80, SET FONT LATIN1, SHOW TERM, SHOW MEM. HELP SET
TWDESK.COM           a desktop with windows and icons: HELP TWDESK
6:TWDEMO.COM         TWIN, text-mode windows: a demo (menus, windows,
                     alerts, sounds; a 1351 mouse in port 1: MODE MOUSE)
6:CKTERM.COM         shows the screen's features, from a menu: attributes,
                     colours, line drawing, smooth scrolling, a moving
                     low-res picture, the screen modes, the fonts
6:CKHIRES.COM        the hi-res modes, with test cards
6:CKGSX.COM          pictures drawn with GSX; M: draw with the mouse
6:TEKDEMO.COM        what a Tektronix 4010 draws, with cross hairs
COPY ZXD ZSCONFIG FILEATTR RELOG
                     only on zsdos.d81: ZSDOS's programs

User 1:
ASM, LOAD, DDT       Digital Research's CP/M 2.2 assembler, loader and
                     debugger
MAC.COM, Z80.LIB, RMAC.COM, LINK.COM, XREF.COM, ZSID.COM
                     Digital Research's macro assembler (Z80.LIB: Z80
                     instructions as macros), relocating assembler,
                     linker, cross-reference and Z80 debugger
SAMPLE.ASM           an example for ASM: ASM SAMPLE, LOAD SAMPLE, SAMPLE

User 2:
TE.COM, TE.TXT       TE 1.73, a text editor with menus
CAL.COM, CAL.TXT     a calendar: CAL 12 2026
COPYING.TXT, GPL3.TXT
                     the GNU GPL, versions 2 and 3
TWCLOCK.COM          a clock with a picture: TWCLOCK 14:30 27.12.2026
GSXDRAW.COM          a drawing program (GSX.SYS and DDC128.PRL, in user 0,
                     are the graphics system it uses)
*.DRW                pictures for it: GSXDRAW HOUSE. It saves GEM's
                     .GEM files, for other programs Windows' .WMF and
                     .SVG too, and opens .WMF

User 3:
BLOKI.COM            falling blocks as they first were, on a Soviet PDP-11
TWMINES.COM          find the mines, with the mouse or keys (not on zsdos.d81)
CPMTRIS.COM          falling blocks; the cursor keys

User 5:
BBCBASIC.COM         BBC BASIC itself (SYS: DIR leaves it out); the command
                     BASIC, in user 0, starts it
COLOURS MANDEL MENU PAINT PHONE SIEVE SNAKE TUNE (.BBC)
                     samples for it: BASIC MENU, or open one in TWDESK.
                     Their source as text: src/basic

User 4 (data files; FONT, SOUND and CONFIG.INI find them there):
LATIN1.FN1 LATIN2.FN1 LATIN9.FN1 CP437.FN1
GREEK.FN1 CYRILLIC.FN1 ARABIC.FN1 APL.FN1
                     language sets for codes 80-FF in colour mode:
                     FONT LATIN2 (ISO 8859-1, -2, -15, the IBM PC's
                     code page 437, ISO 8859-7, 8859-5, 8859-6 in isolated
                     forms)
SYSTEM.SFX, ALARMS.SFX sounds: the usual ones, others (SOUND)
BBS.LST              the boards for NET BBS; TWCLOCK.SCR the clock's pictures
CALC CALENDAR CHARMAP CONTROL KEYCAPS MINES NOTEPAD PUZZLE SOUNDS (.ACC)
                     the small programs in TWDESK's Desk menu

User 13 is TWDESK's trash. User 14 (settings):
CONFIG.INI           for each start: SETUP changes it
DESKTOP.INI          TWDESK's: names for the user areas, windows, icons
NOTEPAD.TXT, CALENDAR.TXT
                     TWDESK's notepad and calendar, once used

Keys and screen
---------------
CAPS LOCK works as caps lock. The screen understands the ADM-3A/ADM-31
codes of Commodore's CP/M 3 (ESC = row col, ESC T, ESC Y, ESC E,
ESC R ...): HELP CODES and HELP KEYS.

Licences
--------
- This CP/M's own code (BIOS, loader, HELP, tools): MIT licence, see
  the repository's LICENSE.
- CP/M 2.2 (CCP, BDOS) and the DRI programs: Digital Research, Inc.;
  DRDOS, Inc. allows their use and redistribution
  (http://www.cpm.z80.de/license.html).
- TE 1.73: Miguel Garcia / FloppySoftware, GPL v2 or later
  (COPYING.TXT in user 2; https://github.com/MiguelVis/te).
- CAL: Kevin Boone, GPL v3 (GPL3.TXT in user 2;
  https://github.com/kevinboone: cpm-cal).
- BBC BASIC (Z80): (c) R. T. Russell, zlib licence; BBCBASIC.COM is his
  file unchanged (https://github.com/rtrussell/BBCZ80), BASIC.COM ours.
- CPMTRIS: (c) 1996, 1999 Russell Marks, GPL v2 or later (COPYING.TXT
  in user 2); changed here for this screen and its cursor keys
  (from https://git.imzadi.de/acn/vt100-games).
  The source of these six: free-src.zip beside the disk images.
- The language sets: LATIN1, CP437 and most of GREEK from Daniel Hepper's
  font8x8 (public domain), the APL signs our own, LATIN2, LATIN9, CYRILLIC
  and ARABIC from the Linux console fonts of kbd 2.9.0 (lat2-08, lat9-08,
  LatArCyrHeb-08; GPL), made by tools/mkfn1.py; their source: fonts-src.zip
  beside the disk images.

Status: work in progress. Not there yet: hard disks.
