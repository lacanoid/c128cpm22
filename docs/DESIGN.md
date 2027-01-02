# Design

Hardware facts the port depends on, where each comes from, and the
choices made from them. "CP/M 3" below means Commodore's C128 CP/M 3
BIOS sources in `refs/c128cpm/cpm` (`cxequ.lib` is the equates file);
docs/CPM3.md describes that system as a whole.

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

**Page 0 and 1**: the MMU maps the CPU's page 0 and page 1 wherever
P0/P1 point, in every bank. CP/M 3 points them at bank 1 so that the
Z80's page zero (JP WBOOT, JP BDOS, FCB, DMA buffer) is bank 1 RAM, and
around every 8502 call (`?fun65`, cxio.asm) points them back at bank 0
for the 8502's own zero page and stack, then at bank 1 again. The MMU
latches a pointer when its low byte is written, so the high byte goes
first. We do the same (src/bios/b85.z80).

## What we set (src/boot/loader.s, src/bios/b85.z80)

| Register | Value | Why |
| --- | --- | --- |
| PCRA..PCRD | 3Fh 7Fh 3Eh 7Eh | as CP/M 3; the Z80 switches CR by writing FF02 (bank 1 RAM) and FF03 (bank 0 + I/O) |
| RCR ($D506) | 08h | top 1 KB common (FC00-FFFF) only: CP/M owns bank 1 up to FBFF, and the KERNAL LOAD into bank 1 happens before |
| P0, P1 | bank 1 while the Z80 runs, bank 0 while the 8502 runs | as CP/M 3 |
| CR while CP/M runs | 7Fh | bank 1, all RAM: CCP and BDOS sit at D200-E7FF, under the I/O area, so I/O stays off; the Z80 reaches the chips with IN/OUT |
| CR while BIOS8502 runs | 3Eh | bank 0 RAM + I/O; BIOS8502 maps the KERNAL itself when it needs it |

## Memory map (config.mk)

![CP/M 2.2: bank 0 and bank 1](pictures/map-cpm22.svg)

(The pictures are drawn by tools/mkmaps.py. Heights are not to scale.)

Bank 1, as the Z80 sees it while CP/M runs:

| Range | What |
| --- | --- |
| 0000-00FF | page zero (JP WBOOT, IOBYTE, JP BDOS, FCB, DMA buffer) |
| 0100-D1FF | TPA, 52.25 KB |
| D200-D9FF | CCP (2 KB) |
| DA00-E7FF | BDOS (3.5 KB) |
| E800-FBFF | BIOS (5 KB) |
| FC00-FFFF | common page area (shared with bank 0) |

![The common memory](pictures/map-common.svg)

The common page area follows CP/M 3's own layout, so its BIOS8502
techniques carry over:

