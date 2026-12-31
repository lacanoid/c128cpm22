CP/M 3 for the Commodore 128
============================

cpm3.d81 is a bootable 3.5" disk for a 1581 drive (or VICE's x128 with
a 1581 as drive 8): Digital Research's CP/M 3 (CP/M Plus) with a new
BIOS. It is built from https://github.com/lacanoid/c128cpm22 (make
cpm3; this copy: images/cpm3.d81). This text is on the disk as
README.TXT.

It is new: so far it has only run in VICE. Keep copies of your files.

Starting it
-----------
- Put the disk in drive 8 and switch the C128 on (or reset it).
- VICE: x128 -80col -drive8type 1581 -8 cpm3.d81
  Add -reu -reusize 2048 for the RAM disk M:.
- cpm3.prg (images/) is all of the system in one program: LOAD and RUN it.
  After REU INSTALL it needs no disk: the RAM disk is A:, drive 8 is M:.
It uses the 80-column screen only (RGBI).

What is different from our CP/M 2.2 (cpm22.d81)
-----------------------------------------------
- 60K for programs (2.2: 52K).
- Digital Research's CP/M 3 programs: DIR TYPE ERASE RENAME PIP SHOW SET
  SETDEF SUBMIT DATE DEVICE ED GET PUT SAVE. HELP shows how to use them.
- A clock: DATE, DATE 12/25/95 20:15:00. A reset sets it to 1978.
- CBM MOUNT [D9] makes the Commodore disk in drive 9 K:, to read and
  write (HELP MOUNT).
- Disks can be changed at the A> prompt without ^C.
- Text on the screen comes more slowly than with 2.2 (about 740
  characters a second; 2.2 about 1350), but faster than with Commodore's
  CP/M 3 (about 260).

The same: the drives (A:, B: 1581 or 1571; M: in the REU), the keyboard,
the screen modes, and our programs MODE CLS FONT REU REBOOT SOUND SCREEN XDIR
CBM DUP TERM NET TWWW VI TWDESK OPEN COMPILE SET SHOW SETUP CONFIG HELP DUMP. (TWRUN
helps TWDESK; DRISET and DRISHOW are Digital Research's SET and SHOW, which
ours start.) User areas: 2 TWCLOCK, a clock with a picture, and GSXDRAW,
to draw (these two, TWWW, DUP and TERM are not on the ZPM3 disk), 3 games,
BLOKI, CWORDLE and FTM, 4 fonts, sounds and desk accessories,
5 BBC BASIC (the command BASIC), 6 demos, 13 TWDESK's trash, 14 settings
(CONFIG.INI, DESKTOP.INI).
M: is shared: files put there by one system are seen by the other after a
reset.

CPM3.SYS is the system itself and CCP.COM the command line: don't erase
or replace them. To make another disk, copy this one whole.

Keys typed while a program runs are kept, up to 15, as with CP/M 2.2
(CP/M 3's own BDOS keeps only the last; ours is patched). ^S stops the
output only when no other key is waiting.

FTM (Find That Mine!) is (c) 2012-2020 Miguel Garcia / FloppySoftware,
GPL v3 or later (GPL3.TXT beside it); changed here to start without the
name of a terminal. Its source: free-src.zip beside the disk images
(from https://github.com/MiguelVis/ftm).
CWORDLE is (c) Kevin Boone, GPL v3 (https://github.com/kevinboone/cwordle).

Digital Research's programs are used under DRDOS, Inc.'s permission of
2022 to use, change and pass on CP/M. The rest: see the repository.
