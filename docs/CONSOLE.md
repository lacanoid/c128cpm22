# The console: control codes and escape sequences

The 80-column VDC console (`src/bios/vdc.z80`) follows Commodore's CP/M 3
terminal emulation (`refs/c128cpm/cpm/cxem.asm`). That emulation is a
subset of the Lear Siegler ADM-31, plus ADM-3A and Kaypro codes and
Commodore's own colour sequence. Programs installed for an "ADM-31",
"ADM-3A", "Kaypro" or "C128 CP/M 3" terminal should work on both.

CKTERM.COM on the system disk (`src/test/cpm/ckterm.z80`) shows them, from
a menu (the user, 2026-12-27): 1 attributes, colours, the cursor, inserting
and deleting; 2 line drawing, MouseText, sounds; 3 smooth scrolling; 4
low-res; 5 the console modes (a border at the screen's edges, about 3 s each
or to a key); 6 the fonts. After a test SPACE goes to the next one, M to the
menu, and the mode is again what it was. L, or `CKTERM L`, runs them all over
and over, unattended (the user: "for fun displays"). ESC in a test goes to
the menu, Q or ^C ends the program. 1 and 2 only use BDOS function 6,
so they run on Commodore's CP/M 3 too.

The screen is 80 x 25, or 40 x 25 (`MODE CO40` / `BW40`). Rows and
columns count from 0. Colour and the attributes other than reverse need
colour mode (`MODE CO80`; `VDCATTR = 1` in config.mk makes it the mode
at cold boot). Monochrome mode accepts those sequences and ignores what
it cannot show; it is the faster one.

## MODE.COM

`MODE` (`src/test/cpm/mode.hz`; what it shares with CONFIG is setmode.hz, `HELP MODE`, `MODE ?`) changes the
console's settings while CP/M runs, as MS-DOS's MODE does:

| Command | Does |
| --- | --- |
| `MODE` | show the settings |
| `MODE MONO`, `BW80` / `CO80` | monochrome / colour, 80 columns |
| `MODE BW40` / `CO40` | the same, 40 columns |
| `MODE 80` / `40` | the columns only |
| `MODE COLOR f[,b]` | character [and background] colour, 0-15 or a name |
| `MODE CURSOR w ...` | `BLOCK`, `LINE` (`UNDERLINE`); `BLINK`, `NOBLINK` (`STEADY`), `FAST`, `OFF`. The scan lines are not settable (the user's choice) |
| `MODE KBD DELAY=n RATE=r` | keys repeat after n/60 s, then r times a second |
| `MODE KEY name=text` | what a key types ("Function keys"); `MODE KEY` shows them all, `KEY name=` takes one away, `KEY OFF` all |
| `MODE SHIFT L` / `R` | move the picture a character left / right |
| `MODE SOUND VOL=n` / `ON` / `OFF` | the volume of all the sounds (0: none) |
| `MODE BELL w ...` / `MODE CLICK w ...` | the ^G sound / the key click: a slot 0-47, `OFF`, or a change to that slot: `PITCH=Hz`, `WAVE=TRI\|SAW\|PULSE\|NOISE`, `LENGTH=frames`, `ATTACK=` `DECAY=` `SUSTAIN=` `RELEASE=` (0-15, the SID's) |

Several go in one line (`MODE CO40 COLOR WHITE,DBLUE CURSOR LINE`). All
are checked first: on an error nothing changes. Changing colour mode or
columns clears the screen. The settings last until the next cold boot.

How: the BIOS's jump table has an 18th entry, `CONMODE` at BIOS+51,
followed by `'C128',1`. Our programs find it with
src/test/cpm/c128.inc (CMFIND, 2026-12-20): there, or at USERF's
BIOS+90 with the signature at BIOS+99 (our CP/M 3 build,
docs/CPM3BIOS.md), also under XSUB (the fixed address E800); on another
BIOS they say so and stop. `C=0` returns `HL` = the
console's settings block, `DE` = the keyboard's, `BC` = the drives'
devices and `A` = CONMODE's version (17); `C=1` programs the VDC from
the block, `C=2` sets the drives' devices (MODE DRIVE), `C=3` / `C=4`
load / read glyphs (FONT.COM), `C=5` (version 4) puts the built-in font
back (FONT DEFAULT; cold boot keeps a copy of 00-7F at D000 in bank 0),
`C=6` (version 5) sets MODE VIC's view, 7 to 15 came later (sounds, mouse,
smooth scrolling, low-res, devices: below). `src/bios/vdc.z80` documents
them.

### MODE VIC: the disk cache on the VIC screen

`MODE VIC n` turns the VIC (the 40-column output) on in hires bitmap
mode over 8K of bank 0, where BIOS8502's sector cache is (159
sectors, 3000-CEFF; on CP/M 3 79 sectors from 3800): every bit of the cached sectors is a pixel, and
the picture changes as sectors are read and written. The
Z80 sets the VIC itself (CIA2 port A bits 0-1, D011, D016, D018,
D020).

| n | Bitmap | What is there | Colours from |
| --- | --- | --- | --- |
| 0 | 2000-3FFF | BIOS8502's code, the cache's start | 0400 (BIOS8502's low part; the boot note's screen during the boot) |
| 1 (default) | 4000-5FFF | the cache | 6000 |
| 2 | 6000-7FFF | the cache | 4000 |
| 3 | A000-BFFF | the cache | 8000 |
| 4 | C000-DFFF | the cache's end, the font copy (D000) | E000 |
| 5 | E000-FFFF | the CCP+BDOS copy (to F5FF), low-res code (F600), the common area with the FE00 host buffer | C000 |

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

A design for 132 columns of characters 5 points wide, for a real C128 to try and for cpm128: [WIDE.md](WIDE.md).

## FONT.COM

`FONT name` loads a character set from a file (type `.FNT` if none
given); `FONT SAVE name` saves the one on the screen; `FONT DEFAULT`
puts the built-in one back; `FONT` alone prints help
(`src/test/cpm/font.hz`, `HELP FONT`).

