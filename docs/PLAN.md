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

## The order (after v0.9; agreed with the user, 2026-12-29)

What helps most people first, and what other work rests on before that work. Details are in the sections below.

1. **A real C128.** Nearly everything has run in VICE only. The user has no C128 with a 1581 and an 80-column monitor
   ready, but an SD2IEC; so others have to be able to test and report: "Reports from real machines" below.
2. **Terminal translators**: the VT52's family is built (TERM.COM, docs/CONSOLE.md "TERM"); next ANSI, Tektronix. The speed of the console's operations is
   measured already (CKOPS, docs/SPEED.md "Operations").
3. **Our programs on Unix**, a first version: moved up from the last place, as it "might help us debug programs faster" (the user, 2026-12-29). Each VICE
   run takes minutes, a run on the host seconds, with every memory access open to checks. For that a window is not needed first: whole programs
   (TWDESK, GSXDRAW) with keys and mouse from a script, the screen as text or a picture. VICE stays for the last check: timing, disks, the 8502.
4. **TWIN's menus, buttons and dialogs shared, in HZ/M**: GSXDRAW's file dialogs need them.
5. **A much better GSXDRAW** on top of those: file dialogs, desk accessories, GEM's formats.
6. **Files that describe programs** (.PIF; the user: "could be important").
7. **The BDOS**: measured (docs/SPEED.md "The BDOS's own time"); two small patches are worth a try.
8. **The proxy's second way in**, for WWW64: when its agent has answered; then further up.

## A spreadsheet and a word processor for TWIN (the user's idea, 2026-12-29)

Our own, "twin versions", with windows, menus, the mouse and the clipboard, and "something which can reasonably communicate with modern
systems". Plans, nothing built. Both rest on item 4 above (menus, buttons, dialogs in HZ/M), so after it; the spreadsheet first: a grid
suits a text screen, and what it needs (a field to type in, a file dialog) the word processor needs too. WordStar and SuperCalc themselves
should run as they are, installed for the ADM-31 (not tried).

**What both share**

- **Modern text**: UTF-8 in and out, as TWWW does it already: the letters of the loaded font (Latin-1, Latin-2, Greek, ...) become their
  codes, what the font has not becomes a likeness, and the user is told when saving would lose something. Lines end in LF or CR LF; both are read.
- **How files travel**: a web address opened in place (`http://...`, through the WiC64, as NET GET does), a Commodore disk (K:), or a
  disk image with cpmimg on the other machine. Sending *to* a modern system needs a receiver: cbmproxy could get a folder for uploads (a PUT with a
  password). The WiC64's file upload is not tried.
- **The clipboard** has text, so cells and paragraphs go to and from NOTEPAD, VI, TWWW and each other: cells with tabs between them.
- **In memory**: the TPA has 52K, TWIN and a program some 20K. Files of 25K or so; more in bank 0's borrowed 10K or on M: later.

**TWCALC, a spreadsheet**

