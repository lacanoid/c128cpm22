# CP/M 2.2 for the Commodore 128

A port of Digital Research's CP/M 2.2 to the Commodore 128, as an
alternative to Commodore's CP/M 3 (CP/M Plus). The goals:

- **Fast, pleasant console I/O**: a lean 80-column VDC driver (direct
  register writes, VDC block copy for scrolling) and a buffered keyboard
- **A simple, flat CP/M 2.2** with the stock DRI CCP and BDOS, for
  software that wants 2.2's internals
- **More storage**: an REU RAM disk in the same layout as Commodore's
  CP/M 3 (files move between the two through a reset), sharing bigger
  REUs with [sonido64/xdos64](https://github.com/lacanoid/sonido64)'s
  [EBR](docs/STORAGE.md#reu-ram-disk-m-srcbiosreuz80), and hard-disk
  partitions of up to 8 MB

**Status: boots to `A>` from a 1581 disk, with PIP, STAT, ED, ASM, DDT
and the rest of DRI's programs, and a HELP of its own** (`make system`, then
`make run-system`), or from BASIC with `RUN"CPM"`: the 80-column
console (3.8 times as fast as Commodore's CP/M 3: [docs/SPEED.md](docs/SPEED.md); codes in [docs/CONSOLE.md](docs/CONSOLE.md); settings at boot in [CONFIG.INI](docs/CONFIG.md)), the
interrupt-driven keyboard, A:/B: on 1581 drives, and the REU RAM disk
M: in CP/M 3's format. Not yet: the 1571 format, hard disks, the
printer. See [docs/PLAN.md](docs/PLAN.md).

**To try it without building:** [images/cpm22.d81](images/cpm22.d81)
(see [images/readme.txt](images/readme.txt)); in VICE,
`x128 -80col -drive8type 1581 -8 images/cpm22.d81 -reu -reusize 512`.

## Quick start (macOS)

```sh
tools/bootstrap.sh      # cc65 + GNU make via Homebrew, builds asl into tools/bin
brew install --cask vice   # if you don't have VICE; put x128/c1541 on PATH
make refs               # reference sources and DRI's CP/M 2.2 programs into refs/ (pinned)
make test               # host-side tests (Python)
make config             # optional: choose the build's options in a menu
make system             # build CP/M 2.2: build/cpm22.d81
make run-system         # boot it in x128
make                    # what else there is to make
```

The smoke test is the toolchain's end-to-end check. On boot you should see:

1. `BOOTING CP/M 2.2 SMOKE TEST...` (the C128 KERNAL found the boot sector)
2. a red border and `HELLO FROM THE Z80 - CP/M 2.2 TOOLCHAIN OK` on the
   80-column screen (the Z80 ran)
3. `Z80 RAN AND CAME BACK: OK` and `READY.` (control came back to the 8502)

Linux works the same way (`apt install cc65 vice python3 build-essential`).
More in [docs/TOOLCHAIN.md](docs/TOOLCHAIN.md).

## Layout

| Path | What |
| --- | --- |
| `config.mk` | the memory map (CCP, BDOS, BIOS origins) and the options' defaults; `make config` writes your own choices to `local.mk` (not in git) |
| `src/bios/` | the Z80 BIOS: `diskdefs.z80` (DPBs, DPHs, SELDSK), `reu.z80` (REU RAM disk M:), `vdc.z80` (80-column console), `kbd.z80` (keyboard), `b85.z80` (calls to BIOS8502), `fd1581.z80` (1581 drives, deblocking), `bios.z80` (the top level: jump table, BOOT, cold-boot entry) |
| `src/boot/` | 8502 code (ca65): `loader.s` (the CP/M boot sector), `cpmprg.s` (the same as a program: `RUN"CPM"`), `startcpm.inc` (their shared part), `bios8502.s` (the 8502 half of the BIOS), `smoke.s`, `kbdboot.s` (keyboard test, reads CAPS LOCK for the Z80), `boot.cfg`, `bios8502.cfg` |
| `src/test/` | `z80hello.z80`: the Z80 half of the smoke test; `vdctest.z80`: console driver test; `kbdtest.z80`: keyboard test; `cpm/`: CP/M programs for the test disks (CKHELLO.COM, CKWRITE.COM, CKSPEED.COM, CKSWAP.COM, CKTERM.COM: the console's features; MODE.COM: console settings; FONT.COM: load and save fonts) |
| `src/help/` | `help.hlp` (HELP.COM's text), `sample.asm`, `readme.txt` (README.TXT on the disk, images/readme.txt) |
| `src/basic/` | samples for BBC BASIC, as text; `tools/mkbbc.py` makes the .BBC files |
| `images/` | built system disks (`make images`): `cpm22.d81`, and `zsdos.d81` with ZCPR 1.0 + ZSDOS 1.1 (`make zsys`, docs/ZSYSTEM.md); `bdsc.d81` and `bdsc-cpm3.d81`, CP/M 2.2 and 3 with the BDS C compiler (docs/CLANG.md); `cpm22.prg`, CP/M 2.2 as one program; `cpm3.d81`, CP/M 3 with our BIOS (`make cpm3`, docs/CPM3BIOS.md); and their readmes |
| `tools/` | `bootstrap.sh`, `fetch-refs.sh`, `mkd64.py` (bootable .d64/.d71/.d81 images, PRG files, CP/M 1581 disks with files and `$$$.SUB`), `vicetest.sh` (unattended x128 runs), `vicetest-swap.py` (the same, changing drive 9's disk mid-run), `cpm3d64.py` (files on Commodore's CP/M 3 1541 disks) |
| `tests/` | host-side tests; `check_cpmtest.py` checks the disk the CP/M test run wrote |
| `docs/` | design, plan, storage, console, speed, toolchain, references; [CPM3.md](docs/CPM3.md): how Commodore's C128 CP/M 3 works |
| `refs/` | fetched reference sources and DRI's programs (not committed) |
| `CLAUDE.md` | working notes for continuing the project with Claude |

## Licences

The code in this repository is under the MIT licence; see
[LICENSE](LICENSE).

The DRI CP/M sources (fetched into `refs/`, not committed) are under the
grant DRDOS, Inc. made in 2022 to use, distribute and modify CP/M and its
derivatives; see `refs/cpm22/LICENSE.txt`. Commodore's CP/M 3 BIOS sources
in `refs/c128cpm` are used for reference only. The system disk carries
DRI's CP/M 2.2 programs (PIP, STAT, ED, ASM, LOAD, DDT, SUBMIT, XSUB),
fetched by `make refs` from www.cpm.z80.de (`cpm22-b.zip`, pinned
by its sha256); DRDOS, Inc. allows their use and redistribution
(http://www.cpm.z80.de/license.html). HELP.COM and its text are ours.
