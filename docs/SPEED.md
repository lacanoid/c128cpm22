# Speed

How fast this CP/M is next to Commodore's CP/M 3 for the C128, measured
with the same program on both, and where the time goes. `make speed`
repeats the measurements.

## Console output

Characters per second (8502 cycles a character in brackets):

| Test | This CP/M, monochrome | This CP/M, colour build | Commodore CP/M 3 |
| --- | ---: | ---: | ---: |
| 1 BDOS function 2 | **1002** (983) | **708** (1390) | **263** (3740) |
| 2 BDOS 2, with colour changes | 1005 (980) | 732 (1346) | 270 (3644) |
| 3 BIOS CONOUT, called directly | 1771 (556) | 1022 (963) | 440 (2234) |
| 4 BIOS CONOUT, no scrolling | 1877 (525) | 1102 (894) | 472 (2083) |
| Timer interrupt, share of the CPU | 12.0% | 12.0% | 19.8% |

- Through the BDOS, as programs print, this CP/M is **3.8 times** as
  fast as CP/M 3 in its default monochrome build, and **2.7 times** in
  the colour build. The colour build is the fairer match: CP/M 3 always
  keeps colour and attributes per character, as that build does.
- The first run of the earlier CKSPEED.COM gave 1036 characters/s for
  test 1. It is 3% slower now; not explained yet.

### Where the time goes (monochrome build)

From the differences between the tests, for test 1's 983 cycles a
character:

| Part | Cycles a character | Share |
| --- | ---: | ---: |
| The BDOS (function 2: ^S check through CONST, column count for tabs) | 427 | 43% |
| CONOUT itself: VDC register writes, cursor | 525 | 53% |
| Scrolling (about 4400 cycles each time, 25 times) | 31 | 3% |

The timer interrupt (60 Hz: keyboard scan, CAPS LOCK through the 8502)
takes 12% of the CPU on top of whatever runs. Most of it is likely the
8502 round trip for CAPS LOCK at every tick (not measured apart yet).

In the colour build CONOUT costs 894 cycles instead of 525: each
character also goes to attribute RAM, which means setting the VDC's
update address again and a second data write.

So the next speed-ups, in order of what they can give:

1. **CONOUT's VDC traffic.** The VDC's update address counts up after
   each data write: when the next character goes right after the last
   one (most of the time), the address need not be set again. The
   colour build can write a line's characters and attributes in runs.
2. **The timer interrupt.** Read CAPS LOCK less often (every 4th tick
   is still 15 times a second), or keep the 8502 call out of the tick.
3. **The BDOS.** It is DRI's code; the ^S check calls CONST for each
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