- **SYLK (.SLK) is its own file** (the user's idea, 2026-12-29; proposed, not decided): Microsoft's format for exchanging sheets, from Multiplan's time.
  Plain text, one short record a line (`C;Y4;X2;K6;ESUM(R[-3]C:R[-1]C)`), so it can be read and written as it goes by, with little code. It has
  what CSV has not: formulas, column widths, number formats. Excel and LibreOffice open it, so no format of our own is needed.
  - To solve: formulas are in R1C1 form, so they are translated from and to `B1:B3`. Letters beyond ASCII are the weak point: programs differ there.
  - To try before deciding: files from today's Excel and LibreOffice, both ways. Excel may warn about .SLK files or refuse them, by its security settings.
- **CSV for values**, and TAB-separated text: commas or semicolons, quotes, decimal point or comma (found when reading, asked when not clear).
  A CSV must not begin with `ID`: Excel takes it for SYLK then. DIF (VisiCalc's) has values only and adds nothing to CSV. .XLSX is out of reach on
  the C128 (zipped XML).
- **Size**: 64 columns, 254 rows, only used cells take memory: about 1500 in 20K.
- **Numbers**: decimal, 10 digits or so, so that 0.10 stays 0.10: BCD routines of our own. The choice is measured first: recalculating 500 cells
  should take about a second.
- **Formulas** as everywhere: `=A1+B2*3`, `$`, SUM, AVERAGE, MIN, MAX, COUNT, IF, ROUND; recalculated in order of need, circles are found.
- **Screen**: a grid of 8 columns by 18 rows, the formula's line above it, marking with mouse or keys; copying changes the addresses.
- **Charts**: bars, lines and pies through GSX, in a 640 x 200 picture, printed with SHOT PLOT. DR Graph is the model, and its limits are known.
- **Steps**: 1 the engine with its tests on the host (against Python); 2 the grid and files; 3 SYLK, CSV and clipboard; 4 charts.

**TWWRITE, a word processor**

- **Markdown is its own format**: headings, bold, italic, lists, quotes, links are plain text that every modern system reads and turns into HTML, .docx or
  PDF. The screen shows them as what they mean (bold bright, italic underlined or in a colour), not the signs.
- **RTF for what goes straight to Word or LibreOffice**: writing it is easy (the same few features), reading it only as far as text, bold, italic
  and paragraphs. No HTML (the user: "might be a bit heavy"): Markdown becomes that on the other side. Plain text always. WordStar files read: strip the high bits, know ^B ^S ^Y.
- **Editing**: paragraphs wrap by themselves; the text is a gap buffer with lines counted per paragraph; undo; find and replace; marking with mouse or
  shift; a word count. Page breaks shown as lines.
- **Printing** through the PRINTER option: bold and underlined by the printer's codes (Commodore, Epson), page numbers, margins.
- **Steps**: 1 wrap, edit, Markdown on the host's test screen; 2 menus and files; 3 clipboard and RTF; 4 printing.
- **Later**: a spelling check against a word list on M: (a 50,000-word list packed is about 150K).

**Decided by the user when it starts**: the names, and whether both come on the system disk (74K free; a disk of their own, "Office", is likely).

## Reports from real machines (the user's idea, 2026-12-29)

"Perhaps we need a bug reporting/diagnostic tool people can run and submit reports from a true machine?" A proposal, not built:

- **One program on the diagnostics disk** (diag.d81), REPORT.COM, not on the system disks. It asks little, runs the checks one after
  another, and writes REPORT.TXT: the build, PAL or NTSC, the VDC's version and memory, the REU's size, each drive's
  type and what its ROM says, disk speeds, the console's speeds, the mouse, the clock, the WiC64, the printer if one says yes.
- **It writes each step down before it does it**, so that after a hang the file ends with the step that hung.
- **What only a person sees or hears** (colours, blinking, the sound, the mouse's direction) it asks: Y, N or a remark.
- **Sending it**: as an issue on GitHub, from a form with the same headings. Nothing is sent by the program itself, and the report has
  no names, no network address, no file names from other disks.
- **If CP/M does not start at all** no CP/M program helps: a small BASIC program for that case, which says on
  the 40-column screen what the drive answers and how far the start came.
- **Without a 1581**: a drive that knows no burst commands is taken for a 1581 already and read by the plain block commands
  (src/bios/fd1581.z80), so an SD2IEC with cpm22.d81 mounted may start as it is, slowly. Not tried on one; the user has one.
- **Without an 80-column monitor**: the C128's RGBI socket has a monochrome picture for a composite monitor or a TV on pin 7
  (from memory: check the manual before anyone solders).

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
  code of the GSX driver does the drawing. For other programs' output TERM.COM (built: the VT52's family).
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
a rewrite, and it printed a little slower than DRI's (docs/SPEED.md). **Measured 2026-12-29** (docs/SPEED.md "The BDOS's own time",
tests/bdosprof.py): two places stand out, the directory's checksum (opening files, logins) and the way in and out of function 2
(text). Each is a small patch, as tools/ccppatch.py does for the CCP, if the bytes can be found; about 20 ms an open and 10% on text.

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

**Research, 2026-12-29** (web pages and licence files only; nothing downloaded or tried):

- **Proposal: our own host program**, from the device models tests/z80run.c has (the video chip, bank 0, CONMODE, the WiC64). No emulator
  looked at has those, so building on one saves little. Under free licences there are [RunCPM](https://github.com/MockbaTheBorg/RunCPM) (MIT),
  [tnylpo](https://gitlab.com/gbrein/tnylpo) (BSD), [ntvcm](https://github.com/davidly/ntvcm) (CC0) and
  [z80pack](https://github.com/udo-munk/z80pack) (MIT): good for comparing.
- **The CPU**: z80run.c's stops at some instructions. [superzazu/z80](https://github.com/superzazu/z80) (MIT, C) is said to pass zexall and
  is among the fastest in [one comparison](https://rejunity.github.io/z80-from-schematics/). A download: ask first.
- **The screen**: keep the simulated video memory, compare it with the last picture some 30 times a second, and send only what changed.
  TWIN and GSX might then run as they are, without a Unix version. Not tried; the first thing to find out.
- **Pictures as sixels**: xterm, foot, WezTerm, iTerm2 and Windows Terminal show them; kitty has its own way; Apple's Terminal
  probably not (sources disagree; try it). All of them report the mouse. None reports a key's release or C=.
- **First step**: TWDESK with text and mouse only.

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
- **The name** (the user, 2026-12-29: "maybe just .ini or maybe .app for extension?"). Proposal: the text inside as in our .INI files,
  so the same code reads it, and the type **.APP**: it says what it is, and TWDESK can show an .APP as the program with its icon.
  Plain .INI would mix them with settings. OPEN now takes an .APP for a program file; none of ours is one, so that meaning
  goes, or OPEN looks at the first character (`[`). Not decided yet.

## Bring-up order rule

Get the Z80 handoff working before anything else, then output, then
reading, then writing. Test each in VICE, then on real hardware.
