# Commodore's C128 CP/M 3: how it works

What is specific to Commodore's CP/M 3 for the C128, as far as this
project has read it in the sources or checked it on real disk images.
It is the hardware reference for our BIOS and the system we compare
against. Our own choices are in DESIGN.md, STORAGE.md and CONSOLE.md;
this page links to them where they go deeper.

## Which CP/M 3

Two versions are used here, and they are not the same build:

| What | Where | Date |
| --- | --- | --- |
| BIOS sources (`cx*.asm`, `fast8502.asm`, `cxequ.lib`) | `refs/c128cpm/cpm` (github.com/csoren/c128cpm, docs/REFERENCES.md) | `cxequ.lib` says 04 May 98; other files carry 1984-86 dates |
| a binary built from them, `cpm+128.d71` | `refs/c128cpm/releases` | the "cpmfast" release (Linards Ticmanis) plus Kerberos SRAM support |
| Commodore's boot disk, for comparisons | `disks/28may87-1.d64` (zimmers.net; git-ignored) | 28 May 87 |

The source tree is a later, patched version of Commodore's BIOS (1581
support switched on with `use$1581`, 80-column speedups). Where this
page describes the sources, the 28 May 87 binary may differ in detail.
What was checked on that disk is marked so.

## The system's shape

- **Banked CP/M 3** (`banked equ true`). The BDOS and most of the BIOS
  run in **bank 0**. The TPA is in **bank 1**, where page zero is RAM
  (bank 0 has the Z80 ROM at 0000-0FFF). This gives a TPA of about
  58-59 KB, against our 52.25 KB.
- **Common memory** is the top 8 KB in the MMU's RCR. CP/M 3 switches
  to 4 KB while it copies the CCP. The common area has the same layout
  as ours: the IM 2 table at FC00, the parameter block at FD00,
  `JP int` at FDFD, the disk buffer at FE00, and the switch routines at
  FFD0-FFFF. The MMU values are in DESIGN.md, "MMU values used by
  CP/M 3".
- **Bank 0's low memory** (`cxequ.lib`):

| Address | What |
| --- | --- |
| 0000 | the Z80 ROM |
| 1000 | VIC colour memory (with I/O), and the key tables (3 x 256 bytes) |
| 1400 | the 40-column screen: an 80 x 25 virtual screen, 4000 bytes |
| 2400 | bank parameters |
| 2600 | BIOS8502 (1.5 KB) |
| 2C00 | the VIC screen |
| 4000 | free from here |
| E000 | the CCP copy, for warm boot (0C80h bytes) |

## Boot and warm boot

- The boot sector loads the loader. The loader loads `CPM+.SYS`, which
  GENCPM builds from the banked BDOS (`bnkbdos3.spr`, `resbdos3.spr`)
  and the linked BIOS.
- **Cold boot** (`?ldccp`, cxio.asm): reads **CCP.COM from the disk**
  to 0100h with a multi-sector read, then copies it to bank 0 at E000.
  CCP.COM has to be on the boot disk.
- **Warm boot** (`?rlccp`): sets common memory to 4 KB and copies 0C80h
  bytes from bank 0's E000 back to 0100h, so it never touches the disk.
  - Our warm boot does the same with the CCP and BDOS, 5.5 KB to bank
    0's E000 (src/bios/bios.z80, SYSCPY). Our CCP is not a file, and
    the BDOS is not banked.

## BIOS8502: the 8502's half

The Z80 calls the 8502 through the parameter block at FD00 (`vic$cmd`
at FD01, then drive, track, sector, count, data) and the switch
routines. fast8502.asm's command table (`iotbl`):

