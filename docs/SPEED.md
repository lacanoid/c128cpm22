# Speed

How fast this CP/M is next to Commodore's CP/M 3 for the C128, measured
with the same program on both, and where the time goes. `make speed`
repeats the measurements.

## Console output

Characters per second (8502 cycles a character in brackets), measured
2026-12-19 after the console work (below):

| Test | This CP/M, monochrome | This CP/M, colour build | Commodore CP/M 3 |
| --- | ---: | ---: | ---: |
| 1 BDOS function 2 | **1239** (795) | **861** (1144) | **263** (3740) |
| 2 BDOS 2, with colour changes | 1233 (799) | 884 (1113) | 270 (3644) |
| 3 BIOS CONOUT, called directly | 2292 (430) | 1266 (778) | 440 (2234) |
| 4 BIOS CONOUT, no scrolling | 2451 (402) | 1372 (718) | 472 (2083) |
| Timer interrupt, share of the CPU | 1.9% | 1.9% | 19.8% |

- Through the BDOS, as programs print, this CP/M is **4.7 times** as
  fast as CP/M 3 in monochrome mode, and **3.3 times** in colour mode.
  Colour mode is the fairer match: CP/M 3 always keeps colour and
  attributes per character, as that mode does.

### What changed (2026-12-19)

Test 1, monochrome, step by step (the colour build went 708 -> 862):

| Step | BDOS 2 | CONOUT | Timer interrupt |
| --- | ---: | ---: | ---: |
| before | 1051 | 1837 | 11.3% |
| CAPS LOCK through the 8502 every 8th tick, not every tick | 1071 | 1871 | 9.6% |
| no keyboard scan while no key is down (one read of all columns) | 1166 | 2036 | 1.7% |
| the cursor moved at the next tick, not after each character | 1266 | 2385 | 1.9% |
| CAPS LOCK every 30th tick (twice a second), tried | 1242 | 2295 | 1.7% |
| back to every 8th tick (the user: 30 was too slow to notice a toggle) | 1239 | 2292 | 1.9% |
| the sound player (sound.z80) at each tick, nothing playing | 1206 | 2232 | 4.3% |
| the player skips its voices once all three are idle | 1236 | 2284 | 2.1% |
| the mouse driver (off) and the colour attribute runs | 1232 | 2271 | 2.5% |

Reading CAPS LOCK less often than every 8th tick gives 0.2% of the CPU,
so it stays at 7.5 times a second (KCAPEV, kbd.z80).

The sound player walked its three voices at every tick even when none
played: 2.4% of the CPU. Now it counts the idle voices (SNDIDC); when
all three were idle it returns at once, until SFXPLY starts a row. What
is left (0.2%) is the tick's frame count and that check. The colour
build: 858 characters a second through the BDOS.

**Colour mode, attribute runs** (2026-12-19): each character cost two
update-address changes (character, then its attribute at +800h). Now
PUTCA writes the character as monochrome does (no address change while
characters follow each other) and only counts the attribute into a run
of equal attributes in consecutive cells; ATRFL writes the run with one
VDC block fill when it breaks, before any fill or copy (scrolls,
clears), before the mouse looks at the screen, and at each tick. Colour
build, test 1: **858 -> 1000** characters a second through the BDOS,
CONOUT 1638 (test 3). The tick went 2.1% -> 2.5% (the run flush and the
mouse flag).

Moving the cursor at the tick: CONOUT sets VDCBSY while it works and
only marks the cursor as moved (CURDRT); the tick writes R14/R15 when
CONOUT is not in the middle of a VDC access. So the cursor may lag a
character for up to 1/60 s, and the interrupt never splits a VDC
register access (the rule for anything the tick does on the VDC).

### Where the time goes (monochrome)

From the differences between the tests, for test 1's 795 cycles a
character:

| Part | Cycles a character | Share |
| --- | ---: | ---: |
| The BDOS (function 2: ^S check through CONST, column count for tabs) | 364 | 46% |
| CONOUT itself: VDC register writes | 401 | 51% |
| Scrolling | 28 | 3% |

In colour mode CONOUT costs 717 cycles instead of 401: each character
also goes to attribute RAM, which means setting the VDC's update
address again and a second data write.

Next speed-ups, in order of what they can give:

1. **CONOUT's VDC traffic.** The VDC's update address counts up after
   each data write: when the next character goes right after the last
   one (most of the time), the address need not be set again. Colour
   mode could write a line's characters and attributes in runs.
2. **The BDOS.** It is DRI's code; the ^S check calls CONST for each
   character. ZSDOS is not faster here (below: 8% slower).

## The Z80 build: ZSDOS + ZCPR

`make zsys-speed` runs CKSPEED on the Z80 build (`make zsys`: ZCPR 1.0
and ZSDOS 1.1 in the CCP and BDOS slots, the same BIOS;
docs/ZSYSTEM.md). Measured the same day (2026-12-19) as the DRI build,
monochrome, in VICE:

| Test | DRI CCP + BDOS | ZCPR + ZSDOS |
| --- | ---: | ---: |
| 1 BDOS function 2 | **1051** (937) | **967** (1019) |
| 2 BDOS 2, with colour changes | 1053 (935) | 967 (1018) |
| 3 BIOS CONOUT, called directly | 1837 (536) | 1837 (536) |
| 4 BIOS CONOUT, no scrolling | 1956 (504) | 1956 (503) |
| Timer interrupt, share of the CPU | 11.3% | 11.3% |

- ZSDOS's function 2 costs about 483 cycles a character against DRI's
  401: **8% slower** through the BDOS. It does more for each character
  (its own type-ahead check through CONST and its column count), and
  the Z80 instructions it uses do not make up for it.
