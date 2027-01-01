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
   **Next for the user's SD2IEC: a JiffyDOS-compatible driver** (the user, 2027-01-01: "but not today"): BIOS8502 speaks JiffyDOS's serial protocol
   itself, so no ROM in the C128 is needed; faster than the KERNAL's, which the images use on such a drive now (that works in VICE, both systems).
   To be tested in VICE against a 1581 with a JiffyDOS ROM. What is known: docs/STORAGE.md "SD2IEC".
2. **Terminal translators**: the VT52's family and ANSI are built (TERM.COM, docs/CONSOLE.md "TERM") and their speed compared
   (docs/SPEED.md "Terminals"); Tektronix 4010 too (2026-12-31).
3. **Our programs on Unix**: a first version is built (cpm128, [UNIX.md](UNIX.md)); it found two faults on its first day.
4. **TWIN's menus, buttons and dialogs shared, in HZ/M**: GSXDRAW's file dialogs need them.
5. **A much better GSXDRAW** on top of those: file dialogs, desk accessories, GEM's formats. A small GEM of our own could carry it (docs/GEM.md, studied
   2026-12-31). TWIN's menus over the picture: done (same day). A menu there opens in 0.25 s (docs/SPEED.md
   "Drawing"). GEM's and Windows' files and the desk accessories: done. See "Left over from GSXDRAW" below.
6. **Files that describe programs** (.PIF; the user: "could be important"): built as .APP, docs/CONFIG.md.
7. **The BDOS**: measured (docs/SPEED.md "The BDOS's own time"); two small patches, built (`BDOSFAST`).
8. **The proxy's second way in**, for WWW64: when its agent has answered; then further up.

## GSXDRAW next (the user, 2026-12-31)

"add saving .GEM, selecting several elements and zoom first, in the spirit of GEMdraw. maybe .gem should actually be it's default format?", "wmf as well, perhaps".

1. Saving `.GEM`: done (2026-12-31), the default, as nothing is lost.
2. Selecting several elements, groups: done (2026-12-31; docs/GRAPHICS.md "GSXDRAW").
3. Zoom: done (2026-12-31; docs/GRAPHICS.md "GSXDRAW"). At four times the picture is 2560 x 800 points, larger than the screen. Later perhaps: the view
   moves along when the cursor comes to its edge.
4. Saving `.WMF` and `.SVG`: done (2026-12-31; docs/FTL.md), by translators as with `.GEM`. Later perhaps HPGL, reading too.
5. **Colours as halftones in View > Monochrome** (the user, 2026-12-31: "we should do that, in a reasonable manner"): done (same day, docs/GRAPHICS.md). The
   classic Mac's QuickDraw did not do it for programs either: on a black and white screen its eight old colours are black, but for white; the fine greys were
   patterns that the programs chose (docs/REFERENCES.md). For PRINT and PLOT the same table would do.

**GPLOT as a window program** (the user, 2026-12-31): done, GSXPLOT (docs/GPLOT.md). It saves the plot as a .GEM picture, for GSXDRAW. The plotter's numbers and
expressions (float.hz, expr.hz) are for TWCALC too, if decimal numbers turn out to be needed there.

## v0.10 (started 2026-12-29)

- Done: boxes with patterns by the 8502 (the user asked, 2026-12-29), the two GSX faults of v0.9, TERM, SCREEN PLOT, the first cpm128. Until it is out, the v0.9 disks still crash when a key is pressed in GSX.
- **REPORT.COM**, item 1 above: "Reports from real machines" below.
- **TWIN's menus, buttons and dialogs in HZ/M**, item 4: done (2026-12-30, docs/TWIN.md), TWDEMO uses them. **File dialogs in GSXDRAW**, on the same: done (same day).
- **The picture**: trump X, the Wheel of Fortune, for CKTERM; a fair by a river for TWCLOCK: done (2026-12-30, docs/SCREENS.md).
- **ANSI in TERM**, and HELP, FONT, SOUND, SCREEN and TWCLOCK in HZ/M: done (same day; docs/LANGUAGE.md).
- .APP files are built (docs/CONFIG.md ".APP files").
- **An .APP of its own, without a program** (the user, 2027-01-01): built the same day as `RUN=` (docs/CONFIG.md ".APP files"). Not there: SCREEN=, FONT= and TERM= for such a command.

