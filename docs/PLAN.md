# Plan

**This is the first plan (December 2026), kept as history.** All of it but the hard
disks has been done since; what the system is now: README.md and docs/DESIGN.md.

The port is a new **non-banked CP/M 2.2 BIOS** under the stock DRI CCP and
BDOS. Most hardware problems are solved in Commodore's CP/M 3 BIOS
(`refs/c128cpm/cpm`); the work is mostly taking those solutions into 2.2's
simpler BIOS interface and adding what CP/M 3's BDOS did for us
(blocking/deblocking: 2.2's BDOS works in 128-byte records only).

## Step 0: tooling and references (this commit)

- [x] Toolchain choice: asl (Z80, 8080), ca65 (8502), VICE, Python
- [x] `tools/bootstrap.sh`, `tools/fetch-refs.sh` (pinned commits)
- [x] `tools/mkd64.py`: bootable .d64/.d71/.d81 with BAM, tested
- [x] Smoke test: boot sector -> Z80 -> back to the 8502 (`make run`)
- [x] Drafts: `src/bios/diskdefs.z80`, `src/bios/reuebr.z80`
- [ ] Assemble everything on the Mac and fix syntax (not done yet)
- [ ] Smoke test passes in x128
- [ ] `make cpm22` builds CCP (2048 bytes) and BDOS (3584 bytes)

## Step 1: first boot to `A>`

1. [x] **Loader** (src/boot/loader.s, `make system`): the boot sector
   loads BIOS8502 (extra sectors) and `CPM22.SYS` (KERNAL LOAD into bank
   1), sets up the MMU and the switch routines, and starts the Z80 at
   the cold-boot entry (docs/DESIGN.md "The CP/M loader"). Boots in VICE
   to the CCP's `Bdos Err On A: Select`.
   The system disk is now also the CP/M disk (docs/STORAGE.md "1581").
   [x] The same as a program, `RUN"CPM"` (src/boot/cpmprg.s).
2. **BIOS skeleton** (src/bios/bios.z80): [x] the 17-entry jump table,
   page zero, BOOT, CONOUT on the VDC, CONIN/CONST, BIOS8502 calls
   (B85CALL). [ ] WBOOT reloading CCP+BDOS (from bank 0 or the REU),
   LIST.
3. [x] **Disk READ** through BIOS8502, with DEBLOCK (Alteration Guide
   algorithm) for 256-byte sectors: the 1581 first (src/bios/fd1581.z80,
   A: and B:), boots to `A>`.
4. [x] **WRITE** with deblocking. `make shots` boots build/cpmtest.d81,
   whose `$$$.SUB` runs DIR, TYPE, CKHELLO.COM, CKWRITE.COM (writes 200
   records, reads them back), SAVE, REN, ERA; tests/check_cpmtest.py
   then checks the written image.
5. [ ] The 1571 (C128 GCR CP/M format, as CP/M 3) and the 1541.

## Step 2: make it nice

- [x] VDC driver (src/bios/vdc.z80): ADM-3A/ADM-31/Kaypro emulation,
  scrolling by VDC block copy, blinking block cursor. Monochrome by
  default, attributes and colour as a build option (`VDCATTR`).
  Tested with `make vdctest shots`.
- [x] Keyboard (src/bios/kbd.z80): matrix scan incl. the extra keys
  ($D02F), shift/ctrl, CAPS LOCK (via the 8502: CAPSRD), auto-repeat,
  type-ahead buffer; scanned from the CIA1 timer B interrupt (Z80 IM 2).
  Test: `make run-kbdtest`, by hand.
- Keyboard, later: function keys with strings.
- Warm boot from bank 0 or the REU system track instead of disk.

## Step 3: storage

- [x] REU RAM disk M: in Commodore's CP/M 3 layout (`src/bios/reu.z80`),
  REUGET/REUPUT through BIOS8502 command 4; tested with 128K, 512K,
  2 MB and 16 MB REUs and both ways with CP/M 3 (docs/STORAGE.md).
- [x] Disk tests: B: on drive 9, a drive change in `$$$.SUB`, a disk
  change mid-run, no drive, no disk, write protect.
- More floppy formats: C64 CP/M, MFM (Kaypro, Osborne, ...) on the 1571.
- Hard disk: IEC devices first (CMD HD, SD2IEC, Ultimate's drives) with
  block commands, then expansion-port storage.
- `CPMREU.COM`: add a `CPM` partition to an existing EBR from CP/M.
- A Z80 build (ZSDOS + ZCPR 1.0), later a banked CP/M 3 with ZPM3 for
  more TPA: docs/ZSYSTEM.md.

## Step 4: polish

- [x] DRI's CP/M 2.2 programs on the system disk (PIP, STAT, ED, ASM,
  LOAD, DDT, SUBMIT, XSUB, DUMP) and HELP.COM with help on them, the
  CCP's commands and the C128 (src/help/help.hlp). `make shots` runs
  HELP, STAT, PIP [V], ASM + LOAD of SAMPLE.ASM.
- A Z80 build: ZSDOS (or Z80DOS) for the BDOS, ZCPR3 for the CCP, the
  Z-System tools (the user's idea; sources and licences to check).
- Host tools in C for CBM CP/M disk images, like Commodore's `ctools`
  (the user's idea): our 1581 format and CP/M 3's 1541/1571 formats.

- Printer (device 4) via BIOS8502.
- Configuration utility (colours, keyboard, drives).
- Release disk images.

## Idea: TWWWW, a web browser

(The user, 2026-12-28; not built.) After the user's design for `www64`, a
browser for run64 on the C64 Ultimate: a proxy on a Linux machine fetches the
pages and turns them into screens, the computer only shows them. Ours is called
`TWWWW`, a TWIN program (`www64` is the C64's), and there is **one proxy for both projects** (the
user): it knows nothing of either computer, only what a request asks for. What
differs here is in the last column.

| Part | The design | Here |
| --- | --- | --- |
| Network | the Ultimate's | a WiC64: `NET` can already fetch from a URL (docs/NETWORK.md), so the proxy speaks plain HTTP |
| Request | URL, width, other wishes | 80 or 40 columns, colour or monochrome, which character set |
| Page | a series of screens, each fetched when needed | the same |
| Kept | a few screens, the next ones fetched ahead; long jumps too | many: M: or the REU holds the whole of most pages |
| Encoding | light, only what can be shown | text, runs of VDC attributes, a table of links with their places |
| Packing | quick to unpack | run lengths first (as .SCR files, docs/SCREENS.md); more only if it is measured to help |
| Display | bitmap | text: the VDC has 80 columns, colours and 512 characters; pictures in low-res |
| Back | forms and input fields | fields on the page, sent as one request |

- The proxy is a project of its own, in neither repository's tree.
- To agree on before either side is written: the request and the encoding, in one
  document both projects use, with a version number in it.
- The proxy sees everything that is read or typed, so it is the user's own, on
  their network; no passwords through it.
- For the rest of the system: a scrolling text area with links, and an input
  line, in TWIN; viewers that keep long files on M: (now 41K in TWFILES, 11K in
  TWDESK).
- First step: the proxy with one request (URL, width, screen number) and text
  with numbered links, tried with `NET GET` and `TYPE`. No new program is needed
  to see how today's pages look.

## Bring-up order rule

Get the Z80 handoff working before anything else, then output, then
reading, then writing. Test each in VICE, then on real hardware.
