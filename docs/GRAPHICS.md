# Hi-res graphics: useful modes, and GSX

The user, 2026-12-28: a GSX driver for our system, with better graphics than
low-res, and first a list of useful modes. Every mode of ours has to work in VICE.
**CKHIRES.COM** (user area 6; `src/test/cpm/ckhires.hz`) shows them all; the
GSX driver is built (below).

## What VICE 3.10 shows (2026-12-28)

| Mode | In VICE |
| --- | --- |
| 640 x 200: two colours; colours by cells 8, 4 and 2 lines high | **exact** |
| 320 x 200: two colours; colours by cells 8, 4 and 2 lines high | **exact** |
| 640 x 400 and 320 x 400 interlaced | **not right** |

"Exact": each point of the test picture was compared with a screenshot. Going into a mode and
back to the text works on CP/M 2.2 and CP/M 3, and the text comes back as it was.

**Interlaced**: the bitmap is not read line by line but as two halves, first the lines 0, 2,
4 ..., then 1, 3, 5 ... Stored so, both fields appear, but VICE begins them some lines too late: the
first at line 6, the second at 15. With cells 4 lines high it goes wrong altogether. Whether a real
VDC does the same is not known, so nothing was shifted to suit VICE. For later; a try on a real C128
(CKHIRES, modes 8-11) would tell.

CKHIRES has three pictures, chosen with 1, 2 and 3: points and lines, and two test cards like
television's (the user's idea), which show if circles are round. The round card took between 8 and
16 seconds at real speed: circles and patterns are drawn point by point. A driver needs faster lines and fills.

## The VDC's modes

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
- **It draws straight into the VDC's memory.** A copy of the picture would take 16 KB of the TPA. Level lines and fills go by
  the VDC's own fills. Slanted lines and filled boxes are the 8502's (below).
- **Colours clash** where a cell would need three: the last one wins. A cell filled in both its lines keeps the fill as
  its first colour, so that what is drawn on top costs nothing.
- **XOR** turns the points of a cell round in the cell's own colours, so drawing twice leaves no trace. Only a cell
  that was never drawn in gets the ink.
- **After a program ends** without closing: a warm boot brings the text back.

Times, counted on the host's Z80 at 2 MHz (the VDC's waits come on top):

| | ms |
| --- | --- |
| level line, 600 points | 4 |
| the same dashed; in XOR | 76; 103 |
| slanted line, 600 points | 198 |
| upright line, 150 points | 65 |
| filled box, 400 x 150 | 475; with the 8502 92 |
| filled box, the whole screen; 40 x 20 | 336 and 77; with the 8502 42 and 24 |
| 40 characters | 851 |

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

**The 8502's part** (the user: "speed up the 8502 drawing code", "filled areas then"; src/gsx/ddcfast.s): slanted lines in the
replace mode, all solid boxes, and boxes with a halftone or a hatch in the replace mode (2026-12-29): whole cells two rows at a time by the VDC's own fill, the cells at the sides point by point,
their colours looked at once for two rows. It lives at 0800-09FF, 0B00 and 0D00-0FFF in bank 0, which are BASIC's and which the Z80 can neither read
nor write (it has its ROM there): the driver loads it higher up, and BIOS8502's command 14 (run the code at the address in the
mailbox) has it copy itself down. Command 13 calls it. So the driver needs a BIOS8502 of build 98 or later; with an older one it says it
cannot open. The host's Z80 runner has a small 8502 for it (tests/z80run.c, each instruction counted as 4 cycles, so its times are rough).
36 pictures of random lines and boxes were the same, point by point, as the Z80's.
All patterns repeat after 4 rows, so 4 bytes in the mailbox say them. A box gives the 8502 whole pairs of rows only: a row alone at its top or bottom shares its
cells with a row that is not the box's, so the Z80 draws it, and it looks at the cells' colours first (`careful` in ddcdraw.hz), as for level lines. Before that,
a line over a filled box left a black line beside it. Free: 6 bytes in the driver's bank 0 part, about 100 at 0800, 41 at 0B00, a few at 0D00.

