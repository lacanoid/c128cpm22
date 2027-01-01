# CP/M for the Commodore 128

A new CP/M for the C128's Z80: **CP/M 2.2** and **CP/M 3** on a BIOS
written from scratch, with a fast 80-column screen, a desktop, colour
graphics, compilers and a RAM disk. It boots from a 1581 diskette,
or starts from BASIC as one program.

| | |
| :---: | :---: |
| <a href="docs/pictures/twdesk.png"><img src="docs/pictures/twdesk.png" width="400" alt="TWDESK with two windows and the calculator"></a> | <a href="docs/pictures/lowres.png"><img src="docs/pictures/lowres.png" width="400" alt="Low-res graphics: Strength, a tarot card with a lady and a lion"></a> |
| **TWDESK**, a desktop with icons, windows and a mouse | **Low-res graphics**, 160 x 100 in 16 colours |
| <a href="docs/pictures/gsxdraw.png"><img src="docs/pictures/gsxdraw.png" width="400" alt="A harbour at night with a lighthouse and a ship"></a> | <a href="docs/pictures/gsxdialog.png"><img src="docs/pictures/gsxdialog.png" width="400" alt="A dialog with a list of pictures, drives and user areas"></a> |
| **GSXDRAW**, a drawing program, 640 x 200 | ... with file dialogs |
| <a href="docs/pictures/gsxtall.png"><img src="docs/pictures/gsxtall.png" width="400" alt="A city by the sea in white dots on black"></a> | <a href="docs/pictures/twmines.png"><img src="docs/pictures/twmines.png" width="400" alt="A field of mines in a window, partly uncovered"></a> |
| ... and 640 x 400, colours as halftones | **TWMINES**, find the mines |
| <a href="docs/pictures/gsxplot.png"><img src="docs/pictures/gsxplot.png" width="400" alt="A surface like a drop falling into water, as a net of lines"></a> | <a href="docs/pictures/twsol.png"><img src="docs/pictures/twsol.png" width="400" alt="Solitaire: seven columns of cards on green"></a> |
| **GSXPLOT** plots functions, surfaces and data | **TWSOL**, solitaire |
| <a href="docs/pictures/twin.png"><img src="docs/pictures/twin.png" width="400" alt="Overlapping windows in colour"></a> | <a href="docs/pictures/mandel.png"><img src="docs/pictures/mandel.png" width="400" alt="The Mandelbrot set"></a> |
| **TWIN**, windows and menus in text mode | **MANDEL.C**, compiled and run on the C128 |
| <a href="docs/pictures/cmenu.png"><img src="docs/pictures/cmenu.png" width="400" alt="The C menu"></a> | <a href="docs/pictures/vi.png"><img src="docs/pictures/vi.png" width="400" alt="vi with a C program"></a> |
| **C**: edit, compile and run from one menu | **vi**, the Unix editor |
| <a href="docs/pictures/notepad.png"><img src="docs/pictures/notepad.png" width="400" alt="The notepad on the desktop"></a> | <a href="docs/pictures/charmap.png"><img src="docs/pictures/charmap.png" width="400" alt="The character map"></a> |
| **Notepad**, a desk accessory that keeps its pages | **Characters**, every font on the screen |
| <a href="docs/pictures/copy.png"><img src="docs/pictures/copy.png" width="400" alt="A marked line of text with the mouse pointer"></a> | <a href="docs/pictures/kdrive.png"><img src="docs/pictures/kdrive.png" width="400" alt="A Commodore disk's files in a TWDESK window"></a> |
| **Copy and paste** with the mouse, in any program | **Commodore disks** as drive K: on CP/M 3 |
| <a href="docs/pictures/clock.png"><img src="docs/pictures/clock.png" width="400" alt="A castle over a lake in spring, with the time and date"></a> | <a href="docs/pictures/clocknight.png"><img src="docs/pictures/clocknight.png" width="400" alt="The same place on an autumn night, lights in the windows"></a> |
| **TWCLOCK**, through the seasons ... | ... and through the night, with the real moon |

