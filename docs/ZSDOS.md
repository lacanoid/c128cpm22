# ZSDOS for CP/M people

`images/zsdos.d81` (`make zsys`) is this CP/M 2.2 with its two DRI
parts replaced: ZSDOS 1.1 instead of the BDOS, ZCPR 1.0 instead of the
CCP. The BIOS, the drives, the console and every program on the disk
are the same. CP/M 2.2 programs run unchanged: ZSDOS answers the same
BDOS calls the same way. This page is what is different, for someone
who knows DRI's CP/M 2.2. How it is built: docs/ZSYSTEM.md.

The sign-on says `ZSDOS 1.1 + ZCPR 1.0, Commodore 128`.

## The command line (ZCPR 1.0)

**The prompt** shows the user area when it is not 0: `A>` in user 0,
`A3>` in user 3, `B10>` in user 10. Inside a SUBMIT file it is `A$`
instead of `A>`, so you can tell typed commands from submitted ones.

**Finding a command.** Typing `FOO` looks for, in this order:

1. a built-in command;
2. `FOO.COM` in the current user area of the current drive;
3. `FOO.COM` in the default user area (0; `DFU` changes it) of the
   current drive;
4. `FOO.COM` in the default user area of drive A:.

So `B:` then `PIP` works with PIP only on A:. Our patched DRI CCP
(tools/ccppatch.py) does step 3 but not step 4. A command it cannot
find gives `FOO?`.

ZCPR reads `$$$.SUB` in the current user area (on A:), so a `USER`
command inside a submit file ends the submit; our DRI CCP reads it in
user 0.

**PIP from another user area** (`PIP X=X[G1]`) works since v0.6. It ended in
"CANNOT CLOSE DESTINATION FILE": PIP copies byte S1 of the source's FCB into
the destination's before it closes it, and ZSDOS keeps the file's user number
in that byte, so it looked for `X.$$$` in user 1. Our ZSDOS
(tools/zsys2asl.py, CLOSU) looks in the current user area too when a close
does not find the file. tests/test_bdos.py runs PIP on it.

**Built-in commands:**

| Command | What it does | Different from DRI's CCP |
| --- | --- | --- |
| `DIR [d:][afn] [A\|S]` | directory, 4 names a line with `\|` between them | `A`: also $SYS files; `S`: only $SYS files |
| `ERA afn` | erase | lists each file it erases |
| `TYPE ufn [P]` | type a file | pages after 24 lines by default (a key goes on, ^C stops); `P` turns paging off |
| `LIST ufn` | type a file to the printer (LST:) | new |
| `SAVE n ufn [S]` | save n pages from 100h | n may be hex (`SAVE 1AH X.COM`, as DDT shows sizes); `S`: n is 128-byte records |
| `REN new=old` | rename | |
| `USER n` | change user area (0-15) | |
| `DFU n` | set the default user area for finding .COM files | new |
| `GET adr ufn` | load a file at address adr (hex), do not run it | new |
| `JUMP adr` | call address adr (hex) | new |
| `GO` | run what is at 100h again (after `GET 100 X.COM` or a program that ended) | new |

