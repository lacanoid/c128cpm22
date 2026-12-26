# The APL set

`FONT APL` (colour mode) loads APL symbols at codes 80-FF, font 1, as the
language sets; for reading and writing APL text (no APL interpreter for
CP/M is known). Asked for by the user 2026-12-20 and 2026-12-26, built
2026-12-26: the map and the glyphs are in
[tools/aplfont.py](../tools/aplfont.py), made into APL.FN1 by
tools/mkfn1.py.

The map is the upper half of IBM's code page 907, "APL ASCII". The codes
907 leaves free hold later symbols (bold below; ours, so other systems
don't have them there). 00-7F stay ASCII: `*`, `^`, `|` and `~` are APL's
star, and, stile and tilde.

| | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | A | B | C | D | E | F |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 8x | A̲ | B̲ | C̲ | D̲ | E̲ | F̲ | G̲ | H̲ | I̲ | J̲ | K̲ | L̲ | M̲ | N̲ | O̲ | P̲ |
| 9x | ⎕ | ⍞ | ⌹ | Q̲ | R̲ | S̲ | T̲ | U̲ | ⊤ | V̲ | W̲ | ¢ | X̲ | ⊥ | ← | ⌶ |
| Ax | Y̲ | Z̲ | **⍬** | **⍣** | **⍤** | **⍥** | **⍨** | **≢** | **⊆** | ⌈ | ¬ | → | ∪ | **⍪** | ⍕ | ⍎ |
| Bx | ░ | ▒ | ▓ | │ | ┤ | ⍷ | ⍸ | ≡ | ∵ | ╣ | ║ | ╗ | ╝ | ⍂ | ⌻ | ┐ |
| Cx | └ | ┴ | ┬ | ├ | ─ | ┼ | ⌷ | **⌸** | ╚ | ╔ | ╩ | ╦ | ╠ | ═ | ╬ | **⊇** |
| Dx | ↑ | ↓ | ⍟ | ∆ | ∇ | ⌊ | **⊢** | **⊣** | **⋄** | ┘ | ┌ | █ | ▄ | ▌ | ▐ | ▀ |
| Ex | ⍺ | ß | ⊂ | ⊃ | ⍝ | ⍲ | ⍴ | ⍱ | ⌽ | ⊖ | ○ | ∨ | ⍳ | ⍉ | ∊ | ∩ |
| Fx | ⌿ | ⍀ | ≥ | ≤ | ≠ | × | ÷ | ⍙ | ∘ | ⍵ | ⍫ | ⍋ | ⍒ | ‾ | ¨ | nbsp |

FD is the high minus. The glyphs are drawn for this project, except the
Greek letters, box drawing, ß ¢ × ÷ ¬ and the letters under the
underscores (font8x8, public domain).

What follows is the research it was built on.

## Which layout

There is no common 8-bit APL standard. APL today is Unicode (GNU APL,
Dyalog: the APL symbols around U+2336-U+237A in UTF-8); ISO/IEC 13751
standardises the language and its characters, not an 8-bit code. The
8-bit layouts are IBM's ([Wikipedia: Digital encoding of APL
symbols](https://en.wikipedia.org/wiki/Digital_encoding_of_APL_symbols),
which has their full tables):

| Layout | 00-7F | 80-FF | APL symbols |
|---|---|---|---|
| IBM 907, "APL ASCII" (IBM 3812) | ASCII, with APL overstrikes at 21 2A 2D 3A 5C 5E 7C 7E, CP437 graphics at 01-1F | APL, the 26 underscored letters (80-A1), box drawing and blocks | about 81 |
| IBM 909 | as 907 | Latin accents at 80-AF (as CP437), APL at B0-FF | about 60 |
| IBM 910 | as 909, CP437's 01-1F kept | as 909 | ? |
| ISO-IR-68, IBM 371 | 7-bit; glyphs made by overstriking with BS; no lower case | - | - |
| IBM 293, 310, 351 | EBCDIC | - | - |

(The counts are the research agent's, from the tables; not checked by
hand.)

**Suggestion** (followed): IBM 907's upper half as the map. It has the most APL
symbols, it is the one meant for ASCII machines, and its table is
public. Our 00-7F stay plain ASCII (907's overstrike glyphs there are
left out), and the ~35 cells 907 spends on box drawing could keep it
(they match CP437's shapes) or take the APL symbols 907 lacks. A
mapping table to Unicode goes with the set, since any APL text today
is Unicode.

## Glyphs

No free 8x8 APL font was found. GNU Unifont has an APL build,
Unifont-APL8x16 (8x16, 512 glyphs, GPL v2+ with the font embedding
exception, or SIL OFL 1.1: unifoundry.com/unifont), which would need
redrawing to 8 rows, not only cutting. Not checked: the GNU APL
font, APL385 (TrueType), FreeBSD's and kbd's console fonts. Drawing
the ~60-80 symbols ourselves is likely: they are simple shapes, many
made of others (⍋ = ∆ + |, ⌽ = ○ + |).

## Programs

No free APL interpreter for CP/M was found. The 8-bit APL that did
exist, the SuperPET's microAPL (University of Waterloo), is not CP/M.
So the set would be for reading and writing APL text, until an
interpreter turns up.
