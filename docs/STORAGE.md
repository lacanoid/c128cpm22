# Storage: disk parameters, hard disks, REU RAM disk

CP/M 2.2's BDOS sees every drive as 128-byte records described by a Disk
Parameter Block (DPB); the BIOS maps records to the device. Limits:
16 drives, 8 MB a drive. Code: `src/bios/diskdefs.z80`,
`src/bios/fd1581.z80`, `src/bios/reu.z80`.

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
| A:, B: | 1581 or 1571: A: is the drive CP/M was started from, B: drive 8; started from 8 they are 8 and 9 (`fd1581.z80`; MODE DRIVE changes them); on a 1581 our format or CP/M 3's |
| C:, D: | hard-disk partitions, `NHDPART` of them (config.mk: 0 for now, up to 4 for C:-F:): no driver yet, so none are built in until there is one |
| M: | REU RAM disk in CP/M 3's layout, there when the REU has a `CPM` partition or 64K or more free for one (below, "The EBR") |

## 1581 (A:, B:)

The system disk is a 1581 disk that is both a CBM-DOS disk and a CP/M
disk: the C128 boots it (boot sector; BIOS8502, `CPM22.SYS` as CBM
files), and CP/M has the rest. Made by `tools/mkd64.py --cpm1581`.

| DOS tracks | What |
| --- | --- |
| 1-2 | CP/M's system tracks (OFF 4): boot sector, then the files `CPM`, `BIOS8502`, `CPM22.SYS` |
| 3-39, 41-80 | the CP/M data area: 154 CP/M tracks |
| 40 | CBM-DOS header, BAM, directory: skipped by CP/M. `CPM22.SYS` goes on in sectors 20-39 when tracks 1-2 are full |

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
1581 disk can't boot this system, but it can be used on A: or B:.

**CP/M 3's 1581 disks** (later CP/M 3 versions, cxdisk.asm `dpb$1581`,
`c1581$dir$trk` = 39): at login the BIOS reads the CBM directory
(40/3); a disk without our "CP/M AREA" partitions is CP/M 3's
(`FDL3`). Its DPB: SPT 40, 2K blocks, DSM 396, DRM 127 (AL0 C0h), CKS
32, OFF 0. Its map: CP/M track t, plus 1 from track 78 on, is half of
DOS track (that)/2 + 1, so only DOS track 40's first half (logical
sectors 0-19: header, BAM, directory) is skipped. Checked in VICE
(2026-12-19, `make shots`: cpm3disk): our CP/M lists, types, writes
(PIP [V]) and STATs one made by `cpmimg format -3`; Commodore's CP/M 3
(28 May 87) lists and types it, writes to it, and types what ours
wrote.

## cpmimg (tools/cpmimg.c): CP/M files from the host

