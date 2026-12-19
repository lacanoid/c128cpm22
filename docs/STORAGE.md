# Storage: disk parameters, hard disks, REU RAM disk

CP/M 2.2's BDOS sees every drive as 128-byte records described by a Disk
Parameter Block (DPB); the BIOS maps records to the device. Limits:
16 drives, 8 MB a drive. Code: `src/bios/diskdefs.z80`,
`src/bios/fd1581.z80`, `src/bios/reuebr.z80`.

## DPB rules used here

- BLS 1K is only legal while DSM < 256.
- EXM: 1K: 0; 2K: 1 (DSM<256) / 0; 4K: 3 / 1; 8K: 7 / 3; 16K: 15 / 7.
- Allocation vector (ALV) = DSM/8 + 1 bytes of RAM per drive, taken from
  the TPA. Directory blocks are marked in AL0/AL1 from the top bit down.
- **CKS = 0** for every fixed medium (hard disk, REU): no checksum
  vector, no media-change check. Floppies: CKS = (DRM+1)/4.

## Drive letters (diskdefs.z80 DRVTAB)

| Drive | What |
| --- | --- |
| A:, B: | 1581, devices 8 and 9 (`fd1581.z80`); the 1571 format comes later |
| C:, D: | hard-disk partitions, `NHDPART` of them (config.mk: 2 by default, up to 4 for C:-F:) |
| M: | REU RAM disk, enabled by `REUINIT` when its partition is found |

## 1581 (A:, B:)

The system disk is a 1581 disk that is both a CBM-DOS disk and a CP/M
disk: the C128 boots it (boot sector, BIOS8502, `CPM22.SYS` as CBM
files), and CP/M has the rest. Made by `tools/mkd64.py --cpm1581`.

| DOS tracks | What |
| --- | --- |
| 1-2 | CP/M's system tracks (OFF 4): boot sector + BIOS8502 on track 1, then `CPM22.SYS` (and later a CCP+BDOS image for warm boot) |
| 3-39, 41-80 | the CP/M data area: 154 CP/M tracks |
| 40 | CBM-DOS header, BAM, directory: skipped by CP/M |

The data area is marked used in the BAM and covered by two 1581
partition entries (type CBM, "CP/M AREA 1" = tracks 3-39, "CP/M AREA 2"
= 41-80), so neither a CBM-DOS save nor a validate touches it.

Sector mapping: CP/M 3's (cxdisk.asm `c1581$adj`, a CP/M track is half a
DOS track), on the DOS's 256-byte logical sectors, which the DOS maps
to the 512-byte physical ones:

    DOS track  = t/2 + 1, plus 1 from track 40 on     (t = CP/M track, 0-157)
    DOS sector = (t AND 1)*20 + record/2, offset (record AND 1)*128

DPB: SPT 40, 2K blocks (BSH 4, BLM 15, EXM 0), DSM 384 (770 KB),
DRM 255 (4 directory blocks, AL0 F0h), CKS 64, OFF 4. ALV 49 bytes,
CSV 64 bytes a drive.

How it differs from CP/M 3's 1581 format: CP/M 3 uses OFF 0 and skips
only the half of track 40 that holds the CBM directory, so its CP/M
directory sits on DOS track 1, where the boot sector must be. A CP/M 3
1581 disk can't boot this system; reading one (auto-detected by its
directory) is left for later.

I/O: the BIOS deblocks with DRI's algorithm (Alteration Guide) on
256-byte host sectors, using the common buffer FE00 as the host
buffer. BIOS8502 command 2/3 reads/writes one DOS sector through the
KERNAL: channels 15 and 2 ("#") stay open, `U1 2 0 t s` / `B-P 2 0` +
256 bytes + `U2 2 0 t s`, then the error channel. So any drive the
KERNAL can address with block commands works, at the KERNAL's speed
(fast serial on a 1571/1581). The burst commands CP/M 3 uses (`U0`) are
the way to make it faster.

## Commodore's CP/M 3 1541 format (tools/cpm3d64.py)

For tests against CP/M 3 (`make speed`), tools/cpm3d64.py lists, reads
and adds files on Commodore's C128 CP/M 3 disks in the 1541 format
(cxdisk.asm `dpb$c128$SS`: 1K blocks, DSM 169, 64 directory entries,
OFF 0, 8-bit block numbers). The routine that maps its sectors
(`FR$trk$sect`) is not in the sources we have, so the layout was read
off the 28 May 87 system disk, by finding its files' sectors in the
image:

- 256-byte logical sectors run through DOS tracks 1-35 in order;
- in a track, position i is sector `5*i mod (sectors on the track)`,
  starting again at sector 0 on each track;
- track 1's positions 0 and 1 (sectors 0 and 5: the boot sectors) and
  track 18's position 0 (sector 0) are left out: 680 sectors, 170
  blocks.

Checked: CCP.COM, KEYFIG.COM, FORMAT.COM and HELP.HLP (82K, most of the
disk) read back byte for byte equal to copies extracted by other means
(refs/c128cpm/releases). The 1571 double-sided format (2K blocks)
should be the same per side; not worked out yet.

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
