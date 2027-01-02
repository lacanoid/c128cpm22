# Pictures of the screen, and the clock

## Taking and showing them

**C= P** takes a picture of the 80-column screen in any program; a sound says it is
done. The BIOS copies it to spare memory of the video chip, so it is kept until SCREEN
has saved it, the next one, a reset or the end of the power, or a
program that needs that memory itself (GSXDRAW's dialogs, CKHIRES). Then, at the prompt:

| Command | |
|---|---|
| `SCREEN` | save it as SCREEN01.SCR, SCREEN02.SCR ... (the first free number) |
| `SCREEN SAVE name` | save it as name.SCR |
| `SCREEN PRINT` | print it as text; `SCREEN PRINT name` a .SCR file |
| `SCREEN PLOT` | print it dot by dot, as it looks; `SCREEN PLOT name` a file |
| `SCREEN name` | show a .SCR file; `SCREEN *` all of them, a key for the next, ESC ends |

TWDESK opens .SCR files too (`SCR=SCREEN` in CONFIG.INI's `[OPEN]`; an older
CONFIG.INI needs that line, or has `SCR=SHOT`: SCREEN was called SHOT until v0.9).

- Text in 80 or 40 columns, monochrome or colour, or low-res; not the hi-res pictures of GSX programs (GSXDRAW, CKGSX: only
  their colours come out, in coarse stripes). Text keeps the glyphs it
  uses: frames, icons and foreign letters look right with any font.
- It needs the 64K video chip (a C128D has it) and a program that lets the BIOS look at
  the keyboard: one that asks for a key, or whether there is one. In a long
  calculation the picture is taken when it next does.
- There is one picture at a time: a second C= P replaces the first.

**Printing** (docs/DEVICES.md has the printer's settings):

- `PRINT`: letters as they are, frames as `+ - |`, other signs as spaces. Any printer.
- `PLOT`: with `MODE PRT 4` for a Commodore MPS-801 or 803: 480 dots across, so a text screen lies sideways. With
  `MODE PRT 4 ASCII` for an Epson or one like it (`ESC *`): upright, 640 dots across. What is lit on
  the screen is black. Low-res pictures (`PRINT` too) come in greys, a pattern of dots for each colour.
- It takes minutes: a page is 16000 to 40000 bytes, one by one over the serial bus. ESC or ^C stops it.
- Of a file with several pictures the first is printed.

`tools/scr.py` on the host makes a PNG of a .SCR (`png`), and a .SCR of one or more PNGs
(`make`), for pictures and sprites; `info` says what is in one.

## The .SCR file

32 bytes, then packed blocks; the rest of the last record is 1Ah.

| Byte | |
|---|---|
| 0-3 | `SCR1` |
| 4 | 0 text, 1 low-res |
| 5, 6 | width and height: characters, or pixels (low-res: an even width, to 160 x 100) |
| 7 | text: 1 there are attributes, 2 there are glyphs; low-res: 1 colour 0 is see-through |
| 8 | how many frames (text: 1) |
| 9, 10 | text: the text and background colour (RGBI) |
| 11-14 | days since 1.1.1978 (as CP/M 3), hour, minute; 0 unknown |
| 16-31 | a name, 0 at its end |

**Packed**: a byte n below 80h: the next byte n times; 80h + n: n bytes as they are; 0:
the block's end.

- **Low-res**: a block a frame, rows from the top, two pixels a byte, the left one in
  the low half. A sprite is a small see-through picture, its frames one after the
  other; `SCREEN` plays them in the middle of the screen.
- **Text**: the characters; then the attributes, if any, as the VDC has them (bits 0-3
  the colour, 4 blink, 5 underline, 6 reverse, 7 the second character set); then the
  glyphs: 64 bytes, a bit for each of the 512 (bit 0 of the first byte = glyph 0), and
  8 bytes for each one that is set.

For programs: src/test/cpm/scr.hz unpacks a block.

## How C= P works

The keyboard's interrupt sees the key and leaves a request at FF9F. The next CONST does
the work, when no one else is using the VDC (`SHOT` in src/bios/vdc.z80): the
chip's own block copy moves 16K, the text or the low-res picture, to C000 in the video
memory, and seven bytes about the mode go to A000. SCREEN.COM reads them there. (TWDESK keeps its
own picture behind them, A100-BFFF: docs/TWIN.md "Coming back at once".) CONMODE's
version is 16 since then.

## TWCLOCK

A clock to leave running, in a shop window say: a castle over a lake, with two
stone lions on the shore (each release has another place, below), the time in large digits, the date and a month's calendar. In user area 2 (not on the ZPM3 disk,
which is full); low-res, so it needs the 64K video chip.

    TWCLOCK [hh:mm] [d.m.yyyy] [CAL | NOCAL] [ANALOG] [DEMO]
    TWCLOCK NET [+h[:mm]] [CAL | NOCAL]

- `TWCLOCK 14:30 27.12.2026` sets both. CP/M 3 knows them already (DATE SET). On 2.2 the
  C128's clock keeps the time until it is switched off, but there is no date: without
  one there is no calendar, and each hour shows another season.
- `TWCLOCK NET` takes both from a WiC64 (NETWORK.md "The clock"); `+1` if it is an hour
  behind.
- The **season** goes by the month. The sky follows the hour, with sunrise and sunset by
  the season; the **moon** has its real phase. Snow, petals, leaves, smoke,
  butterflies or fireflies, a boat, a bird, a cat now and then (at night who belongs to the release: a lion); from 6 December to 6
  January there are lights on the tree.
- **ANALOG** (or the key A) shows a face with an hour, a minute and a second hand, the date
  beside it.
- Keys: A hands or digits, C the calendar (now and then, always, never), S the next season, F fast (a day
  in some minutes; `DEMO` starts so), SPACE the cat, Q ends.

The four landscapes are drawn by `tools/mkclock.py` into TWCLOCK.SCR (user area 4), four
frames of an ordinary .SCR whose sky and water are see-through: `SCREEN TWCLOCK` there shows them,
and another picture of that kind works as well. The colours of the day,
dusk and night are made from the same drawing (src/test/cpm/twclock.hz).
`tests/test_twclock.py` checks its dates, weekdays and moon for every day of 1978-2077.

## A picture for each release

CKTERM's low-res page and TWCLOCK get new pictures with each release, after a card of
the tarot. The old ones stay:

| release | card | CKTERM | TWCLOCK |
|---|---|---|---|
| v0.6 - v0.8 | (none yet) | a beach at sunset, with a boat, a UFO and two cats | a house by a lake below the mountains (since v0.8) |
| v0.9 | IX, the Hermit | the old man with his lantern in the mountains, with an owl, a wolf and mist | a windmill by a canal; at night the Hermit walks by |
| v0.10 | X, the Wheel of Fortune | blindfolded Fortune at her wheel, which turns, with a sphinx, a snake and a jackal riding on it | a fair by a river, with a big wheel; at night Fortune rolls a hoop by |
| v0.11 | XI, Strength | a woman who closes a lion's mouth with her bare hands; a light runs along the sign of infinity over her, the lion's tail sways, its cub is after a butterfly | a castle over a lake, with two stone lions on the shore; at night one of them goes for a walk |

CKTERM's pictures, as each release's own disk shows them:

| v0.6 - v0.8 | v0.9, the Hermit | v0.10, the Wheel of Fortune | v0.11, Strength |
|---|---|---|---|
| <img src="pictures/release-v0.8.png" width="240" alt="A beach at sunset"> | <img src="pictures/release-v0.9.png" width="240" alt="IX, the Hermit"> | <img src="pictures/release-v0.10.png" width="240" alt="X, the Wheel of Fortune"> | <img src="pictures/release-v0.11.png" width="240" alt="XI, Strength"> |

(`docs/pictures/release-vN.N.png`, 960 x 720; a new release adds its own.)

TWCLOCK's, by season and at night (v0.9's Hermit, v0.10's Fortune and v0.11's lion go by):

