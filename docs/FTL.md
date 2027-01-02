# File translators

A program can read files of other programs through a small library that is loaded only while it is needed (the user, 2026-12-31:
"file translator libraries ... they should probably be loadable, so that they don't hang around if not used"). GSXDRAW is the first to use
one: `GEM.FTD` reads `.GEM`, the pictures of GEM Draw and Ventura's clip art; `WMF.FTD` reads `.WMF`, those of 16-bit Windows.

- **Named by the file's type**: `GEM.FTD` reads `.GEM`. A new translator needs no change in the programs' loader.
- **`.FTS`** saves a drawing (`GEM.FTS`), and may read back what it saved: GSXDRAW asks it first, then the .FTD.
- **`.FTD`** is a translator for drawings. Other kinds get a type of their own (texts, tables), as what they hand over is something else.
- **Where**: user area 4, with the system's other data; it is looked for in the file's user area, 4, 0, then the same on A:.
- **In memory** it is at the top of what is free, with 4K to work with, and gone after the call. That is 12K, more than CP/M 2.2 can spare beside a large plot, so GSXDRAW
  lets what it is given wait in the video chip's memory (C000, 16K) until the translator has gone.

## The file

A `.PRL` as DRI's (256 bytes of head with the length at 1, the code for 0100h, a bit for each byte that moves), but the variables behind the code are left out: the head's
word at 4 is their size, and the loader clears them. `tools/mkprl.py -b` makes it. Its first bytes in memory:

| Offset | |
| --- | --- |
| 0 | `JP` to the start |
| 3 | `FTD1`: a translator for drawings, version 1; `FTS1`: one that saves them |
| 7 | its name, a 0 at the end |

## The call

The program calls its first byte with DE = a job (src/test/cpm/ftlcall.hz). The translator has a stack of its own.

| Field | Who | |
| --- | --- | --- |
| version, what | program | 1; 1: read the file, 2: write it |
| read() | program | the next 128 bytes to `record`; `ended` = 1 at the end. Writing: `record` to the file; `stop` = 1 if the disk is full |
| take() | program | here is `item`, one finished piece. For a drawing: an element (src/test/cpm/drawing.hz). Writing: the next one to `item`, please; 0: that was all, and the next call begins again with the first |
| room | program | 4K, to be used as it likes; writing: nothing |
| plain | both | a drawing: 1, it is in black and white |
| stop | program | 1: memory is full, no more |
| result | translator | 0 done, 1 not such a file, 2 it ends too soon |
| left | translator | 1: something could not be shown, such as a bitmap. The program says so |

The translator calls neither CP/M nor the screen, so it does not matter which program it works for.

## In a program

src/test/cpm/ftl.hz does all of it:

```
ftl_floor = ...                         // free memory: from here
ftl_top = ...                           // to here
switch ftl_run(&file, "FTD", take_piece) { FTL_DONE { ... } ... }
```

Saving: `ftl_ready(&file, "FTS", 0)` loads the translator, then the program makes the file, then `ftl_save(next_piece, 0)`.

`ftl_limit` says what is left to the program meanwhile.

## Writing one

src/ftl/NAME.hz, a `driver` in HZ/M; add NAME to `TRANSLATORS` in the Makefile. gem.hz and wmf.hz are the examples, 8K each, the limit. One that saves is src/ftl/NAMEsave.hz, in `SAVERS`: gemsave.hz, wmfsave.hz, svgsave.hz, 4K each; page.hz has what the last two share: the page of 8192 x 5120 units, circles, markers. shapes.hz has what both readers
need: the file byte by byte, the picture's place on the surface, thick lines, curves, circles, letters as elements. Up to 8192 bytes the file takes 8K on
the disk. tests/gemfile.py and tests/wmffile.py write files for tests/test_ftl.py and tests/test_wmf.py, which open them with GSXDRAW on the host.

## WMF

A `.WMF` file is a list of calls to Windows' GDI, in words, low byte first (Microsoft's document [MS-WMF] describes it):

- Often a "placeable" head first: 9AC6CDD7h, a handle, the box (left, top, right, bottom), units to an inch, 0, 0, a sum: 22 bytes.
- The head: kind (1, 2), 9, version, length (32 bits), number of objects, longest record (32 bits), 0.
- Records: length in words (32 bits, with these three words), function, the parameters, **the last one first**. Function 0 is the end.

What WMF.FTD makes of it:

- **The window** (SetWindowOrg, SetWindowExt) fills the surface; the placeable box gives its shape. Without a window the box is taken, or 1024 x 768.
- **Colours are ink**: paper is white in Windows, black here. A colour is drawn as densely as its weakest part is darker than white: black is
  white, dark red and red are red, pink is a thin red halftone, light grey a thin white one.
- **Pens and brushes** take the first free of 48 places, as in Windows, until they are deleted. Hatches are ours; a brush that is a picture is a halftone.
- Lines, polygons (with holes), boxes, round boxes, ellipses, arcs, pies, chords, single points, text (its size, colour, place, turned by 90 degrees).
- **Left out**: bitmaps, clipping, regions. GSXDRAW says so if there were any bitmaps.
- **32-bit files** (`.EMF`, or one of these named .WMF) are "not such a file".

**WMF.FTS** saves one (2026-12-31; src/ftl/wmfsave.hz):

- Colours are ink as above, so a halftone becomes the pale colour that WMF.FTD makes the same halftone of. Hatches are Windows' own.
- The head has the file's length, the longest record and the number of objects, so the drawing is gone through twice; the first time nothing is written.
- Never more than four objects: a new pen, brush or font is made and chosen, then the one before is deleted.
- Letters are Courier New, with the distance from each to the next, so a text is as wide as here whatever font there is.
- Lost: groups, and markers are lines. Dashes: Windows has one length of them.

## SVG

SVG.FTS only saves (2026-12-31, the user: ".svg save, yes"; src/ftl/svgsave.hz). The file is XML with a line for each element, for web browsers and drawing programs:

- **It looks as on the screen**, colours on black, unlike .GEM and .WMF, which are for paper.
- A halftone is its colour, as dark as it looks from afar (an eighth of the points: 63h of FFh). A hatch is a `<pattern>`, written before its first use.
- Elements of a group that follow each other are in a `<g>`. Characters above 7Eh are written by number, as Latin-1.
- What is left of the last 128 bytes is filled with line ends, not 1Ah, which XML forbids.

Both are checked in tests/test_saveothers.py: every number in the file against the drawing's, and the .WMF opened again. The .SVG files were looked at with librsvg; **no other
program has opened the .WMF files yet**.
