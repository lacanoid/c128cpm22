# Storage: disk parameters, hard disks, REU RAM disk

CP/M 2.2's BDOS sees every drive as 128-byte records described by a Disk
Parameter Block (DPB); the BIOS maps records to the device. Limits:
16 drives, 8 MB a drive. Code: `src/bios/diskdefs.z80`,
`src/bios/reuebr.z80`.

## DPB rules used here

- BLS 1K is only legal while DSM < 256.
- EXM: 1K: 0; 2K: 1 (DSM<256) / 0; 4K: 3 / 1; 8K: 7 / 3; 16K: 15 / 7.
- Allocation vector (ALV) = DSM/8 + 1 bytes of RAM per drive, taken from
  the TPA. Directory blocks are marked in AL0/AL1 from the top bit down.
- **CKS = 0** for every fixed medium (hard disk, REU): no checksum
  vector, no media-change check.

## Drive letters (diskdefs.z80 DRVTAB)

| Drive | What |
| --- | --- |
| A:, B: | 1571 (floppy DPHs to come with the disk code) |
| C:, D: | hard-disk partitions, `NHDPART` of them (config.mk: 2 by default, up to 4 for C:-F:) |
| M: | REU RAM disk, enabled by `REUINIT` when its partition is found |

## Hard-disk partitions

One DPB for all partitions: 256 records/track (32 KB), 256 tracks, OFF 0,
4K blocks, DSM 2047 (the 8 MB maximum), 1024 directory entries (8 blocks,
AL0 FFh), EXM 1, CKS 0. ALV 256 bytes per partition.

Device sectors are 512 bytes (4 records):
`LBA = partition base + track*64 + sector/4`, offset `(sector AND 3)*128`,
through the same deblocking code as the MFM floppies. Partition base LBAs
are in `HDBASE` (16384 sectors per partition).

Device options: IEC devices (CMD HD, SD2IEC, the Ultimate's drive
emulation) reuse the 8502 serial path with block commands; expansion-port
storage is faster but must be checked for C128-mode support.

## REU RAM disk and the EBR

The REU is shared with C64-mode software through **sonido64/xdos64's
EBR** (expansion boot record): `refs/sonido64/docs/XDOS.md`, sections
"Partitions" and "The EBR"; code in `refs/sonido64/xdos/xdos64.s`
(`rx_mount`, `rx_pfind`, `rx_tabin`). The REU keeps its contents through
a reset (not power-off), so C64 mode and CP/M can hand data back and forth.

### The EBR (version 3)

The REU's **last page** (last bank, page FF):

| Offset | What |
| --- | --- |
| 0 | "XEBR", then version 3 |
| 5 | next free page in XDOS's partition (page, bank) - xdos64's |
| 7 | RX_RES - xdos64's |
| 8 | swap frames - xdos64's |
| 16 | 4 partitions x 16 bytes: name (12 bytes, 0 after it if shorter, first byte 0 = none), first page (page, bank), last page (page, bank), last included |
| 80 | 7 blocks x 24 bytes - xdos64's |

A range reaching the REU's end gives up its last page to the EBR (xdos64
stores XDOS's default as 00:00-FE in the top bank). At most 4 partitions,
no overlaps. REU size is found as sonido64's `det_reu` does: write each
bank's number to its first byte from bank 255 down, read back from 0 up,
restore every byte.

### What CP/M does with it

- Looks for the partition named **`CPM`**.
- **Never writes an existing EBR.** If there is no EBR at all and
  `EBRAUTO = 1`, it writes a new one with xdos64's default (XDOS = the top
  bank, 00-FE) plus `CPM` = banks 00 .. min(last-1, 127). xdos64 then
  keeps that table (it uses the EBR's table unless given a command line),
  and starts its own blocks empty (RX_RES 0).
- If the EBR has no `CPM` partition: no M:. Add one from C64 mode, e.g.
  `XDOS64 REU:XDOS 07,CPM 00 06` (512K REU). The command line replaces
  the whole table, so always list CPM in it.

### Layout inside the partition

- 8 KB tracks: SPT 64 records, at most 1024 tracks (8 MB).
- **Track 0 = system track (OFF 1)**: record 0 = format header
  (`CP/M 2.2 RAMDISK`, base, tracks, DSM, DRM); records 1.. = CCP+BDOS
  image for warm boot.
- At cold boot the header is compared with the partition's current
  geometry; if it differs (new partition, moved, resized) the directory
  is filled with E5h, then the header written (last, so an interrupted
  format is redone).
- Record address = partition base + (track*64 + sector) * 128.

### Geometry by partition size

Data tracks DT = tracks - 1:

| DT | Block size | Directory | EXM |
| --- | --- | --- | --- |
| up to 32 (256K) | 1K | 64 entries (AL0 C0) | 0 |
| up to 256 (2M) | 2K | 256 entries (AL0 F0) | 1 if DSM<256, else 0 |
| more (to 8M) | 4K | 512 entries (AL0 F0) | 1 |

Examples (checked with a Python model of PSETUP):

| Partition | Tracks | BLS | DSM | EXM | DRM | ALV | Data |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 128K REU, bank 0 | 8 | 1K | 55 | 0 | 63 | 7 | 56K |
| 512K, banks 00-06 | 56 | 2K | 219 | 1 | 255 | 28 | 440K |
| 2 MB, 00-1E | 248 | 2K | 987 | 0 | 255 | 124 | 1976K |
| 16 MB, 00-7F | 1024 | 4K | 2045 | 1 | 511 | 256 | 8184K |

ALV is reserved at its worst case (256 bytes).

### Transfers

As CP/M 3 (`refs/c128cpm/cpm/cxramdsk.asm`): the Z80 sets the REU's
registers with OUT (C128 address, REU address, length), the 8502 fires
the command, and the DMA goes to the bank the 8502 has mapped (bank 0).
With CP/M in bank 1, data goes through the common buffer (FE00) and is
copied with LDIR. `REUGET` / `REUPUT` hide this:
`HL` = C128 address, `A:D:E` = REU bank/page/low, `BC` = length.
