# Plan

**What comes next** is from "TWWW, a web browser" on. Steps 0 to 4 before it are the first plan (December 2026), kept
as history: all of it but the hard disks has been done since, whatever the boxes say. What the system is
now: README.md and docs/DESIGN.md.

The port is a new **non-banked CP/M 2.2 BIOS** under the stock DRI CCP and
BDOS. Most hardware problems are solved in Commodore's CP/M 3 BIOS
(`refs/c128cpm/cpm`); the work is mostly taking those solutions into 2.2's
simpler BIOS interface and adding what CP/M 3's BDOS did for us
(blocking/deblocking: 2.2's BDOS works in 128-byte records only).

## Step 0: tooling and references (this commit)

- [x] Toolchain choice: asl (Z80, 8080), ca65 (8502), VICE, Python
- [x] `tools/bootstrap.sh`, `tools/fetch-refs.sh` (pinned commits)
- [x] `tools/mkd64.py`: bootable .d64/.d71/.d81 with BAM, tested
- [x] Smoke test: boot sector -> Z80 -> back to the 8502 (`make run`)
- [x] Drafts: `src/bios/diskdefs.z80`, `src/bios/reuebr.z80`
- [ ] Assemble everything on the Mac and fix syntax (not done yet)
- [ ] Smoke test passes in x128
- [ ] `make cpm22` builds CCP (2048 bytes) and BDOS (3584 bytes)

## Step 1: first boot to `A>`

1. [x] **Loader** (src/boot/loader.s, `make system`): the boot sector
   loads BIOS8502 (extra sectors) and `CPM22.SYS` (KERNAL LOAD into bank
   1), sets up the MMU and the switch routines, and starts the Z80 at
   the cold-boot entry (docs/DESIGN.md "The CP/M loader"). Boots in VICE
   to the CCP's `Bdos Err On A: Select`.
   The system disk is now also the CP/M disk (docs/STORAGE.md "1581").
   [x] The same as a program, `RUN"CPM"` (src/boot/cpmprg.s).
2. **BIOS skeleton** (src/bios/bios.z80): [x] the 17-entry jump table,
   page zero, BOOT, CONOUT on the VDC, CONIN/CONST, BIOS8502 calls
   (B85CALL). [ ] WBOOT reloading CCP+BDOS (from bank 0 or the REU),
   LIST.
3. [x] **Disk READ** through BIOS8502, with DEBLOCK (Alteration Guide
   algorithm) for 256-byte sectors: the 1581 first (src/bios/fd1581.z80,
   A: and B:), boots to `A>`.
4. [x] **WRITE** with deblocking. `make shots` boots build/cpmtest.d81,
   whose `$$$.SUB` runs DIR, TYPE, CKHELLO.COM, CKWRITE.COM (writes 200
   records, reads them back), SAVE, REN, ERA; tests/check_cpmtest.py
   then checks the written image.
5. [ ] The 1571 (C128 GCR CP/M format, as CP/M 3) and the 1541.

## Step 2: make it nice

- [x] VDC driver (src/bios/vdc.z80): ADM-3A/ADM-31/Kaypro emulation,
  scrolling by VDC block copy, blinking block cursor. Monochrome by
  default, attributes and colour as a build option (`VDCATTR`).
  Tested with `make vdctest shots`.
- [x] Keyboard (src/bios/kbd.z80): matrix scan incl. the extra keys
  ($D02F), shift/ctrl, CAPS LOCK (via the 8502: CAPSRD), auto-repeat,
  type-ahead buffer; scanned from the CIA1 timer B interrupt (Z80 IM 2).
  Test: `make run-kbdtest`, by hand.
- Warm boot from bank 0 or the REU system track instead of disk.

## Step 3: storage

- [x] REU RAM disk M: in Commodore's CP/M 3 layout (`src/bios/reu.z80`),
  REUGET/REUPUT through BIOS8502 command 4; tested with 128K, 512K,
  2 MB and 16 MB REUs and both ways with CP/M 3 (docs/STORAGE.md).
- [x] Disk tests: B: on drive 9, a drive change in `$$$.SUB`, a disk
  change mid-run, no drive, no disk, write protect.
- More floppy formats: C64 CP/M, MFM (Kaypro, Osborne, ...) on the 1571.
- Hard disk: IEC devices first (CMD HD, SD2IEC, Ultimate's drives) with
  block commands, then expansion-port storage.
- `CPMREU.COM`: add a `CPM` partition to an existing EBR from CP/M.
- A Z80 build (ZSDOS + ZCPR 1.0), later a banked CP/M 3 with ZPM3 for
  more TPA: docs/ZSYSTEM.md.

## Step 4: polish

- [x] DRI's CP/M 2.2 programs on the system disk (PIP, STAT, ED, ASM,
  LOAD, DDT, SUBMIT, XSUB, DUMP) and HELP.COM with help on them, the
  CCP's commands and the C128 (src/help/help.hlp). `make shots` runs
  HELP, STAT, PIP [V], ASM + LOAD of SAMPLE.ASM.
- A Z80 build: ZSDOS (or Z80DOS) for the BDOS, ZCPR3 for the CCP, the
  Z-System tools (the user's idea; sources and licences to check).
- Host tools in C for CBM CP/M disk images, like Commodore's `ctools`
  (the user's idea): our 1581 format and CP/M 3's 1541/1571 formats.

- Printer (device 4) via BIOS8502.
- Configuration utility (colours, keyboard, drives).
- Release disk images.

## TWWW, a web browser

First version built 2026-12-28: docs/WWW.md. Next, if it proves useful:

- packing (zlib would halve what is sent; an unpacker for the Z80 first);
- pages kept on M: or in the REU, so more is there without asking;
- custom characters (the user's idea): the proxy sends the glyphs a screen needs, TWWW
  keeps 63 in the font places that programs may use (60-7F and E0-FE of the second set),
  or borrows font 1's 80-FF and puts it back;
- pictures in low-res; bookmarks; saving a page as text;
- the same proxy for run64's `www64` on the C64 Ultimate: a second way in, over TCP;
- video: the C64 and C128 format of another project (KINO), through that second way in,
  so for run64. TWWW shows such a link as text.

## HZ/M, a small language for our programs

Zocky's suggestion, 2026-12-28; built the same day; TWWW is written in it:
docs/LANGUAGE.md. Open: whether the checker is run over the BIOS too.

**More of our programs in it** (the user, 2026-12-29), those that still change often. MODE, CONFIG and SETUP are done
(2026-12-29, docs/LANGUAGE.md). Before an assembler one goes, compare sizes and speed, and run both on the same input. The user:
should HZ/M know about TWIN? In part it does (twin.hzi: registers, the screen); menus, buttons and dialogs as tables, in a file that all
TWIN programs share, would be next, with the first of them that is remade. The BIOS and its drivers stay in assembler.

## Hi-res graphics and GSX

The user's idea, 2026-12-28. The modes: docs/VDCMODES.md. The GSX driver is built: docs/GRAPHICS.md, with what comes next.
In v0.9 (the user, 2026-12-29): the 1351 as GSX's locator, GSXDRAW, a small drawing program like
DR Draw, and DR Graph on our driver, with example graphs. The release after: a much better GSXDRAW, with file dialogs, desk
accessories, and GEM's formats, vectors (.GEM) and bitmaps (.IMG; only two colours a cell of 8 x 2).
A call "set mode n" like the PC BIOS's (the user's comparison) would need room: the resident BIOS has some 50 bytes free.

## Terminals and keys (the user's ideas, 2026-12-29)

- **Terminal translators**: VT52, VT100, VT200 with sixel, ReGIS, Tektronix. First in NET's terminal, where they are of use at
  once: VT52 and VT100 text, then Tektronix (lines only), then ReGIS and sixel (two colours a cell). The line and fill
  code of the GSX driver does the drawing. For other programs' output, on CP/M 3 an RSX; on 2.2 there is no room.
  Compared, with what to build first: docs/CONSOLE.md "Other terminals, compared" (one translator for the VT52's family).
- **Next, in this order** (2026-12-29; 1 to 4 for the coming release, the user; after a look at what the Amstrads and the MSX have):
  1. **Function keys**: done (docs/CONSOLE.md "Function keys").
  2. **DUP**, one program for whole disks, named after RT-11's: done (docs/STORAGE.md "DUP").
  3. **Print screen**: done: SHOT PRINT and SHOT PLOT (docs/SCREENS.md).
  4. **PC disks** (FAT, 720K, on a 1581): on CP/M 3 a drive letter by an RSX, as `K:` is; on 2.2 a program that
     copies files, as CBM does. VICE (its source, src/drive/iec/fdd.c, 2026-12-29): a .d81 always has 10 sectors of
     512 bytes a track, whatever is on it, and a file of 737280 bytes is not taken for a 1581 disk. So a FAT disk with
     10 sectors a track (800K, which FAT allows) can be tested there; 720K, with 9, only on a real 1581. The number of
     sectors must come from the disk's first sector (its BPB), nowhere fixed.
     **On hold** (the user, 2026-12-29: no such hardware here to test on). Atari ST and MSX disks are the same thing. What
     two sources say, Craig Bruce's Little Red Reader (http://csbruce.com/cbm/hacking/hacking04.txt and hacking05.txt)
     and the 1581's ROM (https://github.com/mist64/cbmsrc, DOS_1581): log in with QUERY DISK FORMAT (`U0` 1Ah), as INQUIRE takes a
     512-byte disk for one with 10 sectors a side; read `U0` 00h, cylinder 0-79, sector from 1, count, write 02h, with 10h more
     for the PC's *first* side; a read of several sectors goes on to the other side; a login can take 12 s; use
     channel 15 only. A trial in BIOS8502 (512-byte sectors through the cache, about 250 bytes) was written, not run.
  5. Later: **other CP/M formats** (Kaypro, Osborne, ... on a 1571). They need the BIOS's sector reads and disk
     tables, below what an RSX sees, so more likely a build option.
- **Front-end commands** (the user's idea, 2026-12-29): SET, SHOW and COMPILE: done (docs/CONFIG.md, docs/CONSOLE.md).
- **Amstrad programs**: those that use only the BDOS or GSX could run; others expect the Amstrad's screen codes (much like a
  VT52), so after the VT52 translator. Games that use the hardware will not.

## A faster BDOS? (the user's question, 2026-12-29)

Not a rewrite: most of the time goes into the drives and the console below the BDOS, and programs rely on its quirks. ZSDOS is
a rewrite, and it printed a little slower than DRI's (docs/SPEED.md). First measure where the BDOS itself spends its
time (tests/bdosrun.c can count cycles by address): directory searches on big disks, function 2's work for each
character, the allocation vector at a login. Then patch the one or two places that stand out, as tools/ccppatch.py does for the CCP.

## The joystick (JOYSTICK in config.mk, off)

To try before it goes on by default: a Bluetooth game controller as VICE's joystick 2 (the user has one, later), then a real stick
on a C128. Build with `make JOYSTICK=1 system`; all directions, the button, repeats, typing while it is held, the mouse in port 1.

## Our programs on Unix (the user's idea, 2026-12-29; after the coming release)

A fast CP/M emulator with a BIOS compatible with ours, so that TWDESK, MODE, NET and the rest run in a terminal window: "mouse is
available. so are other things." What it needs: CONMODE and the settings blocks (docs/CONSOLE.md), the terminal's mouse and
colours, the clock, and the network without a WiC64.

TWIN and GSX talk to the VDC only where there is one. On Unix they give their output to a layer that converts between the Unix
terminal and CP/M's (the user): TWIN's few lowest routines (a cell, a run, a block copy, the pointer) and the GSX driver are the
places to change; text, colours and mouse go to the terminal, hi-res pictures too, as
sixels, which many Unix terminals show (the user), so no window of our own is needed. TWIN is part of each program, so a program either looks at its
start which screen it is on, or is built for Unix. tests/z80run.c has a start of each: a Z80, the BDOS, a VDC, bank 0, a WiC64. Others' emulators to look at
first, with their licences: RunCPM, tnylpo, ntvcm (from memory, none tried).

## .PIF files (the user's idea, 2026-12-29; the release after the coming one)

As on Windows: a small text file, `NAME.PIF`, that describes a program, to fit new and old programs into the system. OPEN and
TWDESK read it. What it could say: the title, the program and where it is (drive, user area), arguments, the screen mode
and colours, the types it opens, whether to wait for a key at the end, and an icon. [RUN] and [OPEN] in CONFIG.INI
hold some of this now; a .PIF would come with its program instead.

- **The icon**: 16 bytes in hex, an emblem as TWDESK's own (two glyphs, docs/TWIN.md "Programs' emblems"), or the number of a
  built-in one. The user: user-defined characters too, for the program itself.
- **Room**: font 2's 01-1E are full with TWDESK's 15 emblems; those of .PIF files would take the places of
  emblems that are not on the screen, so 15 different ones at a time.
- **To solve**: TWDESK never reads files to draw icons, as that is slow on a 1541 or 1571. One file for a disk's icons,
  written by TWDESK when it finds a new .PIF, would do.
- GEM's desktop on the PC had a set of icons for kinds of programs to choose from; its list is still to be found.

## Bring-up order rule

Get the Z80 handoff working before anything else, then output, then
reading, then writing. Test each in VICE, then on real hardware.