**BBSs of today**, called with NET and a WiC64:

| | |
| :---: | :---: |
| <a href="docs/pictures/bbs.png"><img src="docs/pictures/bbs.png" width="400" alt="A pirate made of coloured characters"></a> | <a href="docs/pictures/rcbox.png"><img src="docs/pictures/rcbox.png" width="400" alt="RC-BOX, a BBS on a CP/M computer"></a> |
| Black Flag | RC-BOX, which runs on CP/M 2.2 itself |
| <a href="docs/pictures/pharcyde.png"><img src="docs/pictures/pharcyde.png" width="400" alt="The Pharcyde's title picture"></a> | <a href="docs/pictures/archaic.png"><img src="docs/pictures/archaic.png" width="400" alt="Archaic Binary's title"></a> |
| The Pharcyde | Archaic Binary |
| <a href="docs/pictures/beers.png"><img src="docs/pictures/beers.png" width="400" alt="20 For Beers' title"></a> | <a href="docs/pictures/level29.png"><img src="docs/pictures/level29.png" width="400" alt="Level 29's title, drawn with lines"></a> |
| 20 For Beers | Level 29 |

## What you get

**The system**
- **Five times as fast on the screen** as Commodore's CP/M 3: 1350
  characters a second against 263 ([measurements](docs/SPEED.md)).
- **Two systems on one BIOS**: CP/M 2.2 with Digital Research's own CCP and
  BDOS, and CP/M 3 with 60K for programs. ZSDOS + ZCPR, and ZPM3, too.
- **No lost keys**: an interrupt-driven keyboard with type-ahead.
- **A quick 1581**: burst mode, our own code in the drive, and a sector
  cache in bank 0. 1571 disks and CP/M 3's own disks work as well.
- **A RAM disk of up to 4 MB** in an REU, in Commodore's CP/M 3 format up
  to 512K, and still there after a reset.
- **Commodore disks** from a 1541, 1571 or 1581: `CBM` copies their files to
  and from CP/M, and on CP/M 3 the disk is drive `K:`, read and written by
  every program ([how](docs/CBMDISK.md)).
- **CP/M as one program**: `cpm22.prg` and `cpm3.prg` start with `RUN`, and
  from the RAM disk they need no diskette at all.

**The screen**
- **Copy and paste in any program**: mark text with the mouse, and the right
  button types it, also into a BBS. A double click takes a word.
- Colour or monochrome, 80 or 40 columns, switched at any time.
- ADM-3A, ADM-31 and Kaypro codes, line drawing, MouseText, four fonts,
  smooth scrolling.
- **Function keys**: any key can type a text, in every program.
- Low-res graphics a program draws by printing, and **GSX**, Digital Research's graphics
  system: 640 x 200 in 16 colours, for DR Graph and our GSXDRAW ([how](docs/GRAPHICS.md)).
- **Pictures of the screen**: C= P in any program, then `SCREEN` saves, shows or prints them
  ([how](docs/SCREENS.md)).
- Drive lights at the bottom of the screen, sounds and key clicks, a 1351
  mouse.
- Language sets: Latin-1, -2 and -9, CP437, Greek, Cyrillic, Arabic, APL.

**The programs**
- **TWDESK**: files as icons, folders, a trash can, and desk accessories: calculator,
  calendar, notepad, character map, key caps, sound board, control panel, puzzle, mines.
  Copy and paste between them and the prompt.
- **BDS C** with a menu around `vi`, and example programs.
- **BBC BASIC** with samples, from a drawing program to games.
- Assemblers and debuggers (ASM, MAC, RMAC, LINK, DDT, ZSID), an
  editor with menus, a calculator, games.
- **CBM** copies files to and from ordinary Commodore disks; on CP/M 3 such a
  disk can be a drive of its own, `K:`, to read and write ([how](docs/CBMDISK.md)).
