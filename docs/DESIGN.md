# Design

Hardware facts the port depends on, where each comes from, and the
choices made from them. "CP/M 3" below means Commodore's C128 CP/M 3
BIOS sources in `refs/c128cpm/cpm` (`cxequ.lib` is the equates file).

## The two processors

- The **Z80** starts first at power-up, runs its ROM (mapped at
  0000-0FFF in bank 0), checks for a CP/M boot disk, C64 cartridges and
  the C= key, and hands over to the 8502.
- **Switching**: bit 0 of the MMU's mode register $D505 selects the CPU
  (0 = Z80, 1 = 8502). The stopped CPU resumes right after its own write
  when it gets the bus back. The 8502 writes $B0 to start the Z80; the
  Z80 writes $B1 (with `OUT (C),A`, BC = D505h) to give the bus back.
- **Where the Z80 resumes**: the system's Z80 switch routine sits at
  FFE0-FFED in RAM, so after the first hand-over the Z80 resumes at
  **FFEE**. A program that wants the Z80 to run its code puts `JP addr`
  at FFEE (c128lib's reference on $D505; the VICE bug #1987 example; a
  commodore-128.org forum example). The KERNAL keeps RST 08h ($CF) there.
- The 8502 must map **RAM at FFEE** before starting the Z80 (e.g. $FF00 =
  $3E); with the KERNAL ROM mapped the Z80 would execute ROM bytes.
- The **Z80 reaches every chip with IN/OUT** and a full 16-bit port
  address in BC (`LD BC,0D600h / OUT (C),A`): VIC, SID, MMU, VDC, CIAs,
  REU. So memory at D000-DFFF can be plain RAM for CP/M.
- In **RAM bank 0 the Z80 sees its ROM at 0000-0FFF**; CP/M 3 therefore
  runs its TPA in **bank 1**, where page zero is RAM.

## MMU values used by CP/M 3

From `cxequ.lib` (`MMU$tbl$M`):

| Register | Value | Meaning |
| --- | --- | --- |
| CR ($D500) | 3Fh | bank 0, all RAM, no I/O |
| PCRA..PCRD | 3Fh 7Fh 3Eh 7Eh | bank 0 RAM / bank 1 RAM / bank 0 + I/O / bank 1 + I/O (LCRs at FF01-FF04) |
| MCR ($D505) | Z80 on | |
| RCR ($D506) | common 8K top | (a comment elsewhere says 0Bh, 16K; the table uses 8K) |
| P0L/P0H, P1L/P1H | 00/01, 01/01 | page 0 and page 1 pointed at bank 1 |

Configuration byte ($FF00 / CR): bit 0 = I/O off, bit 1 = RAM at 4000,
bits 2-3 = RAM at 8000, bits 4-5 = RAM at C000, bit 6 = RAM bank 1.
$00 = KERNAL's normal map (all ROMs, I/O, bank 0), $3E = bank 0 RAM + I/O.

**To understand before copying**: why CP/M 3 points page 0/1 at bank 1,
and how that interacts with the 8502's own zero page and stack while
BIOS8502 runs.

## Memory map (config.mk)

Bank 1, as the Z80 sees it while CP/M runs:

| Range | What |
| --- | --- |
| 0000-00FF | page zero (JP WBOOT, IOBYTE, JP BDOS, FCB, DMA buffer) |
| 0100-D1FF | TPA, 52.25 KB |
| D200-D9FF | CCP (2 KB) |
| DA00-E7FF | BDOS (3.5 KB) |
| E800-FBFF | BIOS (5 KB) |
| FC00-FFFF | common page area (shared with bank 0) |

The common page area follows CP/M 3's own layout, so its BIOS8502
techniques carry over:

| Address | CP/M 3 use |
| --- | --- |
| FC00 | IM 2 interrupt table (to FDFD) |
| FD00 | parameter block: the 8502 mailbox (command, drive, track, sector, count, data) |
| FE00 | 256-byte disk buffer |
| FF00-FF04 | MMU registers (always visible) |
| FF60 / FF90 / FFD0 | interrupt / boot / BIOS stacks, growing down |
| FFD0 | `enable_z80`: 8502 code |
| FFDC | `return_z80` |
| FFE0 | `enable_6502`: Z80 code |
| FFEE | `return_6502`: where the Z80 resumes |