**Quick text** (2026-12-31): letters of size 1, upright, in the replace mode, with x at a multiple of 8, are the 8502's too: 32 at a time, a row of
points of all of them in one go, their shapes out of the VDC's own font (so a font loaded by FONT shows). On the host 1560 Z80 cycles a letter instead of
27500, 2200 when the letter's top is an odd row: then its first and last row share their cells with rows that are not the text's and go cell by cell.
120 random pictures of all kinds of calls were the same, point by point, as before. Other sizes and directions, other modes, any other x: as before.

**Clipping, function 129** (2026-12-31), as GEM's `vs_clip`: control[0] = 129, one number, 1 and two corners in GSX's coordinates, or 0: the whole screen
again. Nothing is drawn outside, whatever the call; clearing the screen (3) and the graphic cursor are not clipped, and opening ends it. The driver answers with the
number: one that does not know the call gives no answer (control[4] stays 0). Lines that leave the rectangle are drawn point by point by the Z80, slower than others.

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

### Our core and loader: GSX.SYS, GSX.COM (2026-12-29)

`make build/gsx.com`; src/gsx/gsx.hz and gsxload.hz, in HZ/M.

- `GSX PROGRAM ARGUMENTS` starts a program with GSX, unchanged. `GSX /A PROGRAM` puts the loader in front of
  PROGRAM.COM for good, as GENGRAF does; the old one stays as PROGRAM.BAK.
- **ASSIGN.SYS** may be left out: then the driver is DDC128. It is needed only for a second device: a program that
  prints opens device 21, and its driver comes in over the screen's. We have only the screen's.