- A **printer** on the serial bus and **RS-232** on the user port
  ([how](docs/DEVICES.md)).
- **NET**, with a WiC64: files from the web, telnet, and BBSs in
  colour from a list you can change
  ([how](docs/NETWORK.md)).
- **TWCLOCK**: a landscape through the seasons with the time (also from the
  Internet), a calendar and the real moon.
- **TWWW**, a web browser for today's pages, as text in colour, with a WiC64 and a proxy
  on another computer ([how](docs/WWW.md)).
- **TWMINES** and **TWSOL**: find the mines, and solitaire, in a window, with the mouse or keys.
- **GSXPLOT** plots functions, surfaces and data in colour, with menus; it knows gnuplot's commands ([how](docs/GPLOT.md)).
- **GSXDRAW** draws with the mouse: lines, circles, polygons, text, to move, copy and colour. It saves GEM's `.GEM` pictures, opens and saves Windows' `.WMF`, saves `.SVG` for web browsers, and has the desk accessories.
- **DUP** copies, formats, checks and compares whole disks, with one drive, too.
- **TERM** runs programs made for an Amstrad's, MSX's, Heath's, VT52's or VT100's screen, and Tektronix 4010 drawings.
- **OPEN** starts the right program for a file, **COMPILE** makes a program from its source,
  **SET** and **SHOW** have one word for each setting ([how](docs/CONFIG.md)).
- **SETUP** changes the settings for each start; **HELP** explains it all.

**The build**
- One `make images` turns out every disk; `make config` is a menu of
  options.
- Tests that run by themselves, in VICE and on the host.

New in each version: [CHANGELOG.md](CHANGELOG.md).

## Try it

