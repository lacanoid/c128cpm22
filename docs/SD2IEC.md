# The SD2IEC, and a CMD HD: a faster driver (design)

The user, 2027-01-02: CP/M on a stock C128 whose only drive is an SD2IEC, "with reasonable speed": no RAM expansion, no
JiffyDOS ROM in the C128. "It should be loaded only if there is a need", "if burst mode works, we should use that", and a C128 program on the card
that starts CP/M from a disk image one chooses. The SD2IEC is device 9 and stays there.

**State (2027-01-02): built, and tried in VICE** against 1581s with a JiffyDOS ROM, on CP/M 2.2 and 3. **Nothing here has met a real SD2IEC.**

## To try it on a real one

1. On the card: `sdcpm.prg` and any of the disk images (`cpm22.d81` first), from images/.
2. The C128 on its 80-column screen, the SD2IEC as device 9: `RUN"SDCPM",U9`.
3. A letter starts an image. CP/M's drive A: is then device 9.
4. What we would like to know: does the list come; does CP/M start, and how long does it take; `DIR`, `XDIR`, `HELP`; does writing work (on a copy of the image): `PIP X.TXT=README.TXT[V]`.

## What was measured

`make jiffytest` (src/test/jiffytest.s; needs roms/JiffyDOS_1581.bin): 20 sectors of a track, one at a time by `U1`, in VICE.

| | 20 sectors | |
| --- | --- | --- |
| the KERNAL, a 1541 (the slow serial bus: what an SD2IEC gets now) | 16.1 s | 0.3 KB/s |
| the KERNAL, a 1581 (fast serial, no burst) | 3.7 s | 1.3 KB/s |
| **jiffy.s, a 1581 with JiffyDOS** | **1.7 - 1.8 s** | **2.9 KB/s** |
| for comparison: our burst reads, a whole file (SPEED.md) | | 5-7 KB/s |

- No wrong byte in 20 sectors compared and one written and read back, PAL and NTSC.
- The 1541's time has its own disk's turning in it, but most of it is the bus.
- A byte takes about 0.13 ms of a sector's 85; the rest is the command, and the 1581's disk. An SD2IEC has no disk that turns, so it should
  be faster than this: 3 to 5 KB/s is a guess until it is tried.
- A 1581 without JiffyDOS is recognised as such, and a 1541 too.

## Which way a drive is spoken to

Asked once for each drive, at its full login (`c_inq` in BIOS8502), the best one first:

1. **Burst**, as now: `U0` INQUIRE, and the KERNAL has found the drive fast. 1571, 1581, and a CMD HD by its manual.
2. **JiffyDOS**: LISTEN with a wait before the last bit; a drive that knows it pulls DATA for a moment. SD2IEC; JiffyDOS drives are caught by 1.
3. **The KERNAL**, as now.

A build option, `JIFFY` (config.mk, `make config`), leaves 2 out.

Two things were wrong for such drives until then, whichever way the bytes go:

- **No sector cache without burst.** Now what is read by 2 and 3 goes into it as well, one sector at a time: nothing is read ahead, as there is nothing to gain.
- **Each warm boot was a full login**, as the check for the same disk (`tverify`) read its key sector by burst only. It uses the drive's own way now.

## The protocol

Two bits at a time on CLK and DATA, in step by the clocks alone. Written from Open ROMs' description and the SD2IEC's own source
(REFERENCES.md), not from JiffyDOS's code. Times in microseconds:

| | 1st pair | 2nd | 3rd | 4th | the end |
| --- | --- | --- | --- | --- | --- |
| the drive sends, after we let DATA go: bits (CLK, DATA) | 10: 0, 1 | 20: 2, 3 | 31: 4, 5 | 41: 6, 7 | 52: CLK up = the last byte |
| we look at | 15 | 25 | 36 | 46 | 56 |
| the drive looks, after we let CLK go | 17: 4, 5 | 30: 6, 7 | 41: 3, 1 | 54: 2, 0 | 67: CLK up = the last byte |
| we have set it at | 12 | 25 | 37 | 49 | 61 |

- **Wait before the start**: between CLK up (the drive is ready) and DATA up (go) a 1581 needs about 25 us; 15 gave wrong bytes. We wait 35. The SD2IEC
  does not mind.
- **1 MHz**, interrupts off, no NMI from the user port. At 2 MHz each access to the port waits for the 1 MHz bus: not exact.
- **The VIC blank**, or it stops the 8502 for its rows. It is, unless `MODE VIC` is on: then it has to go dark for the transfer, from the
  next frame on, once a disk command and not once a sector.
- Every wait for the drive has an end, 8 s: a drive that is gone gives "Bad Sector", not a dead computer (tried in VICE).

## Where the code goes

Built so (src/boot/bios8502.s, 2027-01-02). jiffy.s and its sector commands are 765 bytes, three pages.

- **In the file `BIOS8502`, kept only if it is needed.** The file is four blocks longer. They arrive at 3400 in bank 0 and run at 3000 (CP/M 3: 3800): the first
  four places of the sector cache. The fourth, the search, is free again right after the first login.