| Cmd | What |
| --- | --- |
| -1 | reset the C128 |
| 0 | initialize the 8502 (IRQ/BRK/NMI vectors, PAL/NTSC) |
| 1 / 2 | read / write a sector (KERNAL `U1`/`U2`, 1541 speed) |
| 3 / 4 | set up a fast (burst) read / write: 1571 and 1581 |
| 5 | test the drive and disk type (burst INQUIRE) |
| 6 | query the disk's format (burst QUERY) |
| 7 | print a character |
| 8 | format a disk |
| 9 | jump to user code (address in count/data) |
| 10 / 11 | RAM disk (REU) read / write: starts the DMA |
| 12 | printer status |
| 13 / 14 | read / write the processor port $01 |
| 15 | copy the ROM characters to VDC RAM |

- Drives are bits of `vic$drv`: bit 0 = device 8 ... bit 3 = device 11.
  Bit 7 picks unit 1 of a dual drive. Each device opens its own data
  and command channels.
- BIOS8502 sets CR to 3Eh on exit and turns CIA1's timer B interrupt
  back on before it returns to the Z80.
- Our BIOS8502 (src/boot/bios8502.s) has its own, smaller command set:
  0 nothing, 1 read port $01 (CAPS LOCK), 2/3 read/write a DOS sector
  (burst, or `U1`/`U2`), 4 REU DMA, 5 INQUIRE. Its mailbox is at FD08,
  because our IM 2 table uses FD00.

## Interrupts and the keyboard

- **IM 2**, I = FCh, the table points to FDFD (`JP ?sysint`, cxintr.asm).
  CIA1 **timer B** drives it. Without a 6551, the interrupt is also the
  **software RS232** on the user port, so timer B runs at 3 times the
  baud rate: cxio.asm's baud table holds the timer value and how many
  ticks go between keyboard steps (`int$rate`). With no baud rate set,
  6818 cycles, about 150 Hz.
- **The keyboard is scanned in the interrupt**, as a state machine
  (`key$scan$state`) spread over ticks. Raw key codes go into an 8-key
  buffer (`key$buffer`). CONIN and CONST (`?kbin`, `?kbstat`) read from
  it and translate through the key tables. CP/M 3 does not poll.
  - Our KINT scans the whole matrix every tick, at about 60 Hz, into a
    16-byte type-ahead buffer (src/bios/kbd.z80).
  - Why CP/M 3 still loses keys when you type fast, as the user saw, is
    not worked out. The short buffer and the scan spread over many
    ticks are candidates.
- Key tables: pointers `key$tbl` and `fun$tbl` in the parameter block.
  The tables are in bank 0 at 1000h; function key strings and colours
  also have tables. KEYFIG.COM edits them. CAPS LOCK is read from the
  8502's port $01, as ours.
- **Clock**: `?time` reads CIA1's time-of-day clock (BCD, AM/PM turned
  into 24 hours) into the SCB's `@hour`, `@min` and `@sec`.

## Console

- **Two screens**: the VDC's 80 columns and the VIC's 40. The 40-column
  screen is a window on an 80 x 25 virtual screen in bank 0 that follows
  the cursor (`stat$enable` bit 6 turns that off). Ours uses the VDC
  only and makes 40 columns on the VDC itself (CONSOLE.md, MODE.COM).
- **Status line**: line 25 belongs to the system, for disk status and
  messages (cx80.asm). The 24 lines above it are the terminal.
- **Emulation**: ADM-31 / ADM-3A / Kaypro codes, colours with ESC ESC
  ESC (cxem.asm). A VT-100 emulation, cxvt.asm, exists but is off
  (`use$vt100 equ false`). CONSOLE.md compares the codes with ours and
  with the real ADM-31.
- **Character devices** (`@ctbl`): KEYS, 80COL, 40COL, PRT1 and PRT2
  (serial-bus printers on devices 4 and 5), 6551, RS232 (the software
  UART). DEVICE.COM assigns them.
- Measured speed, 80 columns: 263 characters a second, against ours at
  about 1000 (SPEED.md).

## Disks

### Drives

`@dtbl` (cxext.asm):

