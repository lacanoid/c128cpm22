# Speed

How fast this CP/M is next to Commodore's CP/M 3 for the C128, measured
with the same program on both. `make speed` repeats the measurements.

## Console output

| | This CP/M 2.2 | Commodore CP/M 3 | Ratio |
| --- | ---: | ---: | ---: |
| 8502 cycles | 3,332,460 | 12,997,825 | 3.90 |
| Time | 3383 ms | 13,195 ms | 3.90 |
| Characters per second | 1036 | 265 | 3.90 |
| 8502 cycles per character | 951 | 3708 | 3.90 |

This CP/M is **3.9 times as fast** at console output.

### What was measured

- **The test:** SPEED.COM (`src/test/cpm/speed.z80`) clears the screen
  (^Z), then dumps memory 0000-02FF the way a monitor program does: 48
  lines, each with the address, 16 bytes in hex and the same 16 as text.
  That is 73 characters a line and two screens, so it scrolls. Every
  character goes through BDOS function 2, the way most programs print:
  3505 characters in all.
- **The clock:** CIA2's timers A and B, chained into a 32-bit counter
  of 8502 clock cycles. The program reaches them with Z80 `IN`/`OUT`,
  which work in any memory map, so the same .COM file runs unchanged
  on both systems. Time = cycles / 985 (the PAL clock is 985,248 Hz,
  so the ms figures are 0.02% high); characters/s = 3505 * 1000 / ms.
- **The systems:**
  - this CP/M 2.2, as of 2026-12-19: the monochrome VDC build (the
    default), booted from a 1581;
  - Commodore's CP/M 3, the 28 May 87 boot disk (zimmers.net,
    `pub/cpm/sys/c128/system/28may87-1.d64.gz`), booted from a 1541
    with SPEED.COM run by its PROFILE.SUB.
- **The machine:** VICE 3.10 x128, PAL C128, 80-column VDC screen for
  both, `-default` settings. The cycle count comes from the emulated
  CIA, so VICE's warp mode doesn't change it.
- **Repeatability:** CP/M 3 gave exactly the same count on every run.
  Ours varies by a few hundred cycles (3,332,460 to 3,332,843), as the
  keyboard interrupt falls at different points.

### Repeating it

```sh
make refs            # once
make speed X128=/path/to/x128
```

`make speed` boots `build/speed.d81` (this CP/M, SPEED in its
`$$$.SUB`) and saves the screen to `build/speed.png`. If Commodore's
boot disk is at `disks/28may87-1.d64` (git-ignored), it also copies the
disk, adds SPEED.COM and a PROFILE.SUB with `tools/cpm3d64.py`, boots
it in 80 columns, and saves `build/cpm3speed.png`. The result is the
last line on each screen, for example:

    SPEED: 3505 characters in 3332460 cycles = 3383 ms (PAL), 1036 characters/s

On an NTSC C128 the cycle counts still compare, but the ms and
characters/s lines are about 4% low (the NTSC clock is 1,022,727 Hz).

### Where the time goes (not yet measured)

951 cycles a character is still a lot: the Z80 gets about 2 of the 8502's
cycles, so some 1900 Z80 T-states for each character. Candidates:

- the BDOS's path for function 2 (it checks the console for ^S and
  counts columns for tabs);
- CONOUT's VDC register writes and waits;
- scrolling: 24 VDC block copies of a screen;
- the 60 Hz keyboard tick, which calls the 8502 to read CAPS LOCK.

Profiling these is the next step.
