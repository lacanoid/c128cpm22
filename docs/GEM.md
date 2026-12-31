# GEM's desktop: what we can use of it

Read 2026-12-30: the source of the GEM 3.0 desktop (`ppddesk.zip`, 156K, https://www.seasip.info/Gem/desktops.html: John Elliott's
version for Pacific C; Digital Research's own files, released by Caldera in 1999 under the GPL, version 2). It is the
desktop only, about 9,000 lines of C for the 8086: the AES (windows, dialogs) and the VDI (drawing, `.GEM` files) are other
packages. Our copy is in `disks/gem` (not in the repository). What is below are ideas; no code was taken. If
some ever were, the program with it would have to be under the GPL.

## The icons for kinds of programs

This is the list the user remembered. Sixteen kinds, each with **two** icons: one for the program (numbers 8-23) and one for
its documents (40-55). Below 8 are the hard disk, the diskette, the folder and the trash.

| | Kind | Of ours |
| ---: | --- | --- |
| 0 | generic | any other |
| 1 | spreadsheet | TWCALC (planned) |
| 2 | word processor | VI, TE, TWWRITE (planned) |
| 3 | database | |
| 4 | drawing | GSXDRAW |
| 5 | painting | SCREEN |
| 6 | project planning | |
| 7 | graphs | DR Graph |
| 8 | outliner | |
| 9 | accounting | |
| 10 | multi-function | |
| 11 | education | |
| 12 | communication | NET, TWWW, TERM |
| 13 | tools | DUP, REU, SETUP |
| 14 | games | BLOKI, CPMTRIS, TWMINES |
| 15 | output | printing |

The pictures were in two files of the released GEM (`DESKLO.ICN`, `DESKHI.ICN`), not in this archive. At 48 points wide
they would not fit our 16 x 5 emblems anyway: we draw our own.

## Worth taking, best first

1. **Documents look like their program's.** GEM finds a file's icon by the program its type belongs to, and
   shows that program's document icon. For TWDESK: the sheet of paper gets the emblem of the program that `[OPEN]` gives for
   its type, so a `.DRW` has GSXDRAW's pencil, a `.BBC` the owl. No file is read for it, and the 15 emblems are there already. (**Done** 2026-12-31, by a fixed list of types: docs/TWIN.md "Documents' emblems".)
2. **What a program's description holds** (our `.APP` files have it now, docs/CONFIG.md). GEM's record, in use for years: the name, up to
   eight document types, graphics or text, "takes parameters", "needs all the memory", the icon's number. Against our
   list it adds two: **"takes parameters"**, and a **kind by number** for the icon, so that most programs need no picture of their own.
3. **Parameters asked for.** A program marked so gets a small dialog before it starts, "Parameters: ____". TWDESK starts
   programs with nothing after the name; `DUP`, `PIP` or `NET` are of little use that way. (**Done** 2026-12-31: TWDESK asks for every .COM but window programs.)
4. **A new name when a copy meets a file of the same name.** Its dialog shows both names, the second to be changed; the same name
   means replace it; and there is **Stop** beside Cancel, for the rest of the files. Ours asks "Replace?" yes, no. A copy
   into the same user area asks for a name too: the easy way to duplicate a file.
5. **The windows are as they were** after a program. GEM writes its desktop's state into the AES's memory before it starts one
   (`shel_put`), the same text as DESKTOP.INF, and reads that first. Ours opens one window again. On our side the text of
   `[WINDOWS]` could wait in bank 0, or on M:.
6. **What a file would be dropped on lights up** while it is dragged. Ours ticks (the user's idea), which says that something takes it, not
   what.
7. **Scrolling moves what is there** and draws only the new rows (`win_blt`). Ours draws the window anew, off the
   screen. The VDC copies blocks by itself, so a long list would scroll faster.

## Not for us

- Folders in folders, the "New Folder" icon: CP/M has user areas.
- Its file format (`#G08FF *.APP@ @`): our `.INI` files can be read and changed by people.
- Two windows of fixed size and place: ours overlap.
- Formatting from the desktop: the user wants none in TWDESK.

## Next to read, if wanted

For GSXDRAW's `.GEM` (below) and `.IMG` files the desktop is no help. Their formats are in the VDI's programmer's guide, and the GEM
AES and VDI sources (GPL too) are on other pages of the same site. Not downloaded.

# Could we have GEM itself? (the user, 2026-12-31: "we can use c compiler on linux")

**In short**: the original programs, no; a small GEM of our own could be made, and the C128's two banks suit it. Better still: TWIN's toolkit
on both screens, text and hi-res, over a driver that knows the most useful of the VDI's calls (below). Nothing is built or measured with a compiler yet; the sizes marked ~ are estimates.

## What there is

GEM has three parts. All were released under the GPL in 1999; EmuTOS (GPL, C, for the Atari ST) has all of them too, alive and well kept.

| Part | What it does | We have |
| --- | --- | --- |
| VDI | lines, areas, text, copying of blocks, the mouse pointer | GSX and DDC128, its forerunner: the same kind of calls, a third of them |
| AES | windows, menus, dialogs, events, resource files | TWIN's, for text; hiui.hz draws dialogs over a hi-res picture |
| Desktop | the file manager | TWDESK |

We found no GEM for a Z80. SymbOS (windows on CPC and MSX) and ZXdesk (Spectrum) are programs of their own.

## Why not the original

- **Size.** The desktop alone is 47K of 8086 code, a program that brings neither windows nor drawing. A CP/M 2.2 program has 54K for
  itself and its data. A Z80 C compiler (SDCC, z88dk) makes more code than an 8086 one: ~1.3 to 2 times. The AES and VDI are not smaller
  (~60K and ~40K there).
- **Its pointers are 32 bits**, segment and offset, everywhere (object trees, resources). Each use would be a call on a Z80.
- **Speed.** The CPU does all of it there. Here the picture is behind the VDC's two registers: ~19,000 bytes a second written by the Z80,
  so a whole screen of 16,000 is nearly a second. Only the VDC's own fills and copies are fast.

## What would work: a GEM of our own

- **The AES in bank 0, the program in bank 1.** It is what the GSX driver does now with 10K lent by the disk cache. The cache has 40K in one
  piece (3000-CFFF). With all of it lent: 10K the driver, ~20K the AES, 8K for what lies under menus and dialogs, or for a small cache. The
  program keeps its 54K but for ~1K of calls, and the resource it loads. On CP/M 3 the cache has 20K, so there it needs the REU, or a smaller AES.
- **GEM's calls**, by name and meaning: `evnt_multi`, `objc_draw`, `objc_find`, `form_do`, `form_alert`, `menu_bar`, `graf_rubberbox`, `wind_create`,
  `wind_get` and `wind_set`, `rsrc_load`: about 40 of its 100. The desktop's source uses 45, which is a good list to start from.
- **PC GEM's `.RSC` files as they are.** They are little-endian, as the Z80 is, objects of 24 bytes with offsets from the file's start. So dialogs
  and menus can be made with the existing resource editors. (An Atari's have the bytes the other way round.)
- **Text straight into the VDC** in whole cells of 8 points, as hiui.hz does: 25 lines of 80. A letter by GSX takes 20 ms, so a window full would take
  half a minute.
- **Windows at multiples of 8 points across**: then the VDC moves them by itself. Up and down any row; colours go by pairs of rows.
- **Black on white with a few colours**, as a cell of 8 x 2 points has two.
- **Programs in C or HZ/M.** SDCC on Linux or a Mac for C: it can put code at any address and call assembler. For the AES itself HZ/M or assembler: we
  know what they make, and its size decides whether all this fits.

What one would get: GEM's look in 640 x 200 with overlapping windows, on a C128 with a 64K VDC (a C128DCR, or one extended from 16K). What not: programs of PC GEM or the Atari (other
processors); their sources only if they are small and get along with 54K.

## The VDI in GSX's place (the user, 2026-12-31: "we can perhaps replace gsx with vdi")

Yes, as the layer below, with GSX kept as a way in. The VDI came out of GSX: calls numbered the same way (1 open, 2 close, 5 escapes, 6 lines, 8 text,
9 filled areas, 11 bars ...), the same five arrays. So the driver need not be a new one:

- **What it lacks**, by use: block copies from memory
  (`vrt_cpyfm`), the pointer on and off (`v_show_c`, `v_hide_c`), questions about the present settings
  (`vq_...`), virtual workstations (each window its own colours and styles).
- **The difference to keep apart**: GSX counts both ways from 0 to 32767 and from the bottom up; the VDI counts points from the top. So a GSX call is
  scaled and turned, then does the VDI's. The driver does that scaling already, as its first step.
- **GSX programs run on**: DR Graph, GSXDRAW, CKGSX, by GSX.SYS and DDC128.PRL as now. A GEM program goes in past the scaling, by a call of its own.
- **Room** decides it: the driver's part in bank 0 has little left of its 10K, so more calls need more of the disk cache, or
  the 8502's code. That the cache can lend 40K on CP/M 2.2 makes it possible.

It is worth having without the rest of GEM: with clipping, copies and quick text GSXDRAW's dialogs would no longer have to go round the driver.

### Call by call (the user: "give me a comparison of what is missing and what would be sensible to do")

GSX has calls 1-33, the VDI those and 35-39, 100-131. The desktop's source uses the ones marked D.

| VDI | What | Ours now | Sensible? |
| --- | --- | --- | --- |
| 1-4, 6-9, 11 | open, clear, lines, markers, text, areas, bars, circles, pies | there | - |
| 12-26, 32 | heights, turned text, colours, line types, fills, writing mode | there, but for wide lines (16) and more fonts (21) | wide lines: yes, GSXDRAW could use them. Fonts: later |
| 28, 31, 33 | locator, string | there | - |
| 35-38, 102, 115 | what is set now? | no | **yes, small**: a dialog can put back what it found |
| 39 | text to the left, middle, right | no | yes, small |
| 100, 101 D | virtual workstation: settings of its own | no | **a small form**: save and restore one block of settings, not many open at once |
| 129 D | clipping | **there** since 2026-12-31 | - |
| 109, 121 D | copy a block: screen, memory | the screen's | **yes**, screen to screen by the VDC at whole cells: **there** since 2026-12-31, and to its spare memory and back (109, docs/GRAPHICS.md); from memory for icons (121, one colour): not yet. Free places and all 16 logic operations: no |
| 122-124, 111 | the pointer: show, hide, shape, where | a cross, 18 and 19 | **yes**: hiui.hz has an arrow of its own already |
| 114 D | fill a box, no outline | 11 does it | yes: another name for 11 |
| 8 at whole cells | text quickly | **there** since 2026-12-31, 17 times as fast (docs/GRAPHICS.md) | - |
| 104, 106-108, 112, 113 D | outline off, bold and underlined, arrow ends, own patterns | no | own line and fill patterns: small. The rest later |
| 11, forms 5-10 | ellipses, round corners, justified text | circles only | round corners and ellipses: later |
| 103, 105 | fill up to a border, read a point | no; 27 neither | 105 small. 103: slow here, no |
| 116, 117, 131 | how wide is this text? | no | small: all our letters are 8 points |
| 110, 118, 125-127 | formats of pictures, a program's own interrupts | no | no: the AES's `evnt_multi` does for it |
| 119, 120, 130 | fonts from the disk | no | later, one font of 8 x 8 by FONT's files |

So about 15 calls of 37, in this order: **quick text, clipping, pointer, block copies, questions and save/restore**, then wide lines and round corners.
The first three help GSXDRAW at once.

## TWIN and GEM: one toolkit, two screens (the user: "perhaps there is some harmonization to be had here?")

Yes, and part of it exists. TWIN took GEM's split, its events and its windows' parts (twwin.hz has GEM's names: title, close, full, move, info, size). And
since 2026-12-30 twui.hz draws dialogs on **both** screens: it knows only VTEXT, VCELL, VBOX, VSAVE, VREST and `wait_event`, from twin.hzi in text, from
hiui.hz in 640 x 200. These few calls are the seam; everything above it can be shared.

| | GEM | TWIN | Together |
| --- | --- | --- | --- |
| Coordinates | points, words | cells, bytes | **cells, bytes** for windows, menus, dialogs on both; points only inside a window's picture |
| Drawing | VDI | twin.z80; hiui.hz | the seam above; hiui.hz on the VDI's quick text, clipping and copies, so no more past the driver |
| Dialogs | object trees, 24 bytes an object, `.RSC` | tables of parts, 10 bytes each | keep ours; a host tool turns a `.RSC` into our tables when one wants to draw a dialog on a PC |
| Menus | titles, items as objects | label and key; choosing is typing | keep ours: everything works by keys too. hiui.hz has the menu bar since 2026-12-31 |
| Events | `evnt_multi`: a list of what to wait for | `wait_event`: any of 5 | the same already; ours is the shorter one |
| Windows | `wind_*`, handles, redraw lists | twwin.hz: a table, a callback each | twwin.hz over the seam: the VDC moves cells in hi-res too, 8 rows at a time |
| Accessories | .ACC | .ACC | **built**: they draw by TWIN's calls, so the same files open over GSXDRAW, with another table of calls (hiacc.hz) |

**Text in the bitmap, letter for cell** (the user, 2026-12-31: "twin text mode can be nicely mapped to bitmap mode, if characters get to keep their cell
positions"). That is the key to it, and hiui.hz writes this way: the 80 x 25 cells of the text screen are 8 x 8 points each. A line of text is written row of
points by row of points, so the VDC counts the address up by itself: 8 addresses for a whole line, not 8 for each letter. The letters come from a copy of the font
in memory, turned round (128 top rows, then 128 second rows ...), the colours by 4 fills. Counted from the code, without the VDC's waits: 0.4 ms a letter,
against the 20 of GSX's text; a line of 80 in about 30 ms, a screen full in under a second. The text screen itself stays quicker (0.1 ms a letter with its colour).
What would make it quicker still:

- **The 8502 writes the line**, as it does the boxes: 1.4 to 1.6 times is what it gained there. One handoff a line, 0.24 ms.
- **Empty lines and runs of blanks by fills**: most of a window is empty.
- **Scrolling and moving by the VDC's copies**, as in text: a line is 640 bytes of picture and 320 of colour, 6 times a text line's.
- **twin.z80 with a second set of the lowest calls** (VTEXT, VCELL, VFILL, VBAR, VBOX, VSAVE, VREST, VFRAME), chosen when the program is built, or loaded:
  then all TWIN programs could open in the bitmap, unchanged above that.
- **The driver's own text (GSX's call 8)** by the same routine when the letters are upright, of size 1 and on a cell: DR Graph and GSXDRAW profit as they are.

What it gives: a program is written once and opens in text (quick, small) or in hi-res. GSXDRAW gets menus, windows and the desk
accessories without a second toolkit. TWIN stays small, as nothing of GEM's is added to the text side.

**Then a whole AES in bank 0 is not needed at first.** GEM's own names (`form_do`, `wind_open` ...) could come later as a thin layer for C programs. This is
the way I would go: the shared toolkit rather than a GEM.

## The steps, each worth something alone

1. **The driver**: quick text, clipping, the pointer as an XOR cross, block copies: all built 2026-12-31, most drawing by the 8502 now. 20 bytes are left in its
   bank 0 part. Left: the pointer on and off (122, 123), and hiui.hz drawing through it. GSX programs as before.
2. **The menu bar on hi-res** (twui.hz over hiui.hz): GSXDRAW has TWIN's menus and its dialogs from one source. Built 2026-12-31.
3. The desk accessories in GSXDRAW: done (2026-12-31). **twwin.hz over the seam**, windows in hi-res: when a program needs them.
4. **Measure GEM's own AES** with SDCC, if we still want its calls: three files as they are (objects, forms, windows), their size and speed in cpm128.
5. **GEM's names for C programs**, `.RSC` files, a hi-res desktop: only after 4.

**Advice**: 1 and 2 in the release after v0.10, as part of the better GSXDRAW (docs/PLAN.md). TWDESK in text stays: it will always be the faster one.

For step 4 we need: SDCC, and GEM's AES with its source (205K) and VDI (179K), https://www.seasip.info/Gem/gemxm.html (the GEM/XM versions), or those of
EmuTOS. Nothing of it is downloaded.

Read for this: [Intel GEM](https://www.seasip.info/Gem/), [FreeGEM](https://en.wikipedia.org/wiki/FreeGEM), [EmuTOS](https://emutos.sourceforge.io/),
[z88dk](https://github.com/z88dk/z88dk), [SDCC's Z80 page](https://sourceforge.net/p/sdcc/wiki/z80), [ZXdesk](https://hackaday.com/2026/09/21/).

## The .GEM file

A picture as a list of calls to GEM's VDI ("metafile"). GSXDRAW opens it through GEM.FTD ([FTL.md](FTL.md)). Sources: [REFERENCES.md](REFERENCES.md) "GEM".
All in words of 16 bits, low byte first.

**The head**, usually 24 words; its second word says how many:

| Word | |
| --- | --- |
| 0 | FFFFh |
| 1 | the head's length in words |
| 2 | version x 100: 101, 310, 400 |
| 3 | 2: y goes down (0, 0 at the top left); 0: up |
| 4-7 | the picture's extent: xmin, ymin, xmax, ymax; all 0: not known |
| 8, 9 | the page's width and height in tenths of a millimetre |
| 10-13 | the coordinates of its corners: lower left x, y, upper right x, y; all 0: 0 to 32767 |
| 14 | bit 0: there are bitmaps |

**Then the calls**: opcode, number of points, number of integers, sub-opcode, the points (x, y), the integers. FFFFh ends the file.

| Call | GEM.FTD makes |
| --- | --- |
| 6 lines | lines; thicker than 3 points: polygons; with arrows |
| 9 area, 114 rectangle | polygons, bars |
| 11: bar, arc, pie, circle, ellipse, rounded boxes, justified text | the same or lines and polygons |
| 7 markers, 8 text | markers, text in our two sizes; turned text as letters one below the other |
| 6, 9 with sub-opcode 13 (Bezier curves) | lines and polygons |
| 14-25, 32, 39, 104, 106-108, 113 attributes | colour, pattern, thickness, alignment |
| bitmaps, all others | left out; for a bitmap GSXDRAW says "Some parts ..." |

- **Black and white change places**, as paper is white in GEM and our screen is black.
- The extent fills the drawing surface, the shape is kept. An element has 75 points at most: longer lines are cut up, areas lose points evenly.
- **Not tried with a file made by GEM itself**: we found none that can be had alone, only whole program disks. The tests write their own. What the
  pages did not say is from memory: the colours' order, the flags of Bezier points, what holds when a file sets nothing.

### Ours

What GSXDRAW saves (src/ftl/gemsave.hz, 2026-12-31). The page is 256 x 160 mm, 32767 x 20480 units, y downwards: units as high as wide, which other programs can be expected to
handle best. Lines, bars, polygons, markers, circles, arcs and text are GEM's calls of that name, black and white change places.

A drawing holds more than that says: its y has 1.6 times as many steps, arcs have points and not angles. So there are notes, by the call that GEM has for a program's own
(opcode 5, sub-opcode 99, the first integer says what; those above 100 are free), which others skip:

| Integers | |
| --- | --- |
| 5847h, `GSXDRAW1`, a word | first in the file: it is ours; 1: black and white |
| 5848h, words | before a call: a bit for each of its points, 1: y is one more than 8/5 of the file's |
| 5900h + n | the elements from here on are in group n; 0: in none |
| 5848h, a bit, x, y, radius, x, y ... | before a circle or an arc: the middle and radius as in the call, then its other points as they were |

GEM.FTS reads such a file back exactly. If there is a call in it that it never writes, or a note does not fit its circle (another program changed the file), GEM.FTD reads
it as any other. GEM has no hatch that falls to the right: that one is GEM's wider hatch (2), so another program shows it rising.
**Not tried** in GEM or another program: only our own GEM.FTD has read them as a stranger (tests/test_gemsave.py).
