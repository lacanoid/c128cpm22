# Working notes: CP/M 2.2 for the C128

Read this first when continuing the project. It records what was decided,
why, what is verified and what is not. Update it at the end of each session.

## The project in one paragraph

A non-banked CP/M 2.2 for the Commodore 128: stock DRI CCP + BDOS
(`refs/cpm22`, assembled at our addresses), a new Z80 BIOS, and an 8502
helper (BIOS8502) for what the Z80 can't easily do (IEC disk I/O, the
REU's DMA trigger). Commodore's CP/M 3 BIOS (`refs/c128cpm/cpm/cx*.asm`)
is the hardware reference: copy its solutions, not its banked structure.
The user's motivation: faster, nicer console I/O than CP/M 3, plus
hard-disk and REU support.

## Decisions so far

- **Toolchain**: `asl` (Macroassembler AS) for all Z80 and 8080 code (the
  DRI sources in refs/cpm22 are formatted for it); `ca65`/`ld65` for the
  8502 side; VICE `x128` to run, `c1541` to inspect; `tools/mkd64.py`
  (ours, stdlib Python) makes bootable images. No other build deps.
- **Memory map** (`config.mk`, docs/DESIGN.md): CP/M in **RAM bank 1**
  (as CP/M 3's TPA: no Z80 ROM at 0000h there). CCP D200, BDOS DA00,
  BIOS E800-FBFF (5 KB), common page area FC00-FFFF. TPA 52.25 KB (2 KB
  down from the first map; it went 1 KB lower for a while and came back
  once the cold-boot code left the resident BIOS: docs/DESIGN.md). CCP, BDOS,
  BIOS must stay contiguous (CCP+800h = BDOS, BDOS+0E00h = BIOS).
- **Common area** follows CP/M 3's layout (cxequ.lib): FC00 IM2 table,
  FD00 parameter block / mailbox, FE00 256-byte disk buffer, FF00-FFFF
  8502 and the switch routines (FFD0 enable_z80, FFDC return_z80, FFE0
  enable_6502, FFEE return_6502). The MMU shares it (RCR top common).
- **Disks** (docs/STORAGE.md, src/bios/diskdefs.z80): hard-disk partitions
  (C:, D:; `NHDPART` in config.mk, 2 by default, at most 4) are fixed 8 MB DPBs (4K blocks, DSM 2047, 1024 dir entries, CKS 0,
  OFF 0), 512-byte device sectors, LBA = base + track*64 + sector/4.
- **REU RAM disk** (src/bios/reuebr.z80): M: lives in the EBR partition
  named `CPM` (sonido64/xdos64's REU partition scheme, refs/sonido64
  docs/XDOS.md "The EBR"). Geometry is computed at cold boot from the
  partition size (8 KB tracks, SPT 64, OFF 1, block size by tier). Never
  writes an existing EBR; makes a new one (XDOS top bank + CPM) only if
  there is none (`EBRAUTO`). Track 0 of the partition: format header in
  record 0, CCP+BDOS image from record 1 (fast warm boot).
- **Console** (src/bios/vdc.z80, docs/DESIGN.md): 80-column VDC only,
  ADM-3A/ADM-31/Kaypro sequences as cxem.asm. Build option `VDCATTR`
  (config.mk): 0 = monochrome, the default (R25 bit 6 clear, colour
  from R26, no attribute RAM); 1 = per-cell colour, blink, underline,
  half intensity. VDCINIT rebuilds the font at 2000h as ASCII + reverse
  (80-FF) from the KERNAL's set at 3000h. Colour: ESC ESC ESC 20h+n
  (char) / 30h+n (background), n = RGBI, as read from cxem.asm/cxkey.asm.
- **Keyboard** (src/bios/kbd.z80, docs/DESIGN.md): polled matrix scan of
  CIA1 + VIC D02F, key = col*8+row (CP/M 3 numbering), our own 2-byte
  table, CAPS LOCK read from the 8502's port $01 bit 6 through CAPSRD
  (once a tick; the BIOS8502 layer must provide it), C= ignored, repeat
  on CIA1 timer A ticks, 16-byte type-ahead.
- **Cold boot** (docs/DESIGN.md): each BIOS module has a resident part
  and a cold-boot part (`BIOSPART` 1 / 2; undefined = both, for the test
  programs). The cold-boot part (VDCINIT, the font, KBINIT, REUINIT and
  its buffers) is assembled at INIT_ORG = 0100 in the TPA, runs once,
  then CP/M overwrites it. The loader must load it and start the Z80
  there. New cold-boot-only code goes in the cold-boot part.
- **REU transfers**: as CP/M 3 (cxramdsk.asm): Z80 sets the REU registers
  with OUT, the 8502 fires the command, data bounces through the common
  buffer at FE00 (the DMA sees bank 0).

## Verified vs. not

Verified:
- `tools/mkd64.py`: unit tests (`make test`), .d64, .d71 and .d81 BAM
  layout. The smoke test image is a .d81 (1581 in drive 8).
- Smoke test (2026-12-18): asl builds `z80hello.z80`, ca65/ld65 build
  `smoke.s`, and `build/smoke.d81` boots in VICE 3.10 x128 with a 1581 on
  drive 8: boot message, Z80 hello on the VDC, `Z80 RAN AND CAME BACK: OK`.
  x128 is not on PATH here: `make run X128=/Applications/vice-x86-64-sdl2-3.10/bin/x128`.
- `make lint` assembles `src/bios/*.z80` (four far JRs in reuebr.z80
  became JP).
- `make cpm22`: ccp.bin 2048 and bdos.bin 3584 bytes at D200/DA00. This
  asl rejects the DRI sources' `.cpu 8080`, so the Makefile assembles a
  copy in build/ with a plain `cpu 8080`.
- VDC console (`make vdctest shots`): both builds pass src/test/vdctest.z80
  in VICE (all 95 ASCII glyphs, reverse, cursor addressing, clear EOL/EOS,
  insert/delete line, scroll, wrap, blinking block cursor; attribute
  build: half intensity, underline, 16 colours).
- BIOS size (`make lint`, NHDPART 2, disk + console + keyboard modules):
  resident E800-F1D8 monochrome, E800-F24B attributes: 2600 / 2485 bytes
  left below FC00 for the jump table, boot, BIOS8502 calls, deblocking
  and the 1571 tables. Cold-boot part 0100-07A9 / 07C3.
- Keyboard: tested by hand in x128 by the user (2026-12-19), with the C=
  caps toggle; works. CAPS LOCK through the 8502 since: `make
  run-kbdtest` shows the 8502's $01 at start (73h with CAPS LOCK up),
  which proves the Z80 -> 8502 -> Z80 round trip (src/boot/kbdboot.s
  serves it); the CAPS LOCK key itself not yet pressed in it.
- `make shots` / tools/vicetest.sh run x128 in the background
  (SDL_MAC_BACKGROUND_APP): checked that it never took the focus.
- C128 facts with sources (docs/DESIGN.md has the citations): boot sector
  format; Z80 resumes at FFEE of the RAM it sees; Z80 ROM at 0000-0FFF in
  bank 0; CP/M 3's MMU table, common area and bank 0 layout (cxequ.lib).
- EBR layout read from sonido64's xdos64.s (P_TAB 16, B_TAB 80, entry =
  12-byte name + first page/bank + last page/bank, "XEBR",3).

**Not verified yet** (the first session could not run outside tools):
- Blink (ESC B 2) only seen in one frame, not seen blinking.
- Keyboard repeat timing: the CIA1 timer A tick rate is assumed (60 Hz),
  not measured.
- reuebr.z80 logic only checked by reading and by a Python model of the
  geometry tiers; no Z80 execution yet.

## Next steps

1. Unit tests for the Z80 code: run `reuebr.z80` routines in a Python Z80
   emulator (e.g. the `z80` package on PyPI) against a fake REU and EBR.
2. Step 1 of docs/PLAN.md: CP/M boot loader (8502) + BIOS skeleton with
   CONOUT on the VDC, then the 1571 path through BIOS8502.

## Conventions

- Z80 sources: Zilog mnemonics, upper-case, `EQU/DB/DW/DS`, `IF/ENDIF`,
  labels with colons; no assembler-specific macros unless needed.
- 8502 sources: ca65, `-t none` (no PETSCII translation: upper-case ASCII
  bytes are the same codes).
- Hex in config.mk without prefix; the Makefile adds `0...h`.
- Docs: one topic a file in docs/, decisions recorded here.
