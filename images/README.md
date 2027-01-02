# Ready-made CP/M disks for the C128

Take one, no building needed. The disks are 1581 images (3.5", 800K): for a
real 1581, or VICE's x128 with a 1581 as drive 8. The `.prg` files are CP/M as
one program.

**Not sure? Take [cpm22.d81](cpm22.d81).**

| File | What it is |
| --- | --- |
| [cpm22.d81](cpm22.d81) | **CP/M 2.2**, the main disk: the fastest screen, and most programs (TWDESK, vi, BBC BASIC, assemblers, games) |
| [cpm3.d81](cpm3.d81) | **CP/M 3**: 60K for programs instead of 52K, a clock, disks changed without ^C; with the plotters and solitaire, without the assemblers |
| [desktop.d81](desktop.d81) | **the desktop**: starts in TWDESK in colour, for a mouse (a 1351 in port 1): GSXDRAW, GSXPLOT, a clock, games, pictures and BBC BASIC in folders, opened by a double click. On CP/M 3 |
| [zsdos.d81](zsdos.d81) | as cpm22.d81, but with ZSDOS 1.1 and ZCPR 1.0 in place of Digital Research's BDOS and CCP, and with ZSDOS's tools; without TWMINES and 640 x 400 in GSXDRAW |
| [bdsc.d81](bdsc.d81) | **the C compiler** BDS C with a menu, vi and examples, on CP/M 2.2. It starts CP/M itself: type `C` |
| [bdsc-cpm3.d81](bdsc-cpm3.d81) | the same on CP/M 3 |
| [diag.d81](diag.d81) | **diagnostics**: test programs for the disks, screen, keyboard, mouse and sound. **Have a real C128?** `REPORT` checks it and writes REPORT.TXT for us: [how to send it](../docs/REPORT.md). It starts CP/M 2.2 |
| [cpm22.prg](cpm22.prg) | CP/M 2.2 as **one program**: `LOAD` and `RUN` it from any disk |
| [cpm3.prg](cpm3.prg) | CP/M 3 as one program |
| [sdcpm.prg](sdcpm.prg) | for an **SD2IEC**: put it on the card beside the disk images, `RUN"SDCPM",U9`, choose one. New, not yet tried on a real one: [what to try](../docs/SD2IEC.md) |

The programs bring the system only. They need a CP/M disk in drive 8, or
nothing but an REU: run `REU INSTALL` once from cpm22.d81 (cpm3.d81 for
CP/M 3). From then on the RAM disk is A: and drive 8 is M:.

More to read, and sources:

| File | What it is |
| --- | --- |
| [readme.txt](readme.txt) | what is on cpm22.d81 and zsdos.d81, how to use it, whose programs they are; README.TXT on the disk |
| [readme-cpm3.txt](readme-cpm3.txt) | the same for cpm3.d81 |
| [free-src.zip](free-src.zip) | the sources of TE, KCALC, CAL, CWORDLE, BBC BASIC and CPMTRIS (CWORDLE, a word game, and KCALC, a calculator, are only here, `cwordle.com` and `kcalc.com`, to leave room on the disks) |
| [fonts-src.zip](fonts-src.zip) | the fonts the language sets were made from |

## Starting

- **A C128**: the disk in drive 8, the monitor on the 80-column output, then
  switch on or reset. From BASIC: `RUN"CPM"`.
  Another drive: `BOOT U9`, or `RUN"CPM",U9`; that drive is A: then
  (`cpm22.prg` and `cpm3.prg`: only if there is no drive 8).
- **VICE**, with a RAM disk:

  ```sh
  x128 -80col -drive8type 1581 -8 cpm22.d81 -reu -reusize 2048
  ```

  Without a disk: `x128 -80col -reu -reusize 2048 -autostartprgmode 1
  -autostart cpm3.prg`. (Not with a disk in the drive: then start it with `RUN`.)

Then `HELP` lists the topics, `MODE CO80` turns colour on and `TWDESK` starts
the desktop. CP/M writes to its disk: keep a copy.

`make images` makes all of these again. The programs' licences: readme.txt.
