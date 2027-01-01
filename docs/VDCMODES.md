# The C128's 80-column screen: graphics modes

For anyone who wants pictures on the 8563/8568 (the VDC), also outside this project. Each mode has a
number, as on an IBM PC, so that programs, files and streams can name it. CKHIRES.COM shows all
but 0, 12 and 13, chosen from a menu (`src/test/cpm/ckhires.hz`: a complete example).

There is no BIOS call "set mode n" yet: low-res has one (docs/CONSOLE.md), a GSX driver uses mode 4
(docs/GRAPHICS.md), and CKHIRES sets the registers itself, as described here.

## The modes

| No. | Picture | Colours | A colour cell | Picture bytes | Colour bytes | VDC memory | In VICE 3.10 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | text, 80 x 25 | 16, or two | 8 x 8 | 2000 | 2000 | 16K | right |
| 1 | 640 x 200 | two | - | 16000 | - | 16K | right |
| 2 | 640 x 200 | 16 | 8 x 8 | 16000 | 2000 | 64K | right |
| 3 | 640 x 200 | 16 | 8 x 4 | 16000 | 4000 | 64K | right |
| 4 | **640 x 200** | 16 | 8 x 2 | 16000 | 8000 | 64K | right |
| 5 | 320 x 200 | two | - | 8000 | - | 16K | right |
| 6 | 320 x 200 | 16 | 8 x 8 | 8000 | 1000 | 16K | right |
| 7 | **320 x 200** | 16 | 8 x 2 | 8000 | 4000 | 16K | right |
| 8 | 640 x 400 interlaced (our DDC400.PRL, GSXDRAW's View menu) | two | - | 32000 | - | 64K | right |
| 9 | 640 x 400 interlaced | 16 | 8 x 8 | 32000 | 2 x 4000 | 64K | looks right (the user: "kind of ok") |
| 10 | 640 x 400 interlaced | 16 | 8 x 4 | 32000 | 2 x 8000 | 64K | looks right (the user: "kind of ok") |
| 11 | 320 x 400 interlaced | 16 | 8 x 8 | 16000 | 2 x 2000 | 64K | looks right (the user: "kind of ok") |
| 12 | **160 x 100** ("low-res", ESC V 1) | 16, any point any colour | 4 x 2 is a point | (8000, always F0h) | 8000 | 64K | right |
| 13 | text, 40 x 25 | 16, or two | 8 x 8 | 1000 | 1000 | 16K | right |
| 14 | 320 x 200 | 16 | 8 x 4 | 8000 | 2000 | 16K | right |
| 15 | text, 80 x 30, PAL | 16, or two | 8 x 8 | 2400 | 2400 | 16K | right |
| 16 | text, 80 x 60 interlaced, PAL | 16, or two | 8 x 8 | 4800 | 4800 | 64K | looks right (the user: "kind of ok") |
| 17 | 640 x 240, PAL | two | - | 19200 | - | 64K | right |
| 18 | 640 x 240, PAL | 16 | 8 x 2 | 19200 | 9600 | 64K | right |
| 19 | 640 x 480 interlaced, PAL | two | - | 38400 | - | 64K | right (as 20) |
| 20 | 640 x 480 interlaced, PAL | 16 | 8 x 8 | 38400 | 2 x 4800 | 64K | looks right (the user: "kind of ok") |
| 21 | text, 80 x 50 interlaced | 16, or two | 8 x 8 | 4000 | 4000 | 64K | looks right (the user: "kind of ok") |

- **Right**: in modes 1 to 7 and 14 every point of a test picture was compared with a screenshot, in 8 to 11 and 20 too (2027-01-01: each field's screenshot,
  without a point that differs; of 11 the upper field only); 0, 12 and 13 are
  in daily use. **None of this was tried
  on a real C128 yet**, and on 16K none of the pictures: "16K" says only that they fit.
- Two colours: for the whole screen. 16 colours: any two of them in each cell.
- **15 to 21** (the user, 2026-12-31) are only in CKHIRES so far. In the user's VICE the PAL ones look right and interlaced text "kind of ok" (2027-01-01). A PAL frame has 312 lines, an NTSC one 264: 240 fit in both, in VICE too (NTSC: up to
  the picture's very edge, so a monitor may hide some). R6 is 30 rows, R7 half way between them and the frame's end: (frame + 30) / 2, in rows of 8.
  Here "right" means looked at in VICE, not compared point by point. For daily use programs and the console driver must first ask for the number of rows instead of
  knowing 25 (docs/PLAN.md).
- Points: at 640 x 200 about twice as high as wide, at 320 x 200 about square.
- More than 80 cells across works on many monitors, but not in VICE.
- **More with less**: a bitmap that never changes, and only the colour bytes are written: mode 12, and the
  mixed patterns and blocks of KINO, a video format (its own project, docs/KINO.md there). KINO's `DMIX50` and
  `DPIX50` are mode 14, its `DPIX100` mode 4.

## Memory

![The video chip's memory: text, GSX (mode 4), low-res (mode 12)](pictures/map-vdc.svg)

- **Bitmap**: line after line from the top, a byte is 8 points, bit 7 the left one. Line y begins at
  y x 80 (or y x 40). It is not in cells of 8 bytes as the VIC's.
- **Colours**: a byte a cell, row after row. **Low half: the colour of the 1s; high half: of the 0s** (the
  other way round than in the VIC's screen memory).
- **Colour numbers** are RGBI: 8 red, 4 green, 2 blue, 1 bright. 0 black, 1 dark grey, 14 light grey, 15 white; not
  the VIC's numbers.
- **Interlaced**: two halves one behind the other, first the lines 0, 2, 4 ..., then 1, 3, 5 ... Not quite: see "Interlaced" below.
- We put the bitmap at 4000h and the colours at 8000h (mode 12, the GSX driver) or C000h (CKHIRES). The text's memory
  0000-3FFF (text 0000, colours 0800, characters 2000) is left alone, so the text comes back as it was.
- With 64K, A000-BFFF is TWDESK's (its picture, while a program runs; mode 8 reaches to BE3F) and C000-FFFF that of C= P, dialogs over a picture and block copies.

## Registers

Those that differ from the text screen; the others stay as the KERNAL sets them for PAL or NTSC.

| Register | Value |
| --- | --- |
| 9 | lines in a cell - 1: 7, 3 or 1 |
| 4 | the frame's height in cells - 1. Cells of 8 lines: as for text. 4 lines: (R4 + 1) x 2 - 1. 2 lines: (R4 + 1) x 4 - 1. Interlaced: twice as many cells again |
| 7 | where the picture begins, counted in cells: x 2, x 4 as above |
| 6 | cells down: 25, 50 or 100; interlaced twice that |
| 12, 13 | where the bitmap is |
| 20, 21 | where the colours are |
| 25 | bit 7 bitmap; bit 6 colours by cell; bit 4 double width (320); bits 0-3 as they were |
| 26 | two colours: high half the 1s, low half the 0s |
| 8 | 0, interlaced 3 |
| 28 | bit 4: 64K. It must be set **before** the characters are written: changing it later mixes the memory up |

Across:

| | R0 | R1 | R2 | R22 | R34 | R35 |
| --- | --- | --- | --- | --- | --- | --- |
| 640 | 7Fh | 50h | 66h | 78h | 7Dh | 64h |
| 320 | 3Fh | 28h | 36h | 89h | 3Eh | 36h |

## Interlaced

Until 2027-01-01 we put the second half straight behind the first and called VICE wrong. The user saw that the two fields were one row of letters
apart and asked whether we set the VDC right: we did not. L = lines in a cell (R9 + 1), R = R6, W = bytes in a line; what VICE 3.10 shows, measured with a bitmap whose
lines carry their numbers:

| | Upper lines (0, 2, 4 ...) | Lower lines (1, 3, 5 ...) |
| --- | --- | --- |
| bitmap, in lines from R12, R13 on | L/2 - 1, and on | (R + 1) x L/2 further |
| colours, in rows from R20, R21 on | 1, and on (but the first row of cells has row 0) | R + 1, and on |

- So 640 x 400 in cells of 8: R12, R13 = the picture - 3 x 80, and line 1 is 51 x 4 x 80 = **16320** bytes behind line 0, not 16000. In cells of 4 lines: 1 line, 101 x 2 x 80 = 16160.
- **Each field has colours of its own**: they are needed twice, R rows apart, so an interlaced picture could have two colours a cell in each field. Write the first row once more
  in front of them.
- With a program for the real chip it agrees: Fred Bowen's 640 x 480 (Commodore; REFERENCES.md) has R9 = 6, R6 = 76 and puts the second field 21360 bytes = 267
  lines behind the first, where a field has 266; VICE shows his fields 267 lines apart. That a field begins with line L/2 - 1 is known from VICE only: on a real C128 the picture
  may be 3 lines lower, with rubbish above it. **Nobody has looked there yet.**
- Text has none of this: both fields read the same letters and colours.
- A screenshot of VICE's has one field only.

What helps:

- **Change them just after a frame begins** (register port bit 5: 1 in the vertical blank), with the screen made black
  before (R25 bit 6 off, R26 = 0). Otherwise it flashes, and changing the cell's height in the middle of a frame
  loses the picture for some frames.
- **Fill** by the VDC itself: write one byte, then a count - 1 to R30 (R24 bit 7 = 0): up to 256 bytes at once. A level
  line or a filled box is mostly such fills. Bit 7 = 1 copies from R32, R33 instead.
- Reading or writing a byte at a new place costs three waits (R18, R19, R31), the next byte only one.

## Which one?

- **4** for drawings, charts and text with pictures: the most points that are sure, with colours nearly where you want them.
- **7** for photographs and games: half the bytes, square points.
- **14** for moving pictures on every C128: only 2000 colour bytes a picture, and in 16K there is room for two sets of
  them, so that R20, R21 can switch from one picture to the next.
- **12** where any point must have any colour, or where a whole picture must change quickly.
- **1** or **5** for a C128 with 16K. The text's characters are overwritten by mode 1 and have to be made again.
- **8 to 11**: not before someone has seen them on a real C128 (run CKHIRES).

## Others, to compare

| Computer | Picture | Colours |
| --- | --- | --- |
| Amstrad CPC | 160 x 200, 320 x 200, 640 x 200 | 16, 4, 2 of 27; every point its own |
| Amstrad PCW | 720 x 256 (or 200) | one |
| Epson QX-10 | 640 x 400 | one |
| MSX2 (V9938) | 256 x 212; 512 x 212; 256 x 212 | 16; 16; 256; every point its own |

The CPC's three modes are close to our 12, 7 and 1. The CPC and the PCW came with GSX drivers of their
own, and DR Draw and DR Graph were sold for them (docs/GRAPHICS.md). Sources: Wikipedia on the
[CPC](https://en.wikipedia.org/wiki/Amstrad_CPC), the [PCW](https://en.wikipedia.org/wiki/Amstrad_PCW) and the
[QX-10](https://en.wikipedia.org/wiki/Epson_QX-10); [V9938](https://en.wikipedia.org/wiki/Yamaha_V9938); John Elliott on the
[Amstrad GSX drivers](https://seasip.info/Cpm/gsxint.html).
