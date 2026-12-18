# Plan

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

1. **Loader** (8502 boot sector): load the system image (CCP+BDOS+BIOS,
   BIOS8502, and the BIOS's cold-boot part at INIT_ORG) from track 1
   sectors, set up the MMU (common area, bank 1 for CP/M), copy the
   switch routines, start the Z80 at the cold-boot entry
   (docs/DESIGN.md "Cold boot").
2. **BIOS skeleton**: the 17-entry jump table, page zero (JP WBOOT at
   0000h, JP BDOS at 0005h, IOBYTE), CONOUT on the VDC, CONIN/CONST by
   polling CIA1.
3. **Disk READ** through BIOS8502: 1571 / 1541, C128 GCR format, with
   DEBLOCK (Alteration Guide algorithm) for 256-byte sectors. `DIR` works.
4. **WRITE** with deblocking: test hard; this is where corruption shows.

## Step 2: make it nice

- [x] VDC driver (src/bios/vdc.z80): ADM-3A/ADM-31/Kaypro emulation,
  scrolling by VDC block copy, blinking block cursor. Monochrome by
  default, attributes and colour as a build option (`VDCATTR`).
  Tested with `make vdctest shots`.
- [x] Keyboard (src/bios/kbd.z80): matrix scan incl. the extra keys
  ($D02F), shift/ctrl, CAPS LOCK (via the 8502: CAPSRD), auto-repeat,
  type-ahead buffer; polled. Test: `make run-kbdtest`, by hand.
- Keyboard, later: scan from a timer interrupt; function keys with
  strings. The BIOS8502 layer must provide CAPSRD.
- Warm boot from bank 0 or the REU system track instead of disk.

## Step 3: storage

- REU RAM disk M: in the EBR partition `CPM` (`src/bios/reuebr.z80`):
  the REU transfer layer (REUGET/REUPUT via BIOS8502), tests.
- More floppy formats: C64 CP/M, MFM (Kaypro, Osborne, ...) on the 1571.
- Hard disk: IEC devices first (CMD HD, SD2IEC, Ultimate's drives) with
  block commands, then expansion-port storage.
- `CPMREU.COM`: add a `CPM` partition to an existing EBR from CP/M.

## Step 4: polish

- Printer (device 4) via BIOS8502.
- Configuration utility (colours, keyboard, drives).
- Release disk images.

## Bring-up order rule

Get the Z80 handoff working before anything else, then output, then
reading, then writing. Test each in VICE, then on real hardware.