- Tests 3 and 4 do not go through the BDOS, so they are the same: the
  BIOS is the same.
- Both builds are faster than the table above (1002 then, 1051 now) on
  the same DRI code: the BIOS changed since that measurement (the
  console tables, the 1581 driver); not looked into.

**Again, 2026-12-20** (the user asked for ZSDOS in the results), both
builds with today's BIOS (attribute runs, the mouse driver off), both
console modes; characters a second, 8502 cycles a character in
brackets:

| Test | DRI, mono | ZSDOS, mono | DRI, colour | ZSDOS, colour |
| --- | ---: | ---: | ---: | ---: |
| 1 BDOS function 2 | **1232** (800) | **1127** (874) | **1000** (985) | **918** (1073) |
| 2 BDOS 2, with colour changes | 1226 | 1126 | 1009 | 927 |
| 3 BIOS CONOUT, called directly | 2271 | 2273 | 1638 | 1600 |
| 4 BIOS CONOUT, no scrolling | 2441 | 2439 | 1807 | 1752 |
| Timer interrupt | 2.5% | 2.5% | 2.5% | 2.5% |

ZSDOS stays about 8-9% slower through the BDOS (74-88 cycles more a
character); the BIOS rows match within VICE's noise.

### What was measured

- **The test program:** CKSPEED.COM (`src/test/cpm/ckspeed.z80`). Each test
  clears the screen (^Z), then dumps memory 0000-02FF the way a monitor
  program does: 48 lines of the address, 16 bytes in hex and the same 16
  as text, 73 characters a line, two screens, so it scrolls.
  - **Test 1** sends every character through BDOS function 2 (3505 in
    all), as most programs print.
  - **Test 2** adds a colour change before the hex and before the text
    of every line: ESC ESC ESC 20h+n, the sequence of Commodore's CP/M 3
    (`cxem.asm`), so it runs on both. In the monochrome build it changes
    the colour of the whole screen.
  - **Test 3** calls the BIOS's CONOUT straight from its jump table
    (WBOOT + 9). Test 1 minus test 3 is the BDOS's part.
  - **Test 4** is test 3 with the cursor put back at the top (ESC =)
    every 20 lines, so the screen never scrolls. Test 3 minus test 4
    (allowing for the 96 characters of ESC =) is the scrolling.
  - The counts of characters include the escape sequences.
- **The timer interrupt's share:** a fixed Z80 loop timed with
  interrupts on, then with them off (DI): (on - off) / on. Measured at
  the start and after each test; it stays the same.
- **The clock:** CIA2's timers A and B, chained into a 32-bit counter
  of 8502 clock cycles. The program reaches them with Z80 `IN`/`OUT`,
  which work in any memory map, so the same .COM file runs unchanged
  on both systems. ms = cycles / 985 (the PAL clock is 985,248 Hz, so
  the ms figures are 0.02% high); characters/s = characters * 1000 / ms.
- **The systems:**
  - this CP/M 2.2, 2026-12-19: the default monochrome build
    (`VDCATTR = 0`) and the colour build (`VDCATTR = 1`), from a 1581;
  - Commodore's CP/M 3, the 28 May 87 boot disk (zimmers.net,
    `pub/cpm/sys/c128/system/28may87-1.d64.gz`), from a 1541, with
    CKSPEED.COM run by its PROFILE.SUB.
- **The machine:** VICE 3.10 x128, PAL C128, 80-column VDC screen for
  all, `-default` settings. The cycle counts come from the emulated
  CIA, so VICE's warp mode doesn't change them.
- **Repeatability:** runs differ by a few hundred cycles at most, as
  the timer interrupt falls at different points.

### Repeating it

```sh
make refs            # once
make speed X128=/path/to/x128
```

`make speed` boots `build/speed.d81` (CKSPEED in its `$$$.SUB`) and saves
the screen to `build/speed.png`; builds the colour version in
`build/attr` and saves `build/attr/speed.png`; and, if Commodore's boot
disk is at `disks/28may87-1.d64` (git-ignored), copies that disk, adds
CKSPEED.COM and a PROFILE.SUB with `tools/cpm3d64.py`, boots it in 80
columns, and saves `build/cpm3speed.png`. Each screen ends with the
table.

On an NTSC C128 the cycle counts still compare, but the ms and
characters/s figures are about 4% low (the NTSC clock is 1,022,727 Hz).

## Warm boot

Each warm boot (a program's end, ^C) logs A: in again, and the CCP
reads its directory (for $$$.SUB). CKWBOOT.COM (src/test/cpm/
ckwboot.z80) times it with CIA2's timers: `CKWBOOT L` runs BDOS 13
(reset), 14 (select A:) and 17 (search) ten times; `CKWBOOT S`, then
commands, then `CKWBOOT` times whole commands. 2026-12-20, VICE,
1581, monochrome:

| | a login (L) | a CKHELLO command |
| --- | ---: | ---: |
| Before (INQUIRE each login) | 3.39 s | 1.32 s |
| Same-disk check only | 2.02 s | 0.87 s |
| And no CBM directory read | **0.66 s** | |

The login used to INQUIRE, which forgot the drive's cached tracks, and
read the CBM directory (DOS 40/3) through the cache, a whole track; the
directory track was then read again in full. Now BIOS8502 re-reads the
first sector of the drive's most recently cached track (one burst
sector) and compares it with the cached copy: the same, and the cache,
the drive type and the DPB stay. When the CBM directory is read, it is
one sector, not its whole track. The remaining 0.66 s is mostly that
one burst sector and the BDOS's directory scan from the cache. The
CKHELLO column was measured before the last step.