| Drive | What |
| --- | --- |
| A:-D: | disk devices 8-11 |
| E: | A:'s drive again, with a different disk. On a one-drive system this lets PIP copy between two disks (`PIP E:=A:FILE`). Switching between A: and E: rings the bell, shows "Insert Disk E in Drive A" on the status line, waits for RETURN and logs the disk in again (`drive$A$E`) |
| M: | the RAM disk on an REU |
| H: | an external system over RS232, only in an EXTSYS build |

Ours: A: and B: are on devices 8 and 9, or any others set with MODE
DRIVE. There is no E:. Hard-disk partitions are C: and D:, and M: is
the REU (STORAGE.md).

### Finding the format at login

`login$154X` (cxdisk.asm) asks BIOS8502 command 5, the burst INQUIRE,
and goes by its status byte:

1. Bits 2-3 both set: not a fast drive, so a **1541**. The disk is
   read as a Commodore GCR disk.
2. Bit 7 set: not a Commodore disk: an MFM disk on a 1571 (CP/M 3
   knows Kaypro, Osborne, Epson, IBM-8 and a few other formats; not
   covered here).
3. Bits 4-5 = 10 (512-byte sectors): a **1581**.
4. Otherwise a GCR disk, on a 1541 or 1571. Track 1 sector 0 is read:
   - it starts with `CBM` and ends with FFh: **C128 double-sided**;
   - it starts with `CBM` only: **C128 single-sided**;
   - no `CBM`: a **C64 CP/M 2.2** disk.

We use the same INQUIRE to tell a 1571 from a 1581 (src/bios/fd1581.z80,
FDLOGIN). Single-sided 1541 disks, C64 disks and MFM disks are not supported.

### The DPBs

All have OFF 0 except the C64 one. The sizes are from cxdisk.asm's
`dpb` macros:

| Format | Sector, SPT | Tracks | Block | Directory | Size |
| --- | --- | --- | --- | --- | --- |
| C128 single-sided (1541) | 256-byte sector, 1 a track | 680 | 1K | 64 | 170K |
| C128 double-sided (1571) | 1024-byte sector, 1 a track | 340 | 2K | 128 | 340K |
| C64 CP/M 2.2 | 256, 17 a track | 34 | 1K | 64 | 136K, OFF 3 |
| 1581 | 1024, 5 a track | 159 | 2K | 128 | 720K |

- The 1541 and 1571 formats tell CP/M there is one sector a track and
  use the "track" as a sector number counting through the whole disk.
  The BIOS maps it to a DOS track and sector, so all 17-21 sectors of
  every track are used.
- In CP/M records, the double-sided DPB is SPT 8, BSH 4, BLM 15, EXM 1,
  DSM 169 (8-bit block numbers), DRM 127, AL0 C0h, CKS 32. That is what
  our DPB1571 uses.

### The GCR layouts (1541 and 1571)

The sector map (`FR$trk$sect`) is not in our sources. It was worked
out from disk images (tools/cpm3d64.py):

- Logical 256-byte sectors run through DOS tracks 1-35 in order. In a
  track, position i is DOS sector `5*i mod n`, where n is the number of
  sectors on the track, starting at sector 0 each time.
- Left out: track 1's positions 0 and 1 (sectors 0 and 5, the boot
  sectors) and track 18's position 0 (sector 0, the CBM directory
  header). That leaves 680 sectors a side.
- **Double-sided**: side 1 repeats this on DOS tracks 36-70, leaving
  out track 36's positions 0 and 1 and track 53's position 0. Logical
  sectors 680-1359 are on side 1.
  - Checked on `cpm+128.d71`: its KEYFIG.COM and HELP.HLP equal the
    28 May 87 1541 disk's.
  - Our 1571 driver reads and writes this format. CP/M 3 types and
    writes files on a disk ours wrote, and the other way round
    (2026-12-19).
- In a burst command to a 1571 the track for side 1 is 36-70, the DOS
  track number. Tracks 1-35 plus the side bit read the wrong data.
- A burst read of a whole 1571 track sends the sectors in **skew-5
  order**, not 0, 1, 2: page k of what comes in is sector `5k mod n`.
  This was found while building our disk cache. The 5-skew layout and
  the drive's order agree, which is likely why Commodore chose it.