**SUBMIT:** `$$$.SUB` is always run from drive A:, whatever the current
drive is (ZCPR's SUBA option), so a submitted `B:` changes the drive
for the lines after it and the rest of the file still runs.

## The BDOS (ZSDOS 1.1)

### Paths and public files

- **The path.** When a program opens a file that is not in the current
  user area and drive, ZSDOS also looks for it along its path: here A:
  user 0 only (the internal path in ZSDOS). Only files marked $SYS are
  found that way, and a file found along the path is read-only to the
  program (a write gives `File W/P`).
  Mark a file on A: $SYS (STAT, or FILEATTR) and programs in other user
  areas and on other drives can read it: help files, overlays, a
  dictionary.
- **We changed one option.** ZSDOS as shipped finds *any* file along the
  path, $SYS or not (flag bit 6, "relaxed path"). That breaks DRI's PIP:
  `PIP B:=HELP.HLP` finds A:HELP.HLP when it checks whether its
  destination exists, and leaves the copy as `B:HELP.$$$`. This build
  has bit 6 off. RomWBW's ZSDOS notes say the same about PIP and
  suggest COPY.
- **Public files** (the ZSDOS / Plu*Perfect public file convention):
  a file with the high bit of the second letter of its name set (f2')
  is seen from every user area of that drive, read-only. FILEATTR sets
  it (`P`). DRI's tools do not know the bit; STAT shows such a file
  with a strange second letter at worst.

### Disks

- **Fast relog.** After ^C (warm boot) ZSDOS does not read the
  directory of every drive again: a drive whose directory checksum
  still matches is kept as it was. Warm boots are quicker.
- **Disk changes** are still found: ZSDOS compares the directory
  checksums (as DRI's BDOS does), and if a disk was changed it logs the
  new one in quietly, with no `Bdos Err On B: R/O` that DRI's BDOS gives
  when you write to a changed disk. After a program that writes the
  directory behind the BDOS's back (a disk editor, a formatter), run
  `RELOG`.
- **Error messages** say more: `ZSDOS error on B: Bad Sector`, then
  the BDOS function number and the file name, where DRI's BDOS says
  `Bdos Err On B: Bad Sector`.
- **Read-only drives** (`STAT B:=R/O`, BDOS 28) stay read-only when a
  program resets drives with BDOS 37 (flag bit 2, "hard R/O"); with
  DRI's BDOS that reset makes them R/W again.

### For programmers

All DRI 2.2 functions (0-40) work as documented. ZSDOS adds:

| C | What |
| --- | --- |
| 12 | still returns 0022h (CP/M 2.2) |
| 39 | fixed-disk login vector |
| 45 | set the error mode (as CP/M 3: FFh return errors, FEh show and return, else show and wait) |
| 47 | return the DMA address |
| 48 | return the DOS version: H = 'S' (ZSDOS), L = 11h (1.1) |
| 98, 99 | get, set the time (a clock driver must be loaded) |
| 100, 101 | get, set ZSDOS's flag byte (what ZSCONFIG changes) |
| 102, 103 | get, set a file's date stamps |

`ZSDOS ` (with a space) is at the start of the BDOS (DA00h), the
entry is at DA06h as usual. Some programs look at BDOS+0 for DRI's
serial number: ZSDOS puts its name there instead.

Both parts are also slightly slower for console output: about 8% for
BDOS function 2 (docs/SPEED.md).

## Programs on zsdos.d81

The disk has nearly everything the DRI disk has (not TWMINES, and not
DDC400.PRL, the driver for 640 x 400), in the same user areas (0:
PIP, STAT, VI, SUBMIT, XSUB, HELP, MODE, FONT, DUMP and the other everyday
programs; 1: ASM, LOAD, DDT, MAC, RMAC, LINK, XREF, ZSID; 6: the demos), and these, in user 0,
from the ZSDOS distribution (RomWBW's ZSDOS disk; GPL as ZSDOS):

| Program | What |
| --- | --- |
| `COPY` | copy files; wildcards, verify, asks before replacing; keeps date stamps. Use it instead of PIP for copying between drives and user areas |
| `ZXD` | sorted directory with sizes, attributes and (if stamped) dates |
| `ZSCONFIG` | show and change ZSDOS's options while it runs (path, public files, fast relog, ...) |
| `FILEATTR` | set or clear a file's attributes: R/O, $SYS, archive, public |
| `RELOG` | log all drives in again (after a disk was changed behind ZSDOS's back) |

Checked in VICE (2026-12-19): `ZXD *.COM` and `ZXD B:` (sorted, with
sizes; the "Modified" column stays empty without stamps), `COPY
B:=HELP.HLP` (copied and verified; the copy is the same byte for byte),
`FILEATTR HELP.HLP` (shows the attributes), `RELOG`, `ZSCONFIG` (its
menu shows "Path w/o System Attr: NO", our change). Without a ZCPR 3
environment ZSCONFIG says "No Z3 Environment Found" and goes on.

Not on the disk, in refs/zsystem/tools after `make refs`: the date and
time programs (TD, FILEDATE, LDDS, LDP2D, LDNZT, PUTDS, INITDIR,
SETUPZST, TESTCLOK, ZSVSTAMP): they need a clock driver, and the C128
has none for ZSDOS yet (the CIA's time-of-day clock could be one; it
forgets the time at power-off). DATSWEEP and SETTERM are set up for an
ANSI terminal, not our ADM-31 console. PUTBG is for BackGrounder II,
which we do not have.

The ZSDOS manual and its programmer's manual (PDF) are in
refs/zsystem/tools too.
