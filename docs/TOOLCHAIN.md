# Toolchain

| Tool | For | Where from |
| --- | --- | --- |
| `asl`, `p2bin` (Macroassembler AS) | Z80 BIOS; the DRI 8080 CCP/BDOS | built by `tools/bootstrap.sh` into `tools/bin` |
| `ca65`, `ld65` (cc65) | 8502: boot sectors, BIOS8502 | Homebrew `cc65`, apt `cc65` |
| `x128`, `c1541` (VICE) | run images, inspect them | `brew install --cask vice`, apt `vice` |
| `python3` | `tools/mkd64.py`, tests | system |
| GNU make | building asl on macOS (`gmake`) | Homebrew `make` |

Why asl: the DRI sources in `refs/cpm22` are formatted for it (and
verified to rebuild the original binaries), and it also assembles Z80
(and 6502), so one assembler covers all Z80/8080 code. ca65 for the 8502
because it is the common C128 tool and its linker configs make fixed
layouts (a 256-byte boot sector at $0B00) easy.

## Setup on macOS

```sh
tools/bootstrap.sh          # brew install cc65 make; builds asl
brew install --cask vice    # if needed
export PATH="/Applications/vice-arm64-gtk3-<version>/bin:$PATH"   # x128, c1541
make refs
```

The VICE cask's folder name depends on the version and CPU; alternatively
pass the tools to make: `make run X128=/path/to/x128`.

asl needs its message files; the Makefile sets `AS_MSGPATH=tools/bin`.
To run asl by hand: `export AS_MSGPATH=$PWD/tools/bin`.

## Targets

