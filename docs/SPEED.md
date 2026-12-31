# Speed

How fast this CP/M is next to Commodore's CP/M 3 for the C128, measured
with the same program on both, and where the time goes. `make speed`
repeats the measurements.

## At a glance

Five systems, all in VICE's x128 at 80 columns, measured 2026-12-26 with
the same two programs (CKSPEED.COM, CKDISK.COM):

- **CP/M 2.2**: this project's main system (images/cpm22.d81);
- **ZSDOS**: ZSDOS 1.1 + ZCPR 1.0 on the same BIOS (images/zsdos.d81);
- **our CP/M 3**: DRI's banked CP/M 3 on our own BIOS (images/cpm3.d81);
- **ZPM3**: ZPM3 + ZCCP on that BIOS (`make zpm3`);
- **Commodore CP/M 3**: the 28 May 87 boot disk.

GitHub draws the charts; elsewhere the numbers are in the tables below.

```mermaid
xychart-beta
    title "Text through the BDOS, monochrome, characters a second"
    x-axis ["CP/M 2.2", "ZSDOS", "our CP/M 3", "ZPM3", "Commodore CP/M 3"]
    y-axis "characters a second" 0 --> 1400
    bar [1347, 1225, 743, 1031, 263]
```

```mermaid
xychart-beta
    title "BIOS CONOUT called directly, monochrome, characters a second"
    x-axis ["CP/M 2.2", "ZSDOS", "our CP/M 3", "ZPM3", "Commodore CP/M 3"]
    y-axis "characters a second" 0 --> 3000
    bar [2723, 2723, 2151, 2151, 440]
```

```mermaid
xychart-beta
    title "Reading a 200K file from a 1581, seconds (less is better)"
    x-axis ["CP/M 2.2", "ZSDOS", "our CP/M 3", "ZPM3", "Commodore CP/M 3"]
    y-axis "seconds" 0 --> 60
    bar [42.2, 41.4, 45.2, 45.9, 58.0]
```

```mermaid
xychart-beta
    title "Reading a 200K file from a 1571, seconds (less is better)"
    x-axis ["CP/M 2.2", "ZSDOS", "our CP/M 3", "ZPM3", "Commodore CP/M 3"]
    y-axis "seconds" 0 --> 90
    bar [66.3, 66.0, 61.4, 61.4, 89.5]
```

**Screen**, characters a second:

| | CP/M 2.2 | ZSDOS | our CP/M 3 | ZPM3 | Commodore CP/M 3 |
| --- | ---: | ---: | ---: | ---: | ---: |
| BDOS 2, monochrome | **1347** | 1225 | 743 | 1031 | 263 |
| BDOS 2, colour | **987** | 901 | 612 | 791 | 263 |
| CONOUT, monochrome | **2723** | 2723 | 2151 | 2151 | 440 |
| CONOUT, colour | 1583 | **1584** | 1367 | 1367 | 440 |
| Timer interrupt, share of the CPU | **2.5%** | 2.5% | 3.2% | 3.2% | 19.8% |
| BDOS 2, monochrome, against Commodore's | 5.1x | 4.7x | 2.8x | 3.9x | 1x |

**Disk**, seconds to read a file from drive B: (record by record, BDOS 20):

| | CP/M 2.2 | ZSDOS | our CP/M 3 | ZPM3 | Commodore CP/M 3 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1581, 30K | 6.1 | **6.1** | 6.3 | 6.7 | 8.7 |
| 1581, 30K, again | 6.2 | **6.0** | 7.2 | 7.5 | 8.7 |
| 1581, 200K | 42.2 | **41.4** | 45.2 | 45.9 | 58.0 |
| 1571, 30K | 8.7 | **8.7** | 8.7 | 8.7 | 13.0 |
| 1571, 30K, again | 8.7 | **8.7** | 9.1 | 9.1 | 13.0 |
| 1571, 200K | 66.3 | 66.0 | **61.4** | 61.4 | 89.5 |
| 200K, 1581 / 1571, KB a second | 4.7 / 3.0 | 4.8 / 3.0 | 4.4 / 3.3 | 4.4 / 3.3 | 3.4 / 2.2 |

- All four of ours beat Commodore's in every row: 2.3 to 5.1 times as
  fast on the screen through the BDOS, 1.3 to 1.5 times on long reads.
