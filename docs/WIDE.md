# 132 columns: a design

Nothing of this is built. The user's idea (2026-12-31): the VDC can make its characters 5 points wide, and then 132 of them fit on a line: "this
supposedly doesn't work in vice, but we can pretend it does (something to test) and design driver in that respect".

**One driver, in the BIOS, for the C128 and for cpm128** (docs/UNIX.md). cpm128 then has to do only what the video chip does: draw characters as wide as register 22 says.
So the driver can be written and tested there, and a real C128 decides whether the hypothesis holds. VICE stays black (docs/CONSOLE.md "No wider screen"), so the
mode stays an extra: nothing may need it, and 80 columns are what a disk starts with.

## What is known, what is not

132 x 5 = 660 points, 20 more than now: 1.25 microseconds more of a line's 63.5.

| | |
| --- | --- |
| Known | the registers count in characters, and R22 sets a character's width; the KERNAL's values, from which those below are worked out |
| Not known | whether the chip gets its bytes fast enough. A line of points needs 132 glyph bytes in 41 microseconds, one each 0.31; now 80 in 40, one each 0.5 |
| Not known | whether the chip's own row buffers hold 132 characters and attributes |
| Not known | how many monitors show all 660 points |

If the bytes come too slowly without attributes as well, the mode is dead on the C128. If only the attributes are too much, it is a monochrome mode.

## Registers

80 columns are the KERNAL's. The others keep the line's length, the sync and the picture's middle where they are, counted in points.

| Register | 80 columns | in points | 132 columns | in points |
| --- | --- | --- | --- | --- |
| 0, characters in a line - 1 | 7Eh | 1016 | CAh | 1015 |
| 1, characters shown | 50h | 640 | 84h | 660 |
| 2, where the sync begins | 66h | 816 | A5h | 825 |
| 3, low half: the sync's width | 9 | 72 | 14 (4Eh) | 70 |
| 22, width - 1, points of it shown | 78h | 8, 8 | 45h | 5, 5 |
| 34, 35: display on, off | 7Dh, 64h | 1000, 800 | C8h, A0h | 1000, 800 |

(The BIOS writes 7Fh to register 0 when it comes back from 40 columns, 1024 points; either works.) The upright ones, 4 to 9, stay: 25 rows, PAL or NTSC as before.

## The video chip's memory

132 x 25 = 3300 cells (0CE4h), more than the 2K between characters and attributes now. So the attributes go to + 1000h, and nothing else moves:

| Where | 80 columns | 132 columns |
| --- | --- | --- |
| 0000 | characters, 2000 | characters, 3300 (to 0CE3) |
| 0CE4 | attributes since 0800 | the row for the drive lights, 132 |
| 0E00 | | ESC Q's spare line (1020 now) |
| 1000 | TWIN's spare screen | attributes, 3300 (to 1CE3); the lights' at 1CE4; the spare line's at 1E00 |
| 2000-3FFF | the fonts, 8 points | the same, kept for the way back |
| A000-BFFF | free | the fonts, 5 points (R28 = B0h) |

- **A 64K VDC** is needed for that place for the font. On 16K the narrow font would go over the other at 2000, which comes back from its copy in bank 0 as `FONT DEFAULT`
  does it; later, if at all.
- Low-res and GSX (4000-9F3F), and the picture of the screen (C000), are not touched.

## Characters 5 points wide

A letter is 4 points and a gap, 7 or 8 rows high: with points twice as high as wide that is a narrow letter, but a usual one. `m`, `w`, `M`, `W`, `#`, `%`, `@` are the hard ones.
We draw them ourselves, 96 glyphs, 768 bytes, from a text file as APL's (tools/aplfont.py). In the second set: frames and lines (all 5 points of the cell), arrows, blocks. MouseText and icons do not
fit and stay blank. 80-FF for the user's 8-bit sets: later.
The 768 bytes come from a file, not out of the BIOS: `MODE CO132` reads WIDE.FN1 from user area 4.

## The driver (vdc.z80)

A build option, `WIDE`, 0 at first. The settings block says 132 in NCOLS, the byte where 80 and 40 are now, and CONMODE 1 applies it, so MODE needs only the word `CO132` (and `BW132`).

| What | Now | With 132 |
| --- | --- | --- |
| ROWADR, row x columns | shifts for 40, doubled for 80 | add NCOLS as often as the row says: shorter, and 0.1 ms at most |
| SCRSZ, cells in all | 1000 or 2000 | ROWADR of row 25 |
| attributes | + 0800h, at three places in the code, and registers 20, 21 | SETMOD writes 08h or 10h into those places |
| ESC Q's spare line | 1020h | 0E00h; at 80 columns as now |
| SETMOD's tables | two | a third, with registers 3 and 28 |
| cursor by ESC = | column + 20h | the same: up to A3h, 8 bits are enough |
| `CP 80` in mouse, smooth scrolling, copy and paste | "not 80" means 40 | smooth scrolling and the mouse: off in this mode at first |
| drive lights (BIOS8502) | row at 07D0 | row at 0CE4; or off |

**Room**: the resident BIOS has 32 bytes left, this needs about 80 more by a guess. So first something has to move to bank 0 (237 bytes free there); SETMOD's tables
are the first candidate, about 24 bytes. CP/M 3's banked BIOS is full to the byte as well.

**Speed**: a scroll copies 6300 bytes in colour instead of 3840, so it takes 1.65 times as long. A character costs what it does now.

## Programs

- **What only prints** runs as it is. VI, XDIR, NET and the like ask for the width already; those that take "not 80" for 40 (FONT CHARS, CKTERM) have to be changed.
- **What works the VDC itself**, TWIN and hiui.hz, has the attributes at + 0800h. TWINIT must ask for 80 columns and TWIN's end must put 132 back.
  GSX and low-res bring registers of their own and end in SETMOD, so they need nothing.
- **CP/M 3** has the width in its SCB (1Ah), for DIR and others: MODE sets it.

## cpm128

- `pixels()` takes the character's width from register 22 and the place of the font from register 28; pictures get 660 points a line, the terminal 132 cells.
- In a terminal without pictures: 132 characters in the terminal's own font, no narrow font needed.
- As wide as the window: `MODE CO132` typed by the user at first. A window that says its size to CP/M would need other widths than these three; not now.
- A second way was tried first and put aside: cpm128 keeping a wide screen of its own and doing CONOUT's work itself. It would serve disks of older
  releases too, but it is a second terminal beside the BIOS's, and says nothing about the C128.

## The order

1. **CKWIDE.COM** (diagnostics disk, `.Z80` or HZ/M, 1-2K): sets the registers above, shows a ruler of 132 columns in a narrow font of digits and letters, first without attributes, then
   with. Keys change registers 0, 2, 3, 22 and the number of columns one by one, and the values are on the screen. It needs nothing of the BIOS, and **it settles the hypothesis**: any C128 with a
   64K VDC and an 80-column monitor will do. REPORT.COM's form can ask for it.
2. cpm128 draws narrow characters; CKWIDE is right there.
3. The narrow font.
4. Room in the BIOS, then the driver, with `WIDE=1`, tested by comparing the screen after random codes with a model, as the 80-column one.
5. MODE, TWINIT, the programs that ask for 80.

Only 1 is worth doing before a C128 has answered, unless we want the mode for cpm128 alone; then 2-5 are just as good.