Bank 0 (CP/M 3's layout, a guide for ours): 0000 Z80 ROM, 1000 VIC
colour / key tables, 1400 40-column screen, 2400 parameters, **2600
BIOS8502 (1.5 KB)**, 2C00 VIC screen, 4000 up free, E000 CCP copy for
warm boot.

**TPA size**: 52.25 KB is the price of a flat 2.2 with a full BIOS in
bank 1. The first map (CCP DA00, BIOS F000: 54.25 KB) left the BIOS 3 KB;
the disk modules alone assembled to F000-FBC2, mostly allocation vectors
(4 x 256 for the hard-disk partitions, plus M:) and buffers, so the
system moved down 2 KB to give the BIOS 5 KB (2026-12-18). The console
and keyboard drivers filled that too, so (2026-12-19) the default went
to 2 hard-disk partitions (`NHDPART`, 256 bytes of ALV each) and the
system down 1 KB more. Then the cold-boot code moved out of the resident
BIOS ("Cold boot" below) and the system went back up 1 KB: BIOS 5 KB at
E800, about 2.5 KB of it still free (2026-12-19). CP/M 3 reaches 58-59 KB because its BDOS and most of its BIOS
live in bank 0. If TPA matters later: move the big BIOS parts (VDC
driver, keyboard tables) to bank 0 and call them through a small
trampoline in the common area.

The RCR common size: CP/M 3 uses 8 KB; we need at least the top 1 KB
(FC00-FFFF). Choose when the loader is written: a larger common area
lets the BIOS share more with bank 0 without copying.

## Boot

The KERNAL's BOOT_CALL (also run at power-up from device 8) reads track 1
sector 0 to $0B00. Format (C128 Programmer's Reference Guide; c128lib):

| Offset | What |
| --- | --- |
| 0 | "CBM" |
| 3 | load address of extra sectors (lo, hi) |
| 5 | bank |
| 6 | number of extra sectors (read from track 1 sector 1 onward) |
| 7 | message, 0-terminated ("BOOTING message...") |
| | file name, 0-terminated (empty: none) |
| | code: JSR'd to |

`tools/mkd64.py` writes the boot sector and the extra sectors and patches
byte 6. The smoke test (`src/boot/smoke.s` + `src/test/z80hello.z80`)
uses exactly this path.

## Cold boot

The BIOS comes in two parts (`BIOSPART` in each module, assembled
together by src/bios/lint.z80):

- **Resident** at BIOS_ORG (E800): everything CP/M calls while it runs.
- **Cold-boot code** at INIT_ORG (0100, in the TPA): VDCINIT and the font
  builder with its tables, KBINIT, REUINIT with the REU detection, EBR
  handling, geometry and directory format, and their buffers (EBRBUF,
  HDRBUF, SECBUF). It runs once, may call the resident part, and is then
  overwritten by whatever CP/M loads at 0100.

Planned flow: the 8502 loader loads both parts (and CCP+BDOS), starts
the Z80 at the cold-boot entry, which initialises the console, keyboard
and M:, then jumps to the resident BIOS's BOOT (page zero, CCP). Moving
this code out of the resident BIOS saved about 1.7 KB (2026-12-19).

## BIOS structure (planned)

- **Jump table**: the 17 CP/M 2.2 entries (BOOT, WBOOT, CONST, CONIN,
  CONOUT, LIST, PUNCH, READER, HOME, SELDSK, SETTRK, SETSEC, SETDMA,
  READ, WRITE, LISTST, SECTRAN).
- **Console**: src/bios/vdc.z80, 80-column VDC only (no 40-column
  VIC-II driver). Terminal: the ADM-3A / ADM-31 / Kaypro II set of
  Commodore's cxem.asm, plus its ESC ESC ESC colour sequence. Two builds
  (`VDCATTR` in config.mk):
  - **0, monochrome (default)**: VDC register 25 bit 6 (attribute
    enable) clear; the whole screen in register 26's colour; attribute
    RAM never written. One VDC write per character, half the scrolling
    work, the smaller BIOS.
  - **1, attributes**: per-cell colour, blink, underline and half
    intensity in attribute RAM at 0800h. A second write per character.
  - **Font**: with attributes off the VDC reaches only the set at 2000h
    (uppercase/graphics). So VDCINIT rebuilds 2000h-2FFF as ASCII
    (00-7F) plus reverse video (80-FF) by VDC block copy from the
    KERNAL's lower/upper case set at 3000h; the eight ASCII glyphs
    PETSCII lacks are bitmaps in vdc.z80. Both builds use this font
    (alternate-set bit 0) and do reverse video through bit 7 of the
    character. It relies on the KERNAL having loaded its fonts into the
    VDC, which it does at reset.
  - **Colours**: `ESC ESC ESC c`, c = 20h+n character colour, 30h+n
    background, n the VDC's RGBI value. From the CP/M 3 sources, not a
    manual: cxem.asm hands c to FR$color, which its colour keys
    (A0h-EFh, Programmer's Reference Guide) reach as 20h-6Fh, and the
    logical colour table in cxkycode.asm is the identity. (A comment
    there says 50h-7Fh; the code says otherwise.)
- **Keyboard**: src/bios/kbd.z80, polled from CONST/CONIN. Matrix: CIA1
  port A (DC00) drives columns 0-7, VIC D02F bits 0-2 the C128's extra
  columns 8-10, CIA1 port B (DC01) reads the rows; key = column*8 + row,
  CP/M 3's numbering. New key-downs and auto-repeat (ticks = CIA1 timer
  A underflows, the KERNAL's 60 Hz, read without resetting it) go into a
  16-byte type-ahead buffer. Our own table, 2 bytes a key (unshifted,
  shifted); CTRL+letter and CAPS LOCK computed, CTRL for the missing
  ASCII characters as CP/M 3 (CTRL : { ; } = ~ pound ` / \ <- DEL).
  CAPS LOCK is not in the matrix: it is bit 6 of the 8502's own
  processor port ($01, 0 = locked), which the Z80 cannot read. KPOLL
  reads it once a tick through CAPSRD: the Z80 hands the bus to the
  8502, which copies $01 to a mailbox and hands it back (each CPU
  resumes after its own $D505 write), as CP/M 3 does with ?fun65. The
  BIOS8502 layer must provide CAPSRD; src/boot/kbdboot.s does for the
  test. The C= key sends nothing.
  Cursor keys send the WordStar keys, INST/DEL ^H, RUN/STOP ^C. Function
  keys, HELP, CLR/HOME and ALT send nothing yet.
- **Disks**: DPH/DPB tables (src/bios/diskdefs.z80), DEBLOCK, and the
  8502 mailbox for 1571 I/O (BIOS8502, as cxdisk.asm + fast8502.asm).
- **REU**: src/bios/reuebr.z80 (docs/STORAGE.md).

## Open questions

- RCR common size and where BIOS8502 lives (bank 0 at 2600 like CP/M 3?).
- Interrupts: Z80 IM 2 with the table at FC00 (CP/M 3) or polling first?