## Left over from GSXDRAW (2026-12-31)

- **twwin.hz over a picture** (several windows with frames): not built. No program needs it yet: an accessory brings its own window, and moves it. hiui.hz
  lacks two of the calls it wants (VFRAME, TWOFF).
- **GSX's calls 122 and 123** (pointer on, off) in our driver: no room. Its bank 0 part has 1 byte left, its other part's page is nearly full. hiui.hz has a pointer
  of its own meanwhile. Room could come from larger letters drawn by the 8502 instead of DRAW_GLYPH (374 bytes).
- **640 x 400 on a real C128**: DDC400.PRL is there to be tried: is the picture's first line at the top, and do the fields meet? (VDCMODES.md "Interlaced")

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
- **Charts**: bars, lines and pies through GSX, in a 640 x 200 picture, printed with SCREEN PLOT. DR Graph is the model, and its limits are known.
- **Steps**: 1 the engine with its tests on the host (against Python); 2 the grid and files; 3 SYLK, CSV and clipboard; 4 charts.

**TWWRITE, a word processor**

- **Markdown is its own format**: headings, bold, italic, lists, quotes, links are plain text that every modern system reads and turns into HTML, .docx or
  PDF. The screen shows them as what they mean (bold bright, italic underlined or in a colour), not the signs.
- **RTF for what goes straight to Word or LibreOffice**: writing it is easy (the same few features), reading it only as far as text, bold, italic
  and paragraphs. No HTML (the user: "might be a bit heavy"): Markdown becomes that on the other side. Plain text always. WordStar files read: strip the high bits, know ^B ^S ^Y.
- **Rich and plain** (the user, 2026-12-31: "rich and plain text modes, switchable, like mac's textedit"): a menu item changes a document from one to the other. Plain, for .TXT,
  sources and .INI files: what is in the file is what is seen, signs too, lines may be left unwrapped, no formatting in the menus. Rich, for .MD, .RTF and
  WordStar: formatting is shown and set. A new file's type or its contents decide the mode it opens in.
  **From rich to plain** it asks which (the user: "add option to use markup and loose less formatting"): with markup (`**bold**`, `# heading`: what Markdown can say
  stays, and becomes formatting again when changed back) or the text only, after a warning that the formatting goes. As the document in memory is Markdown anyway,
  the first is only another way of showing it, and nothing is lost by it.
- **Editing**: paragraphs wrap by themselves; the text is a gap buffer with lines counted per paragraph; undo; find and replace; marking with mouse or
  shift; a word count. Page breaks shown as lines.
- **Printing** through the PRINTER option: bold and underlined by the printer's codes (Commodore, Epson), page numbers, margins.
- **Steps**: 1 wrap, edit, Markdown on the host's test screen; 2 menus and files; 3 clipboard and RTF; 4 printing.
- **Later**: a spelling check against a word list on M: (a 50,000-word list packed is about 150K).

**Decided by the user when it starts**: the names, and whether both come on the system disk (74K free; a disk of their own, "Office", is likely).

## Reports from real machines (the user's idea, 2026-12-29)

"Perhaps we need a bug reporting/diagnostic tool people can run and submit reports from a true machine?" **REPORT.COM is built** (2026-12-29): docs/REPORT.md. What was
planned; open are the BASIC program and all that needs a real machine:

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

**The order** (the user, 2026-12-30; "we are only interested in those we wrote"): TWDEMO first, "rewrite it and update it some, so that it has desk
accessories, etc.", on the shared menus, dialogs and windows (twui.hz, twwin.hz, twacc.hz); then TWCLOCK, FONT, SOUND, SCREEN, HELP. TWDESK after that, a
part at a time, its dialogs in TWDESK.OVL first. VI and K: work well and stay.

## Hi-res graphics and GSX

The user's idea, 2026-12-28. The modes: docs/VDCMODES.md. The GSX driver is built: docs/GRAPHICS.md, with what comes next.
In v0.9 (the user, 2026-12-29): the 1351 as GSX's locator, GSXDRAW, a small drawing program like
DR Draw, and DR Graph on our driver, with example graphs. The release after: a much better GSXDRAW, with file dialogs, desk
accessories, and GEM's formats, vectors (.GEM) and bitmaps (.IMG; only two colours a cell of 8 x 2).
A call "set mode n" like the PC BIOS's (the user's comparison) would need room: the resident BIOS has some 50 bytes free.

