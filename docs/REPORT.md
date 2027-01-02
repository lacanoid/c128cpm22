# REPORT.COM: what a real C128 says

Most of this system was only seen in VICE. REPORT.COM is for people with a real C128 (the user's idea, 2026-12-29): it looks at the
machine, writes what it finds to a file, and the file comes to us.

## For those who have a C128

1. Put [images/diag.d81](../images/diag.d81) on a 3.5" disk for a 1581, or mount it on a drive that knows .d81 images. Start the C128 with it.
2. Type `REPORT` and answer the questions with Y, N, or R and a remark. It takes a few minutes.
3. Send REPORT.TXT: [Issues](https://github.com/lacanoid/c128cpm22/issues/new?template=report.yml) on GitHub, "Report from a real C128".

The file is plain text. To get it off the disk: `build/cpmimg diag.d81 get REPORT.TXT` from an image; `CBM PUT REPORT.TXT [T D9]`
to an ordinary Commodore disk in drive 9; or `TYPE REPORT.TXT` and photos of the screen.

**If it hangs**, that is just what we want to know. The file ends with the check that hung; start it again without that check, by its number:
`REPORT 9`. The report before is kept as REPORT.OLD.

| Command | |
| --- | --- |
| `REPORT` | everything |
| `REPORT A` | alone: without the questions |
| `REPORT S` | on the screen only; for a disk that cannot be written |
| `REPORT 9 10` | without the checks 9 and 10 |

There is nothing about you in it: no names of files or disks, no network address. The WiC64 is only asked for its version. Nothing is sent by the program.

**What it changes**: it writes REPORT.TXT, REPORT.OLD and, for a moment, a 16K file REPORT.$$$ on the disk it is started from. Other disks are
only read. In the REU one byte in nine banks is changed and put back, as at each start of CP/M. The drives' DOS is started afresh (the command UI).

## The checks

| | |
| --- | --- |
| 1 System | CP/M 2.2 or 3, the console's version and mode, the drives |
| 2 Computer | PAL or NTSC by counting the VIC's lines; the MMU's version; sums of BASIC, the editor and the KERNAL, to tell versions (and JiffyDOS) apart; the VDC's version, memory and registers |
| 3 Both processors | the Z80 hands over to the 8502 and back, 1024 times |
| 4 Memory | what programs have, with three patterns |
| 5 Clock | how long its second takes by the processor's clock: a mains frequency that does not fit shows here |
| 6 Screen | 1840 characters written and read back, also after the VDC moved them; speeds |
| 7 REU | its size, 32K read twice, the speed |
| 8-11 Drives 8 to 11 | what they say they are, burst or not, the disk; 30K read twice (10K without burst), the speed |
| 12 A file | 16K written and read back |
| 13 Mouse | asks to move it to the edges |
| 14 WiC64 | its version |
| 15 Printer | one line |
| 16 What you see and hear | colours, blinking, a steady picture, the bell, the keyboard |
| 17 Your own words | |

## How it is made

- [report.hz](../src/test/cpm/report.hz), and [askdrive.s](../src/test/cpm/askdrive.s) for the 8502: BIOS8502's own commands give only the two digits of
  a drive's status, and the name is in its text (`73,CBM DOS V10 1581,00,00`). It runs at 3C00 in bank 0, in the disk cache (behind jiffy.s, SD2IEC.md), which is emptied before.
- Before each check the text so far is written, the file closed (CP/M 3: flushed) and opened again.
- Drives are read through BIOS8502's command 2, into FE00. CP/M 2.2's BIOS keeps its own sector there: so the file is on the disk before, and the BIOS is
  told to forget the sector after (`give_back`). Without that a part of the report was lost.
- A 1581 keeps what was written to a track until it goes to another one. UI throws that away: the report's own last part and the directory, seen in
  VICE. So it is sent to tracks 1 and 80 first; then BIOS8502 closes its channels (an empty DOS command), as its own code in the drive is gone too.
- Speeds are counted by CIA2's timers, with the clock of PAL or NTSC as check 2 found it. If that is left out, NTSC is assumed.
- tests/test_report.py runs it on cpm128, also cut off in the middle.

**What it found before it saw a real C128** (2026-12-29, in VICE): every PAL machine was taken for NTSC. The BIOS read the KERNAL's flag at 0A03 in bank 0
with the Z80, which has its own ROM there. The clock took 1.2 s for a second, and sounds were a little too low. The BIOS counts the VIC's lines now.

Seen in VICE to the end on CP/M 2.2 and 3, PAL and NTSC, with a 1581 (also JiffyDOS), a 1571 and a 1541; the WiC64, the printer and a real mouse not tried. VICE keeps the last
sector it wrote in its own file buffer: detach the disk before you look at the image.

VICE's NTSC C128 has 50 Hz mains unless told otherwise (`-power60`): then the clock's second is 1.2 s, rightly.

Not there: a small BASIC program for a C128 on which CP/M does not start at all (docs/PLAN.md).