### 1581

CP/M 3's map (`c1581$adj`): a CP/M track is half a DOS track, on the
DOS's 256-byte logical sectors. Only the half of track 40 with the CBM
header, BAM and directory is skipped. OFF 0 puts CP/M 3's own
directory on DOS track 1, so CP/M 3 1581 disks don't carry a boot
sector. Ours uses the same map with OFF 4 and all of track 40 skipped
(STORAGE.md, "1581").

### Burst I/O

- CP/M 3 reads and writes 1571/1581 sectors with the burst commands:
  `U0` + command + track + sector + count on channel 15. The data then
  moves over the fast serial line: the CLK line is toggled, CIA1's SDR
  is read and the ICR waited on.
- If `$0A1C` bit 6 stays clear after the command, the drive is not
  fast, so the 1541 path (`U1`/`U2`) is used.
- Our version and its findings: docs/DESIGN.md and
  src/boot/bios8502.s. Our burst I/O reads whole tracks into a bank 0
  cache. CP/M 3 reads with a multi-sector count.

### RAM disk M:

From cxramdsk.asm:
- It starts at REU address 0, sized 128K or 512K: CP/M 3 never uses
  more.
- A directory label is the format key.
- Transfers go through the common buffer, and the 8502 starts each
  DMA.

Ours uses the same layout, and each system reads what the other wrote
(STORAGE.md, "REU RAM disk M:").

## Extensions to the BIOS

- **USERF** (BIOS entry 30, `?user`, cxio.asm), A = function:

| A | What |
| --- | --- |
| 0 | read bank 0 memory at DE into C |
| 1 | write C to bank 0 memory at DE (refused for 0000-0FFF and FF00-FFFF) |
| 2 | scan the keyboard (`?kyscn`) |
| 3 | call a ROM function (L = its number) |
| 4 | call a BIOS8502 function (L = its number) |
| 5 | read the MMU's mode register D505 into A |
| other | the version number in HL |

- Our CONMODE is BIOS entry 18, which is CP/M 3's CONOST slot. Moving
  it to USERF's slot 30 would keep CP/M 3 programs from calling it by
  mistake. That is not done yet; our programs already look there too
  (src/test/cpm/c128.inc: CONMODE at BIOS+90, 'C128' at BIOS+99), and
  on Commodore's CP/M 3 they say they need our BIOS (checked in VICE
  with XDIR and CKMOUSE, 2026-12-20).
- **The SCB** (System Control Block, cxscb.asm) is at FE00 in the
  BDOS's bank. It holds the redirection vectors (`@civec` etc.), page
  mode, the date (days since 1 Jan 78) and the time, the error mode,
  and the multi-sector count. CP/M 2.2 has no SCB.
- **The parameter block** at FD00 also holds the sound, colour and
  function-key table pointers, the RS232 settings and buffer, and the
  keyboard state.

## What we take from it, and what not

| Part | CP/M 3 | Ours |
| --- | --- | --- |
| TPA | bank 1, about 59 KB (banked) | bank 1, 52.25 KB (flat CP/M 2.2) |
| Common area FC00-FFFF | IM 2 table, parameters, FE00 buffer, switch routines | the same layout, mailbox at FD08 |
| Warm boot | CCP from bank 0's E000 | CCP + BDOS from bank 0's E000 |
| Keyboard | interrupt state machine, 8 keys, ~150 Hz timer | whole scan every tick, 16 keys, 60 Hz |
| Screen | VDC 80 and VIC 40 (virtual screen), status line | VDC only, 80 or 40 columns, 25 lines |
| 1571 | C128 single- and double-sided, C64, MFM | C128 double-sided only |
| 1581 | OFF 0 | OFF 4, bootable |
| Disk speed | burst, multi-sector | burst, sector cache in bank 0, 2 MHz during I/O |
| REU | M:, 128K/512K | M:, the same layout; larger ones (to 4 MB) in ours |
