# The console: control codes and escape sequences

The 80-column VDC console (`src/bios/vdc.z80`) follows Commodore's CP/M 3
terminal emulation (`refs/c128cpm/cpm/cxem.asm`). That emulation is a
subset of the Lear Siegler ADM-31, plus ADM-3A and Kaypro codes and
Commodore's own colour sequence. Programs installed for an "ADM-31",
"ADM-3A", "Kaypro" or "C128 CP/M 3" terminal should work on both.

CKTERM.COM on the system disk (`src/test/cpm/ckterm.z80`) shows them:
attributes, the 16 colours, cursor addressing, clear to end of line,
insert/delete character and line. It only uses BDOS function 2, so it
runs on Commodore's CP/M 3 too. On our BIOS it then tours the console
modes through CONMODE (colour 80, colour 40, monochrome 40, monochrome
80, about 3 s each or to a key), each with a border at its screen's
edges, and goes back to the mode it started in.

The screen is 80 x 25, or 40 x 25 (`MODE CO40` / `BW40`). Rows and
columns count from 0. Colour and the attributes other than reverse need
colour mode (`MODE CO80`; `VDCATTR = 1` in config.mk makes it the mode
at cold boot). Monochrome mode accepts those sequences and ignores what
it cannot show; it is the faster one.

## MODE.COM

`MODE` (`src/test/cpm/mode.z80`, `HELP MODE`, `MODE ?`) changes the
console's settings while CP/M runs, as MS-DOS's MODE does:

| Command | Does |
| --- | --- |
| `MODE` | show the settings |
| `MODE MONO`, `BW80` / `CO80` | monochrome / colour, 80 columns |
| `MODE BW40` / `CO40` | the same, 40 columns |
| `MODE 80` / `40` | the columns only |
| `MODE COLOR f[,b]` | character [and background] colour, 0-15 or a name |
| `MODE CURSOR w ...` | `BLOCK`, `LINE`; `BLINK`, `FAST`, `STEADY`, `OFF` |
| `MODE KBD DELAY=n RATE=r` | keys repeat after n/60 s, then r times a second |
| `MODE SHIFT L` / `R` | move the picture a character left / right |

Several go in one line (`MODE CO40 COLOR WHITE,DBLUE CURSOR LINE`). All
are checked first: on an error nothing changes. Changing colour mode or
columns clears the screen. The settings last until the next cold boot.

How: the BIOS's jump table has an 18th entry, `CONMODE` at BIOS+51,
followed by `'C128',1` (MODE checks it). `C=0` returns `HL` = the
console's settings block, `DE` = the keyboard's, `BC` = the drives'
devices and `A` = CONMODE's version (5); `C=1` programs the VDC from
the block, `C=2` sets the drives' devices (MODE DRIVE), `C=3` / `C=4`
load / read glyphs (FONT.COM), `C=5` (version 4) puts the built-in font
back (FONT DEFAULT; cold boot keeps a 2K copy at D000 in bank 0),
`C=6` (version 5) sets MODE VIC's view. `src/bios/vdc.z80` documents
them.

### MODE VIC: the disk cache on the VIC screen

`MODE VIC n` turns the VIC (the 40-column output) on in hires bitmap
mode over 8K of bank 0, where BIOS8502's track cache is (four 10K
slots at 3000, 5800, 8000, A800): every bit of the cached tracks is a
pixel, and the picture changes as tracks are read and written. The
Z80 sets the VIC itself (CIA2 port A bits 0-1, D011, D016, D018,
D020).

