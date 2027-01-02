# Hi-res graphics: useful modes, and GSX

The user, 2026-12-28: a GSX driver for our system, with better graphics than
low-res, and first a list of useful modes. Every mode of ours has to work in VICE.
**CKHIRES.COM** (user area 6; `src/test/cpm/ckhires.hz`) shows them all, from a menu since
2026-12-31, with 240 and 480 lines and tall text screens besides; the GSX driver is built (below).

## What VICE 3.10 shows (2026-12-28)

| Mode | In VICE |
| --- | --- |
| 640 x 200: two colours; colours by cells 8, 4 and 2 lines high | **exact** |
| 320 x 200: two colours; colours by cells 8, 4 and 2 lines high | **exact** |
| 640 x 400 and 320 x 400 interlaced | right (2027-01-01); it flickers |

"Exact": each point of the test picture was compared with a screenshot. Going into a mode and
back to the text works on CP/M 2.2 and CP/M 3, and the text comes back as it was.

**Interlaced**: the bitmap is read as two halves, first the lines 0, 2, 4 ..., then 1, 3, 5 ..., with a gap of one row of cells between them
(VDCMODES.md "Interlaced"). Until 2027-01-01 we left no gap, and blamed VICE for two fields that did not meet; the user asked "are you sure you are setting
the VDC quite right?" Not seen on a real C128 yet (CKHIRES, modes I to L).

CKHIRES has three pictures, chosen with 1, 2 and 3: points and lines, and two test cards like
television's (the user's idea), which show if circles are round. The round card took between 8 and
16 seconds at real speed: circles and patterns are drawn point by point. A driver needs faster lines and fills.

## The VDC's modes

