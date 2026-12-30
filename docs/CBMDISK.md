# Commodore disks under CP/M

Two ways to the files on an ordinary Commodore disk (1541, 1571, 1581):

- **CBM.COM** copies them, on all our systems: `CBM GET`, `CBM PUT`, `CBM DIR`
  and the rest (HELP CBM).
- **CBM MOUNT**, on CP/M 3 and ZPM3, makes the disk a drive of its own, `K:`,
  which every program can read and write.

## K:

    CBM MOUNT [D9]        drive 9's disk is K:
    CBM MOUNT E: [D8 T]   drive 8's is E:, its SEQ files are PETSCII text
    CBM MOUNT [D9 R]      to read only
    CBM UNMOUNT           no more

Any letter from C: to P: will do, but not M:. Without `[Dn]` it is A:'s drive.
One disk at a time; it stays until UNMOUNT or a reset. Then:

    DIR K:
    TYPE K:LETTER.SEQ
    PIP A:=K:*.TXT
    PIP K:=LETTER.TXT
    ERA K:OLD.TXT
    K:
    DUMP HELLO.TXT

![CBM MOUNT, CBM DIR, DIR K: and TYPE K:LETTER](pictures/cbmdisk.png)

Programs run from it, VI opens its files, and TWDESK has an icon for
it. The disk can be changed at any time, but not while a program writes to it; the
next DIR or open notices.

- **Files:** SEQ, PRG and USR; REL files and partitions are left out. They are
  in every user area.
- **A name without a type** gets the file's Commodore type: the SEQ file `LETTER` is
  `LETTER.SEQ`, the program `GAME` is `GAME.PRG`, a USR file `.USR`. `K:LETTER` finds it
  as well. It goes the other way too: a new `X.SEQ` is a SEQ file called `X`, and a
  file that is changed and saved keeps its name and type for the C64. (If there is
  another file `X` already, the new one is called `X.SEQ` in full.)
- **DEL files** and files never closed (`*` in the CBM directory) are left out.
- **New files** with any other type, or none, are PRG, byte for byte, in whole records of 128 bytes. A
  file is on the disk once the program has closed it: if it stops before that,
  nothing is left behind, and the blocks are free again.
- **Locked** files (`<` in the CBM directory) are CP/M's read-only ones:
  `SET K:NAME [RO]` locks one, `[RW]` unlocks it.
- **TWDESK's trash** (the user's idea) works there too. A file in it has the
  type `DEL` in the CBM directory and keeps its blocks, also after the drive's
  VALIDATE. Its first letter is changed (shifted), so that a C64 does not find the
  old file by its name. Other people's `DEL` lines, for decoration, are not shown there either.
  For CP/M's programs the trash is user area 13.
- **Names** are made to fit CP/M. A last dot with one to three characters after
  it starts the type; characters CP/M does not take become `-`; a longer
  name is cut to five characters, `~` and its number in the directory: `SPACE INVADERS`
  is `SPACE~03.PRG`. If two files look alike all the same (`GAME`, a PRG, and `GAME.PRG`), the
  first one is meant; deleting deletes only that one.
- **`[T]`** turns PETSCII into ASCII in SEQ files, and the ends of lines into
  CR LF. PRG files are never changed. New files are SEQ then, turned into PETSCII
  (but not a new `X.PRG` or `X.USR`), and can only be written from start to end: for texts, not programs.
- **Sizes** in DIR and SHOW come from the disk's block counts, so up to two
  records too many. A file's last record is filled up with 1Ah.
- **Random access** works: a program may jump about in a file, and have several
  open. Going back starts from the file's first sector (the cache helps).

How fast (30,000 bytes read by CKDISK, in VICE; A:'s own CP/M format on a 1581:
7.5 s):

| Drive | Time |
| --- | ---: |
| 1581 | 5.5 s |
| 1571 | 11.0 s |
| 1541 | 86 s |

Writing (PIP copies 30,000 bytes from A:, loading PIP and reading A: included):

| Drive | Time |
| --- | ---: |
| 1581 | 25 s |
| 1571 | 64 s |
| 1541 | 112 s |

A 1541 has no burst mode, so each block takes its time.

## How it works

CP/M 3 lets a program leave a part of itself resident below the BDOS: an RSX. It
sees each BDOS call first. Ours (`src/test/cpm/cbmrsx.z80`, 6 KB) does the calls
for its drive itself and passes the others on; while it is there, programs have
that much less memory. `tools/mkrsx.py` puts it in CP/M 3's CBM.COM. CP/M 2.2 has no RSXs, so
no MOUNT there.

- **A file** is a chain of sectors, each naming the next. The place in it is kept
  in the program's own FCB (bytes D0 to DF), so there is no table to run full.
- **Sectors** come through BIOS8502, as A:'s do: burst mode and the sector cache
  on a 1571 or 1581.
- **Writing** goes by sectors too, not through the drive's DOS: so several files can
  be written at once, and at any record. The block map (BAM) is kept in memory; new
  blocks are taken there only. A close writes the data, then the map, then the
  directory entry, and sends the drive `I0`, so that its DOS reads the map again. Blocks
  are chosen as the DOS does: near the directory, 10, 6 or 1 sectors apart
  (1541, 1571, 1581).
- **Another disk** in the drive before a file is closed: the close fails, and nothing
  is written to that disk.
- **The trash:** the driver's own BDOS call 96 moves a file in or out. Its type is
  kept in the upper half of the entry's byte 21, which only REL files use.
- **A new disk:** at an open or a first search, at most once a second, the block
  map is read past the cache. If its checksum is different, the drive's sectors
  in the cache are forgotten, and A: or B: logs in again if it is the same drive.
- **After an error** a drive's first INQUIRE can fail; it is asked twice. Before
  that, a burst drive could be taken for a slow one, and reads took six times as long.

Checked: `tests/test_cbmrsx.py` runs the RSX on the host against 1541, 1571 and
1581 images and checks every block of what it wrote; VICE's `c1541` and the three drives' own
VALIDATE find nothing wrong. By hand in VICE on CP/M 3 and ZPM3. Not tried: a real
drive, an SD2IEC. GEOS files: only copy them away; deleting one leaves some of its
blocks taken. Keep a copy of a disk that matters.