- The banked systems lose screen speed to 2.2. Called directly, their
  CONOUT is 21% slower (14% in colour); the rest is in the BDOS, where
  ZPM3's costs much less than DRI's (39% more characters a second).
- On a 1581 the banked systems take 7 to 9% longer than 2.2 for 200K (12%
  until later that day): "Why CP/M 3 reads a 1581 slower", below. Why they
  are the fastest of the five on a 1571 has not been looked into.
- Commodore's CP/M 3 has one colour mode, so its figure is in both rows.
- Same data disks for all: CP/M 3's formats, random data, the 1581's made
  with `cpmimg format -3`, in drive 9. Commodore's system booted from a
  1541, the others from a 1581. Single runs, VICE only: nothing here is
  from a real C128.

The sections below are older and tell how CP/M 2.2 got there; their
figures are from the dates given, some from other disks.

## Why CP/M 3 reads a 1581 slower

2026-12-26, the 200K file: 48.7 s on our CP/M 3 and 43.4 s on 2.2, now
**45.2 s** and 42.2 s. Every request to BIOS8502 was logged with its cycle
count (VICE's `trace exec`, which does fire for the 8502). A sector that
is in the cache, cycles from one read to the next: 12317 on 2.2, 16515 on
CP/M 3, now 13810.

What was changed:

- **No extra copy** (about 2.2 s). BIOS8502 put the sector at FE00, FDREAD
  (bios3.z80) copied its 256 bytes to the BDOS's buffer, and the BDOS
  copies each record to the program. Now BIOS8502 writes it straight to
  the BDOS's buffer when that is in bank 0 or common memory (mailbox +8,
  +9: bios8502.s). Only reads; a program's own buffer in bank 1, and a
  drive without burst, still go through FE00.
- **The directory's sector no longer brings all of track 1** (about 1.2 s;
  2.2 gains it too). Read again in the middle of a file, it is position 0
  and the last read ended a track, so it counted as sequential. Now a
  track's start does so only after the end of the track before it.

What is left, 3 s:

- **Half the cache, about 1.6 s.** 80 sectors, 2 places a position, against
  160 and 4 (the BDOS and BIOS need the rest of bank 0). In the 200K file
  the directory falls out of it twice; each time 8 sectors are read, and
  the next track takes two commands instead of one. A third directory
  buffer for the BDOS changed nothing. Directory sectors that never leave
  the cache would, but then a program that reads and writes at once would
  overwrite what was read ahead.
- **The BDOS's own work**, 1500 cycles a sector, about 1.2 s.
- The second read of the 30K file is slower than the first for the same
  reason: its start was in the cache from the directory's track the
  first time, and 30K does not fit in 20K.

## Our own code in the 1581

2026-12-26, `src/boot/drv1581.s`; measured in VICE with CKDISK, the 1581
in drive 9 with CP/M 3's format, the 200K file:

| | ROM's burst | our code | |
| --- | ---: | ---: | ---: |
| CP/M 2.2, 30K | 6.2 | **4.1** | -34% |
| CP/M 2.2, 200K | 42.2 | **28.8** | -32% |
| our CP/M 3, 200K | 45.2 | **31.8** | -30% |
| ZPM3, 200K | 45.9 | **32.0** | -30% |

(The tables under "At a glance" are from before this.) The JiffyDOS ROM
gives the same times as Commodore's (checked without the read ahead).

- **No handshake per byte.** The ROM waits for CLK before each byte, ~170
  us a byte; its serial port needs 56. Our code sends a status byte, 256
  bytes and a checksum back to back, one CLK change a sector: 34.2 s.
- **Reading ahead.** When a read went to the end of a track, the drive
  reads the next track's first side while CP/M works on this one: 28.8 s.
- The disk itself is read by the ROM's job $AA (a side into the drive's
  5K track cache), so the ROM knows what is there and writes still work.
- The code (237 bytes) goes to the drive's buffer 6 with M-W: again after
  each login and each change of drive. BIOS8502 starts it with M-E.
- If it fails (a checksum, a time-out, a disk error), the ROM's burst
  reads the sector and handles the error as before. BIOS8502 lets the drive
  finish the sector, then pulses ATN to end our code. Checked with a
  build that spoils every eighth checksum: 200K copied without an error,
  52.8 s instead of 29.7 (29.7: the first read after a start).