Take a disk from [images/](images/) (its [readme](images/README.md) says
what each one is), or from the
[releases](https://github.com/lacanoid/c128cpm22/releases). In VICE:

```sh
x128 -80col -drive8type 1581 -8 images/cpm22.d81 -reu -reusize 2048
```

On a real C128: the disk in a 1581 as drive 8, the monitor on the
80-column output, then reset. At `A>` type `HELP`, `MODE CO80` for colour,
or `TWDESK`.

Most of the testing is done in VICE, so reports from real machines are
welcome. Not there yet: hard disks.

## Documentation

Using it:

1. [CONSOLE.md](docs/CONSOLE.md): the screen's codes, colours, fonts,
   low-res graphics, sounds, mouse, copy and paste
2. [CONFIG.md](docs/CONFIG.md): the settings for each start, and SETUP
3. [CLANG.md](docs/CLANG.md): C on the C128
4. [STORAGE.md](docs/STORAGE.md): disk formats, the RAM disk and its
   partitions
5. [CBMDISK.md](docs/CBMDISK.md): files on ordinary Commodore disks, `K:`
6. [DEVICES.md](docs/DEVICES.md): the printer and the serial port
7. [NETWORK.md](docs/NETWORK.md): files from the web and BBSs with a WiC64
8. [WWW.md](docs/WWW.md): TWWW, the web browser
9. [TWIN.md](docs/TWIN.md): windows in text mode, TWDESK, desk accessories
10. [SCREENS.md](docs/SCREENS.md): pictures of the screen, .SCR files, printing, the clock
11. [GRAPHICS.md](docs/GRAPHICS.md): GSX, GSXDRAW, DR Graph
12. [GPLOT.md](docs/GPLOT.md): a small plotter after gnuplot, on a Tektronix terminal or with menus
13. [SPEED.md](docs/SPEED.md): how fast it is, next to the other systems
14. [ZSDOS.md](docs/ZSDOS.md): ZSDOS for people who know CP/M
15. [APL.md](docs/APL.md): the APL character set

Building and changing it:

16. [TOOLCHAIN.md](docs/TOOLCHAIN.md): the tools, and how to install them
17. [DESIGN.md](docs/DESIGN.md): memory map, start, BIOS, how the two
    processors share the work
18. [CPM3BIOS.md](docs/CPM3BIOS.md): our CP/M 3, and ZPM3
19. [ZSYSTEM.md](docs/ZSYSTEM.md): the ZSDOS and ZCPR build
20. [LANGUAGE.md](docs/LANGUAGE.md): HZ/M, the language our newer programs are written in
21. [VDCMODES.md](docs/VDCMODES.md): the 80-column chip's graphics modes, for other projects too
22. [REPORT.md](docs/REPORT.md): have a real C128? What REPORT.COM tells us, and how to send it
23. [UNIX.md](docs/UNIX.md): the disks in a terminal on a Mac or Linux, and by scripts, without VICE
24. [WIDE.md](docs/WIDE.md): 132 columns, a design to be tried on a real C128

Background:

25. [CPM3.md](docs/CPM3.md): how Commodore's CP/M 3 works
26. [REFERENCES.md](docs/REFERENCES.md): sources and manuals
27. [GEM.md](docs/GEM.md): what TWDESK could learn from GEM's desktop
28. [PLAN.md](docs/PLAN.md): what may come next, and the first plan
29. [FTL.md](docs/FTL.md): file translators, small programs that read other programs' files

The scripts of the films about it, with what is said and what is typed, are in
[films/](films/).

## Build it

On a Mac:

```sh
tools/bootstrap.sh         # cc65 and GNU make with Homebrew, asl into tools/bin
brew install --cask vice   # if you don't have VICE; put x128 and c1541 on PATH
make refs                  # CP/M's sources and the free programs, into refs/
make config                # optional: choose the options in a menu
make system                # CP/M 2.2: build/cpm22.d81
make run-system            # start it in x128
make run-unix              # or here in the terminal, without VICE
make cpm3                  # CP/M 3: build/cpm3/cpm3.d81
make test                  # the tests that need no emulator
make                       # what else there is to make
```

Linux works the same way (`apt install cc65 vice python3
build-essential`). More in [docs/TOOLCHAIN.md](docs/TOOLCHAIN.md).

## What is where

| Path | What |
| --- | --- |
| `images/` | the built disks and programs |
| `src/bios/` | the BIOS, in Z80 code: `bios.z80` (2.2), `bios3.z80` (CP/M 3) and their shared drivers (screen, keyboard, drives, REU, sound, mouse, low-res) |
| `src/boot/` | the 8502's half: the loader, `bios8502.s`, the drive code, CP/M as one program |
| `src/test/cpm/` | our CP/M programs (TWDESK, VI, MODE, SETUP, CBM ...) and the test programs; `.z80` is assembler, `.hz` HZ/M |
| `src/gsx/` | GSX: the core, the loader and the screen driver |
| `src/basic/`, `src/c/` | samples for BBC BASIC and C |
| `src/help/` | the text of HELP and the disks' readmes |
| `tools/` | makes disk images, fonts and sounds, fetches the sources, runs VICE unattended; `cpmimg.c` copies files to and from disk images |
| `unix/` | cpm128, which runs the disks in a terminal |
| `tests/` | the tests |
| `config.mk` | the memory map and the options' defaults; your own go to `local.mk` |
| `refs/` | sources fetched by `make refs` (not in the repository) |
| `CLAUDE.md` | working notes for continuing the project with Claude |

## Licences

The code in this repository is under the MIT licence: [LICENSE](LICENSE).

CP/M 2.2, CP/M 3 and Digital Research's programs are used under the
permission DRDOS, Inc. gave in 2022 to use, distribute and modify CP/M and
its derivatives (http://www.cpm.z80.de/license.html). Commodore's CP/M 3
BIOS sources are a reference only; none of its files are on the disks.
The other programs on the disks keep their own licences: see
[images/readme.txt](images/readme.txt), with their sources beside the disks.