![The video chip's memory: text, GSX, low-res](pictures/map-vdc.svg)

A page of its own, with numbers, memory and registers: **docs/VDCMODES.md**.

## GSX

Digital Research's Graphics System eXtension, about 1982: programs draw through BDOS
function 115 with coordinates from 0 to 32767, and a driver, loaded from the disk, does
it for one screen, printer or plotter. DR Graph and DR Draw use it; GEM's VDI
came out of it. The manuals and sources: docs/REFERENCES.md "GSX".

What may be passed on: DRDOS's permission of July 2022 (http://www.cpm.z80.de/license.html) is for
"CP/M and its derivatives", and does not name GSX. A driver of ours is ours.

### How it works (from DRI's guide of 1982 and its sources)

- **GSX.SYS** (the GDOS) catches BDOS call 115 and passes the others on. It turns the program's
  coordinates (0-32767) into the driver's points, at most 75 in a call, and loads another driver when a
  program opens another device. It takes 1 KB, and assembles without errors with DRI's RMAC and LINK
  on the host.
- **The loader**: GENGRAF puts it in front of a program's .COM. At the start it reads ASSIGN.SYS, loads
  the first driver below the BDOS and GSX.SYS below that, and lowers the address at 0006h. So nothing
  is resident without a graphics program, and CP/M 2.2 and 3 are alike to it.
- **ASSIGN.SYS**: a line for each driver, at most five: `01 A:DDC128`. The largest must be first:
  it sets the room for all.
- **A driver** is a page-relocatable .PRL, begun on a page boundary, right behind GSX.SYS. It is
  called with DE = the addresses of five arrays: control, numbers in, points in, numbers out, points out.
  All are words. y = 0 is at the bottom.

A screen driver must have:

| Function | |
| --- | --- |
| 1-4 | open, close, clear, update |
| 5 | escapes: text size, text or graphics, cursor moves, erase, text at the cursor (1-12, 15), the graphics cursor (18, 19) |
| 6, 7, 8, 9 | lines, markers, text, filled areas |
| 10, 11 | cell array (an outline will do), bars |
| 12, 14, 15, 17, 18, 20, 22, 25, 26 | text height, colours, line types, marker types |
| 33 | input mode, only if there is input: 28 (locator) could be our mouse |

### Our driver: DDC128.PRL (built 2026-12-29)

`make build/ddc128.prl`; the source is src/gsx/ddc128.hz, in HZ/M, with the inner loops in assembler. Mode 4 of
docs/VDCMODES.md: 640 x 200, 16 colours, a cell of 8 x 2 points. It needs a VDC with 64K.
The name is as DRI's: DD for device driver, then the machine.

To use it: `DDC128.PRL`, GSX.SYS and GSX.COM (below) on the disk, then `GSX PROGRAM`. The same files work on CP/M 2.2 and CP/M 3.

- **There**: all of the table above; also bars, arcs, pies and circles; text in 8 sizes and four directions; 6
  halftones and 6 hatches; the four writing modes; the cell array; locator (the mouse and the cursor keys, below) and
  string input; the graphics cursor, a cross.
- **Not there**: wide lines, more fonts, reading the picture back, hard copy.
- **It draws straight into the VDC's memory.** A copy of the picture would take 16 KB of the TPA. Nearly all drawing is the 8502's
  (below); level pieces and fills go by the VDC's own fills.
- **Colours clash** where a cell would need three: the last one wins. A cell filled in both its lines keeps the fill as
  its first colour, so that what is drawn on top costs nothing.
- **XOR** turns the points of a cell round in the cell's own colours, so drawing twice leaves no trace. Only a cell
  that was never drawn in gets the ink.
- **After a program ends** without closing: a warm boot brings the text back.

Times in ms, counted on the host (the Z80 and the 8502 at 2 MHz). **The VDC's waits come on top, and they are often the larger part**: what a C128
needs, as VICE has it, is in docs/SPEED.md "Drawing"; the gains are smaller there.

| | the Z80 alone (v0.9) | v0.10 | now |
| --- | --- | --- | --- |
| slanted line, 600 x 100 points | 198 | about 85 | 75 |
| upright line, 150 points | 65 | 64 | 30 |
| level line, 600 points, dashed; in XOR | 76; 103 | 83; 95 | 45; 51 |
| slanted line in XOR | | 193 | 75 |
| filled box, 400 x 150 | 475 | 92 | 92 |
| box in XOR, 300 x 100 | | 2970 | 920 |
| filled triangle, 300 x 150 | | 810 | 420 |
| filled circle, radius 80 | | 620 | 405 |
| cell array, 4 colours, 200 x 100 | | 1860 | 80 |
| 11 letters at a multiple of 8 points | 234 | 17 | 18 |
| 11 letters anywhere else; transparent | 234 | 264; 170 | 36; 34 |
| 11 letters of twice the size | | 568 | 500 |
| copy of 192 x 118 points | | | 86 |

**Slanted lines by the 8502** (the user's idea; measured 2026-12-29 in VICE, by CIA2's timers, VDC waits included). The same
line, cell by cell, in three versions: the driver's Z80 code; that code for the 8502 at 2 MHz; and the 8502 with the
VDC addresses carried along from cell to cell, not worked out for each. Milliseconds, the handoff included:

| | Z80 | 8502 | 8502, addresses carried | |
| --- | --- | --- | --- | --- |
| 600 x 100 points | 233 | 164 | 145 | 1.6 times |
| 600 x 20 | 151 | 115 | 103 | 1.5 |
| 600 x 180, leftwards | 290 | 199 | 176 | 1.65 |
| 60 x 150, steep | 168 | 108 | 92 | 1.8 |
| 150 x 150 | 173 | 112 | 98 | 1.8 |
| 600 x 100, dashed | 224 | 161 | 142 | 1.6 |
| over a filled box, 600 x 140 | 261 | 182 | 159 | 1.6 |
| 30 x 10 | 20 | 17 | 16 | 1.3 |
| 59 lines of 8 x 6 | 483 | 388 | 357 | 1.35 |

All three drew the same picture each time. A handoff alone is 0.24 ms. The last one is in the driver now.

**The 8502's part** (the user: "speed up the 8502 drawing code", "make graphics stuff run on faster 8502 if possible"; since 2026-12-31 it draws
nearly everything). It is in two places:

- **ddcfast.s**, at 0800-09FF, 0B00 and 0D00-0FFF in bank 0, which are BASIC's and which the Z80 can neither read nor write (it has its ROM there): the
  driver loads it higher up, and BIOS8502's command 14 (run the code at the address in the mailbox) has it copy itself down. Command 13 calls it. In
  it: lines in all four writing modes, solid and patterned boxes, letters on whole cells, and `flush`, which puts points into one cell and minds its colours.