| Target | Does |
| --- | --- |
| `make` | a list of what can be made (the comment at the top of the Makefile) |
| `make all` | `lint` + `system` + `smoke` + `vdctest` + `cpmimg` |
| `make lint` | assembles the BIOS, `src/bios/bios.z80` (all modules, stubs for what is missing): the resident part at BIOS_ORG, failing past FC00, and the cold-boot part at INIT_ORG, failing past CCP_ORG |
| `make system` | `build/cpm22.d81`: a CP/M 1581 disk with the loader boot sector, BIOS8502, and `CPM22.SYS` (cold-boot part, CCP, BDOS, resident BIOS) on the system tracks and all programs in CP/M's directory; and `build/cpmtest.d81`, the same with test files and a `$$$.SUB` (run by `make shots`, then checked by tests/check_cpmtest.py) |
| `make speed` | console speed: CKSPEED.COM at boot on this CP/M (monochrome and colour builds), and on Commodore's CP/M 3 if `disks/28may87-1.d64` is there (git-ignored; from zimmers.net); screens to `build/speed.png`, `build/attr/speed.png`, `build/cpm3speed.png` (docs/SPEED.md) |
| `make images` | build all the disks and programs in `images/` (committed): CP/M 2.2, ZSDOS, CP/M 3, the two C disks, the diagnostics disk, `cpm22.prg`, `cpm3.prg`, their readmes and the sources; images/README.md is written by hand |
| `make desktop` | `build/desktop/desktop.d81`: starts in TWDESK, for the mouse, on our CP/M 3 (docs/TWIN.md) |
| `make cpm3`, `make zpm3`, `make zsys` | CP/M 3, ZPM3, and ZSDOS + ZCPR: `build/cpm3/`, `build/zpm3/`, `build/zsys/` |
| `make build/bdsc.d81`, `make build/cpm3/bdsc.d81` | the C compiler's disks (docs/CLANG.md) |
| `make build/cpm22.prg`, `make build/cpm3.prg` | CP/M as one program (docs/DESIGN.md) |
| `make run-system` | boot `build/cpm22.d81` in x128 |
| `make smoke` | `build/smoke.d81`: boot sector (ca65) + Z80 test (asl) |
| `make run` | `x128 -80col -drive8type 1581 -8 build/smoke.d81` |
| `make config` | a menu of the build's options (below) |
| `make vdctest` | `build/vdctest.d81` (console driver test, config.mk's `VDCATTR`), `build/vdctest-attr.d81` (colour mode at boot), `build/kbdtest.d81` (keyboard) |
| `make build/term.png`, `make build/modetest.png` | CKTERM.COM / a few MODE commands at boot, a screenshot to look at (no check) |
| `make run-vdctest` | boot `build/vdctest.d81` in x128 |
| `make run-kbdtest` | boot `build/kbdtest.d81` in x128: echoes keys (by hand) |
| `make shots` | boot the test disks unattended, in the background (no focus), screens to `build/*.png` (`tools/vicetest.sh`; `VICE_OPTS` adds x128 options), each checked on the image afterwards: the CP/M test (also from `RUN"CPM"` and on the colour build), the utilities, B: on drive 9 with a drive change in `$$$.SUB`, a disk change mid-run (`tools/vicetest-swap.py`), M: on a 512K REU (`tests/check_reu.py` reads the REU image), smoke and both vdctests. With `roms/JiffyDOS_1581.bin` (git-ignored) the CP/M test also runs on a JiffyDOS 1581; with `disks/28may87-1.d64`, M: goes to Commodore's CP/M 3 and back |
| `make check-image` | `c1541 -attach build/smoke.d81 -dir` |
| `make cpm22` | `build/ccp.bin`, `build/bdos.bin` at config.mk's origins |
| `make test` | `python3 -m unittest` over `tests/`: also VI, the C menu, the calculator, the notepad and the character map, on a Z80 on the host (`tests/z80run.c`, `tests/accrun.c`) |
| `make refs` | `tools/fetch-refs.sh`: the reference repositories at pinned commits, and `refs/cpm22bin` (DRI's CP/M 2.2 distribution disk, `cpm22-b.zip`, checked by sha256) |
| `make clean` / `distclean` | remove what is in build/ and can be built again (films and used disks stay) / also refs/ and the built tools |

## Running in VICE

- x128 opens two windows: VIC-II (40 columns) and VDC (80 columns). The
  smoke test's Z80 line is on the VDC window; the 8502's messages on
  whichever screen BASIC uses (`-80col` presses the 40/80 key).
- x128's default drive 8 is a 1571 with true drive emulation; keep it on
  if the boot does not start (the boot reads raw blocks).
- Unattended runs: `tools/vicetest.sh IMAGE OUT.png [CYCLES]` runs x128
  with `-limitcycles` and `-exitscreenshot`, as a background app
  (`SDL_MAC_BACKGROUND_APP=1`), so it does not take the focus. The VDC
  cursor blinks, so a screenshot may catch it off. A watchdog kills
  any x128 still running after `VICE_TIMEOUT` seconds (default 180).
  On macOS `bin/x128` is a wrapper that starts the real x128 detached,
  so the watchdog finds it by its `-exitscreenshot` path.
- Looking inside a running x128: start it with `-remotemonitor
  -remotemonitoraddress ip4://127.0.0.1:6519`, then send monitor
  commands with `printf 'bank cpu\nm fd00 fd01\nr\nx\n' | nc -w 2
  127.0.0.1 6519`. The banks are `cpu`, `ram`, `ram00`, `ram01`, `io`,
  and others. The bank setting stays from one connection to the next,
  so name it every time.
- VICE's monitor can show and step the Z80 as well as the 8502 (see the
  monitor's `cpu` command in the VICE manual).

## Troubleshooting

- **asl: "cannot open message file"**: AS_MSGPATH is not set or
  `tools/bin/*.msg` is missing; rerun `tools/bootstrap.sh`.
- **asl build fails on macOS with `!=`**: use GNU make (`gmake`), as the
  bootstrap script does.
- **Image boots to READY with no "BOOTING"**: the boot sector's "CBM" is
  missing or drive 8 has no image; check `make check-image`.
- **"BOOTING..." then a hang**: the Z80 did not come back. For the smoke
  test's disk, check that $FFEE holds `C3 00 30` while the Z80 runs, and that `$FF00 = $3E` was set.

## Build options (make config)

`make config` (tools/config.py: Python's curses, nothing to install) shows
the options in a menu: up and down choose, left and right change, D takes the
default, S saves, Q quits.

| Option | Variables | Choices (the first is the default) |
|---|---|---|
| Screen at boot | `VDCATTR` | monochrome, colour |
| Size of a new M: | `REUNEW` | 1 MB, 512K, 2, 4 MB: the RAM disk made in a REU over 512K that has none (docs/STORAGE.md "The EBR") |
| Drive lights | `LIGHTS` | yes, no: M:'s too (docs/CONSOLE.md "Drive lights") |
| Light for drive M: | `LIGHTM` | yes, no (docs/CONSOLE.md "Drive lights") |
| Low-res graphics | `LOWRES` | yes, no (docs/CONSOLE.md "Low-res") |
| Mouse | `MOUSE` | yes, no: with copy and paste (docs/CONSOLE.md "Mouse") |
| Joystick | `JOYSTICK` | no, yes: a joystick in port 2 as cursor keys (docs/CONSOLE.md "The joystick") |
| Faster BDOS | `BDOSFAST` | yes, no: short cuts in DRI's BDOS (docs/SPEED.md "The BDOS's own time") |
| Smooth scrolling | `SMOOTH` | yes, no: whether MODE SMOOTH is there (docs/CONSOLE.md "Smooth scrolling") |
| Printer | `PRINTER` | yes, no (docs/DEVICES.md) |
| RS-232 | `RS232` | yes, no (docs/DEVICES.md) |
| BBC BASIC | `BBCBASIC` | yes, no: on the disks or not |
| C compiler | `BDSC` | yes, no: whether `make system` and `make cpm3` build its disks |
| SamaruX | `SAMARUX` | no, yes: the Unix-like shell on the 2.2 disks |
| 1581 reads | `FD81CODE`, `FD81PHYS` | our drive code, the ROM's burst, the ROM's with whole tracks (docs/SPEED.md) |
| 1581 serial clock | `FD81CLK` | 7, 5 or 4 us a bit; only for our drive code |
| VICE's x128 | `X128` | the emulator for `make run`, `make shots` |

- **The defaults are in config.mk.** Only what differs is written, to
  `local.mk`, which git ignores and the Makefile reads after config.mk.
  Lines of your own in local.mk stay. Without it everything is as in
  config.mk.
- **What depends on an option is built anew** when it changes
  (`build/options.txt` has those of the last build), also by the command
  line: `make system LIGHTM=0`.
- **Left out** (`LIGHTS=0`, `LOWRES=0`, `MOUSE=0`, `SMOOTH=0`, `PRINTER=0`, `RS232=0`): the programs are the
  same and still run; MODE says what the system was built without. Room it
  gives: docs/DESIGN.md "Room".
- **`make images` leaves local.mk out** (`STOCK=1`), so the disks in
  images/ always have the defaults.
- **Without the menu**: `tools/config.py --set LIGHTM=0 VDCATTR=1`,
  `--show`, `--defaults`.
- The memory map and `NHDPART` (no hard-disk driver yet) are not in the
  menu: change them in config.mk.