| Address | CP/M 3 use | Ours |
| --- | --- | --- |
| FC00 | IM 2 interrupt table (to FDFD) | the same: FC00-FD00 all FDh (I = FCh) |
| FD00 | parameter block: the 8502 mailbox (command, drive, track, sector, count, data) | mailbox at FD08 (FD00 is the table's last byte), B85SP FD18, B85IEN FD1A, B85CALL FD20, its stack below FDF0 |
| FDFD | JP to the interrupt handler | JP KINT |
| FE00 | 256-byte disk buffer | the same |
| FF00-FF04 | MMU registers (always visible) |
| FF60 / FF90 / FFD0 | interrupt / boot / BIOS stacks, growing down |
| FFD0 | `enable_z80`: 8502 code |
| FFDC | `return_z80` |
| FFE0 | `enable_6502`: Z80 code |
| FFEE | `return_6502`: where the Z80 resumes |

Bank 0 (CP/M 3's layout, a guide for ours): 0000 Z80 ROM, 1000 VIC
colour / key tables, 1400 40-column screen, 2400 parameters, **2600
BIOS8502 (1.5 KB)**, 2C00 VIC screen, 4000 up free, E000 CCP copy for
warm boot. Ours: BIOS8502 at 2600 up to 2FFF (2.5 KB, about 250
bytes free; bios8502.cfg), the sector cache 3000-CEFF (its first three pages are jiffy.s when a drive needs it: SD2IEC.md), the function keys CF00-CFFF, the
font copy D000-D4FF (00-7F, whose inverse is 80-FF, and MouseText;
D500-DBFF the clipboard), the sound slots DC00-DFFF, the CCP+BDOS copy
E000-F5FF, **the BIOS's bank 0 part 1300-1BFF** (src/bios/bank0.z80; its
stack is under FC00) and its second part, low-res, at F600-FB7F
(src/bios/lores.z80). 0400-07FF is the rest of BIOS8502 (segment LOW, nearly full:
the CBM file commands, the printer, RS-232): only the 8502 can use bank 0
below 1000, the Z80 reads its ROM there. The cache's tables are at 1F20-20FF,
some of BIOS8502's variables at 2100-2140, the drive lights at 2200, its code for the 1581 at 2400 and its
write buffer at 2500 (at boot: the 40-column note). 1C00-1F1F (the
KERNAL does not use it once CP/M runs) has the mouse's copy and paste
(docs/CONSOLE.md, loaded by MODE).

### The BIOS's bank 0 part

Rarely used BIOS code lives in bank 0 (since 2026-12-19), to free the
resident BIOS for drivers. Sizes and free bytes below are those of the day named;
today's are in "Room".

- **Built:** src/bios/bank0.z80 is assembled for B0_ORG (1300, config.mk)
  inside the cold-boot part of CPM22.SYS (PHASE). COLD copies it to
  bank 0 with BK0PUT before it calls any of it.
- **Called:** through B0CALL in the common area (b85.z80). A = the
  function; BC, DE, HL and the flags pass both ways. B0CALL maps bank 0
  (CR = PCRA), turns interrupts off (the handler is in bank 1), uses a
  stack in bank 0 (B0STK, FC00 down) and clears B85IEN for the call.
- **B85CALL keeps the caller's CR** (B85CR), so bank 0 code can call
  BIOS8502 too.
- **What bank 0 code sees:** bank 0 below FC00, the common area, and
  bank 1's page 0 and 1. Not the resident BIOS's variables: the
  resident stub passes them in registers and updates them afterwards.
- **In it so far:** VICVW (CONMODE 6, MODE VIC) and the font restore,
  FNTDEF / FNTHI (CONMODE 5, MODE MONO / CO80), whose data is in bank 0
  already. 223 bytes; the resident BIOS went from 1 byte free to 163.
  Then FDLOGIN's CBM-directory scan (its sector is FE00, common): 245
  free. Then the mouse (docs/CONSOLE.md "Mouse"), almost all of it in
  bank 0, run from the timer tick through B0CALL: 133 free; the bank 0
  part is 1000 bytes with the pointer shapes (F600-F9E7, B0STK-64 =
  FBC0 the limit).
  Then the font calls FNTPUT / FNTGET (CONMODE 3/4, 2026-12-20: a glyph
  a B0CALL through BKBUF, bank 0 can't see the TPA): 68 free, spent on
  CONOUT's fast path (docs/SPEED.md). The bank 0 part is now 474h
  bytes, and the cold-boot part ends at D1B5 (D1FF the limit): the
  system tracks are full (0 CBM blocks free), so INIT_ORG can't go
  lower and only about 70 more bytes can move to bank 0.
  Smooth scrolling (SMTH0, 2026-12-26; 7 CBM blocks are free by now): the bank 0 part is 578h bytes, up to FB77,
  INIT_ORG C200, 102 bytes left in the cold-boot part, 18 in the resident.
- **Room (2026-12-27, the user: "free up space first"):** the keyboard's
  matrix scan, decoding and tables went to bank 0 (kbscan.z80, function
  10; the tick calls it only while a key is down, so the idle tick costs
  the same), and the bank 0 part from F600 to 1300-1BFF:

  | Part | Free before | Free now |
  | --- | ---: | ---: |
  | resident BIOS, to FBFF | 19 | 560 |
  | bank 0 part, to 1BFF | 0 | 292 |
  | BIOS8502 at 2600 (2.2 / CP/M 3) | 28 / 1 | 417 / 390 |
  | BIOS8502's low part, 0400 | - | 624 |
  | CP/M 3's banked BIOS, down to 8800 | about 16 | 1.8 KB |

  INIT_ORG was C000 then (31 bytes left in the cold-boot part; it can go lower,
  a page a CBM block: 3 are free on the system tracks). BIOS8502's low
  part is loaded at 3000 and copied by vicmsg, which the boot now always
  calls. CP/M 3's room came from the font copy (1K instead of 2K, and
  256 bytes of MouseText at 1000 instead of 1K mostly zeros): its sector
  cache, as big as before, is at 3800-87FF.
- **Low-res (2026-12-27):** its code (lores.z80, 927 bytes, up to 1408) is a
  second part at F600-FB7F in bank 0, copied by COLD too. INIT_ORG is BA00
  (BB00 to build 86), and `CPM22.SYS` (67 blocks) no longer fits tracks 1-2:
  mkd64.py puts the rest on track 40, sectors 20-39 (13 free), which CP/M never
  uses.
- **Now (build 87, 2026-12-28)**, bytes free: resident BIOS 50, bank 0 part 209
  (to 1BFF) and 481 (to FB7F), cold-boot part 165, BIOS8502 274 (CP/M 3: 247), its
  low part 45, the drive lights' pages 4. CP/M 3: docs/CPM3BIOS.md "Room left".
  On 2026-12-29, after lending the cache (below) and the function keys: resident BIOS 64, BIOS8502's low part 45.
  On 2026-12-30 (build 118): resident BIOS 32, bank 0 part 237 and 481, cold-boot part 168, BIOS8502 263 (CP/M 3: 236).
  On 2027-01-02, with the ways without burst and jiffy.s: BIOS8502 79 (CP/M 3: about 50), its low part 15, jiffy.s's pages 3.
- **Left out by build options (2026-12-27)**, bytes free (CP/M 2.2):

  (measured before pictures of the screen, sounds and the printer were added)

  | Build | resident BIOS | bank 0, 1300-1BFF | CPM22.SYS |
  | --- | ---: | ---: | ---: |
  | all in (the default) | 302 | 268 | 16050 |
  | `LOWRES=0` (F600-FB7F free too) | 536 | 292 | 14792 |
  | `MOUSE=0` (1C00, copy and paste, free too) | 371 | 1025 | 15981 |
  | `SMOOTH=0` | 312 | 428 | 16040 |
  | all three out | 612 | 1209 | 14716 |

  `LIGHTS=0` frees none of that, but 2207-23FF in bank 0 and a few bytes in
  BIOS8502.
- **Cost:** INIT_ORG went down 1.25 KB (C800 to C300), 5 blocks more
  of CPM22.SYS. No TPA: programs overwrite the cold-boot part anyway.

**TPA size**: 52.25 KB is the price of a flat 2.2 with a full BIOS in
bank 1. The first map (CCP DA00, BIOS F000: 54.25 KB) left the BIOS 3 KB;
the disk modules alone assembled to F000-FBC2, mostly allocation vectors
(4 x 256 for the hard-disk partitions, plus M:) and buffers, so the
system moved down 2 KB to give the BIOS 5 KB (2026-12-18). The console
and keyboard drivers filled that too, so (2026-12-19) the default went
to 2 hard-disk partitions (`NHDPART`, 256 bytes of ALV each) and the
system down 1 KB more. Then the cold-boot code moved out of the resident
BIOS ("Cold boot" below) and the system went back up 1 KB: BIOS 5 KB at
E800, about 2.5 KB of it still free (2026-12-19). The console work
(line drawing, MouseText, the cursor at the tick) filled it to FC00
exactly, so `NHDPART` went to 0 until there is a hard-disk driver
(2026-12-19: 552 bytes free again). Then the sounds filled it to 1 byte,
and the first bank 0 move (below) freed 163 (133 after the mouse). CP/M 3 reaches 58-59 KB because its BDOS and most of its BIOS
live in bank 0. If TPA matters later: move the big BIOS parts (VDC
driver, keyboard tables) to bank 0 and call them through a small
trampoline in the common area.

The RCR common size: CP/M 3 uses 8 KB; we use the top 1 KB (FC00-FFFF):
with more, part of the BIOS at E800-FBFF would be bank 0's RAM.

### Borrowing from the disk cache (2026-12-29)

A program that needs room in bank 0 can borrow the cache's last set of 40 sectors: 10 KB in one piece, A800-CFFF, on CP/M
3 6000-87FF; all but its last page, which is the function keys' (docs/CONSOLE.md). The GSX driver does (docs/GRAPHICS.md, with a picture).

1. NLINE, a byte at 2606 (B85ORG+6), says how many sectors the cache may keep: 159, on CP/M 3 79. Another value: an older BIOS, or it
   is lent already. Write 120 there, on CP/M 3 40 (CONMODE 7).
2. Write 40 zeros to 1F20 + the new number: those places are empty when they come back. Writes go to the disk
   at once, so nothing is lost.
3. The warm boot sets NLINE again (vdc.z80 CACHEB): nothing to give back. (Not in a build with LOWRES=0, where
   the GSX driver does not start either: the cache stays smaller until the next cold boot.)

One program at a time. CKLEND.COM (diagnostics disk) reads and writes files while it is lent.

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

### The CP/M loader (src/boot/loader.s, `make system`)

The system disk, `build/cpm22.d81`, is a normal CBM-DOS disk:

- **Boot sector**: the loader, without extra sectors.
- **`BIOS8502`**: a PRG file (src/boot/bios8502.s), loaded to 2200 in bank
  0 (`B85_LOAD`): the drive lights, the 1581's drive code, the 40-column note, and from 2600
  (`B85_ORG`) BIOS8502. Until v0.4 it was in the boot sector's extra
  sectors and in `CPM` too.
- **`CPM22.SYS`**: a PRG file, INIT_ORG (BA00) to the end of the
  resident BIOS: the BIOS's cold-boot part, CCP, BDOS, resident BIOS.
  It is one range because the cold-boot part sits just below the CCP.
  The loader loads it with the KERNAL's LOAD straight into bank 1
  (SETBNK 1: the KERNAL's bank 1 is 7Fh, all RAM). Any drive the KERNAL
  can load from works: 1541, 1571, 1581, SD2IEC.

- **The drive CP/M was started from is A:** (2027-01-01; the user's SD2IEC is device 9): the loader leaves the KERNAL's current device (FA) at FFF4, the
  BIOS's cold boot (STDEV) puts it in FDDEV. B: is drive 8 then; started from 8, or if the byte is 0, they are 8 and 9 as ever. `BOOT U9`,
  `RUN"CPM",U9`. After a reset, and REBOOT, the C128 looks on drive 8 by itself. CONFIG.INI's `[DRIVES] A=` still has the last word.
  The one-file programs may come from any CBM disk, so they ask for drive 8 first (an empty command) and take their own drive only if nobody answers.
- **`CPM`**: the same loader as a program (src/boot/cpmprg.s), the
  first file in the directory: `RUN"CPM"` (or `LOAD"CPM",8` and `RUN`,
  or shift+RUN/STOP) starts CP/M from BASIC, also from a disk or drive
  that can't boot. A `10 SYS7181` line at 1C01, then the same code as the boot sector's
  (src/boot/startcpm.inc, shared by both). It sets 1 MHz first, in case
  BASIC's FAST was on. If a file isn't there it prints
  `CP/M NOT LOADED` and returns to BASIC. Tested by `make shots`
  (build/cpmrun.d81 has no boot sector; VICE types `run"cpm"`), and by
  hand after FAST, on a JiffyDOS 1581.

- **CP/M as one program** (`cpm22.prg`, `cpm3.prg`, src/boot/onefile.s, 2026-12-27; the
  user: "it would contain the entire system ... this could then boot from
  drive m:, without a diskette"): 22.4K with BIOS8502 and CPM22.SYS in it,
  so `LOAD` and `RUN` from anything that can load a program is enough. It
  copies CPM22.SYS to bank 1 and goes on as `CPM` does.
  - **Without a diskette**: if the REU's M: is the start drive (`REU
    INSTALL`, or `REU BOOT ON`), the two drives change places: **A: is the RAM
    disk, M: is the disk drive** (8, if there is one), and the sign-on says so. The BDOS logs in A: at
    each warm boot, and CONFIG.INI, `$$$.SUB`, HELP and ZSDOS's path are on
    A:, so none of them had to change. SELDSK does it (diskdefs.z80 DSWAP);
    COLD decides (PRGFLG, set by the program). A start from the system disk
    never swaps.
  - Otherwise A: is drive 8 if there is one, else the drive the program
    came from; with no disk in it the BDOS says "Bad
    Sector" until there is one.
  - Programs tell the RAM disk by its DPB: no directory checksum (CKS 0).
    REU and TWDESK do.
  - `make shots` (onefile) runs the CP/M test from it on a disk without
    system files. CP/M 2.2 and ZSDOS (`make ZSYS=1 B=build/zsys
    build/zsys/cpm22.prg`).
  - **CP/M 3** (`cpm3.prg`, 34.7K, `-D CPM3=1`): CPM3.SYS's pages go to their
    places from the last one down, as they overlap the program. The same
    PRGFLG (BIOS+104) and swap, in bios3.z80; the BDOS's table of drives
    (DTBL) changes places too, or it would miss changed disks. CCP.COM is
    read from A:, so without a disk and an REU it asks for one and goes on
    at a key (the BDOS's error mode, SCB+4Bh, is FFh until then). M:'s CKS
    has bit 15 set there (GENCPM makes it 8080h), 0 on 2.2. Its test
    (cpm3/onefile) starts from drive 9: it does not fit a CP/M disk's spare
    tracks.

Then the loader:
1. **the VIC screen**: it calls BIOS8502's `vicmsg` (B85ORG+3: the boot
   sector has no room), which at its end copies BIOS8502's low part over
   the VIC's screen (0400). Booted on the 40-column screen (the KERNAL's
   `$D7` bit 7 clear), it first clears the VIC screen and writes a note
   that CP/M runs on the 80-column screen and to switch the monitor to
   the RGBI output, for about 2 s (120 of the KERNAL's ticks). Then,
   either way, the VIC is blanked (D011 bit 4) with a black border:
   CP/M uses the VDC only, and BIOS8502's 2 MHz disk commands would show
   garbage on it. Checked in VICE with `-40col -exitscreenshotvicii`;
2. sets SEI and CR = 3Eh;
3. sets PCRA-D and RCR (table above);
4. writes FFD0-FFFF;
5. jumps to enable_z80 (FFD0).

The common page FFD0-FFFF is laid out as CP/M 3's:

| Address | CPU | Code |
| --- | --- | --- |
| FFD0 | 8502 | enable_z80: SEI, CR = 3Eh, $D505 = B0h, NOP |
| FFDC | 8502 | return_z80: JMP BIOS8502 (each 8502 call starts here) |
| FFE0 | Z80 | enable_6502: DI, CR = 3Eh; FFE6: $D505 = B1h (B85CALL enters here), NOP |
| FFEE | Z80 | return_6502: first start: `LD (0FF02h),A` (CR = bank 1), `JP INITORG`; B85INIT then puts RET here |
| FFF9 | 8502 | RTI; the NMI, RESET and IRQ vectors point at it |

Each CPU stops right after its own $D505 write and continues there
when it gets the bus back. So the Z80 continues at FFED/FFEE, and the
8502 continues at FFDB/FFDC.

The CP/M side of a call is `B85CALL` (src/bios/b85.z80), copied to FD20
in the common area at cold boot. It writes the command to the mailbox at
FD08 and switches to a stack in the common area. It then sets CR = 3Eh
and points page 0/1 at bank 0, and calls FFE6. When the 8502 hands the
bus back, B85CALL points page 0/1 at bank 1 again and sets CR = 7Fh.
BIOS8502 does the command and returns through FFD0:

| Command | |
| --- | --- |
| 0 | nothing |
| 1 | read port $01 (CAPS LOCK) |
| 2, 3 | read, write a disk sector |
| 4 | start the REU's DMA |
| 5 | log a disk in (INQUIRE) |
| 6-9 | CBM files: open, read, write, close (CBM.COM) |
| 10 | a character to the printer |
| 11, 12 | RS-232: send, receive |
| 13 | call the code at 0D00, which a program put there (GSX's lines and boxes: docs/GRAPHICS.md) |
| 14 | call the code at the address in the mailbox (it copies itself down to 0800-0FFF) |

The parameters are at the top of src/boot/bios8502.s.

**Not yet**: CP/M-format boot disks. On a C128 CP/M 1571 disk, CP/M owns
every sector, so there is no CBM-DOS file for the KERNAL to load. The
loader will have to read `CPM22.SYS` from the CP/M directory, or from
reserved sectors.

## Console speed

5.1 times as fast as Commodore's CP/M 3 (1347 characters/s against
263 through the BDOS; 987 in colour mode; before the faster BDOS), `make speed`.
docs/SPEED.md has the tables, where the time goes and how it was
measured.

## Cold boot

The BIOS comes in two parts (`BIOSPART` in each module, assembled
together by src/bios/bios.z80):

- **Resident** at BIOS_ORG (E800): everything CP/M calls while it runs.
- **Cold-boot code** at INIT_ORG (BA00, in the TPA below the CCP):
  B85INIT, VDCINIT and the font
  builder with its tables, KBINIT, REUINIT with the REU detection, EBR
  handling, geometry and directory format, and their buffers (EBRBUF,
  HDRBUF, SECBUF). It runs once, may call the resident part, and is then
  overwritten by programs in the TPA.

Flow: the loader loads `CPM22.SYS` and starts the Z80 at COLD
(INIT_ORG). COLD runs B85INIT (B85CALL to the common area, RET at FFEE,
page 0/1 to bank 1), copies the bank 0 parts, runs VDCINIT and
KBINIT, prints the sign-on, checks that CCP and BDOS were loaded, copies them to
bank 0, puts `A:CONFIG BOOT` in the CCP's command buffer (docs/CONFIG.md), runs REUINIT and
jumps to GOCPM in the resident part, which writes page zero and enters the
CCP. Moving this code out of the resident BIOS saved about 1.7 KB
(2026-12-19).

## BIOS structure

- **Jump table**: the 17 CP/M 2.2 entries (BOOT, WBOOT, CONST, CONIN,
  CONOUT, LIST, PUNCH, READER, HOME, SELDSK, SETTRK, SETSEC, SETDMA,
  READ, WRITE, LISTST, SECTRAN).
- **Console**: src/bios/vdc.z80, 80-column VDC only (no 40-column
  VIC-II driver). Terminal: the ADM-3A / ADM-31 / Kaypro II set of
  Commodore's cxem.asm, plus its ESC ESC ESC colour sequence
  (docs/CONSOLE.md lists every code, against CP/M 3 and the ADM-31).
  ESC Q / ESC W (insert/delete a character) move the rest of the line
  with VDC block copies; ESC Q goes through VDC RAM 1020h (1820h for
  attributes), unused, since the VDC copies upwards only. Two modes,
  switched at run time by MODE.COM through the BIOS's 18th entry,
  CONMODE (docs/CONSOLE.md); `VDCATTR` in config.mk picks the one at
  cold boot. Each in 80 or 40 columns (40: pixel double, R0-R2, R22,
  R34-R35 from lacanoid/run64's rgb64; vertical registers kept).
  - **monochrome (default)**: VDC register 25 bit 6 (attribute
    enable) clear; the whole screen in register 26's colour; attribute
    RAM not written. One VDC write per character, half the scrolling
    work. PUTC is a JP that SETMOD points at PUTCM or PUTCA.
  - SETMOD clears the screen before it changes the registers, and takes the
    drive lights' 26th row away first: a new mode over the old cells and
    attributes showed garbage for a moment (the user, 2026-12-27).
  - **colour**: per-cell colour, blink, underline and half
    intensity in attribute RAM at 0800h. A second write per character.
  - Columns are NCOLS (80/40) and SCRSZ (25*NCOLS), not constants.
  - **Font**: with attributes off the VDC reaches only the set at 2000h
    (uppercase/graphics). So VDCINIT rebuilds 2000h-2FFF as ASCII
    (00-7F) plus reverse video (80-FF) by VDC block copy from the
    KERNAL's lower/upper case set at 3000h; the eight ASCII glyphs
    PETSCII lacks are bitmaps in vdc.z80. Both builds use this font
    (alternate-set bit 0). In monochrome reverse video is bit 7 of the
    character; in colour it is the attribute's reverse bit, and 80-FF are
    free for fonts. It relies on the KERNAL having loaded its fonts into the
    VDC, which it does at reset.
  - **Colours**: `ESC ESC ESC c`, c = 20h+n character colour, 30h+n
    background, n the VDC's RGBI value. From the CP/M 3 sources, not a
    manual: cxem.asm hands c to FR$color, which its colour keys
    (A0h-EFh, Programmer's Reference Guide) reach as 20h-6Fh, and the
    logical colour table in cxkycode.asm is the identity. (A comment
    there says 50h-7Fh; the code says otherwise.)
- **Keyboard**: src/bios/kbd.z80, interrupt driven like the KERNAL's,
  so keys typed while a program is busy are kept. Matrix: CIA1
  port A (DC00) drives columns 0-7, VIC D02F bits 0-2 the C128's extra
  columns 8-10, CIA1 port B (DC01) reads the rows; key = column*8 + row,
  CP/M 3's numbering. New key-downs and auto-repeat go into a 16-byte
  type-ahead buffer.
  - **The interrupt:** CIA1 timer B, which KBINIT starts at about 60 Hz
    and lets interrupt the Z80 (ICR 82h).
  - **Its handler:** IM 2 as CP/M 3: I = FCh, the table FC00-FD00 all
    FDh (any vector byte the bus gives), JP KINT at FDFD. KINT
    acknowledges CIA1 (and the VIC), switches to its own stack, scans
    once, and returns with EI / RETI.
  - **CONST and CONIN** only read the buffer.
  - **The VIC raster interrupt:** KBINIT switches it off, as all sources
    share the IRQ line.
  - **8502 calls:** B85CALL runs with interrupts off, since bank 0 is
    mapped and the handler is in bank 1. It turns them back on only if
    B85IEN = 1. KBINIT sets B85IEN, and KINT holds it at 0 while it
    runs. It is a flag rather than `LD A,I`, which on the NMOS Z80
    reads IFF2 wrong when an interrupt is taken during it.

  Why timer B and not timer A: the C128
  KERNAL takes its 60 Hz interrupt from the VIC raster and uses timer A
  for fast serial, and VICE shows timer A stopped after the boot
  (CRA = 08h). CP/M 3 ticks its keyboard on timer B too. Our own table, 2 bytes a key (unshifted,
  shifted); CTRL+letter and CAPS LOCK computed, CTRL for the missing
  ASCII characters as CP/M 3 (CTRL : { ; } = ~ pound ` / \ <- DEL).
  CAPS LOCK is not in the matrix: it is bit 6 of the 8502's own
  processor port ($01, 0 = locked), which the Z80 cannot read. KPOLL
  reads it every 8th tick through CAPSRD: the Z80 hands the bus to the
  8502, which copies $01 to a mailbox and hands it back (each CPU
  resumes after its own $D505 write), as CP/M 3 does with ?fun65. The
  BIOS provides CAPSRD in src/bios/b85.z80 (BIOS8502 command 1);
  kbdtest has its own, served by src/boot/kbdboot.s. The C= key sends
  nothing by itself; with P, C, V, X see docs/CONSOLE.md.
  Cursor keys send the WordStar keys, INST/DEL ^H, RUN/STOP ^C. Function
  keys, HELP, CLR/HOME and ALT type what CONFIG.INI or MODE KEY gave them
  (docs/CONSOLE.md "Function keys").
- **Disks**: DPH/DPB tables (src/bios/diskdefs.z80); the 1581 driver
  with DEBLOCK (src/bios/fd1581.z80); sector I/O through BIOS8502
  commands 2 and 3 and the KERNAL, as fast8502.asm does
  (docs/STORAGE.md "1581"). Two things learned on the way:
  - With CR = 00h (KERNAL in) the 8502 reads ROM at FC00-FFFF, not the
    common RAM: BIOS8502 copies the mailbox (and the sector to write
    from FE00) before it switches the KERNAL in. Writes go through to
    the RAM.
  - The KERNAL's serial code ends each byte with CLI. BIOS8502 masks
    CIA1 timer B (the Z80's tick) while the KERNAL runs and sets the
    timer up again on the way out, as CP/M 3 does.
- **REU**: src/bios/reu.z80, CP/M 3's layout (docs/STORAGE.md).