- **ddcdraw.hz**, as 6502 code between its Z80 code, called through the first (mailbox byte 0 = 80h, the address in bytes 8 and 9). It uses the first one's routines, whose
  addresses the Makefile takes from the linker (build/ddcfast.inc). In it: `SPANS`, `AREAS`, `TEXTS`, `COPYS`.

What the Z80 still does: GSX's calls, clipping of lines, the corners of circles, the edges of areas, turned and larger letters.

- **Pieces of rows go on a list** of 16 (`SPAN`), and `SPANS` draws them in one call, a handoff being 0.24 ms.
- **Areas**: the Z80 makes the table of edges; `AREAS` finds where each row crosses them and draws it, 16 rows a call, as no key is read meanwhile.
- **Letters** of size 1, upright, are written up to 31 at a time, their shapes out of the VDC's own font (so a font loaded by FONT shows). At a multiple
  of 8 points, in the replace mode, a row of points of all of them goes out in one go; anywhere else their rows are first moved by 1-7 points, then
  written cell by cell.
- **Upright lines**, solid, are drawn as a box's side is: a cell's colours are looked at once for its two rows. A pattern's box has two of them, its outline.
- **Boxes** give the 8502 whole pairs of rows only: a row alone at the top or bottom shares its cells with a row that is not the box's, and its cells' colours
  are looked at first (`careful`), as for level lines. All patterns repeat after 4 rows, so 4 bytes say them. Cell arrays are boxes too.

So the driver needs a BIOS8502 of build 98 or later; with an older one it says it cannot open. The host's Z80 runner has a small 8502 for it (tests/z80run.c,
each instruction counted as 4 cycles, so its times are rough). Free: 1 byte in the driver's bank 0 part, 4 at 0800, none at 0B00, 5 at 0D00.

**The same picture, but for three old faults** (some 200 random sequences of calls were compared point by point with the driver before; tests/test_gsx.py has the faults now):
text, dashes and XOR over a box *in their own colour* lost their paper or did not show at all; a line over a cell array's cells of colour 0
lit whole cells; a dashed level line spoiled the row beside it in a box. Where three colours meet in a cell, another one may win than before.
  Since 2027-01-02 an area's own rows look first too (ARPIECE, SPF): two rows share a cell's colours, and at its edges the other row may be somebody else's.