`make cpmimg` builds `build/cpmimg`, plain C99. It lists, copies out,
copies in, erases and formats CP/M files on our 1581 disks and on
Commodore's CP/M 3 1541 (.d64), 1571 (.d71) and 1581 (.d81) disks:

    cpmimg IMAGE [dir [PATTERN...]]
    cpmimg IMAGE get [-t] PATTERN...           (to the current directory)
    cpmimg IMAGE put [-t] [-u N] FILE[=NAME.EXT]...
    cpmimg IMAGE era PATTERN...
    cpmimg IMAGE format [-3] [NAME]            (-3: CP/M 3's 1581)

The format comes from the image's size; a .d81 is ours when it has the
"CP/M AREA" partitions. `-t` converts text (LF and CR LF, ^Z). Patterns
take `*`, `?` and a user number (`3:*.COM`). A new GCR disk gets a CBM
header saying every sector is used, as CP/M 3's FORMAT writes.
tests/test_cpmimg.py checks it against mkd64.py and cpm3d64.py.

I/O: the BIOS deblocks with DRI's algorithm (Alteration Guide) on
256-byte host sectors, using the common buffer FE00 as the host
buffer. BIOS8502 commands 2 and 3 read and write one DOS sector: from the sector
cache in bank 0 if it is there, else from a 1581 by our own code in the drive, from
a 1571 by burst (`U0`), and written by burst (docs/SPEED.md). A drive without burst
gets `U1` / `U2` through the KERNAL, so any drive with block commands works.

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
(refs/c128cpm/releases). The 1571 double-sided format (2K blocks) is
the same on each side, side 1 on DOS tracks 36-70; our 1571 driver
uses it (docs/CPM3.md, "The GCR layouts").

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

**SD2IEC**: the driver's design is in [SD2IEC.md](SD2IEC.md) (2027-01-02). What follows is about a hard disk in a big
file on one (the user, 2026-12-27: on real hardware, probably without a REU; not built). From the firmware's README,
nothing tried:
- A **.DNP image** (up to 16 MB, so an 8 MB partition fits) is the best fit:
  U1/U2 work on mounted images, 256 bytes at a time (the README says it of
  D64 and means all image types unless noted), as our 1581 path before burst.
- A plain file: `P` seeks in one, but the README does not say that one can
  be both read and written at random. REL files are partial. Avoid.
- Raw sectors of the card (`DR`/`DW`, 512 bytes): possible, dangerous to
  the FAT file system on it.
- **Speed**: no burst in the standard firmware; a fork has C128 fast serial
  patches (state unknown). It does not run drive code, it only imitates
  loaders it knows, so our drv1581.s can't work there. That leaves JiffyDOS
  (in the C128's KERNAL, or its protocol in BIOS8502) and the sector cache,
  which is in the C128's own memory.
- **The user's**: firmware 1.0.0atentdead0, no JiffyDOS in the C128
  (2026-12-27). So the KERNAL would be slow; the plan is to speak JiffyDOS's
  serial protocol from BIOS8502 ourselves, no ROM needed. It can be tested in
  VICE against a drive with a JiffyDOS ROM (roms/JiffyDOS_1581.bin).
- **As it is, it may work with cpm22.d81 mounted** (2026-12-29): with every drive taken for one without burst from the start, CP/M starts from a
  1581 in VICE through U1 alone, and passes the whole read and write test (cpmtest.d81) through U1 and U2. Again 2027-01-01, CP/M 3 too: it starts and copies to a second such drive. VICE's own drive without drive emulation (`-trapdevice8`) shows rubbish; that is VICE's shortcut, not a test.
- VICE has no SD2IEC, as far as we know: the image and the U1/U2 code can be
  tried there on a CMD HD, the speed only on the real thing.

## REU RAM disk M: (src/bios/reu.z80)

Up to 512K, M: uses **Commodore's CP/M 3 layout** (`refs/c128cpm/cpm/cxramdsk.asm`),
so a RAM disk made under one system is read by the other. The REU keeps
its contents through a reset (not a power-off), so you can boot CP/M 3,
copy files to M:, reset, boot this CP/M and find them there, and back.
`make shots` tests that both ways when CP/M 3's boot disk is in `disks/`.

### Layout

- The disk is the EBR's `CPM` partition (below); without an EBR it
  starts at **REU address 0**. No system tracks (OFF 0). Record n is at
  the start + n*128. The start is rounded up and the size down to 8K.
- **Directory entry 0 is CP/M 3's directory label**: user byte 20h,
  name `ERTWINE VON`, flags 1. Its first 12 bytes are CP/M 3's "key":
  - there at cold boot: the disk is kept as it is;
  - not there: the whole directory is filled with E5h, then the label goes into record 0. The
    label is written last, so an interrupted format is done again.
  - CP/M 2.2 ignores the label: user 20h is no user's, and its empty
    block list takes nothing from the allocation vector.
- The geometry comes from the partition's size when it is formatted:

| Size | Block | Blocks | Directory | EXM | Label |
| --- | --- | --- | --- | --- | --- |
| to 128K | 1K | to 128 | 64 entries | 0 | CP/M 3's (dpb$RM$128) |
| to 512K | 2K | to 256 | 128 entries | 1 | CP/M 3's (dpb$RM$512) |
| to 1 MB | 4K | to 256 | 256 entries | 3 | ours |
| to 2 MB | 8K | to 256 | 512 entries | 7 | ours |
| to 4 MB | 16K | to 256 | 512 entries | 15 | ours |

A disk is never more than 256 blocks, so its allocation vector stays 33
bytes and M: at most 4 MB. **Over 512K** the label is ` C128CPM22  ` and
its byte 15 the block shift (5-7). CP/M 3 knows no such disk: with its
own label there it would take it for a 512K one and spoil it; as it is,
CP/M 3 does not find its label and formats 512K from REU address 0. So
do not use a large M: and CP/M 3's M: in the same REU.

**A disk keeps the block size it was made with**: a CP/M 3 disk in a
partition over 512K stays a 512K disk until it is formatted.

Label byte 14 = `M`: cold boot starts on M: (`REU BOOT ON`). It is on
the disk, so a new or cleared M: starts on A: again. Without it, CONFIG asks at
the start if M: has programs (CONFIG.md).

CP/M 3 decides 128K or 512K from the REU's status register and never
uses more than 512K. Our SPT is 64 (8 KB tracks); CP/M 3's is 2
(256-byte tracks). That changes the track and sector the BDOS asks for,
not where a record is.

### The EBR

sonido64/xdos64's EBR (expansion boot record, `refs/sonido64/docs/XDOS.md`
"The EBR", `refs/sonido64/xdos/xdos64.s`) shares the REU with C64-mode
software. It lives in the REU's last page:

| Offset | What |
| --- | --- |
| 0 | "XEBR", then version 3 |
| 5 | next free page in XDOS's partition (page, bank) - xdos64's |
| 7 | RX_RES - xdos64's |
| 8 | swap frames - xdos64's |
| 16 | 4 partitions x 16 bytes: name (12 bytes, 0 after it if shorter, first byte 0 = none), first page (page, bank), last page (page, bank), last included |
| 80 | 7 blocks x 24 bytes - xdos64's |

On a REU of 512K or less that page is inside the 512K CP/M 3 uses for
its RAM disk, so CP/M 3 compatibility and the EBR cannot both have it.
What cold boot does (`REUINIT`):

- **An EBR with a `CPM` partition**: M: is that partition, wherever it
  is.
- **An EBR without one**: M: gets the free space from REU address 0 up
  to the first partition, at most `REUNEW` K (config.mk, `make config`: 1024),
  and **is entered as `CPM`** in a
  free slot. CP/M 3's RAM disk is at address 0, so if there is one it is
  kept, files and all. All four slots used: M: works, not entered. Less
  than 64K free: no M:.
- **No EBR, REU bigger than 512K, `EBRAUTO = 1`**: a new EBR, xdos64's
  default (XDOS = the top bank, pages 00-FE) plus `CPM` = `REUNEW` K from bank 00
  on (1024: banks 00-0F, less if XDOS's bank comes first). A CP/M 3 RAM disk found there is kept and must
  fit, so `REUNEW` is not less than 512.
- **No EBR on a REU of 512K or less**: M: is the whole REU and none is
  written (CP/M 3 writes none either).

Other partitions, and the EBR's other fields, are never changed. The
CPM entry's name is upper-case ASCII, the same bytes in PETSCII.

**CP/M 3 knows nothing of the EBR**: it takes the first 512K whatever
is there.

### REU.COM

`REU` shows the size, the partitions and M:. `REU SIZE n` (64-4096 K, a
multiple of 64) changes the CPM partition's end, at most up to the next partition; the next
cold boot uses it. **The files stay if they can**: the block size and the
directory must stay as they are (so at most 256 of its blocks; CP/M 3's
format has 1K blocks to 128K and 2K to 512K) and no file may have a block
past the new end. Otherwise, or with `REU SIZE n ERASE`, it wipes M:'s
label and the next cold boot formats it. It says which before it asks, and
offers to restart the C128 (as `REBOOT` does, src/test/cpm/reboot.inc). A
larger format made smaller keeps its format, also under 512K: CP/M 3 can't
read it then; `ERASE` gives CP/M 3's. `REU BOOT ON|OFF`
sets label byte 14. `REU INSTALL` copies all files of A: to M:, every
user area, with their attributes (files of the same name are replaced,
a running $$$.SUB left out), then does BOOT ON. User area 0 goes first, then 14
(CONFIG.INI: a 512K M: used to be full before it), then 1. If M: gets full in
these it stops, deletes the half file and leaves BOOT as it was; files of the
others that do not fit are left out. Before it copies anything it adds up
what A:'s files need in M:'s blocks (all of the system disk: about 740K in 2K
blocks, 890K in 4K ones). If that is more than M: holds and the REU has room for a
larger one (1024K, or what is free), it offers to make it, as `REU SIZE`
does; that restarts the C128, and `REU INSTALL` then has to be typed again. N copies
what fits. `REU INSTALL RESTART` asks before it begins, and at the end whether to restart (REUINST.APP on the desktop disk,
docs/CONFIG.md); ^C between two files stops both. When the files are copied it reminds people with an emulator to
save the REU's contents (the user, 2027-01-01): in VICE `-reuimage FILE -reuimagerw`. src/test/cpm/reu.z80.

By itself the C128 looks for a boot disk in drive 8 only; `BOOT U9` starts
from another. The BDOS logs in A: at each warm boot whatever the current drive
is: starting on M: does not make the disk unnecessary (cpm22.prg and cpm3.prg do: DESIGN.md).

### Transfers

As CP/M 3: the Z80 sets the REU's registers with OUT (C128 address, REU
address, length), and BIOS8502 command 4 writes the command register
(DF01), since the DMA needs the 8502's bus. The DMA reaches bank 0, so
data goes through **REUBUF** (FF10-FF8F, common area), 128 bytes at a
time, and the Z80 copies it to or from bank 1 with LDIR. Not FE00: that
is the 1581 driver's host sector, which may hold a changed sector not
yet written back. `REUGET` / `REUPUT`: `HL` = C128 address, `A:D:E` =
REU bank/page/low, `BC` = length (any).

### Checking it from the host

VICE saves the REU's contents to a file (`-reuimage FILE -reuimagerw`).
`tests/check_reu.py FILE` lists M: from it (through the EBR), and `check_reu.py FILE
NAME.EXT HOSTFILE` checks a file's bytes. `--make` builds an image with
an EBR and numbered pages, `--rest` checks that nothing outside CPM
changed (`make shots`: reuebr1-3).

### Not done yet

- M: over 4 MB (it needs a larger allocation vector in the BIOS).

## DUP: whole disks

    DUP COPY A: B:        every sector of a disk
    DUP COPY A: A:        the same with one drive: DUP asks for the disks in turn
    DUP FORMAT B: NAME    a new, empty CP/M disk
    DUP FORMAT B: [3] NAME    ... a 1581 disk in CP/M 3's own format
    DUP SYSTEM A: B:      make B: start CP/M (1581, this system's format); its files stay
    DUP VERIFY A:         can all of it be read?
    DUP COMPARE A: B:     are two disks the same?

- Instead of A: or B: a device number will do (8-30).
- It copies any disk made of the DOS's own sectors: CP/M's and Commodore's, 1541, 1571 and 1581, both of the same kind.
  Not MFM disks of other systems, nor protected ones.
- A disk to copy to that is not formatted is formatted first. Before anything is lost it asks; ^C stops it.
- **With one drive** what is read waits in a file on the RAM disk M: (DUP.$$$), as much as is free there, so a 1581
  disk needs one or two rounds with an empty 512K M:. Without M: it waits in memory, about 40K a round: that is a
  lot of changing for a 1581 disk.
- It takes no disk for the other: when it asks for the first one again it must be the same as before, and if the disk
  to write to looks like the one to read, it asks.
- FORMAT makes a 1581 disk in this system's format or a 1571 disk (both sides, CP/M 3's format). The drive's own DOS
  formats, about as long as in BASIC.
- After DUP the disk cache is empty and the BIOS looks at each disk anew.

- SYSTEM is for CP/M 2.2 (and ZSDOS) only: CP/M 3 keeps CPM3.SYS among the files, so there DUP says to copy the whole disk.
  The new disk has no CONFIG.COM, so it says `A:CONFIG?` at the start: copy CONFIG.COM to it, and CONFIG.INI if wanted.

It works on DOS sectors through BIOS8502's commands 2 and 3, as `K:` does (src/test/cpm/dup.hz). tests/test_dup.py runs it
against emulated drives and compares new disks with those of tools/cpmimg.c.