- **The search** (`jprobe`): devices 8-30 are each asked once, about 6 ms. A drive that knows JiffyDOS and answers on the C128's fast bus is left to burst. If nobody is left, all four
  places are the cache's: 159 sectors, as ever. With such a drive it is 156 (CP/M 3: 76 of 79).
- The places are marked as taken anew at every disk command, as DUP and REPORT empty the cache's table themselves. They must not write to the places: REPORT's own code is at 3C00 now.
- The top of the cache is no place for it: the GSX driver borrows that (DESIGN.md "Borrowing from the disk cache"), and GSXDRAW has to read files too.
- On CP/M 3 the GSX driver leaves one place for each position on the track. Positions 0-2 are then read without the cache (`cvict`, C = 1).
- After the search there is a pause of 2.5 ms: without it a burst drive missed the KERNAL's next fast byte, and was taken for a slow one. The same pause is made after each transfer, as a
  precaution only: in VICE a burst drive 8 beside a JiffyDOS drive 9 went on without it too.
- A drive switched on later is slow until the next start. REBOOT is enough.

## The card's own starter: SDCPM

`sdcpm.prg` (src/boot/sdcpm.s), 2K, beside the images on the card. `RUN"SDCPM",U9`, or whatever the device is.

1. It asks the drive it came from whether it knows JiffyDOS. If not, all works, but slowly, and it says so.
2. It lists the `.D81` images and the folders: letters A-P choose, SPACE shows more (120 at most), U goes up a folder, Q ends. RETURN starts what is mounted already.
3. `CD:NAME` mounts the image. What the drive has against it is shown.
4. Then it lets the C128 start the disk as it always does (the KERNAL's BOOT_CALL): **the disk's own boot sector** loads the system. Only the KERNAL's LOAD is replaced meanwhile (the vector
   at 0330), by one that uses jiffy.s. So nothing in an image has to be made for it, and older releases start too.
5. The boot sector tells the BIOS the drive, so A: is device 9; B: is the other one of 8 and 9.

- One image at a time: that is the SD2IEC's own limit. Its button for the next disk works as a disk change does, as the key sector differs.
- Without it everything still works: `RUN"CPM",U9` with an image mounted, only its loading is slow.
- In a release older than this driver CP/M itself is slow afterwards: its BIOS8502 does not know jiffy.s.

Later, and only if this works well: a `.DNP` image as a hard disk (STORAGE.md), which needs room for a third drive.

## Other firmware

The user's is 1.0.0atentdead0, the original line. The fork for drives with more memory (github.com/iszell/sd2iec) knows the C128's fast serial bus, but of the burst
commands only the one that loads a file, and has it off until `U0>B2`. Way 1 then fails as it should, and way 2 is taken. It is faster than way 3 even there.

## A CMD HD

Its manual says it takes all serial modes and burst commands, so way 1 should be enough, and no JiffyDOS.

- **An emulated 1581 partition** has the same blocks as a .D81. Copied there, our disk should start and work as it is.
- **Our own code must not go into it.** BIOS8502 writes its fast reader (drv1581.s) into a 1581's memory. An HD is another computer: ask who it is first
  (`UI`), and read by the ROM's burst there. The same question keeps it from anything else that only says it is a 1581.
- **A native partition** as a large drive is the next step, with the SD2IEC's .DNP: the same layout, the same third drive.

VICE has one (since 3.5), and the user's VICE names the ROM it needs. To try it here:

1. The boot ROM, `CMD HD BOOTROM v280.bin`, in roms/ (not in git). It is in the user's Documents, which this project's tools may not read.
2. An empty .dhd file, as VICE wants it, and CMD's utilities disk to put the HD's own DOS on it and make partitions.
3. Our cpm22.d81 into a 1581 partition, block by block; then a start from it, and cpmtest.d81.

## In which order

| | Step | How it is tested |
| --- | --- | --- |
| 1 | The cache and the quick warm boot for drives without burst: **done** | VICE, `make NOBURST=255`; cpmtest.d81 on both systems |
| 2 | Who is it: `UI` before drive code goes into a drive | VICE: 1571, 1581; then the HD |
| 3 | jiffy.s with ends for its waits, in BIOS8502; `NOBURST`, which leaves burst out (a bit for each device): **done** | VICE, 1581 with JiffyDOS: cpmtest.d81, GSXDRAW, 2.2 and 3; a drive switched off half way |
| 4 | SDCPM.PRG: **done** | VICE: all but the card's folders and `CD`, which only the real one has |
| 5 | The CMD HD | VICE, when its ROM is in roms/ |
| 6 | "To try it on a real one", above | the user's SD2IEC |

What VICE cannot tell: the real lines are slower to rise than VICE's, and the SD2IEC is not a 1581. If bytes are wrong there, the times above are the
first to try, so step 3 keeps them in one place, and REPORT.COM gets a page that reads a sector a hundred times and counts.