**Block copies, function 109** (GEM's number for its own; 2026-12-31), by the VDC itself, whole cells and pairs of rows, points and colours:

| | |
| --- | --- |
| control | 109; 3 points in; 2 numbers in |
| points | two corners of the rectangle (its cells are taken whole), then the upper left corner of the new place |
| intin[0] | 0: to the new place, which may overlap; 1: to the VDC's spare memory (C000-FFFF); 2: back from there to where the two corners are |
| intin[1] | for 1 and 2: where in the spare memory, from 0; 12 bytes for each 8 x 8 points |

It does not look at the screen's edges or at the clipping rectangle. For windows and menus over a picture; hiui.hz still does its own. Tried on the host only, no program uses it yet.

**Two colours a cell, mixed: function 130** (ours, 2026-12-31; the user: "fast char cell aligned halftone fill. background,foreground,halftone value"). 16 colours
become some hundreds this way: two of them and one of six halftones in each cell of 8 x 2 points.

| | |
| --- | --- |
| control | 130; 1 point in; 1 + n numbers in |
| points | the upper left corner of the first cell |
| intin[0] | how high: pairs of rows; + 256 x (how many cells wide each number is, less one) |
| intin[1..n] | a number for each piece across: the colour of the pattern's points, + 16 x the colour between them, + 256 x the filling: 1-6 halftones from thin to thick, 7 all, 8-13 hatches |

The colours are the VDC's own numbers here (docs/VDCMODES.md), not GSX's. One number makes a box; 80 of them, once for each two rows, a picture of 80 x 100 cells
(2.8 s in VICE, mostly the calls). It does not look at the screen's edges. CKGSX's sunset is drawn with it: some 40 mixtures.

**Workstation 2: two colours** (2026-12-31; the user: "monochrome mode for bitmap as well, which skips attribute handling"). Function 1 with
2 as its first number instead of 1. Colour 0 is black, all others are white; the cells' colours are set once and never looked at again. 14 to
27% faster than colour in VICE, for lines, areas and letters (docs/SPEED.md "Drawing"): the rest of the time is the dots', which are the same.

- GSXDRAW: View > Monochrome (and 640 x 400). A picture keeps its colours. A solid filling is shown as a halftone as light as its colour: blue, red,
  magenta, green, cyan, yellow are the six from thin to thick, white is solid (gsxdraw.hz `shades`). Lines, markers and text are white, black is black, a filling
  with a pattern keeps it. Only GSXDRAW does so: to other programs every colour is white. What is saved so opens so again; the next picture with colours
  brings them back, unless the menu asked for black and white.
- With an ASSIGN.SYS that has a line for 1, a second one is needed: `02 A:DDC128`. Without the file it works by itself.
- It is one driver: both halves are assembled a second time (`MONO` = 1), both kinds have the same addresses, and tools/mkprl.py puts the bytes that
  differ behind each half as patches. So an `IF MONO` in ddcdraw.hz or ddcfast.s needs as many bytes either way.

**Clipping, function 129** (2026-12-31), as GEM's `vs_clip`: control[0] = 129, one number, 1 and two corners in GSX's coordinates, or 0: the whole screen
again. Nothing is drawn outside, whatever the call; clearing the screen (3) and the graphic cursor are not clipped, and opening ends it. The driver answers with the
number: one that does not know the call gives no answer (control[4] stays 0). Lines that leave the rectangle are gone through point by point by the Z80, slower than others.

**The graphic cursor** is a cross of 17 x 9 points turned round (XOR) in the bitmap alone, their colours left as they are (the user's idea, 2026-12-31): half
the time it took as lines, 18000 cycles with the call. hiui.hz has the same cross over its dialogs.

**The mouse** (2026-12-29): the locator follows a 1351 in port 1. A button that goes down ends it, as a key does: 20h (a space)
for the left one, 21h for the right one, as GEM's VDI has it. The cursor keys work as before. The mouse is turned on for as long as GSX is open, if it
was off; in monochrome (MODE MONO) there is none. When a program asks again and again (sample mode) and gives the place it began with,
or the last one it got, the mouse goes on from where it is. Tried in VICE with a faked mouse, not with a real one.

**CKGSX.COM** (user area 6; src/test/cpm/ckgsx.hz) shows what GSX can do: filled boxes, counted, through GSX and straight to the VDC (9 with halftones, 11 solid ones, and
41 a second in VICE; 8 before the 8502 drew them), moving lines, string art, a field of bars, charts; M: draw lines with the mouse.

**Tests**: tests/test_gsx.py replays calls on the host and compares every point (lines, boxes, text in all sizes
and directions, areas, XOR). In VICE, John Elliott's GSXTEST 2 under DRI's GSX.SYS: colours on CP/M 2.2 and
CP/M 3; on 2.2 also fills, bars, arcs, pies, lines, markers and text, looked at, not measured. Under our own GSX.SYS: its
menu, lines (2.2) and cell arrays (CP/M 3). Not yet: circles there, DR Draw, a real C128.

### 640 x 400: DDC400.PRL (2026-12-31)

The user: "try making 640x400 monochrome graphics mode". It is a second driver, for any GSX program:

- A program opens **workstation 3**, or an ASSIGN.SYS names it as the only driver, `01 @:DDC400`: then programs that know
  nothing of it (DR Graph) draw with 400 rows too. `CKGSX 400` shows it.
- Two colours, points as wide as they are high, so circles are round without halving. Text is 8 x 8 points at the start: 80 x 50 letters. When a program asks for a height
  (function 12) of 14 rows or more, letters are twice as high as their points say, so 80 in a line, as on 200 rows. (Until zoom was built they were twice as wide too.)
- The same sources as DDC128's with TALL = 1 (`src/gsx/tall/shape.hz`; `flat/` has the 200 rows), all that is only for one of them in `if TALL != 0`.
- The VDC interlaces (R8 = 3; mode 8 in VDCMODES.md): rows 0, 2, 4 ... are 16000 bytes at 4000h, rows 1, 3, 5 ... 16000 more, 16320 behind the first ones (VDCMODES.md "Interlaced"). A row's
  ninth bit travels in bit 7 of the byte with the cell's number.
- It has no function 130 (cells of two colours) and answers 2 where a program asks for the number of colours.
- VICE shows it since 2027-01-01; it was never seen on a real C128. It flickers as all interlaced pictures do. cpm128 shows it (docs/UNIX.md).
  What is drawn is checked point by point in tests/test_gsx400.py.
- In GSXDRAW: **View > 640 x 400** (the user, 2026-12-31), and the same again to go back. Its bar, menus, dialogs and accessories (hiui.hz
  `hi_screen(3)`) have 8 rows of points a line there too, so they are half as high: "we can have smaller menus for now", "we'll fix this better in
  future release". Two lines fit twice in what is kept free for them above the picture. The pointer and the handles are as large as they were.
  The picture keeps its colours; it is saved as black and white only if Monochrome was on before.
- On the CP/M 2.2 disk, the desktop disk and the diagnostics disk; CP/M 3's and ZSDOS's have no room for its 18K (copy DDC400.PRL to user area 0).

### A picture in a file: META.PRL, workstation 31 (2027-01-01)

The user: "doesn't gsx support saving commands to files? or GEM VDI?" GEM's VDI does: workstation 31, its "metafile", writes the calls into a `.GEM` file. DRI's GSX guide of
1983 keeps 31 to 40 for metafiles, but says no format, and no driver for CP/M-80 is known to us. Ours (`src/gsx/meta.hz`) is a driver like the screen's:

| Call | |
| --- | --- |
| 1, workstation 31 | the file will be GEMFILE.GEM on the current drive, as with GEM |
| 5, 100, letters | another name, `[d:]NAME`, in the current user area; before anything is drawn |
| 5, 102, number | 1: a picture in black and white |
| 6 to 9, 11 | lines, markers, text, areas; bar, arc, pie, disc: into the file |
| 12 to 25 | sizes, turns, colours, styles: written when something is drawn with them |
| 3 | what was drawn is forgotten |
| 2 | the end; number out 1: the file is there, 0: nothing was drawn, or the disk is full |

- GSX.COM has it in its table without an ASSIGN.SYS (`31 @:META` in one). A program's other drivers stay as they are: it opens 31, draws, closes, and opens the screen again.
- The head is as in the files GSXDRAW saves (src/ftl/gemhead.hz is shared with GEM.FTS), 32767 x 20480 points, so GSXDRAW reads it with GEM.FTS, as its own. All is there again, some of it one point
  aside: GSX counts to 32768, the file to 32767 (a tenth of the points in test_gsxplot's plot).
- Until the end it is NAME.$$$; an older NAME.GEM goes only when the new one is complete.
- **Lines of two points are joined**, also by going back over the last one: a surface's net took 12K, now 6K, which GSXDRAW has room for.
- It may be no larger than DDC128.PRL's part in the program's memory (0C00h with its variables; 4 bytes are left), or GSX cannot load it (test_gsxcore).
- GSXPLOT uses it. DR Graph could: with `02 @:META` in ASSIGN.SYS its plotter would be a file GEMFILE.GEM (not tried).

### Our core and loader: GSX.SYS, GSX.COM (2026-12-29)

`make build/gsx.com`; src/gsx/gsx.hz and gsxload.hz, in HZ/M.

- `GSX PROGRAM ARGUMENTS` starts a program with GSX, unchanged. `GSX /A PROGRAM` puts the loader in front of
  PROGRAM.COM for good, as GENGRAF does; the old one stays as PROGRAM.BAK.
- **ASSIGN.SYS** may be left out: then the driver is DDC128. It is needed only for a second device: a program that
  prints opens device 21, and its driver comes in over the screen's. We have the screen's and META.PRL.
- Files are looked for in the current user area, then in user 0, then on A: in user 0. (DRI's: only the current one.)
- **Ours and DRI's mix**: a program with DRI's loader in front runs with our GSX.SYS, and ours loads theirs. The same
  program drew the same picture, byte for byte, in all four pairings (on the host).
- One difference: points that come back are rounded up, so that a program which sends one back gets the same dot; DRI's
  round down, and it can be the dot before.
- **A part of the picture on the whole screen: function 131** (ours, 2026-12-31, for GSXDRAW's zoom). control[0] = 131; one number n: 0 all of it, 1 twice as large, 2 four
  times, 3 eight; one point: what is to be in the screen's lower left corner. The number out is 1 (another core gives the driver a function it does not know, so set it to 0
  before). From then on functions 6 to 11 (lines, markers, text, areas, cells, shapes) and 28 (the locator, both ways) count with that part; sizes (12, 19), the
  clipping (129) and the rest are the screen's. A new "open workstation" ends it. Points stay 0 to 32767 and exact: the core multiplies by the larger number of points
  and takes the corner off. So a circle's radius, which goes in as a point, needs the corner's x added. A driver gets points outside the screen, below 0 too: ours takes them in lines,
  polygons, markers, arcs and text, not in bars (11, 1), which must be cut before.
- GSX.SYS takes 1433 bytes of memory (DRI's 1024), GSX.COM is 2.2 KB on the disk and gone once the program runs.

tests/test_gsxcore.py: the command line, the largest program, a second driver, what is missing. In VICE, on CP/M 2.2 and 3: a
program started by GSX.COM, and GSXTEST, which has DRI's loader, with our GSX.SYS.

### The driver in bank 0 (the user's idea; built 2026-12-29)

![From a GSX program to the video chip](pictures/map-gsx.svg)

The driver took 10.7 KB of the program's memory; now it takes 3. DDC128.PRL holds two programs:

- **ddc128.hz**, 3 KB in the TPA: what needs CP/M (keys, the text screen, the escapes), and loading and calling the other.
- **ddcdraw.hz**, 9.7 KB in bank 0: everything that draws. 1 byte is left there.

**Where**: the sector cache keeps several places for each position on a track, side by side in memory. Its last set is
10 KB in one piece (A800-CFFF; CP/M 3: 6000-87FF), and is lent to the driver (docs/DESIGN.md "Borrowing from the disk
cache"). The warm boot gives it back. The disk is slower meanwhile: 120 sectors are kept instead of 159, on CP/M 3 40 instead of 79.

**The file**: a loader (DRI's too) takes only as much of a .PRL as its header says. The other half is behind that: a record
"DDC0" with the number of groups, then 13 records for the 8502 (ddcfast.s), then the groups, each 128 bytes of relocation bits and 1 KB of code. When GSX is opened, the first half
looks for DDC128.PRL in the current user area, in user 0, and on A: in user 0. If it is not there, or the BIOS is an
older one, nothing is drawn.

**A call**: about 100 bytes go to FF10 in common memory (the BIOS's transfer buffer, free between its calls): they switch the bank and
the stack, and copy the program's arrays (GETB, PUTB). On CP/M 2.2 the timer's interrupt works in bank 1 only, so a few bytes
there switch for it: keys typed while it draws are not lost. A call costs about 6000 cycles more than before (3 ms, at the 2 MHz the
Z80 comes to): on the host, a setting 6900 cycles instead of 1000, a short line 22000 instead of 15700; long lines and areas hardly more than before.

The table about slanted lines above was measured before the move.

### GSXDRAW (the user's idea and name; first version 2026-12-29)

`GSXDRAW [NAME]`, user area 2 (`DRW=2:GSXDRAW` in CONFIG.INI tells TWDESK and OPEN, wherever the picture is); src/test/cpm/gsxdraw.hz, 26.5 KB in HZ/M.
A small drawing program. The first one worked as DR Draw does ("first version like dr draw", the user), from DR Draw's manual (docs/REFERENCES.md).
Since 2026-12-31 it has TWIN's menu bar over the picture (docs/TWIN.md "Menus and dialogs on the hi-res screen"); what it can do was the same at first.

- **PICK** is the space bar or the left button, **DONE** RETURN or the right one.
- **A menu** opens by a click on its title or its first letter, the last one again by DONE. An item: a click, its key, its first letter.
- **Desk**: About, and the desk accessories on the disk, in windows over the picture ([TWIN.md](TWIN.md) "Accessories over a picture"); none when the picture leaves no room for
  them. Top right: the memory left for the picture, and its name.
- **File**: New (^N), Open (^O), Save (^W), Exit (^Q), with file dialogs and alerts. The picture's name is at the bar's right end; a new one is offered
  as PICTURE.GEM, PICTURE2.GEM ...
- **Edit**: Undelete (U), Move (M), Copy, Scale, Front, Back, Group (^G), Ungroup (^U), Delete (DEL), Select in a box (X), Select all (^A), Next element (TAB). What cannot be done now is grey.
- **Add**: arc, bar, circle, disc, lines, markers, polygon, text, wedge; a rubber band shows the next line.
- **Color, Style**: a check mark shows the one in use. They change what is selected; if there is nothing, they are for the next new one. The
  Style menu is the lines', fillings', markers' or letters', by the current element, or else by what was added last.
- **View**: Grid (G), Redraw (R), Monochrome (black and white, drawn faster), 640 x 400 (twice the rows, in black and white; it flickers).
- **Selected** is what has a dashed frame, its extent; if it is several elements, each has a handle at each corner (a frame takes 80 ms, handles are quick). PICK on an element selects it, again: the one behind it. **Several**
  (the user, 2026-12-31): PICK with SHIFT held, or `*`, adds the element at the cursor or takes it out again. The mouse moved with its button
  held draws a box, and what is wholly inside is selected (with SHIFT: too); a box round nothing selects nothing. By keys: X and two corners. ^A selects all.
  Move, Copy, Scale, Front, Back, Delete, Color work on all of it, Style on those of the current element's sort (lines, fillings, markers, letters).
  Undelete brings all of the last Delete back, in front of the others, unless its room was needed meanwhile.
- **A group** is selected as one, with one frame. Groups are not nested: a group of groups is one, Ungroup leaves single elements. A copy of
  a group is a group of its own. They are kept in both kinds of files.
- **Zoom** (2026-12-31): `+` shows the picture twice as large, once more four times, with the cursor in the middle; `-` goes back; 1, 2 and 4 are these sizes at once (the user's keys); H puts the cursor's place in the middle. In the View menu:
  Zoom in, Zoom out, Whole picture, Look elsewhere (it asks for the new middle). So the picture is up to 2560 x 800 points (1600 with 640 x 400), and all works there as before. The grid gets finer with
  it, so that points can be set where the small picture has none. The view does not move by itself: what is to be longer than it is begun small. A picture that is opened is seen whole.
  The core does the counting (function 131 above); GSXDRAW cuts lines and areas at the view's edge, as the driver goes along each point of a line that is
  not wholly on the screen (STAR at four times: 31 s before, 10 after, on the host's count), and draws letters larger than size 8 as boxes, dot by dot.
- A grid of 20 x 10 points, to which points snap; 10 x 5 and 5 x 2.5 of the small picture's when zoomed.
- Nothing is drawn over the bar: the driver clips (function 129).

Not as DR Draw, besides the menus: Select took a rectangle round a corner; Front is ours. Not
there: layouts and output, stroke fonts, scaling text, grid sizes. An element has 75 points at most, a text 70 letters.

**For other programs: `.WMF` and `.SVG`** (2026-12-31, the user): Save takes these types too, typed behind the name. WMF.FTS and SVG.FTS write them ([FTL.md](FTL.md)). Something is lost in
each, so the picture keeps its own type and name and is still "not saved": Exit asks.

**Pictures from GEM** (`.GEM`; 2026-12-31): Open and TWDESK take them as they take .DRW. The translator, GEM.FTD in user area 4, is loaded for it ([FTL.md](FTL.md),
[GEM.md](GEM.md) "The .GEM file").

**Saving as .GEM** (the user, 2026-12-31: "maybe .gem should actually be it's default format?"): it is, since nothing is lost by it. A new picture and one that was
a .GEM or .WMF is saved as .GEM, one that was a .DRW as .DRW; another type can be typed. GEM.FTS (4K, user area 4) does it, and reads such files back to the last bit
([GEM.md](GEM.md) "Ours"). They are up to twice as long as a .DRW. A name without a type is NAME.GEM, or else NAME.DRW. If GEM.FTS is missing or there is no
room for it beside a large picture, GSXDRAW says so before it touches the old file, and .DRW works. A picture is written as NAME.$$$ first: on a full disk the old
file stays as it was (since v0.11).

The buttons are looked at between drawing, so a click shorter than a redraw (1-3 s with the grid) is missed. Seen in VICE on 2.2 (a
faked mouse) and CP/M 3 (keys); a real mouse has not been tried.

**A file** (.DRW, not DR Draw's .PIX, which we do not know): "GSXDRAW1", the elements' length (a word), a byte (1: black and white, it opens
as with View > Monochrome; since v0.11), 5 bytes free; then each element:
its length (a word; 0: the end), kind (1 arc, 2 pie, 3 bar, 4 circle, 5 disc, 6 lines, 7 markers, 8 polygon, 9 text), colour 1-7 (0: black),
style, number of points, group (0: none; since v0.11), a byte without a meaning, the points (x, y, words, 0-32767), a text's letters and a 0.

**Example pictures** (2026-12-30, the user), beside it in user area 2: HOUSE, HARBOUR, SPACE, CITY, BALLOONS, C128,
SYSTEM (a diagram), BUSINESS (bars and a pie), HAT (a surface), STAR (lines only), STYLES (every
filling, line, marker and colour with its number); on the CP/M 3 and desktop disks also TRAIN, DESERT and TOUCAN, on the desktop disk
(there in user area 7) AMIGA, which takes 4K. **In black and white**
(2026-12-31, the user: "make some picture for monochrome mode as well"): WAVE, and there also CUBES (a heap of blocks in three patterns) and PLAN (a house).
They are patterns and lines, with black as a colour of its own. tools/mkdrw.py makes them, each a few lines of Python; the others one block of the disk
each. Not on ZPM3's disk. What drawing them showed: a cell of 8 x 2 points has two colours, so solid shapes look best with sides at
multiples of 8; a text has a black ground, and its place should be a multiple of 8 on a solid shape; the last 8 points at the
right edge share their cells with the program's own white frame.

tests/test_gsxdraw.py types into it on the host and looks at the files and the picture; test_gsxselect.py compares selecting, groups and what is done
with them with a small model, for commands by chance too.

### DR Graph

Digital Research's DR Graph for CP/M-80 works with our driver (2026-12-29; menus, forms, graphs in colour; seen in VICE on 2.2 and CP/M 3).
It is not ours to give away, so it is not on our disks; WinWorld has it ([REFERENCES.md](REFERENCES.md)). To run a copy of your own:

1. Its files on a CP/M disk or on M:, `GRAPH.CPM` with the name `GRAPH.COM`, and its `GSX.SYS`.
2. Our driver there too: `PIP B:=A:DDC128.PRL[R]` (it is a system file in user 0).
3. An `ASSIGN.SYS` with two lines, the screen and, as DR Graph asks for a printer or plotter too, the screen again:
   `01 @:DDC128` and `11 @:DDC128`.
4. From that disk: `GRAPH`, or a double click in TWDESK, which knows it by its name.

**Example graphs**, made in DR Graph, are on the diagnostics disk in user area 2 (src/gsx/graphs): `MEMORY` (a pie, what is where in our
CP/M), `SPEED` (bars, the console of five systems) and `DAYS` (lines, hours of daylight). Copy them to its disk, then
2, RECALL, and the name; 9 displays the graph. In its forms TAB goes along a row, RETURN down, ESC to the choices below.

What it needed: it sets a colour with a count of 0 numbers, but gives the number (the driver takes it always now), and it goes back
to text with ESC V 0 while the driver is in memory lent by the disk cache: only a warm boot gives that back (vdc.z80 LRCON).

### Next

1. DR Draw with it.
2. The mouse is there. DRI's own driver for the Amstrad PCW that came with DR Draw had a mouse and a tablet
   ([John Elliott](https://seasip.info/Cpm/gsxint.html)), by the same call that ours answers with the mouse and the cursor keys.
3. **GSXDRAW**: file dialogs, desk accessories, .GEM and .WMF files are done; .IMG (GEM's packed points) is not. Later: the printer as device 21, a picture saved as a file.

DRI's sources (disks/gsx, not committed) say "confidential" in each file, and DRDOS's permission does not
name GSX. We read them to know the interface; no code of theirs goes into ours.