## Terminals and keys (the user's ideas, 2026-12-29)

- **Terminal translators**: VT52, VT100, VT200 with sixel, ReGIS, Tektronix. First in NET's terminal, where they are of use at
  once: VT52 and VT100 text, then Tektronix (in TERM since 2026-12-31, not in NET), then ReGIS and sixel (two colours a cell). The line and fill
  code of the GSX driver does the drawing. For other programs' output TERM.COM (built: the VT52's family, ANSI).
  Compared, with what to build first: docs/CONSOLE.md "Other terminals, compared" (one translator for the VT52's family).
- **Next, in this order** (2026-12-29; 1 to 4 for the coming release, the user; after a look at what the Amstrads and the MSX have):
  1. **Function keys**: done (docs/CONSOLE.md "Function keys").
  2. **DUP**, one program for whole disks, named after RT-11's: done (docs/STORAGE.md "DUP").
  3. **Print screen**: done: SCREEN PRINT and SCREEN PLOT (docs/SCREENS.md).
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
- **A minesweeper for TWIN** (the user, 2026-12-31): done, TWMINES (docs/TWIN.md). It took the place of Find That Mine!. Best times are kept only while it runs.
- **Solitaire for TWIN** (the user, 2026-12-31: "solitaire!"; for v0.11), ours: done, TWSOL (docs/TWIN.md), on CP/M 3's and
  the desktop disk. CP/M 2.2's has 8K free and it needs 12: something would have to go (CAL, TE).
- **Amstrad programs**: those that use only the BDOS or GSX could run; others expect the Amstrad's screen codes (much like a
  VT52), so after the VT52 translator. Games that use the hardware will not.

## A faster BDOS? (the user's question, 2026-12-29)

Not a rewrite: most of the time goes into the drives and the console below the BDOS, and programs rely on its quirks. ZSDOS is
a rewrite, and it printed a little slower than DRI's (docs/SPEED.md). **Measured 2026-12-29** (docs/SPEED.md "The BDOS's own time",
tests/bdosprof.py): two places stand out, the directory's checksum (opening files, logins) and the way in and out of function 2
(text). Each is a small patch, as tools/ccppatch.py does for the CCP. **Built 2026-12-31** (tools/bdospatch.py, `BDOSFAST`): 24 ms an open,
50 ms a login, 16% on text by function 2.

## The joystick (JOYSTICK in config.mk, off)

To try before it goes on by default: a Bluetooth game controller as VICE's joystick 2 (the user has one, later), then a real stick
on a C128. Build with `make JOYSTICK=1 system`; all directions, the button, repeats, typing while it is held, the mouse in port 1.

## Our programs on Unix (the user's idea, 2026-12-29)

**Built the same day**: cpm128 ([UNIX.md](UNIX.md)). Not a CP/M emulator with a BIOS like ours, as first planned, but our real disks on a
simulated C128 whose drives are simulated by their results only: so TWIN, GSX and all programs run as they are, without a Unix version, and
what is tested is what is on the disk.

What could come next, most useful first: more of our tests on it instead of in VICE; the WiC64 (tests/z80run.c has a model of it); CBM files
and `K:`; a folder of this computer as a drive; pictures as sixels, which xterm, foot, WezTerm, iTerm2 and Windows Terminal show (from
their web pages; not tried).

**132 columns** (the user, 2026-12-30 and 31): a design, docs/WIDE.md: characters 5 points wide, one BIOS driver for the C128 and cpm128. Not built. First a small
test for a real C128, CKWIDE: whether the chip can do it at all.

**More fonts or tables in the VDC's memory?** (the user, 2026-12-31: "memory maps show some fonts in bank 0. can we put these in vdc?") The fonts in use
are there; bank 0 has two copies, for FONT DEFAULT (1K) and MouseText. Of each character's 16 bytes in the VDC the lower 8 are never shown: 4K in all. TWDESK
puts its emblems and state there. Moving the two copies would free some 2K of bank 0 on a machine with any VDC: worth it when bank 0 needs room.