| n | Bitmap | What is there | Colours from |
| --- | --- | --- | --- |
| 0 | 2000-3FFF | BIOS8502's code, slot 0's start | 0400 (the boot note's screen) |
| 1 (default) | 4000-5FFF | slots 0 and 1 | 6000 |
| 2 | 6000-7FFF | slot 1 | 4000 |
| 3 | A000-BFFF | slots 2 and 3 | 8000 |
| 4 | C000-DFFF | slot 3's end, the font copy (D000) | E000 |
| 5 | E000-FFFF | the CCP+BDOS copy, the common area with the FE00 host buffer | C000 |

There is no free 1K for the colour matrix, so each cell's colours come
from whatever is in the other half of the VIC's 16K window: they look
random, and a cell whose two nibbles are equal (empty memory, 00) is
invisible. 8000 is not offered: the VIC sees the character ROM at 9000
there. BIOS8502 keeps running at 2 MHz (the user's choice), so the
picture breaks up while it works and comes back between calls.
`MODE VIC OFF` blanks the VIC again; `MODE` shows the view.

### No wider screen

A mode wider than 80 columns was tried and dropped, because every
console mode has to work in VICE. VICE's VDC (vdc.c, vdc-draw.c, 3.10)
draws nothing when a character is under 8 pixels wide (R22 high
nibble below 7), so 6-pixel characters for 132 columns stay black.
It also shows at most 100 columns, and from 82 on its row buffer wraps
back to column 41, so columns 41 and up come out wrong. A real VDC can
do both, but in VICE the widest correct screen is 81 columns.

## FONT.COM

`FONT name` loads a character set from a file (type `.FNT` if none
given); `FONT SAVE name` saves the one on the screen; `FONT DEFAULT`
puts the built-in one back; `FONT` alone prints help
(`src/test/cpm/font.z80`, `HELP FONT`).

- A font file has 8 bytes a character, the top row first, bit 7 the
  leftmost pixel (the VDC's own order).
- **1K**: codes 00-7F; 80-FF become their reverse video, as the
  built-in font, so reverse text still works in monochrome mode.
- **2K**: all 256 codes, loaded as they are. FONT SAVE writes 2K, so
  a saved font loads back exactly.
- The glyphs go into the VDC's character RAM at 2000h (16 bytes a
  code, 8 shown). They stay through MODE's mode and column changes, up
  to the next cold boot, which builds the built-in font again.

Checked in VICE (2026-12-19): FONT SAVE gives a 2K file whose glyphs
match the BIOS's own (OWNGLY's backslash and its reverse); a bold 1K
font made from it on the host loads, shows bold, keeps its reverse
half, and stays bold through MODE CO40, CO80 and MONO. FONT DEFAULT
after loading a font gives back the built-in font byte for byte (FONT
SAVE before and after compared).

40 columns use the VDC's pixel-double mode (R25 bit 4) with R0 = 3Fh,
R1 = 28h, R2 = 36h, R22 = 89h, R34 = 3Eh, R35 = 36h, from
[lacanoid/run64](https://github.com/lacanoid/run64)'s `c1571/rgb64`;
the vertical registers stay as the KERNAL set them (PAL or NTSC), so
the frame rate is the same as in 80 columns. It is the same monitor
and screen memory; the VIC-II is not used.

**Sources.** Ours: `src/bios/vdc.z80`. CP/M 3: `cxem.asm` (its tables
and code, 28 May 87). ADM-31: Lear Siegler, *ADM 31 User's Manual*,
DP-211, May 1980 (bitsavers: `pdf/learSiegler/ADM_31/`).
- Table 4-1: control codes.
- Figure 4-1: the chart of escape sequences.
- Tables 4-2 to 4-6: what each does.

Legend:
- **yes** = supported.
- **part** = partly (see the note).
- **no** = not supported.
- **-** = not a code of that system.

## The real ADM-31, in short

Its screen is 24 x 80 with two pages of memory. Much of what it can do
is for block-mode terminals talking to a host:
- protected fields;
- sending a line, page or message to the host;
- print modes and polling;
- a "personality" of programmable codes.

Its video attributes are field attributes: one ESC G marks where an
area starts and applies up to the end of the line. On the VDC, as in
CP/M 3, each character carries its own attribute, so here they apply
to the characters written after the sequence.

## Control codes

| Code | Function | Here | CP/M 3 | ADM-31 |
| --- | --- | --- | --- | --- |
| ^C 03h, ^D 04h | line turnaround (half duplex) | - | - | yes |
| ^G 07h | bell | yes: CP/M 3's tone on SID voice 1 (sawtooth, fades in about 0.75 s) | yes | yes |
| ^H 08h | cursor left | yes | yes | yes |
| ^I 09h | tab: in protect mode only, to the next unprotected field | - (the BDOS expands tabs to spaces) | - | yes |
| ^J 0Ah | line feed (scrolls at the bottom) | yes | yes | yes |
| ^K 0Bh | cursor up | yes | yes | yes |
| ^L 0Ch | cursor right | yes | yes | yes |
| ^M 0Dh | carriage return | yes | yes | yes |
| ^W 17h | clear to end of screen (Kaypro) | yes | yes | - |
| ^X 18h | clear to end of line (Kaypro) | yes | yes | - |
| ^Z 1Ah | home and clear screen (ADM-3A) | yes | yes | - |
| ^^ 1Eh | home | yes | yes | yes |
| ^_ 1Fh | new line (CR and LF) | yes | **no** | yes |
| ESC 1Bh | starts an escape sequence | yes | yes | yes |
| others below 20h | | ignored | ignored | |

Printing past column 79 wraps to the next line; on the last line that
scrolls the screen, in all three.

## Escape sequences

### Cursor and screen editing

| Sequence | Function | Here | CP/M 3 | ADM-31 |
| --- | --- | --- | --- | --- |
| ESC = r c | cursor to row r-20h, column c-20h | yes | yes | yes |
| ESC - p r c | cursor to page p (0/1), row, column | - | - | yes |
| ESC ? | read the cursor: the terminal sends row + 20h, column + 20h, CR (as keyboard input) | yes | no | yes |
| ESC / | read the cursor with its page | - | - | yes |
| ESC T | clear to end of line | yes | yes | yes |
| ESC t | clear to end of line | yes | yes | - |
| ESC Y | clear to end of screen | yes | yes | yes |
| ESC y | clear to end of screen (the ADM-31: to nulls, protected text too) | yes | yes | yes |
| ESC * , ESC : | home and clear the screen (the ADM-31: to nulls) | yes | yes | yes |
| ESC + , ESC ; | clear the unprotected text, home | **no** | no | yes |
| ESC , | clear to protected spaces | - | - | yes |
| ESC E | insert a line | yes | yes | yes |
| ESC R | delete a line | yes | yes | yes |
| ESC Q | insert a character (the rest of the line moves right) | yes | yes | yes |
| ESC W | delete a character (the rest of the line moves left) | yes | yes | yes |
| ESC q , ESC r | insert mode on / off | **no** | no | yes |
| ESC i , ESC I | tab / back tab (protect mode) | - | - | yes |
| ESC J , ESC K | page back / forward | - | - | yes |
| ESC v , ESC w | auto page on / off | - | - | yes |

### Attributes and colour

| Sequence | Function | Here | CP/M 3 | ADM-31 |
| --- | --- | --- | --- | --- |
| ESC G n | attributes, n a hex mask: 1 underline (or blank, by a switch), 2 blink, 4 reverse; 8-F the same with the alternate character set | yes (8-F: no alternate set); 1 and 2: colour build | part: G0, G2, G4 as the ADM-31; G1 is its alternate set, G3 underline only | yes |
| ESC ) , ESC ( | half intensity on / off. On the ADM-31: write protect on / off, and protected text shows at reduced intensity | part: colour build | yes | yes |
| ESC & , ESC ' | protect mode on / off | - | - | yes |
| ESC B n , ESC C n | attribute n on / off: 0 reverse, 1 half intensity, 2 blink, 3 underline (the ADM-31: set block / conversation mode) | yes (1-3: colour build) | yes | other meaning |
| ESC ESC ESC 20h+n | character colour n; the monochrome build colours the whole screen | yes | yes | - |
| ESC ESC ESC 30h+n | background colour n (the whole screen: the VDC has one) | yes | yes | - |

The colours n (0-15) are the VDC's RGBI values:

| n | Colour | n | Colour |
| ---: | --- | ---: | --- |
| 0 | black | 8 | dark red |
| 1 | dark grey | 9 | light red |
| 2 | dark blue | 10 | dark purple |
| 3 | light blue | 11 | light purple |
| 4 | dark green | 12 | dark yellow (brown) |
| 5 | light green | 13 | light yellow |
| 6 | dark cyan | 14 | light grey |
| 7 | light cyan | 15 | white |

### Others

| Sequence | Function | Here | CP/M 3 | ADM-31 |
| --- | --- | --- | --- | --- |
| ESC D , ESC L + 4 bytes | Kaypro graphics (erase / draw a line); CP/M 3 reads the 4 bytes and draws nothing (the ADM-31: duplex, unformatted print) | skipped, as CP/M 3 (CKBELL checks it) | part | other meaning |
| ESC U , ESC X / ESC u | program mode (show control codes) on / off | **no** | no | yes |
| ESC " , ESC # | keyboard on / off | - | - | yes |
| ESC 4 5 6 7 S | send line / page / message to the host | - | - | yes |
| ESC @ A P L p | print modes | - | - | yes |
| ESC . , ESC o | change / show the personality | - | - | yes |
| other ESC x | | ignored | ignored | |

## What is missing, and worth adding

- **ESC q / ESC r** (insert mode) and **ESC + / ESC ;** (clear,
  without protected fields the same as ESC *) are cheap.
- **ESC G 8-F**: the ADM-31's line-drawing set needs a second character
  set in VDC RAM (attribute bit 7). The font has room only in 64K VDC
  RAM.

Protected fields, pages, block mode, sending to the host and printing
belong to a block-mode terminal and are not planned.

## History

- 2026-12-19: ESC Q / ESC W added; ESC G made the ADM-31's bit mask
  (before: G2 blink, G3 underline as CP/M 3, and G1 wrongly half
  intensity); ^_ added.
