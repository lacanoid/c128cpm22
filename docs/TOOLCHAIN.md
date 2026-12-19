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
| `make` | `lint` + `system` + `smoke` + `vdctest` |
| `make lint` | assembles the BIOS, `src/bios/bios.z80` (all modules, stubs for what is missing): the resident part at BIOS_ORG, failing past FC00, and the cold-boot part at INIT_ORG, failing past CCP_ORG |
| `make system` | `build/cpm22.d81`: a CP/M 1581 disk with the loader boot sector, BIOS8502, and `CPM22.SYS` (cold-boot part, CCP, BDOS, resident BIOS) on the system tracks, HELLO.COM and WRTEST.COM in CP/M's directory; and `build/cpmtest.d81`, the same with test files and a `$$$.SUB` (run by `make shots`, then checked by tests/check_cpmtest.py) |
| `make speed` | console speed: SPEED.COM at boot on this CP/M, and on Commodore's CP/M 3 if `disks/28may87-1.d64` is there (git-ignored; from zimmers.net); screens to `build/speed.png`, `build/cpm3speed.png` |
| `make run-system` | boot `build/cpm22.d81` in x128 |
| `make smoke` | `build/smoke.d81`: boot sector (ca65) + Z80 test (asl) |
| `make run` | `x128 -80col -drive8type 1581 -8 build/smoke.d81` |
| `make vdctest` | `build/vdctest.d81` (console driver test, config.mk's `VDCATTR`), `build/vdctest-attr.d81` (attributes on), `build/kbdtest.d81` (keyboard) |
| `make run-vdctest` | boot `build/vdctest.d81` in x128 |
| `make run-kbdtest` | boot `build/kbdtest.d81` in x128: echoes keys (by hand) |
| `make shots` | boot the system disk, the CP/M test disk (checked by tests/check_cpmtest.py), smoke and both vdctest images unattended, in the background (no focus), screens to `build/*.png` (`tools/vicetest.sh`; `VICE_OPTS` adds x128 options). With `roms/JiffyDOS_1581.bin` (git-ignored) the CP/M test also runs on a JiffyDOS 1581 |
| `make check-image` | `c1541 -attach build/smoke.d81 -dir` |
| `make cpm22` | `build/ccp.bin`, `build/bdos.bin` at config.mk's origins |
| `make test` | `python3 -m unittest` over `tests/` |
| `make refs` | `tools/fetch-refs.sh`: the reference repositories at pinned commits, and `refs/cpm22bin` (DRI's CP/M 2.2 distribution disk, `cpm22-b.zip`, checked by sha256) |
| `make clean` / `distclean` | remove build/ / also refs/ and the built tools |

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
- **"BOOTING..." then a hang**: the Z80 did not come back. Check that
  $FFEE holds `C3 00 30` while the Z80 runs, and that `$FF00 = $3E` was set.