- A font file has 8 bytes a character, the top row first, bit 7 the
  leftmost pixel (the VDC's own order).
- **1K**: codes 00-7F. In monochrome 80-FF become their reverse video, as
  in the built-in font, so reverse text still works.
- **2K**: all 256 codes, loaded as they are. FONT SAVE writes 2K, so
  a saved font loads back exactly.
- The glyphs go into the VDC's character RAM at 2000h (16 bytes a
  code, 8 shown). 00-7F stay up to the next cold boot, which builds the
  built-in font again; 80-FF only until a change between monochrome and
  colour.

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
CP/M 3, each character carries its own attribute, so on ours they apply
to the characters written after the sequence.

## Control codes

| Code | Function | Ours | CP/M 3 | ADM-31 |
| --- | --- | --- | --- | --- |
| ^C 03h, ^D 04h | line turnaround (half duplex) | - | - | yes |
| ^G 07h | bell | yes: sound slot 0, a small bell (below, "Sounds") | yes | yes |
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

| Sequence | Function | Ours | CP/M 3 | ADM-31 |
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

| Sequence | Function | Ours | CP/M 3 | ADM-31 |
| --- | --- | --- | --- | --- |
| ESC G n | attributes, n a hex mask: 1 underline (or blank, by a switch), 2 blink, 4 reverse; 8 the alternate set (on the ADM-31 with the line-drawing option: limited graphics, its figure 4-2) | yes; 1 and 2: colour mode; 8: the 11 line-drawing characters, below | part: G0, G2, G4 as the ADM-31; G1 is its alternate set, G3 underline only | yes |
| ESC M n | MouseText: n = 1 on, 0 off (ours) | yes, colour mode | - | - |
| ESC V n | low-res picture: n = 1 on, cleared; 2 on, as it was; 0 the text again (ours; below) | yes, 64K VDC | - | - |
| ESC S n | play sound slot n-20h (ours; the ADM-31: send) | yes | - | other meaning |
| ESC ) , ESC ( | half intensity on / off. On the ADM-31: write protect on / off, and protected text shows at reduced intensity | part: colour mode | yes | yes |
| ESC & , ESC ' | protect mode on / off | - | - | yes |
| ESC B n , ESC C n | attribute n on / off: 0 reverse, 1 half intensity, 2 blink, 3 underline (the ADM-31: set block / conversation mode) | yes (1-3: colour mode) | yes | other meaning |
| ESC ESC ESC 20h+n | character colour n; ignored in monochrome (MODE COLOR sets its colour) | yes | yes | - |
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

| Sequence | Function | Ours | CP/M 3 | ADM-31 |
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

Protected fields, pages, block mode, sending to the host and printing
belong to a block-mode terminal and are not planned.

## Other terminals, compared

For a translator (docs/PLAN.md), 2026-12-29: what each terminal's programs send, and what our console does for
it now. Sources are at the end; **?** = not found there.

| | Ours (ADM-3A, ADM-31, Kaypro) | VT52 | Heath/Zenith H19 | Amstrad CP/M Plus | MSX | Televideo 9xx | VT100, VT102, ANSI |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Cursor to row, column | ESC = r c | ESC Y r c | ESC Y r c | ESC Y r c | ESC Y r c | ESC = r c | ESC [ r ; c H, decimal |
| Up, down, right, left | ^K ^J ^L ^H | ESC A B C D | ESC A B C D | ESC A B C D | ESC A B C D | ^K ^V ^L ^H | ESC [ n A B C D |
| Home; clear | ^^; ^Z | ESC H; no code of its own | ESC H; ESC E | ESC H; ESC E (the cursor stays) | ESC H; ESC E, ESC j, ^L | ^^; ^Z | ESC [ H; ESC [ 2 J |
| Clear to line's, screen's end | ESC T, ESC Y | ESC K, ESC J | ESC K, ESC J | ESC K, ESC J | ESC K, ESC J | ESC T, ESC Y | ESC [ K, ESC [ J |
| Clear from the start | no | no | ESC o, ESC b; the line ESC l | ESC o, ESC d; the line ESC l | no | no | ESC [ 1 K, 1 J; the line 2 K |
| Insert, delete a line | ESC E, ESC R | no | ESC L, ESC M | ESC L, ESC M | ESC L, ESC M | ESC E, ESC R | VT102: ESC [ n L, M |
| Insert, delete a character | ESC Q, ESC W | no | mode ESC @ / O; ESC N | -; ESC N | ? | ESC Q, ESC W | VT102: -; ESC [ n P |
| Scroll down at the top | no | ESC I | ESC I | ESC I | no | ? | ESC M |
| Part of the screen scrolls | no | no | no | ESC X: any rectangle | no | ? | ESC [ t ; b r: rows |
| Reverse | ESC G 4, ESC B 0 | no | ESC p, q | ESC p, q | no | ESC G 4; some ESC j, k | ESC [ 7 m |
| Underline, blink, bold or half | ESC G 1, 2; ESC ) | no | no | underline ESC r, u | no | ESC G n; ESC ( ) | ESC [ 4, 5, 1 m |
| Colour | ESC ESC ESC n | no | no | ESC b, ESC c | no | no | ANSI: ESC [ 30-47 m |
| Frames | ESC G 8 | ESC F, G | ESC F, G | in the character set | in the character set | ESC $, % | ESC ( 0 |
| Cursor hidden | MODE | no | ESC x 5, y 5 | ESC f, e | ESC x 5, y 5 | ESC . 0 | not on a VT100 |
| Cursor kept, put back | no | no | ESC j, k | ESC j, k | no | ? | ESC 7, 8 |
| Status line | no (drive lights) | no | line 25: ESC x 1 | ESC 1, 0 | no | 950: ESC h, g | no |
| Wrap off | no | - | ESC w | ESC w | no | ? | ESC [ ? 7 l |
| Answers | ESC ? the cursor | ESC Z | ESC Z, ESC n | no | no | ESC ? | ESC [ c, ESC [ 6 n |
| Cursor keys send | ^E ^X ^D ^S | ESC A B C D | ESC A B C D | ? | codes 1C-1F | ? | ESC [ A B C D |

r and c are 20h + the number from 0 everywhere but in the last column.

**Programs.** WordStar 3.0's menu has the ADM-3A, ADM-31, Hazeltine 1500 and Soroc IQ-120 on its first page; it
has no VT100 (people patch it in). Turbo Pascal 3's has 30: ADM-3A, ADM-31, Kaypro, ANSI, Hazeltine, Osborne, Soroc,
Zenith and others. So a program that can be installed needs no translator here: ADM-31 is in both. A translator is for
programs that come ready-made for one machine: Amstrad's and MSX's above all, and Heath's.

**What follows.**

1. **One translator for the VT52's family**: H19, Amstrad and MSX are the same codes with additions that hardly
   collide (ESC b and ESC d differ, ESC E moves the cursor or not, ESC x and y mean something else on the Amstrad). A
   table a machine, one program: built, see "TERM" below.
2. **It has to be a mode**, not more codes: ESC E, Y, L, M, G and others mean something else on ours.
3. **ANSI second**: built too (2026-12-30). NET's terminal has one of its own (docs/NETWORK.md), for boards.
4. **Televideo is nearly ours.** Only ESC $ and ESC % (frames), ESC . (the cursor) and ESC j, k are missing: a few
   entries in our own table, once the BIOS has room, no translator.
5. **Missing underneath**: scrolling down, a region that scrolls, clearing from the start, and keeping the cursor's
   place. A translator can do the last two with what is there. A region needs the BIOS; scrolling down is
   "home, insert a line".

**What it would cost** is mostly our own escape sequences, not the translation: docs/SPEED.md "Operations".

Sources: [H19](https://sebhc.github.io/sebhc/project8080/pgs/h19esc.html) (an emulator's page),
[VT52](https://gunkies.org/wiki/VT52), [Amstrad and Spectrum +3](https://k1.spdns.de/Vintage/Sinclair/86/ZX%20Spectrum+3/ZX%20Spectrum+3%20CP:M%20Manual/appendix3.html),
[MSX](https://konamiman.github.io/MSX2-Technical-Handbook/md/Appendices8and10.html),
[Televideo](https://vt100.net/shuford/terminal/televideo_codes_news.txt) (its author warns of mistakes in the 925's column),
[VT100](https://vt100.net/docs/vt100-ug/chapter3.html), [VT102](https://vt100.net/docs/vt102-ug/appendixc.html),
[WordStar's menu](https://jefftranter.blogspot.com/2014/03/wordstar-30-on-briel-altair-8800.html),
[Turbo Pascal's](https://qiita.com/ht_deko/items/0d8976801c02ec685bd6).

## TERM

`TERM CPC PROGRAM ARGUMENTS` runs a program made for another machine (2026-12-29; src/term). Names: `VT52`; `H19` (Heath, Zenith);
`CPC` or `PCW` (Amstrad's CP/M Plus, the Spectrum +3's too); `MSX`; `VT100`, `VT102` or `ANSI` (all one; 2026-12-30); `TEK`, `4010` or
`4014` (Tektronix, 2026-12-31: "Tektronix" below).

- **How**: TERM puts the translator, VT52.PRL or ANSI.PRL, below the BDOS and lets it stand in front of the BIOS's CONOUT, CONIN, CONST and WBOOT
  entries. The BDOS prints through these as well, so everything the program prints comes by there, on both systems. At the warm boot
  the entries go back. The program has about 3K less memory, 4K with ANSI.
- **Where the codes come from**: the pages named above, and terminfo's h19 entry.
- **All of the table above but**: the cursor is never hidden, character sets and screen modes are not changed (`ESC 2`, `ESC 3`: only the window
  is reset), Amstrad's and MSX's own frame characters (above 7Fh) are printed as the font has them.
- **ANSI**: all of the last column, and rows that scroll as a region, origin and insert mode, `ESC [ 38;5;n m` (only the first
  16 of the 256 colours), `ESC [ c` and `ESC [ 6 n` answered. As on a VT100 a character in the last column does not wrap until the next one comes. Not there: double
  width and height, tabs of one's own, a hidden cursor, bold letters (bright instead). The cursor keys send `ESC [ A` to `D`.
- **24 rows** are used, as those machines have; the last one is the H19's status line if the program switches it on.
- **Windows** (Amstrad's `ESC X`): all of it works for windows over the whole width. In a narrower one, what should scroll is
  wiped instead: our console moves whole rows only. The paper's colour (`ESC c`) is the whole screen's, not the window's: the
  VDC has one background for all cells. Inverse letters (`ESC p`) do give a window its own colour.
- **Keys**: up, down, right, left send `ESC A B C D` (VT52, H19) or 1E, 1F, 1C, 1D (MSX); the Amstrad's are not known and stay ours. As ours are ^E ^X ^D ^S,
  these four can't be typed as control characters there.
- **Speed**: plain text costs about 0.1 ms a character more (0.35 in monochrome, 0.6 in colour without). The VT52's family is all the same, ANSI slower
  because its codes are longer: the table is in docs/SPEED.md "Terminals".
- Needs 80 columns. Real programs tried (2026-12-31, on cpm128 and in VICE for the films): the editor TE's versions for the
  Amstrad CPC (`CPC`) and for ANSI, and cpmtris as its author made it (`ANSI`): all right. Also Miguel Garcia's Find
  That Mine! (github.com/MiguelVis/ftm; its VT52, VT100, PCW and CPC screens) and Hangman from its author's CPC and MSX disks
  (github.com/sblendorio/hangman-cpm), under `VT52`, `VT100`, `CPC` and `MSX`: the same picture on each
  (cpm128; in VICE the PCW, CPC and MSX ones). TE for the PCW needs 90 columns. tests/test_term.py compares random codes with a model of each screen.
- Another family is another .PRL file and a line in term.hz's table; what all share is src/term/front.hz.

### Tektronix

![Axes, curves, line types and points drawn through TERM TEK](pictures/tektronix.png)

`TERM TEK PROGRAM`: a Tektronix 4010, the storage tube that plotting programs drew on in the 1970s, on 640 x 200 points in green (TEK.PRL,
src/term/tek.hz; 2.6K). `TERM TEK PIP CON:=FILE` shows a drawing kept in a file.

- **TEKDEMO** (user area 6; src/test/cpm/tekdemo.hz) shows it: letters, a surface with hidden lines, a globe, curves, a plot, and a page to draw on with the
  cross hairs. It starts TERM by itself. A page takes 5-15 s, as on the tube.
- **What it does**: lines (`GS`), points (`FS`), small steps (`RS`), text in its smallest size, `ESC FF` a new page, `GS BEL` a first line that is seen; from the
  4014 the line types, `ESC` and a grave accent to `d` (dots, dash-dot, dashes, long dashes).
- **The tube's 1024 x 780 points** become 640 x 200: 5/8 across, about 1/4 up. Text has 25 lines a page of 73 letters, not 35 of 74. A full page goes on
  in the right half, as the tube does. Nothing scrolls, and nothing is erased but the whole page.
- **Cross hairs** (`ESC SUB`): cursor keys or the mouse move them; a key or a button ends it. The program reads that key (`l`, `r` for the buttons), the
  place in four characters, and RETURN. `ESC ENQ` tells the place and the state.
- **At the program's end** the drawing stays until a key is pressed. Then the text screen is there as it was.
- **It has its own drawing code** in the program's memory and does not need GSX. A line of average length across the page takes 0.07 s, short ones as much less (cpm128).
- **Not there**: the 4014's letter sizes and its finer points (4096 x 3120), colours, hard copies (C= P does not take it), 640 x 400. A 64K VDC is needed.
- **Checked** on cpm128 by random drawings, compared point for point with a model of the tube, and the cross hairs by keys and mouse (tests/test_unix.py).
- **Against the real [gnuplot](http://www.gnuplot.info/)** (6.0.6 on a Mac, 2026-12-31): six kinds of plots (curves, points, impulses, boxes, surfaces, contours, four on
  a page) by its terminals `tek40xx`, `vttek` and `xterm`, 18 files shown by `TERM TEK PIP CON:=FILE` on cpm128: the lines are point for point where a model of the tube has them,
  and look as in gnuplot's own SVG pictures. One thing was wrong: `vttek` and `xterm` begin and end with VT escape sequences (`ESC [ ? 38 l`),
  which were printed; they are skipped now. gnuplot's `tek410x` is for later, colour terminals and is not understood. gnuplot counts on letters 25 of the
  tube's points high, ours are 31, so its lines of text stand closer together.
- To make such a file: `set term vttek`, `set output "plot.tek"`, `plot sin(x)`, `set output`. `cpmimg DISK put plot.tek=PLOT.TEK` puts it on a disk.
- No line to a host has been tried: NET's terminal does not know these codes.

## Sounds

The console's sounds are **sonido64's KLING effect rows**
(github.com/lacanoid/sonido64, docs/SPEC.md; src/bios/sound.z80): 55
slots in bank 0 (DC00; 8-character names for the first 45 at DE94; 48 and 48 until
2027-01-01, CONMODE version 18), each a 12-byte row:

| Byte | |
|---|---|
| 0 | SID voice 0-2; FFh any free one (3, else 2, else 1); 3 = an empty slot (ours) |
| 1 | waveform: 10h triangle, 20h sawtooth, 40h pulse, 80h noise |
| 2-3 | start pitch (SID units: Hz x 17.03 on PAL) |
| 4-5 | slide, signed: added to the pitch each frame |
| 6 | length: frames with the gate on (0: until stopped) |
| 7, 8 | the SID's AD and SR |
| 9 | pulse width (the high nibble) |
| 10 | loop: bits 6-0 a period in frames (back to the start pitch), bit 7 re-gate then |
| 11 | the next row (a chain), FFh none |

The player is sonido64's `snd_frame`, ported: a frame each timer tick
but every 6th (60 -> 50 Hz, as run64 on NTSC), so lengths are the same
as on the C64; pitches are scaled by 123/128 on an NTSC C128. A row on
another voice than the one before it starts at once (at most three at
a time), one on the same voice when that one ends.

- **^G** plays slot BELSLT (0: one soft note, E6, chosen by the user from eleven
  on 2027-01-01; a struck bell before, CP/M 3's 722 Hz sawtooth at first), **each key** slot CLKSLT (1: CP/M 3's click, a
  noise burst), **ESC S n** slot n-20h (ours: the ADM-31's ESC S is
  "send", which we don't have). SOUND.COM lists the slots, loads
  sonido64's `.SN64` tables (type SFX here: ALARMS.SFX is
  on the disks, from sonido64's alarms.s; on CP/M 3's also GAME.SFX, from game.s, and
  EFFECTS.SFX, from scifi.s, arcade.s and drums.s with six of ours) and plays one.
- **MODE SOUND VOL=0-15** is the SID's one volume, for all the sounds;
  0 (MODE SOUND OFF) means no sound and no SID write at all. **MODE
  BELL n / MODE CLICK n** pick the slot (OFF: none), and PITCH=, WAVE=,
  LENGTH=, ATTACK= ... change that slot's row.
- CONMODE (version 7): MODEBLK+7 = SNDVOL, BELSLT, CLKSLT; function 7 /
  8 copy B bytes to / from bank 0 (the programs reach the slots so);
  function 9 plays slot E.
- **Sounds for programs** (src/sounds/system.s, the user's choice, 2027-01-01) are SYSTEM.SFX
  in user area 4; CONFIG loads it into slots 2-54 at each cold boot (`SOUNDS=` in CONFIG.INI
  names another), `SOUND SYSTEM` at any time. A program plays them by their numbers:

  | Slot | | When |
  |---|---|---|
  | 2 TRASH, 25 DONE | | a file thrown away; a copy, or anything long, is finished |
  | 3 LOST, 42 WON | | the end of a game |
  | 4 DENIED, 24 OOPS | | that can't be done; a mistake |
  | 5 ON, 6 OFF | | a check box |
  | 23 QUESTION, 40 WARNING | | a box with several buttons; with one |
  | 26 DING | | C= P, a door bell |
  | 36 OPEN, 37 CLOSE, 38 TICK, 39 TAP | | windows and menus, a choice moved, a button |
  | 41 SWOOSH, 43 BOING | | something moves, or jumps |
  | 7 LASER, 8 SONAR, 9 SONAR2, 10 EXPLODE, 11 COMPUTER, 12 TELEPORT, 13 ZAP | | for games |

  The other slots are further notes of these, without names. DENIED, ON, OFF, SONAR2, TELEPORT and
  ZAP are sonido64's (ui.s, scifi.s). TWIN's programs no longer bring sounds of their own. Without
  SYSTEM.SFX the BIOS has simpler ones of its own in 23-26 (ASK, OOPS, READY, DING), the others are silent.
  C= P plays DING (OOPS if the VDC has only 16K).
- **While a drive works** the interrupts are off and no frame is played: before a disk
  command SNDHSH lets a short sound end, so none hangs.
- Starting a row reads it from bank 0 through ROWGET, a copy routine
  in the common area (b85.z80), into SFXROW (FF90), so the timer
  interrupt can start rows too (the click, chains) without BKBUF.

## Line drawing and MouseText

**ESC G 8** (with any of 1, 2, 4 added: ESC G C is reverse lines)
switches on the ADM-31's limited graphics: until ESC G 0-7, eleven
characters print as line pieces, as the manual's figure 4-2 shows them
on its keys:

| `-` | `\|` | `\` | `^` | `~` | `[` | `{` | `]` | `}` | `<` | `>` |
|---|---|---|---|---|---|---|---|---|---|---|
| ─ | │ | ┼ | ┴ | ┬ | ┌ | └ | ┐ | ┘ | ┤ | ├ |

The glyphs are ours, at font codes 01-0B (control codes, never shown
otherwise), so they work in both modes; in monochrome their reverse is
at 81-8B. A font FONT loads replaces them.

**MouseText** (the enhanced Apple IIe's and IIc's 32 symbols) is in
the **second character set** in colour mode: codes 40-5F of the set
the attribute's bit 7 selects (VDC 3000h; the user's "fonts 2 and 3"
are its two halves), so all of font 1's 80-FF are free for fonts (the
user, 2026-12-19; until then MouseText was font 1's 80-9F). After
**ESC M 1**, 40-5F print as MouseText: the code Apple gave each symbol,
and the cell gets attribute bit 7, so `@` is the
first (Apple's solid apple, a solid circle in ours: the two apple logos
are circles) and `_` the last. ESC M 0 ends it. Apple's own switch
(ESC alone on, ^X off, and only for inverse characters, which then
show not inverted) clashes with ESC sequences and ^X (clear to end of
line), so ours is new; MouseText in reverse works on ours. In monochrome
80-FF are the reverse glyphs and there is no second set (no attribute
RAM), so ESC M 1 has no effect there. Codes 80-FF are blank in colour
mode, for fonts. The second set's glyph FF is the mouse pointer's.

The four fonts of colour mode (the user's numbering, 2026-12-20):

| Font | Codes | Attribute bit 7 | What is there |
|---|---|---|---|
| 0 | 00-7F | 0 | ASCII, the line glyphs 01-0B |
| 1 | 80-FF | 0 | blank: **the user's** (Latin-n, other 8-bit sets) |
| 2 | 00-7F | 1 | MouseText at 40-5F; **60-7F the applications'** |
| 3 | 80-FF | 1 | TWIN's glyphs at 95-DF, **E0-FE the applications'**, the pointer at FF |

The rest of the second set (font 2's 00-3F, font 3's 80-94) is kept
for the system; TWDESK has its icons there while it runs (01-1E, 20-3F, 80-93). A program loads its own glyphs into the applications'
codes (TWIN: TWAPPG; or CONMODE 3 with E = the code + the second set's
offset, VDC 3000h); they stay, as a mode change writes only MouseText
(40-5F) again.

TWIN's glyphs are loaded by its library (TWINIT), not by the BIOS, as
the user wants the drawing layers out of it: AD-AF close, full and size
boxes drawn after the Atari ST's window gadgets (ours), and IBM code
page 437's shades, single and double frames and blocks at their own
codes B0-DF (single lines as our line glyphs, double at rows and
columns 2 and 5). They stay until the next cold boot. **FONT CHARS**
shows the four fonts as tables (as CP/M 3's CONF MAP; CONF itself is
CP/M 3 only: it patches Commodore's BIOS); in 40 columns two at a
time, in monochrome fonts 0 and 1 only.

Switching modes (MODE MONO / CO80) puts the right set at 80-FF: in
monochrome the built-in font's reverse half (from its copy in bank 0:
a 1K font FONT loaded gets the built-in reverse glyphs back), in
colour mode blanks, and MouseText into the second set. CKTERM's test
2 shows all of it.

## Mouse

Built without it (`MOUSE = 0`, `make config`) CONMODE 10 answers 2 to what
needs a mouse and FFh (off) to a read; the draw lock stays.

A Commodore 1351 in **control port 1**, in its proportional mode
(src/bios/bank0.z80, the user's spec, 2026-12-19):

- **Hidden at first**: CONMODE 10 with E = 4 turns it on without the
  pointer, which appears at the first move (TWDESK; 2026-12-25).
- **Off until asked**: `MODE MOUSE ON` (often `MODE CO80 MOUSE ON`),
  `MODE MOUSE OFF`; `MODE MOUSE COLOR=c` sets the pointer's colour
  (light red at boot, the user), `MODE MOUSE SHAPE=s` its shape (the user): ARROW
  (at boot), BLOCK (the whole cell inverted, as in PC text-mode
  programs), LINE (the cell's bottom two rows), BOX (its outline),
  CROSS, HOURGLASS. CKMOUSE.COM (the diagnostics disk) shows the position and buttons.
- **Colour mode only**: the pointer is glyph FF of the alternate
  character set (attribute bit 7, VDC 3FF0), the shape put there once
  (at ON and when the shape changes). A move writes two bytes: the
  cell gets character FF and an attribute of bit 7 and the pointer's
  colour. BLOCK keeps the cell's character and flips its reverse bit,
  in the pointer's colour, so the character stays readable. The
  cell's old character and attribute come back when the pointer
  leaves. (It used to XOR the shape over the cell's own glyph: 20 VDC
  accesses a move, and the user found it unreadable.) Monochrome has no
  attribute RAM, so no second set: CONMODE 10 answers 1 there.
- **Character cells**: the pointer moves a whole cell at a time, as in
  text-mode MS-DOS programs (the user: "character cell is fine"). The
  driver keeps a finer position (X 0-319, Y 0-199: 4 or 8 a column, 8
  a row) only to choose the cell, so slow moves still get there.
- **Cheap for printing** (the user: hiding and showing the pointer
  costs, so only when it must): a key press hides it (KEMIT sets MSFLG
  bit 2, the tick does it); so does a character written into its very
  cell (PUTCA compares one address) and a fill or block copy (VDCFIL,
  VDCCPY: clears, scrolls, insert/delete), which may cover it. While
  it is hidden this costs one flag test. A move shows it again; so
  does the end of the draw lock (2026-12-20: TWDEMO redraws its clock
  every second and its mouse window ten times a second, and the
  pointer, hidden by each, stayed off until the next move: the user
  found it "more hidden than shown"). After a key it stays hidden until
  a move (MKEYH).
- **The tick** reads the SID's POTX/POTY before the keyboard scan
  changes CIA1's port A (bits 6-7 pick the port whose pots the SID
  reads; FF between scans has port 1's), each 7-bit delta as
  Commodore's 1351 code (noise bit out, signed). It skips drawing while
  CONOUT has the VDC (VDCBSY) and draws at the next tick.
- **Speed**: X runs 0-319 and Y 0-199 whatever the columns, so a cell
  is 4 x 8 units in 80 columns and 8 x 8 in 40. A cell is twice as tall
  as wide in 80 columns and twice as wide as tall in 40, so (the user)
  a vertical delta counts half in 80 columns and a horizontal one in
  40 (MHALF; the odd half step waits in MYR / MXR).
- **Buttons**: left = the joystick's fire line (DC01 bit 4), right =
  its up line (bit 0). They pull keyboard rows low, so the scan masks
  out rows that read low with no column driven.
- **Programs** call CONMODE 10 (version 8): E = 0 off, 1 on (A = 0, or
  1 in monochrome), 10h+c the colour, FFh read: A = buttons (bit 0
  left, bit 1 right; FFh when off), H = column, L = row; 20h+n the
  shape (0 arrow, 1 block, 2 line, 3 box, 4 cross, 5 hourglass; A = 1
  if none such; 2Fh reads it into A, since 2026-12-20: a program shows
  the hourglass while busy and puts the user's shape back);
  version 9: E = 2 / 3 begin / end drawing straight on the VDC (the
  draw lock, docs/TWIN.md: CONOUT's attributes written, the pointer
  hidden, the tick off the VDC until the end; no CONOUT in between; at
  the end the pointer is drawn again at once from the cell's new
  contents, unless a key hid it).
- **Copy and paste** (the user's idea, 2026-12-26; src/test/cpm/
  clip.z80): the left button marks text from the cell where it goes down
  to the one where it is let go, line by line as on Unix, and copies it;
  the right button types the copy through the type-ahead buffer, so any
  program gets it. `MODE MOUSE ON` turns it on, `COPY=OFF` leaves it out.
  - It is not in the BIOS (2.2 has no room): MODE.COM and CONFIG.COM load
    it to bank 0, 1C00 (800 bytes; the text is at D500-DBFF, 1788
    characters, on CP/M 3 at 1100-12FF, 508: tests/test_clip_room.py), and put a JP to it at MXHOOK, the end of the mouse's
    tick. CONMODE 10 with E = 5 (version 10) gives the driver's variables
    and routines. The byte into the type-ahead buffer goes through a stub
    at FFA0 in common memory. CP/M 3's directory buffers gave up 1 KB
    for it (MEMSEG00 1300-1BFF).
  - **While text is marked everything waits**: the code stays in the
    interrupt until the button is up, so no output moves the text away
    (a sound that is playing holds its note).
  - Spaces at a row's end are left out, rows end with CR; a row whose
    last column is not a space goes on in the next without one. MouseText,
    line drawing and control codes become spaces.
  - A program that reads the mouse (CONMODE 10, E = FFh) keeps the buttons
    for 2 s after each read: TWIN programs are not disturbed.
  - **A double click copies a word** (the user, 2026-12-26): the second
    press within half a second, in the same cell or the one beside it. A
    word ends at a space, one of `,;=()<>[]{}|"` or the row's edge, so
    `A:README.TXT` is one; dots at its end are left out. It stays marked for
    0.2 s at least. Held, the second click goes on marking from the word.
  - A key stops a paste. A click on one cell copies nothing. Marking
    needs colour mode (the pointer does).
  - **One clipboard for everything** (the user, 2026-12-28): that place holds
    "CLP", the text, a 0. The desk accessories copy to it and paste from it
    themselves (twclip.inc, through CONMODE 7 and 8), with the mouse off too;
    it survives programs and MODE MOUSE ON, not a reset.
  - **C= C, C= V and C= X** (the keyboard scan, kbscan.z80): in a program
    that owns the mouse they are ^K, ^V and ^Y, the accessories' copy, paste
    and cut; elsewhere C= V pastes as the right button does. They need
    MODE MOUSE ON, so colour mode. C= with another key types nothing.
  - PIP X=CON: does not add line feeds: the file gets the CRs alone.
- **Common area**: MSFLG FD01 (bit 0 on, 1 shown, 2 hide), MSADR
  FD02-FD03 (the pointer's cell), so CONOUT and the keyboard test them
  without a bank switch; the rest of the state is in bank 0.
- **VICE**: `-controlport1device 3` (the 1351) and `-mouse` (grab the
  host's mouse; the menu toggles it too).

## Low-res

The user, 2026-12-27: "apple-2 like low-res graphics mode ... two colors for
two pixels", "plot with printing". 160 x 100 pixels, each in any of the 16
colours, on the 80-column screen, from the colour, 40-column and monochrome
modes alike. `ESC V 1` switches it on, cleared to black; `ESC V 0` brings the
text back as it was (it has its own memory); `ESC V 2` shows the picture
again. A warm boot, MODE and CLS.COM end it.

It needs a VDC with 64K (every C128D with the metal case; a C128 if it was
upgraded). With 16K, or built without low-res (`LOWRES = 0`, `make config`),
ESC V does nothing and CONMODE 11 says FFh.

Printing draws, and what positions the cursor in the text positions the next
pixel:

| Printed | Does |
| --- | --- |
| `0` to `?` (30h+n) | a pixel in colour n, then one to the right |
| ESC ESC ESC 20h+n | the same: setting a colour plots |
| space | one to the right |
| ESC = r c | to row r-20h (0-99), column c-20h (0-159) |
| CR, LF, ^H, ^K, ^L, ^_, ^^ | as in the text, a pixel at a time; no scrolling |
| ^Z, ESC *, ESC : | clear to black |
| ESC ESC ESC 30h+n | clear to colour n |

A row's end goes on in the next row, the last row's in the first. The bell
works, other characters do nothing.

**From programs**, faster: CONMODE (c128.inc's `CMCALL`; version 13), C =

- 11: A = 0 the text is on, 1 or 2 the picture, FFh no low-res here
- 12: a filled box: D = row, E = column, H = height, L = width, B = colour
  (H = L = 1: a pixel)
- 13: a block of pixels: D = row, E = column (even), HL = its width in bytes
  (1-80; a byte is two pixels, the left one the low half), its height, then
  the rows. B = 0: as it is; 1: colour 0 is see-through; 2: the other way,
  from the picture to HL (the two sizes are read, the rows written)
- 14: A = the colour of the pixel at row D, column E

The mouse: CONMODE 10, E = FFh also gives the pixel it is at, D = row,
E = column (version 14); it has no pointer in the picture (PAINT.BAS draws one).

They cut off what is outside and answer FFh while the text is on. A sprite:
read what is under it (B = 2), draw it (1), later put that back (0). To move
one without flicker put it together in memory first, as CKTERM does
(src/test/cpm/lores.inc).

Measured in VICE (2.2, 2026-12-27), all 16000 pixels:

| How | Time |
| --- | ---: |
| printed, BDOS function 2 | 22.7 s |
| printed, the BIOS's CONOUT | 16.8 s |
| CONMODE 12, one pixel a call | 18.7 s |
| CONMODE 13, one block | 0.58 s |
| CONMODE 12, one box | 0.04 s |

So one pixel a call is no faster than printing a row of them; it saves the
ESC = when each is somewhere else.

**How**: the VDC's bitmap mode, where an attribute byte is a cell's two
colours. The bitmap is F0h everywhere (VDC 4000-7E7F), so a cell is two
pixels, and with rows of two lines there are 100: the picture is the
attributes alone, 8000 bytes at 8000h. The code is in bank 0
(src/bios/lores.z80). A VDC with 64K must be told so (R28 bit 4), which
moves what is in its memory: cold boot does it before it makes the fonts
(vdc.z80 VDC64). While the picture is on the cursor, the mouse pointer and
the drive lights keep off it. CKTERM shows it; CKLORES (the diagnostics disk) checks
it against a copy in memory.

Not used: 80 x 50 over the text's own bytes (seen in VICE too), where the
text itself would turn into pixels, as on the Apple II.

## Drive lights

The user, 2026-12-20: a light that "goes on at once when a drive is busy"
and off only a while after. Built 2026-12-26 (CONMODE version 12), on all the
systems. They are off when the system starts; `LIGHTS=ON` in the disk's CONFIG.INI
turns them on (the user, 2026-12-27), so without that file they stay off:

    MODE LIGHTS ON | OFF | KEY
    MODE                  shows it

`LIGHTS=ON` or `OFF` under `[DISPLAY]` in CONFIG.INI, or SETUP's line "Drive lights".

- **A 26th row**, under the console's 25: ` Drive 8 `, green while it
  reads, red while it writes (the user's idea); in monochrome ` Read 8 ` or
  ` Write 8 ` in reverse. It is there only while a drive works (the VDC's R6
  = 26 instead of 25), so programs keep their 25 rows. Places: drives
  with an even and with an odd number (8 and 9, or 10 and 11), and M:.
- **When**: from the first command to the drive until about half a second after
  the last. A sector that comes from the cache does not light it.
  CBM.COM's files do, and so does M: (` Drive REU `, the user: the lights name the
  hardware, so a disk mounted as K: is ` Drive 9 ` too; `LIGHTM = 0`, or
  `make config`, builds a system without M:'s; `LIGHTS = 0` without any: the
  byte at 2200 is then FFh).
- **`KEY`** (the user, 2026-12-27) adds ` Ready. `, cyan, first in the row, while a program waits for a
  key in the BIOS's CONIN: at `A>`, in a program that asks something. CONIN clears a
  byte in common memory (KWAIT, FD07) while it waits; the tick's call finds it, so
  the light comes and goes within a quarter of a second. Programs that look for a key
  now and then while they do other things (TWDESK, by CONST) do not light it.
- **BIOS8502 does it all** (bios8502.s, `light`, `ltick`, at 2200 in bank 0):
  it knows when a drive is really used, and the Z80 side has no room. It
  reads the screen's mode from the VDC's registers and leaves a screen that
  is not 25 rows of 80 or 40 columns alone. The tick's CAPS LOCK call
  (every 8th tick) puts the light out, not while the Z80 uses the VDC:
  VDCBSY is in common memory for that (FD04).
- **Cost** (CKDISK, a 34K file, VICE): a 1581 5.77 s with and without, M:
  1.66 s, without 1.63.
- **The row's memory**: 07D0-081F. In colour, 0800 on are the first row's
  attributes: only cells 0-47 can be used, and the attributes 1000-101F
  hide the rest. TWIN's off-screen copy starts at 1020 for that (TWOFA).
- **With smooth scrolling**: the slide moves the whole picture, so it takes
  the row away first, and the light comes back at the drive's next command:
  while a file scrolls by, the light only flashes.
- **Programs**: the byte at 2200 in bank 0 is the switch (CONMODE 7 and 8
  write and read it).

## Function keys

A key can type a text of up to 63 characters (2026-12-29; the idea is Commodore's KEYFIG and the Amstrad's
SETKEYS). In CONFIG.INI, used at each cold boot:

    [KEYS]
    F1=DIR^M
    SHIFT+HELP=HELP KEYS^M
    CTRL+K=^KB

or `MODE KEY F1=DIR^M` (the CCP makes it upper case) until the next cold boot. Names: F1-F8 (F2 is SHIFT F1), HELP,
HOME, CLR, ALT, ESC, TAB, LF, ENTER, RETURN, DEL, INST, UP, DOWN, LEFT, RIGHT, STOP, SPACE, or the character the key types;
SHIFT+ and CTRL+ before it. In the text `^M` is RETURN, `^[` ESC and so on; `^^` is ^, `^;` a semicolon (else a comment
starts), `^?` DEL, `^ ` a blank at the start or end. A text of one character is as any key: it repeats. All together 151 bytes, with 2
for each key.

It is an extension, as copy and paste is: src/test/cpm/fkeys.inc, loaded by CONFIG or MODE into the last page of the disk
cache's room (CF00 in bank 0, CP/M 3: 8700; the cache keeps 159 sectors, or 79, since then). It puts itself before
the keyboard's scan (KSVEC, whose address is at FDDEV+2) and hands a text out a character a tick, 60 a second, while the key
buffer has room. So it works in all programs, also those that ask the BIOS, and also in those where the text makes no
sense: F1 in VI types DIR and RETURN as commands. With no key defined nothing is loaded. tests/test_fkeys.py runs the code.

### The joystick

A build option, `JOYSTICK` in config.mk or `make config`, **off** for now (the user): tested on a model of the matrix only, not
in VICE or on a real C128.

A joystick in **port 2** types the cursor keys, and its button RETURN (the user, 2026-12-29). Port 1 is the mouse's. To the scan it is
a 12th column of five keys, 58h-5Ch, so it repeats as keys do and can be given other texts, in CONFIG.INI or with MODE:
`MODE KEY FIRE=^[`; the names are JUP, JDOWN, JLEFT, JRIGHT and FIRE. The stick shares its lines with keyboard
columns 0-4. With no column on, port A shows the stick alone; a key held in such a column at the same time is left out by
the check the mouse's buttons needed already (kbscan.z80 KSCAN), so nothing else is typed by mistake. tests/test_joystick.py.

## Smooth scrolling

The user, 2026-12-26: "can we do the smooth scrolling on the terminal
(like on VT-220)", then "put smooth into the terminal driver and add it
to mode". Off at cold boot. CONMODE version 11.

    MODE SMOOTH ON        2 pixel rows a frame
    MODE SMOOTH 1 | 2 | 4
    MODE SMOOTH OFF       a line at once
    MODE                  shows it

`SMOOTH=ON` under `[DISPLAY]` in CONFIG.INI (docs/CONFIG.md), or SETUP's
line "Smooth scrolling". It works in monochrome and colour, 80 and 40 columns, on CP/M
2.2, ZSDOS, CP/M 3 and ZPM3. Seen in VICE; not tried on a real C128.

40 lines of 70 characters through the BDOS (VICE, PAL: 50 frames a second),
with the lines a second:

| | 2.2, monochrome | 2.2, colour | CP/M 3, monochrome | CP/M 3, colour |
|---|---|---|---|---|
| `SMOOTH 1` | 7.3 s (5.5) | 8.3 s (4.8) | 9.7 s (4.1) | 10.6 s (3.8) |
| `SMOOTH ON` | 4.1 s (9.8) | 4.9 s (8.2) | 6.4 s (6.3) | 7.2 s (5.6) |
| `SMOOTH 4` | 2.4 s (17) | 3.2 s (12) | 4.8 s (8.3) | 5.5 s (7.2) |
| `SMOOTH OFF` | 1.4 s (28) | | | |

(Timed by `SMOOTH 0`, src/test/cpm/smooth.z80, `make build/smooth.d81`: the
experiment before this. It prints CIA2's clock, which counts 60ths: its
times are 5/6 of these on a PAL machine.) Switched off it costs a call a
line: CKSPEED 1342 characters a second, 1346 before.

- **A build option**: with `SMOOTH = 0` (`make config`) it is left out;
  CONMODE 10 answers 2 to a speed.
- **How**: when a line feed scrolls, vdc.z80's SCROLL calls bank 0's SMTH0
  until it says "done". At each new vertical blank SMTH0 raises the VDC's
  vertical scroll (R24 bits 0-2) by the speed; after row 7 it is 0 again
  and the console copies the lines up, in that blank.
- **It does not wait** in bank 0, where interrupts are off: the timer tick
  goes on between the calls, so keys and sounds are not lost.
- **The row below the screen** slides in, so SMTH0 makes it blank first
  (a block fill). In colour its cells from 48 on are the first row's
  attributes: attributes of the background's colour, at 1000-101F, hide
  them. TWIN's off-screen drawing (TWOFF) uses that memory too, but no
  TWIN program scrolls by a line feed while it draws.
- **Only a line feed in the last row** is smooth. Delete line (ESC R) and
  insert line jump, so VI, TWDESK and the like are as fast as before.
- **To see it**: CKTERM scrolls 30 lines at each speed (off, 1, 2, 4) in
  the mode it was started in and, from monochrome, in colour too; a key
  skips it and the speed is as before afterwards.
- **Programs**: CONMODE 10 with E = 30h+n sets the rows a frame (1-7, 0
  off), E = 3Fh asks: A = n.

## History

- 2026-12-19: MouseText moved to the second character set (40-5F,
  attribute bit 7): font 1's 80-FF are free in colour mode.

- 2026-12-19: the 1351 mouse in port 1 (MODE MOUSE, CKMOUSE, CONMODE
  10).

- 2026-12-19: sounds: sonido64's effect rows in 48 slots, ESC S n,
  SOUND.COM, the key click (CP/M 3's), MODE SOUND / BELL / CLICK.
- 2026-12-19: ESC G 8 line drawing, MouseText (ESC M), reverse video
  in colour mode from the attribute bit; the cursor moves at the timer
  tick (CONOUT marks it), not after each character.

- 2026-12-19: ESC Q / ESC W added; ESC G made the ADM-31's bit mask
  (before: G2 blink, G3 underline as CP/M 3, and G1 wrongly half
  intensity); ^_ added.