- Files are looked for in the current user area, then in user 0, then on A: in user 0. (DRI's: only the current one.)
- **Ours and DRI's mix**: a program with DRI's loader in front runs with our GSX.SYS, and ours loads theirs. The same
  program drew the same picture, byte for byte, in all four pairings (on the host).
- One difference: points that come back are rounded up, so that a program which sends one back gets the same dot; DRI's
  round down, and it can be the dot before.
- GSX.SYS takes 1253 bytes of memory (DRI's 1024), GSX.COM is 2.2 KB on the disk and gone once the program runs.

tests/test_gsxcore.py: the command line, the largest program, a second driver, what is missing. In VICE, on CP/M 2.2 and 3: a
program started by GSX.COM, and GSXTEST, which has DRI's loader, with our GSX.SYS.

### The driver in bank 0 (the user's idea; built 2026-12-29)

The driver took 10.7 KB of the program's memory; now it takes 3. DDC128.PRL holds two programs:

- **ddc128.hz**, 3 KB in the TPA: what needs CP/M (keys, the text screen, the escapes), and loading and calling the other.
- **ddcdraw.hz**, 9.5 KB in bank 0: everything that draws. 6 bytes are left there.

**Where**: the sector cache keeps several places for each position on a track, side by side in memory. Its last set is
10 KB in one piece (A800-CFFF; CP/M 3: 6000-87FF), and is lent to the driver (docs/DESIGN.md "Borrowing from the disk
cache"). The warm boot gives it back. The disk is slower meanwhile: 120 sectors are kept instead of 159, on CP/M 3 40 instead of 79.

**The file**: a loader (DRI's too) takes only as much of a .PRL as its header says. The other half is behind that: a record
"DDC0" with the number of groups, then 1.5 KB for the 8502 (ddcfast.s), then the groups, each 128 bytes of relocation bits and 1 KB of code. When GSX is opened, the first half
looks for DDC128.PRL in the current user area, in user 0, and on A: in user 0. If it is not there, or the BIOS is an
older one, nothing is drawn.

**A call**: about 100 bytes go to FF10 in common memory (the BIOS's transfer buffer, free between its calls): they switch the bank and
the stack, and copy the program's arrays (GETB, PUTB). On CP/M 2.2 the timer's interrupt works in bank 1 only, so a few bytes
there switch for it: keys typed while it draws are not lost. A call costs about 6000 cycles more than before (3 ms, at the 2 MHz the
Z80 comes to): on the host, a setting 6900 cycles instead of 1000, a short line 22000 instead of 15700; long lines and areas hardly more than before.

The numbers in the tables above were measured before the move.

### GSXDRAW (the user's idea and name; first version 2026-12-29)

`GSXDRAW [NAME]`, user area 2 (`DRW=2:GSXDRAW` in CONFIG.INI tells TWDESK and OPEN, wherever the picture is); src/test/cpm/gsxdraw.hz, 14.4 KB in HZ/M (8.4 before it had dialogs). A small drawing program that works as DR Draw does ("first
version like dr draw", the user), written from DR Draw's manual (docs/REFERENCES.md):

- **PICK** is the space bar or the left button, **DONE** RETURN or the right one. In a menu also TAB, the first letter or 1-9.
- **Main Menu**: Create, Recall, Edit, Save, Exit. Recall and Save have a file dialog, warnings are alerts (2026-12-30; docs/TWIN.md "The file
  dialog"): DR Draw had a prompt for the name, and Directory in this menu.
- **Edit Menu**: Add, Change, Select, Move, Copy, Undelete, Delete.
- **Add**: Arc, Bar, Circle, Lines, Markers, Polygon, Text; arcs and circles open or filled; a rubber band shows the next line.
- **Change**: Color, Style (lines, fillings, markers, the text's size), Scale, Front, Back, Grid, Redraw.
- One element is the **current** one, with a dashed frame, its extent; most functions work on that one. A grid of 20 x 10 points,
  to which points snap.

Not as DR Draw: Select takes a point on the element (again: the one behind it), not a rectangle round a corner; Front is ours. Not
there: zoom and pan, layouts and output, stroke fonts, scaling text, grid sizes. An element has 36 points at most, a text 70 letters.

The buttons are looked at between drawing, so a click shorter than a redraw (1-3 s with the grid) is missed. Seen in VICE on 2.2 (a
faked mouse) and CP/M 3 (keys); a real mouse has not been tried.

**A file** (.DRW, not DR Draw's .PIX, which we do not know): "GSXDRAW1", the elements' length (a word), 6 bytes free; then each element:
its length (a word; 0: the end), kind (1 arc, 2 pie, 3 bar, 4 circle, 5 disc, 6 lines, 7 markers, 8 polygon, 9 text), colour 1-7,
style, number of points, 2 bytes free, the points (x, y, words, 0-32767), a text's letters and a 0.

**Example pictures** (2026-12-30, the user), beside it in user area 2: HOUSE, HARBOUR, SPACE, CITY, BALLOONS, C128,
SYSTEM (a diagram), BUSINESS (bars and a pie), HAT (a surface), STAR (lines only), STYLES (every
filling, line, marker and colour with its number). tools/mkdrw.py makes them, each a few lines of Python; one block of the disk
each. Not on ZPM3's disk. What drawing them showed: a cell of 8 x 2 points has two colours, so solid shapes look best with sides at
multiples of 8; a text has a black ground, and its place should be a multiple of 8 on a solid shape; the last 8 points at the
right edge share their cells with the program's own white frame.

tests/test_gsxdraw.py types into it on the host and looks at the files and the picture.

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
3. **GSXDRAW** much better, in the release after this one: file dialogs (done), desk accessories and GEM's formats (.GEM, a list of drawing calls much like GSX's; .IMG, packed points). Later: the printer as device 21, a picture saved as a file.

DRI's sources (disks/gsx, not committed) say "confidential" in each file, and DRDOS's permission does not
name GSX. We read them to know the interface; no code of theirs goes into ours.