| | spring | summer | autumn | winter | night |
|---|---|---|---|---|---|
| v0.8, a house by a lake | <img src="pictures/clock-v0.8-spring.png" width="150" alt="a house by a lake, spring"> | <img src="pictures/clock-v0.8-summer.png" width="150" alt="a house by a lake, summer"> | <img src="pictures/clock-v0.8-autumn.png" width="150" alt="a house by a lake, autumn"> | <img src="pictures/clock-v0.8-winter.png" width="150" alt="a house by a lake, winter"> | <img src="pictures/clock-v0.8-night.png" width="150" alt="a house by a lake, night"> |
| v0.9, a windmill | <img src="pictures/clock-v0.9-spring.png" width="150" alt="a windmill, spring"> | <img src="pictures/clock-v0.9-summer.png" width="150" alt="a windmill, summer"> | <img src="pictures/clock-v0.9-autumn.png" width="150" alt="a windmill, autumn"> | <img src="pictures/clock-v0.9-winter.png" width="150" alt="a windmill, winter"> | <img src="pictures/clock-v0.9-night.png" width="150" alt="a windmill, night"> |
| v0.10, a fair | <img src="pictures/clock-v0.10-spring.png" width="150" alt="a fair, spring"> | <img src="pictures/clock-v0.10-summer.png" width="150" alt="a fair, summer"> | <img src="pictures/clock-v0.10-autumn.png" width="150" alt="a fair, autumn"> | <img src="pictures/clock-v0.10-winter.png" width="150" alt="a fair, winter"> | <img src="pictures/clock-v0.10-night.png" width="150" alt="a fair, night"> |
| v0.11, a castle | <img src="pictures/clock-v0.11-spring.png" width="150" alt="a castle, spring"> | <img src="pictures/clock-v0.11-summer.png" width="150" alt="a castle, summer"> | <img src="pictures/clock-v0.11-autumn.png" width="150" alt="a castle, autumn"> | <img src="pictures/clock-v0.11-winter.png" width="150" alt="a castle, winter"> | <img src="pictures/clock-v0.11-night.png" width="150" alt="a castle, night"> |

