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
| `make` | `lint` + `smoke` + `vdctest` |
| `make lint` | assembles `src/bios/lint.z80` (all BIOS modules + stubs): the resident part at BIOS_ORG, failing past FC00, and the cold-boot part at INIT_ORG, failing past CCP_ORG |
| `make smoke` | `build/smoke.d81`: boot sector (ca65) + Z80 test (asl) |
| `make run` | `x128 -80col -drive8type 1581 -8 build/smoke.d81` |
| `make vdctest` | `build/vdctest.d81` (console driver test, config.mk's `VDCATTR`), `build/vdctest-attr.d81` (attributes on), `build/kbdtest.d81` (keyboard) |
| `make run-vdctest` | boot `build/vdctest.d81` in x128 |
| `make run-kbdtest` | boot `build/kbdtest.d81` in x128: echoes keys (by hand) |
| `make shots` | boot smoke and both vdctest images unattended, in the background (no focus), screens to `build/*.png` (`tools/vicetest.sh`) |
| `make check-image` | `c1541 -attach build/smoke.d81 -dir` |
| `make cpm22` | `build/ccp.bin`, `build/bdos.bin` at config.mk's origins |
| `make test` | `python3 -m unittest` over `tests/` |
| `make refs` | `tools/fetch-refs.sh` |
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
  cursor blinks, so a screenshot may catch it off.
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
