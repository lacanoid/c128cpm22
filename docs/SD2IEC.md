# The SD2IEC, and a CMD HD: a faster driver (design)

The user, 2027-01-02: CP/M on a stock C128 whose only drive is an SD2IEC, "with reasonable speed": no RAM expansion, no
JiffyDOS ROM in the C128. "It should be loaded only if there is a need", "if burst mode works, we should use that", and a C128 program on the card
that starts CP/M from a disk image one chooses. The SD2IEC is device 9 and stays there.

**State: a design, and its most doubtful part tried.** The transfer itself (src/boot/jiffy.s) works in VICE against a 1581 with
a JiffyDOS ROM. It is not in the BIOS yet. Nothing here has met a real SD2IEC.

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

Two things are wrong for such drives today, whichever way the bytes go:

- **No sector cache without burst**: `c_read` goes straight to `U1`. Reads by 2 and 3 should go into the cache as well. This alone helps every
  program that reads something twice, and the directory most.
- **Each warm boot is a full login**, as the check for the same disk (`tverify`) reads its key sector by burst only. It has to use the drive's own way.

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
- Every wait for the drive needs an end (the trial's have none): a card pulled out must give "Bad Sector", not a dead computer.

## Where the code goes

jiffy.s is 440 bytes; with `U1`, `U2`, `B-P`, the status, the ends of the waits and the cache about 700: three pages. BIOS8502 has 263 bytes left
(CP/M 3: 236).

- **In the file `BIOS8502`, kept only if it is needed.** The file gets three blocks longer. They arrive at 3400 in bank 0, and run at 3000-32FF: the first three
  places of the sector cache (CP/M 3: 3800-3AFF).
- At the start these three places count as taken. When the first logins have found a drive for it, it stays so: 156 sectors
  of cache instead of 159 (CP/M 3: 76 of 79). If not, the cache gets them.
- So with a 1571 or 1581 nothing is lost but three blocks on the system tracks (29 are free, on track 40) and half a second at the start.
- The top of the cache is no place for it: the GSX driver borrows that (DESIGN.md "Borrowing from the disk cache"), and GSXDRAW has to read files too.
- On CP/M 3 the GSX driver leaves one place for each position on the track. Positions 0-2 are then read without the cache.
- A drive switched on later is slow until the next start. REBOOT is enough.

Why not a file read only when it is wanted: it would come over the slow bus, from a disk that may not have it, and `cpm22.prg` has no disk.

## The card's own starter: `CPM` on the SD2IEC

A C128 program of about 2K, `SDCPM.PRG`, with the disk images beside it on the card. `RUN"SDCPM",U9`.

1. It takes the drive it came from, and asks it who it is (`UI`; the answer has "SD2IEC" in it, as its README asks programs to do).
2. It lists the images in the card's directory, .D81 first, with their sizes; the cursor keys or a letter choose, RETURN starts. `/` goes into a folder.
3. `CD:NAME.D81` mounts it.
4. It loads BIOS8502 and then CPM22.SYS or CPM3.SYS from the image, whichever is there, **by jiffy.s**: 25K in about 8 s instead of about 80.
5. Then as `CPM` does (startcpm.inc): the drive goes to FFF4, so **A: is device 9**. B: is drive 8, if there is one.

- All our disks work so: 2.2, ZSDOS, CP/M 3, the desktop. None has to be changed, and no image needs to be unpacked on the card.
- One image at a time: that is the SD2IEC's own limit. Its button for the next disk works as a disk change does, as the key sector differs.
- Without the starter everything still works: `RUN"CPM",U9` with an image mounted, only its loading is slow.
- It uses the screen the C128 was started with. CP/M needs the 80-column one.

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
| 1 | The cache and the quick warm boot for drives without burst | VICE, `slow` = FFh; cpmtest.d81 on both systems |
| 2 | Who is it: `UI` before drive code goes into a drive | VICE: 1571, 1581; then the HD |
| 3 | jiffy.s with ends for its waits, in BIOS8502; a switch that leaves burst out | VICE, 1581 with JiffyDOS: cpmtest.d81, GSXDRAW, 2.2 and 3; a drive switched off half way |
| 4 | SDCPM.PRG | VICE: all but the card's folders and `CD`, which only the real one has |
| 5 | The CMD HD | VICE, when its ROM is in roms/ |
| 6 | A page of "please try": what to copy on the card, what to type, what to look at | the user's SD2IEC |

What VICE cannot tell: the real lines are slower to rise than VICE's, and the SD2IEC is not a 1581. If bytes are wrong there, the times above are the
first to try, so step 3 keeps them in one place, and REPORT.COM gets a page that reads a sector a hundred times and counts.