(`docs/pictures/clock-vN.N-SEASON.png`, 960 x 720; a new release adds its own.)

Each release is a file in `tools/pictures/`: `beach()`, CKTERM's picture; `SPRITES` and
`BEACH`, what moves over it, where and how, and the stars; `clock(season)`, TWCLOCK's
place in spring, summer, autumn and winter; `CLOCK`, where its leaves, smoke, boat,
Christmas lights and walker go. `PICTURES` in config.mk says which are used:

    make PICTURES=v0.8 build/cpm22.d81        with the old ones
    python3 tools/mkpic.py -p v0.8 x.inc x.png        a look at one, without building

For a new release, add a file and set `PICTURES`. The limits: 160 x 100 pixels in the
VDC's 16 colours; a sprite at most 24 pixels wide and 10 rows high, and one picture has
at most one that bobs and one that is `alone`. In TWCLOCK's, black is see-through (sky
above row 58, water from 58 to 71, nothing from 78 down), light red is a window (dark by
day, lit at night), and the time is at the top left, the calendar at the top right.
What turns in CKTERM's picture (v0.10's wheel) is drawn beforehand in all its places: `bands()` says which parts
of the picture change, `turns()` gives them for each place. Sprites that "orbit" follow `BEACH["way"]`, at most 2
columns and 1 row a step. Picture and wheel are packed together by copies of what came before (`pack` in
tools/mkpic.py): 6.5K, where runs alone took 11.8K. TWCLOCK.SCR may have 18688 bytes; mkclock.py stops above that.

`tools/pictures/ideas.py` has a harbour with a lighthouse, drawn for the Moon (XVIII).