- `FD81CLK` in config.mk makes the drive's serial port faster than the
  ROM's: 4 gives 25.6 s, 3 gives 23.9 s. VICE has no cable, so this says
  nothing about a real one: the default is the ROM's, 6.
  `FD81CODE = 0`: the ROM's burst only.
- Writes, and the 1571, are as before.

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

What can still make it faster, or did:

1. **CONOUT's VDC traffic (done, 2026-12-20: below, and the table at the top).** The VDC's update address counts up after
   each data write: when the next character goes right after the last
   one (most of the time), the address need not be set again. Colour
   mode writes a line's characters and attributes in runs.
2. **The BDOS.** It is DRI's code; the ^S check calls CONST for each
   character. ZSDOS is not faster here (below: 8% slower).

## The 8502 for the console? (measured 2026-12-20)

The idea (CLAUDE.md, next steps 5): CONOUT collects text in a buffer
and the 8502, at 2 MHz, writes each run to the VDC in one handoff.
Before building it, **CKVDC.COM** (src/test/cpm/ckvdc.z80) measures
the parts in VICE. It needs a test build with BIOS8502 command 10
(`make B=build/vdct VDCTEST=1`: r runs of n characters from FF10 to
the VDC, and each run's attributes by one block fill), and writes
200,000 characters in runs of n to one screen row three ways: the Z80
itself (update address, then each character after waiting for the
VDC, interrupts off), the 8502 at 250 runs a call (its own speed), and
the 8502 at one call a run (with the handoff each time). Colour mode,
PAL; characters a second (1 MHz cycles a character):

| Run of n | Z80 | 8502 | 8502, a call a run | handoff |
| --- | ---: | ---: | ---: | ---: |
| 10 | 14394 (68) | 21081 (47) | 11015 | 433 us |
| 40 | 18027 (55) | 25687 (38) | 19574 | 486 us |
| 80 | 18801 (52) | 26667 (37) | 22615 | 538 us |
| 10, + attributes | 9514 (104) | 14234 (69) | 8753 | 440 us |
| 40, + attributes | 15513 (64) | 22346 (44) | 17650 | 476 us |
| 80, + attributes | 17355 (57) | 24535 (40) | 21152 | 521 us |

- The 8502 writes the VDC **1.4 times** as fast as the Z80. Its loop is
  about 12 us a character at 2 MHz; the other ~25 us are the VDC's
  ready waits, so the VDC (as VICE emulates it) is the limit, at about
  27,000 characters a second.
- A handoff costs **0.43-0.54 ms**, more than the 0.36 ms of a no-op
  call measured before (the mailbox and the longer command). With a
  call a run, the 8502 is slower than the Z80 below about 20
  characters a run, and 20% faster at 80.
- **But the VDC writes are not where CONOUT's time goes.** CONOUT costs
  430 cycles a character in monochrome (test 3 above), the BDOS 365
  more; the plain VDC writes are 52 of them on the Z80. Moving all of
  them to the 8502, even for free, would save about 15 cycles of the
  ~800 a character through the BDOS: **2%**. The rest of CONOUT (the
  escape state machine, the cursor and column bookkeeping, wrap and
  scroll checks, the mouse and draw-lock flags, register setup) is Z80
  work either way.

So the 8502 console buffer is **not worth building**. What would pay
is making CONOUT's own Z80 code shorter: it spends ~380 cycles a
character on bookkeeping around 52 cycles of VDC writes. A next step
would be to profile it (PC sampling in VICE, as for SamaruX) and give
plain printable characters a short path.

The test build and CKVDC stay (VDCTEST, off by default) for later
measurements.

## Where CONOUT's time goes (profiled 2026-12-20)

CKCOUT.COM (src/test/cpm/ckcout.z80) calls the BIOS's CONOUT in a loop
with plain 72-character lines, homing the cursor every 20 lines (no
scrolling), monochrome. VICE's remote monitor sampled the Z80's PC 699
times while it ran (the samples mapped onto build/bios.lst). Without
the test loop's own 17%:

| Part of CONOUT | Share |
| --- | ---: |
| CONOT1: ESC state, control and DEL checks, line-drawing and reverse flags, then CURADR and CURCOL counted up and the last column checked | 34% |
| PUTC / PUTCM: the jump, PUSH/POP, comparing CURADR with the VDC's update address (16-bit), storing it | 25% |
| VDCW / VDCSEL: selecting register 31, waiting for the VDC, the data write | 15% |
| VDCCUR: marking the cursor for the tick | 11% |
| CONOUT: VDCBSY on and off, the call | 10% |
| the rest (timer interrupt, CR, LF) | 5% |

So the VDC itself (the wait and the two OUTs) is a small part, as
CKVDC said; the time is in the many small steps around each
character, each in its own subroutine. Counted by hand, a plain
character takes about 580 T-states on this path.

**The fast path** (built 2026-12-20, vdc.z80 CONOT1): a printable
character (20-7E) not in the last column, into the cell where the
VDC's update address already is, with no ESC sequence under way, no
reverse and no line drawing (three adjacent flags ORed), goes straight
to the VDC: CURADR, VDUA and CURCOL counted up, CURDRT set for the
tick, one register write. Everything else takes the old path. In
colour mode SETMOD turns the fast path's first instruction into a JR
past it (colour needs the attribute runs). The 64 bytes came from the
font calls (CONMODE 3/4), now in bank 0 (FNTPT0, FNTGT0: a glyph a
call through BKBUF).

Both builds measured the same day, before and after (chars/s):

| Test | Before, mono | After, mono | Before, colour | After, colour |
| --- | ---: | ---: | ---: | ---: |
| 1 BDOS function 2 | 1231 | **1347** | 990 | 988 |
| 2 BDOS 2, with colour changes | 1233 | 1333 | 1003 | 1000 |
| 3 BIOS CONOUT, called directly | 2270 | **2723** | 1598 | 1584 |
| 4 BIOS CONOUT, no scrolling | 2438 | **2927** | 1751 | 1746 |

CONOUT is 20% faster in monochrome, BDOS output 9% (the BDOS's own
time stays); colour mode is unchanged within 1%. Less than the 1.6
times hoped for: the hand count above was optimistic, and the fast
path still has 12 tests and stores and the VDC's wait. The colour
mode's path (attribute runs, the mouse pointer) would need its own
fast path, and room: the resident BIOS has 1 byte free again.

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
- Both builds are faster than the first measurement (1002 then, 1051 in this one) on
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

## The disk cache

2026-12-25: BIOS8502 caches sectors instead of tracks (the user). The
same 40K in bank 0 holds 160 sectors of 256 bytes, each on its own (4
places for each position on a track, the least recently used of the 4
replaced), in place of 4 whole tracks. A read that misses brings one
CP/M block (8 sectors); one that goes on where the last ended, the rest
of the track. Writes go into the cache as well as to the disk. VICE,
monochrome; the track cache measured the same day with the same disks:

| | track cache | sector cache | |
| --- | ---: | ---: | ---: |
| 1581, a 2K file | 1.91 s | **0.87 s** | -55% |
| 1581, 30K | 8.56 s | 8.36 s | -2% |
| 1581, 200K | **41.7 s** | 43.2 s | +4% |
| 1581, STAT, ASM, LOAD, the program | **29.1 s** | 30.0 s | +3% |
| 1581, PIP of 30K with [V] | 56.3 s | **48.2 s** | -14% |
| 1581, ten logins (CKWBOOT L) | 7.0 s | 6.7 s | -3% |
| 1571, a 2K file | 1.28 s | 1.22 s | -4% |
| 1571, 30K | 9.84 s | **7.69 s** | -22% |
| 1571, 200K | 80.9 s | **69.5 s** | -14% |
| 1571, PIP of 30K with [V] | 103.6 s | **97.6 s** | -6% |

(CKDISK's milliseconds were 16 bits then: it printed 15338 and 3952 for the
1571's 200K; 65536 added.) Reading 4 or 16 sectors at a time instead of
8 made a 2K read slower on the 1581 (1.7 and 1.3 s); 16 was slower on
the 1571 too (2K 1.6 s, 200K 73.3 s), 4 changed the rest by 2% or less. The long 1581 read loses in the middle of the file:
the directory's sectors are not all as recent as the one in use, so
some are read again. The figures are single runs.

The login check now compares the first sector cached after the last
login (the directory's first), not the first of the latest track.

## Operations

How long the console's common operations take (CKOPS.COM on the diagnostics disk; VICE, PAL, through CONOUT, 2026-12-29;
microseconds, the timer interrupt included):

| | 2.2 mono | 2.2 colour | CP/M 3 mono | CP/M 3 colour |
| --- | ---: | ---: | ---: | ---: |
| a character | 369 | 619 | 467 | 726 |
| a line of 62 | 18081 | 33523 | 24103 | 39901 |
| cursor to row, column | 1526 | 1395 | 1910 | 1780 |
| cursor up | 549 | 536 | 645 | 632 |
| line feed, not at the bottom | 521 | 509 | 616 | 614 |
| cursor right and left | 995 | 966 | 1184 | 1157 |
| line feed that scrolls | 4433 | 7982 | 4549 | 8107 |
| clear to the line's end | 1442 | 1936 | 1647 | 2125 |
| clear to the screen's end, from the middle | 2115 | 3193 | 2295 | 3390 |
| clear the screen | 2595 | 4485 | 2762 | 4630 |
| insert a line, row 12 | 10482 | 18378 | 10725 | 18717 |
| delete a line, row 12 | 3484 | 5698 | 3736 | 5901 |
| insert a character, column 40 | 2850 | 4502 | 3014 | 4711 |
| delete a character, column 40 | 2380 | 3423 | 2617 | 3631 |
| reverse on and off | 3347 | 3172 | 3915 | 3777 |
| a colour | 1789 | 1817 | 2164 | 2204 |
| one frame character, with ESC G 8 and ESC G 0 | 3829 | 3790 | 4514 | 4495 |

- **An escape sequence costs about 0.4 ms a byte**, whatever it does: a cursor position is as much as four
  characters. A translator that adds its own work to each byte is hardly noticed; one that sends ours in fewer bytes gains.
- **Inserting a line takes three times as long as deleting one**: the rows go down one by one, from the last. That is
  what editors do most after text, so it is the first to look at.
- Frames: a run of them in one ESC G 8 ... ESC G 0, not each its own.
- At 9600 baud a character comes every 1042 microseconds: all but scrolling, inserting and clearing keep up.

## Terminals

What a program made for another terminal costs through TERM (`TERM H19 CKOPS H19`; the user's question; VICE, PAL, CP/M 2.2,
2026-12-30; microseconds). "Ours" is a program that sends our own codes, without TERM. A dash: that terminal has no such code.

| monochrome | ours | VT52 | H19 | CPC | MSX | VT100, ANSI |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| a character | 354 | 432 | 433 | 437 | 435 | 466 |
| a line of 62 | 18131 | 23463 | 23411 | 23481 | 23417 | 25262 |
| cursor to row, column | 1485 | 2819 | 2823 | 2810 | 2820 | 4412 |
| cursor up | 554 | 1075 | 1114 | 1075 | 1066 | 1633 |
| line feed, not at the bottom | 516 | 774 | 790 | 774 | 790 | 810 |
| cursor right and left | 973 | 2101 | 2100 | 2109 | 2101 | 3199 |
| line feed that scrolls | 4437 | 5668 | 5707 | 5660 | 5658 | 5664 |
| clear to the line's end | 1433 | 2132 | 2148 | 2144 | 2141 | 2738 |
| clear to the screen's end | 2073 | 2837 | 2805 | 2799 | 2800 | 3503 |
| clear the screen | 2599 | 4283 | 3319 | 4288 | 3384 | 5743 |
| insert a line, row 12 | 10432 | - | 15372 | 15337 | 15341 | 15959 |
| delete a line, row 12 | 3484 | - | 4333 | 4298 | 4249 | 4979 |
| insert a character, col. 40 | 2823 | - | 5878 | - | - | 4066 |
| delete a character, col. 40 | 2387 | - | 3021 | 3037 | - | 3593 |
| reverse on and off | 3332 | - | 4662 | 4654 | - | 6155 |
| a colour | 1742 | - | - | 2843 | - | 3734 |
| a frame character | 3812 | - | 5714 | - | - | 6126 |

| colour | ours | VT52 | H19 | CPC | MSX | VT100, ANSI |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| a character | 607 | 694 | 698 | 709 | 685 | 712 |
| a line of 62 | 33683 | 39255 | 39097 | 39030 | 39026 | 40971 |
| cursor to row, column | 1358 | 2678 | 2688 | 2676 | 2675 | 4260 |
| cursor up | 521 | 1053 | 1070 | 1086 | 1053 | 1620 |
| line feed, not at the bottom | 494 | 777 | 787 | 787 | 787 | 807 |
| cursor right and left | 955 | 2076 | 2073 | 2071 | 2071 | 3173 |
| line feed that scrolls | 7956 | 9197 | 9155 | 9225 | 9209 | 9238 |
| clear to the line's end | 1925 | 2627 | 2629 | 2631 | 2639 | 3232 |
| clear to the screen's end | 3184 | 3904 | 3917 | 3891 | 3891 | 4545 |
| clear the screen | 4471 | 6159 | 5230 | 6153 | 5267 | 7524 |
| insert a line, row 12 | 18395 | - | 23475 | 23491 | 23503 | 24130 |
| delete a line, row 12 | 5688 | - | 6543 | 6463 | 6434 | 7187 |
| insert a character, col. 40 | 4502 | - | 8012 | - | - | 5707 |
| delete a character, col. 40 | 3406 | - | 4047 | 4090 | - | 4666 |
| reverse on and off | 3184 | - | 4485 | 4492 | - | 5994 |
| a colour | 1763 | - | - | 2854 | - | 3757 |
| a frame character | 3808 | - | 5675 | - | - | 6189 |

- **Text is what counts, and it is 0.08 to 0.11 ms a character more**: 13 to 17% in colour, 22 to 32% in monochrome. A
  letter goes the short way past the translator: four comparisons and the column counted.
- **VT52, H19, CPC and MSX are the same speed**: one translator. H19 and MSX clear with one code, where VT52 and CPC need two.
- **ANSI costs more because its codes are longer**: a cursor position is 8 characters where ours is 4 and the VT52's is 4.
  So of two versions of a program, or two settings in its installer, take ours (ADM-3A, Kaypro) first, then VT52 or H19, then ANSI.
- A colour is slow only on ANSI (5 characters), inserting a line everywhere: that is our console's own 18 ms.
- What the translators send matters most: one byte to our console is 0.4 ms. The first versions put the cursor back
  after each code, moved or not. Now they know where it is; clearing to the screen's end went from 9.4 to 3.9 ms (VT52,
  colour), to the line's end from 5.0 to 2.6, deleting a line from 8.8 to 6.5, an ANSI cursor step from 2.3 to 1.6.

## Drawing

GSX programs draw in 640 x 200 dots (docs/GRAPHICS.md). How long that takes, and what TWIN's menus and dialogs take over such a
picture and on the text screen (the user's questions; VICE, PAL, CP/M 2.2, 2026-12-31; CKDRAW.COM and CKTWIN.COM on the diagnostics disk).
"Now" is what comes after v0.10. The same program ran on the released disks of v0.9 and v0.10.

```mermaid
xychart-beta horizontal
    title "Drawing now, against v0.10 (1 = as fast)"
    x-axis ["clear", "slanted line", "upright line", "level line", "slanted, XOR", "solid box", "halftone box", "triangle", "circle", "text, on cells", "text, elsewhere", "cell array"]
    y-axis "times as fast" 0 --> 15
    bar [1.0, 1.0, 1.3, 1.0, 1.5, 1.0, 1.2, 1.3, 1.2, 5.9, 4.5, 14.0]
```

```mermaid
xychart-beta horizontal
    title "Drawing now, milliseconds (less is better)"
    x-axis ["clear", "slanted line", "upright line", "level line", "slanted, XOR", "solid box", "halftone box", "triangle", "circle", "text, on cells", "text, elsewhere", "cell array"]
    y-axis "milliseconds" 0 --> 800
    bar [39.8, 159.9, 71.0, 16.6, 180.6, 62.0, 199.4, 760.3, 668.5, 102.2, 218.7, 182.1]
```

| milliseconds | v0.9 | v0.10 | now | now, CP/M 3 |
| --- | ---: | ---: | ---: | ---: |
| clear the screen | 40.0 | 40.1 | 39.8 | 39.7 |
| slanted line, 600 x 100 dots | 153.6 | 154.2 | 159.9 | 159.9 |
| upright line, 150 dots | 88.8 | 89.1 | 71.0 | 71.2 |
| level line, 600 dots | 12.7 | 17.4 | 16.6 | 16.5 |
| slanted line in XOR | 266.8 | 267.6 | 180.6 | 180.8 |
| solid box, 400 x 150 | 61.0 | 61.0 | 62.0 | 61.9 |
| box with a halftone, 400 x 150 | 401.6 | 236.6 | 199.4 | 199.3 |
| filled triangle, 300 x 150 | 1014.0 | 1009.0 | 760.3 | 761.1 |
| filled circle, radius 80 | 797.8 | 793.1 | 668.5 | 668.5 |
| 40 letters, at a multiple of 8 dots | 607.1 | 606.7 | 102.2 | 102.1 |
| 40 letters, anywhere else | 974.8 | 976.0 | 218.7 | 218.7 |
| cell array of 4 colours, 200 x 100 | 2542.9 | 2548.5 | 182.1 | 182.0 |

- **Text gained most**: 40 letters in 0.1 s on whole cells; before, the Z80 drew each letter dot by dot. A cell array (DR Graph's
  filled fields) went from 2.5 s to 0.2.
- **Triangles and circles only 1.2 to 1.3 times**, lines not at all: there the VDC sets the pace, not the processor. Each cell is read and
  written, and the VDC lets either of them wait. On the host, which does not count these waits, the gain looked twice as large.
- **An upright line and a box with a halftone**: 1.3 and 1.2 times. Such a box has an outline, and its two upright lines took longer than the
  whole filling: each row looked at its cell's colours anew. Now they are looked at once for two rows, as at a solid box's sides. A
  halftone box whose sides are inside of cells went from 446 ms to 330 (against the day before; not measured in v0.10).
- CP/M 3 draws at the same speed: the driver does the work, the system is hardly in it.

**In two colours** (workstation 2, docs/GRAPHICS.md; `CKDRAW M`; VICE, PAL, CP/M 2.2, 2026-12-31):

| milliseconds | colour | two colours | |
| --- | ---: | ---: | ---: |
| clear the screen | 40.0 | 40.0 | |
| slanted line, 600 x 100 dots | 159.9 | 127.6 | -20% |
| upright line, 150 dots | 71.0 | 61.8 | -13% |
| level line, 600 dots | 16.6 | 12.8 | -23% |
| slanted line in XOR | 180.2 | 130.7 | -27% |
| solid box, 400 x 150 | 61.9 | 48.9 | -21% |
| box with a halftone, 400 x 150 | 199.7 | 163.5 | -18% |
| filled triangle, 300 x 150 | 757.8 | 557.6 | -26% |
| filled circle, radius 80 | 666.9 | 557.2 | -16% |
| 40 letters, at a multiple of 8 dots | 102.8 | 88.3 | -14% |
| 40 letters, anywhere else | 240.5 | 191.1 | -21% |
| cell array of 4 colours, 200 x 100 | 182.0 | 141.6 | -22% |
| a box of two colours mixed, 400 x 150 (function 130) | 82.4 | | |
| a picture of 80 x 100 such cells | 2785.5 | | |

(Letters off the cells take 10% longer than in the table above: a large letter's first and last row no longer spoils its neighbours' colours.)

### TWIN: text and picture

```mermaid
xychart-beta horizontal
    title "TWIN on the text screen, milliseconds"
    x-axis ["row of text", "menu bar", "menu", "its bar moves", "keep", "put back", "dialog"]
    y-axis "milliseconds" 0 --> 550
    bar [5.3, 18.0, 105.6, 8.9, 16.8, 16.6, 81.9]
```

```mermaid
xychart-beta horizontal
    title "TWIN over a picture, milliseconds"
    x-axis ["row of text", "menu bar", "menu", "its bar moves", "keep", "put back", "dialog"]
    y-axis "milliseconds" 0 --> 550
    bar [45.4, 51.6, 322.6, 27.6, 57.2, 57.0, 232.4]
```

| milliseconds | text | over a picture | |
| --- | ---: | ---: | ---: |
| a row of text, 80 letters | 5.3 | 45.4 | 8.6 times |
| the menu bar's 6 titles | 18.0 | 51.6 | 2.9 times |
| a menu of 10 lines, down and up | 105.6 | 322.6 | 3.1 times |
| its bar moves by a line | 8.9 | 27.6 | 3.1 times |
| keep what the menu will cover | 16.8 | 57.2 | 3.4 times |
| put that back | 16.6 | 57.0 | 3.4 times |
| a dialog, 10 x 34, open and closed | 81.9 | 232.4 | 2.8 times |

- **The picture has 6 times as much memory for a cell**: 8 bytes of dots and 4 of colours, where text has a letter and an attribute. So 3 to 8
  times the time is about what it must be.
- **A menu** is there after some 0.25 s and gone after 0.07; at first (the same day) it was 0.44 and 0.09, and a dialog took 427 ms.
- **What made the difference**: four of the same letter in a row, blanks or a frame's line, are the VDC's own fills; a box just drawn is known to be blank,
  so only the letters are written into it; keeping and putting back is one loop in assembler.
- **Where a menu's 323 ms go**: 114 to keep what is under it and put it back, by the VDC's own copies; the rest are the letters, and working out what to write.
- hiui.hz writes 80 letters in 45 ms, straight into the VDC by the Z80; GSX's own text takes 100 for 40, with its call, any place, any mode.
- CP/M 3: within 2% of these.

## The BDOS's own time

Measured 2026-12-29 on the host (`python3 tests/bdosprof.py`): Z80 cycles inside the BDOS only, without the BIOS and the drives, on a
disk as our 1581's with 120 small files and one of 200K. The Z80 does about two cycles a microsecond, so the milliseconds are half
the thousands.

| | DRI's, cycles | | ZSDOS | Most of DRI's goes into |
| --- | ---: | ---: | ---: | --- |
| function 2, a character | 646 | 0.32 ms | 763 | entry and return 54%, column count 23%, the check for ^S 10% |
| function 9, a character | 368 | 0.18 ms | 386 | column count 41%, the string 21%, ^S 17% |
| function 11, is there a key | 457 | 0.23 ms | 514 | entry and return 75% |
| a record, in order | 4532 | 2.3 ms | 5880 | the directory at each new extent, the seek |
| a record written to a new file | 9724 | 4.9 ms | 13261 | the directory's checksums 28% |
| opening the last file of the directory | 253308 | 127 ms | 281113 | the directory's checksums 42%, comparing names |
| a record at random, each in another extent | 277480 | 139 ms | 304278 | the same: it closes one extent and opens another |
| disk reset, one drive logged in | 723268 | 362 ms | 673003 | checksums 31%, the map of used blocks 40% |

- **No rewrite.** Reading 200K in order costs the BDOS 3.6 of the 28.8 seconds a 1581 takes. ZSDOS, a rewrite, is slower in all but the login.
- **The directory's checksum stands out**: 27 cycles a byte, over all 128 bytes of each directory record read, to notice a
  changed disk. The loop done four bytes at a time would take 17: an open of the last file 45000 cycles (22 ms) less, a login
  90000 (45 ms). It needs some 8 bytes more than the BDOS has there, so a patch in a free place.
- **Function 2's way in and out** is the other: 350 cycles for each character printed. A short cut for it at the entry could save perhaps
  150 of the 1480 a character takes in all: 10% faster text. It needs room too.
- Programs that print with function 9 already gain: half the BDOS's time a character.
- Not measured: the BIOS's part of a directory record from the cache.

**Built 2026-12-31** (tools/bdospatch.py; `BDOSFAST` in config.mk, on; CP/M 2.2 with DRI's BDOS only). DRI wrote for the 8080; the
Z80's short jumps make the room, the BDOS is 5 bytes larger, in the page that was free anyway. Function 2 goes to its routine at once,
the checksum adds eight bytes a round, the copying loop is LDIR. tests/test_bdosfast.py gives both the same thousands of random calls
and compares all that comes back.

| the same, cycles | DRI's | with the short cuts | |
| --- | ---: | ---: | ---: |
| function 2, a character | 646 | 415 | -36% |
| function 9, a character | 368 | 370 | |
| function 11, is there a key | 457 | 468 | +2% |
| a record, in order | 4532 | 4171 | -8% |
| a record written to a new file | 9724 | 8506 | -13% |
| opening the last file of the directory | 253308 | 204471 | -19%, 24 ms |
| a record at random, each in another extent | 277480 | 227244 | -18%, 25 ms |
| disk reset, one drive logged in | 723268 | 623193 | -14%, 50 ms |

A character by function 2 takes about 1480 cycles in all, the console driver with it: 231 less is 16%.