**80 x 50, twice the height** (the user, 2026-12-31): the VDC can show 400 lines interlaced (R8 = 3), so 50 rows of text, or 640 x 400 points. Most use for
graphics; TWIN could have twice the room, and cpm128 can show it easily and without flicker (it takes the rows from R6). Against it: interlace flickers on
a real monitor (docs/VDCMODES.md). So: TWIN and the console driver ask for the number of rows instead of
knowing 25, first tried in cpm128; an optional mode on the C128 then, as 132 columns. Text and colours for 50 rows take 8000 bytes: only on a 64K VDC.
640 x 400 in 16 colours: 32,000 bytes of points and, at 8 x 2, 16,000 of colours; that is all but 16K of the VDC's memory. With two colours
640 x 400 is 32,000 bytes and 640 x 480 38,400. What it is for (the user): "a wonderful draw app" and "a nice tektronix terminal", whose 1024 x 780 points are much
better off in 400 lines than in 200. **In GSXDRAW** (the user, 2026-12-31): switched on in its View menu; the menus are
8 lines a row there for now, half as high as they look otherwise, and get their proper size in a later release. Both begin at 640 x 200; the GSX driver could offer the high picture as workstation 3 (1 is colour, 2 two colours).

**80 x 30 and 80 x 60, for PAL** (the user, 2026-12-31: "these could probably actually run on VDC", "and the corresponding bitmap modes"): 240 lines, 480 interlaced; with
bitmaps 640 x 240 and 640 x 480. Numbers 15 to 20 in docs/VDCMODES.md. **80 x 30 and 640 x 240 are right in VICE, PAL and NTSC** (CKHIRES, 2026-12-31), and since 2027-01-01 640 x 480 too (docs/VDCMODES.md "Interlaced"). TWIN and the console driver
need the number of rows as a value for it, as for 80 x 50.
Switching (the user, 2027-01-01): `MODE PAL` and `MODE NTSC`; with `MODE 30` and `MODE 25` as the plain names, as 30 rows work on NTSC in VICE too, up to the
picture's edge. First the console driver and our programs must ask for the number of rows.

**A Synclavier's terminal** (the user, 2026-12-31): its console was a VT100 with a graphics board that did a Tektronix terminal's graphics; probably Digital
Engineering's Retro-Graphics (VT640, 640 x 480; from memory, to be looked up). TERM has both, but one at a time; it would need them together, and the serial line: our RS-232
was never tried on a real C128, and which speed a Synclavier wants has to be found out.

**Screens that change their size** (the user, 2026-12-31: TWIN "say on unix"): cpm128 in a window that is made larger or smaller tells CP/M so. Needed: text
screens of other sizes in cpm128's VDC and in the console driver; TWIN's `TWNC` is a variable already, its rows are not; an event "the screen
changed" for programs, which lay out their windows again (TWDESK, TWDEMO first). The limit is 255 x 255 (the user), as TWIN's
coordinates are bytes. An option of cpm128's, beside the VDC as it is now (the user: "vdc emulation is
kind of cool"): text goes straight to the terminal's own cells, as
ANSI codes, which nearly every Unix terminal understands (the user), so the VDC's 64K are no limit. For that
the calls of twin.z80 that touch the VDC (text, boxes, attributes, save and restore, block copies) become a small layer with two versions: the C128's, as now, and
one that hands each call to cpm128, which TWINIT chooses when it finds itself there; CONOUT the same. The glyphs of fonts 2 and 3 need Unicode
characters for that (cpm128 has a table for most of them).

## .PIF files (the user's idea, 2026-12-29; the release after the coming one)

**Built 2026-12-31 as `.APP`: docs/CONFIG.md \".APP files\".** What follows is how it was thought out; not there are pictures of one's own.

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
- GEM's desktop on the PC had a set of icons for kinds of programs to choose from: sixteen, each with a second one for
  documents (docs/GEM.md, also what its record of a program holds and what else TWDESK could take over).
- **The name** (the user, 2026-12-29: "maybe just .ini or maybe .app for extension?"). Proposal: the text inside as in our .INI files,
  so the same code reads it, and the type **.APP**: it says what it is, and TWDESK can show an .APP as the program with its icon.
  Plain .INI would mix them with settings. OPEN now takes an .APP for a program file; none of ours is one, so that meaning
  goes, or OPEN looks at the first character (`[`). Not decided yet.

## Bring-up order rule

Get the Z80 handoff working before anything else, then output, then
reading, then writing. Test each in VICE, then on real hardware.
