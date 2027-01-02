# Our own CP/M 3 (and ZPM3): the plan

A banked CP/M 3 on our drivers, on its own disk images next to
cpm22.d81 and zsdos.d81 (the user, 2026-12-25). The goal: "leave
Commodore's BIOS behind in the dust", then compare 2.2 with 3.

**State (2026-12-25):** `make cpm3` builds build/cpm3/cpm3.d81, which
boots to `A>` in VICE (1581, 80 columns, monochrome). How Commodore's
works is in CPM3.md.

What works, checked in VICE:

- **A:, B:** 1581 (ours and Commodore's CP/M 3's format) and 1571
  (B:, reading and writing). A disk can be changed at the prompt without
  ^C: a drive not used for 1-2 s is looked at again before the next access
  (bios3.z80 CLKTIK, FDSET), and the BDOS checks its directory (the media
  flags). Tried with two disks of different formats.
- **M:** (reu.z80, as in 2.2): 512K, 1 MB in a 2 MB REU, REU INSTALL,
  start on M: (REU BOOT ON sets the CCP's drive, SCB+13h). 128-byte
  sectors, so no data buffer. The files checked on the host.
- **The clock:** CIA1's time of day, 50 Hz on PAL and 60 on NTSC (rightly so only since 2026-12-29: docs/REPORT.md)
  machines. A reset sets it to 1 January 1978, 00:00. The tick notices
  midnight. DATE shows and sets it.
- **Our programs:** those of the 2.2 disk (but for the assemblers and the free programs), on the disk with CONFIG.INI, the fonts and sounds.
  The same .COM files run on both systems (c128.inc's CMV3, cpm3.inc).
  Cold boot runs CONFIG BOOT before the CCP starts (BOOT in bios3.z80).
- **K:** a Commodore disk as a drive, through an RSX (CBMDISK.md).
- DRI's: DIR TYPE ERASE PIP SHOW DATE DEVICE SET (the last three words of ours: SHOW and SET start
  DRISHOW and DRISET). SETDEF SUBMIT RENAME GET PUT SAVE are on the disk, not tried.
- CKSPEED: BDOS 743 characters a second (Commodore's 263, our 2.2 1236),
  CONOUT 2152; the timer interrupt 3.2%.

Not there yet, or not tried:

- Starting from a 1571 (the disk is a .d81). A real mouse. A real C128.

images/cpm3.d81 is this disk (`make images`), with its own readme;
images/cpm3.prg is the system as one program (docs/DESIGN.md "CP/M as one
program"), which starts from the RAM disk without a diskette.

**ZPM3** (`make zpm3`, build/zpm3/zpm3.d81; since 2026-12-26 it works in
VICE). The same BIOS with ZPM3's BDOS, ZCCP as the CCP and the Z-System
programs from RomWBW: programs in user 15 (ROOT), help in 10 (HELP),
settings in 14 (CONFIG), with our CONFIG.INI and DESKTOP.INI. STARTZPM.COM sets the path (this user, A15, A0)
and loads the directory names and our terminal description
(tools/mktcap.py, for ZFILER and the like). TPA 60.25K before ZCCP's
environment; CKSPEED: BDOS about 1030 characters a second. Tried: SETPATH
SDZ ZSHOW ZFILER ZHELP IF, several commands a line, M:, DATE, XDIR,
VI. SETUP's "Use". Not tried: the other Z-System programs. The disk is
full, so it lacks TWWW, DUP, TERM, TWCLOCK, all demos but CKTERM, GSX with GSXDRAW, GSXPLOT and the
pictures, GPLOT, TWSOL, SETDEF, PUZZLE.ACC, MINES.ACC, MEMORY.ACC, EFFECTS.SFX, GAME.SFX and BBC BASIC with its samples (the user, 2026-12-31).

`make desktop` puts our CP/M 3 (DRI's BDOS) on a disk for the mouse, with TWDESK as the shell: docs/TWIN.md "The desktop disk".

- ZPM3's data buffer must not be in common memory: its read then jumps to
  the copy without setting the byte count (BA28 in the BDOS; the write at
  BA47 sets it). So ALTBNKS = Y in GENCPM's answers, and the BIOS is a page
  higher (ZPM3_ORG F800, its own loader.bin).

**Programs of user area 0** (2027-01-02, tools/bdos3patch.py USER0). CP/M 3 opens a file of user area 0 from the other areas only if it has the SYS attribute,
and that would take our everyday programs out of DIR. In our BDOS any .COM file will do. 17 bytes at its end, which were unused; ZPM3's BDOS is unchanged, as ZCCP
looks in user area 0 by itself.

**Type-ahead** (fixed 2026-12-26, tools/bdos3patch.py). A command typed
while a program printed lost all but its RETURN: before each character the
BDOS looks for a key, for ^S, and keeps it in one byte (@KBCHAR); DRI's
looks again while a key is waiting there, and the new one replaces it. The
status check for ^C only (DIR) does the same, and so does ZPM3. A few bytes
changed in place leave a waiting key alone; the next ones stay in the
BIOS's 16-byte buffer. As on 2.2, ^S and ^C are then seen only when no
other key is waiting. Checked in VICE with SHOW, DIR, DATE, MODE and a
program, on both systems.

**MMU registers from the Z80.** An OUT to D5xxh counts only with I/O mapped
(CR bit 0 = 0), in VICE at least. Before 2026-12-26 CCPMV's change of the
RCR was lost, so the CCP's copy for warm boots lay at E000 in the TPA and a
big program destroyed it: the system hung at the program's end. CKTOP.COM
fills the TPA and ends: the prompt must come back.

VICE's trace exec does not fire for the Z80: traps (JR $) patched into
cpm3.prg do.

Room left: 2 bytes of common memory (the resident BIOS may end at FB00 at
most: the data buffer follows it, and FC00 is ours), and in bank 0 what is
left of the BIOS's last page (about 150 bytes: 2026-12-30); the next page down is the sector
cache's.
To make room (2026-12-26, smooth scrolling) the keyboard's and sounds'
variables and KINT's stack lie over VDCINIT and the font builder, which run
once (kbd.z80 KVARS; KBINIT clears them, so nothing may use them earlier).
About 290 bytes of that code are still free for such variables.

## Building it on the host

`tests/z80run.c -t` runs DRI's RMAC, MAC, LINK and GENCPM on the Mac.
`make cpm3ref` (tools/cpm3ref.py, 14 s) builds Commodore's CP/M 3 from its
sources with them: the CPM+.SYS is **the same as the released one, all
25600 bytes** (`cpm+128.d71` in refs/c128cpm). So a fault in our system
will be in our BIOS, not in the tools.

Ours (the Makefile, `cpm3`):

1. Our modules, assembled by asl as now. A CP/M 3 BIOS has to be
   relocatable (an SPR file: the code and a bit map of the bytes GENCPM
   must relocate). tools/mkspr.py (built, tests/test_mkspr.py) makes it
   from two assemblies, one 100h higher: the bytes that differ are the
   ones to relocate. The SCB's address (FE00h in the source) has to move
   with the origin too, because GENCPM relocates it.
2. GENCPM.COM joins it with RESBDOS3.SPR and BNKBDOS3.SPR into CPM3.SYS.
   src/bios/gencpm3.dat holds GENCPM's answers.
3. tools/cpm3sys.py turns it into one PRG, which our loader (-D CPM3)
   loads to bank 0. ADDBIOS and the ROM's own CPM+.SYS loader are not
   needed.

The PRG (28.8 KB) does not fit the system tracks. `mkd64.py --shared`
puts it in the CP/M area: its sectors belong to the CBM file CPM3.SYS and
to the blocks of a CP/M file of that name (SYS), so neither side uses
them for something else. Don't erase or copy over CPM3.SYS from CP/M.

The source is src/bios/bios3.z80: resident part, then the banked part,
which includes the 2.2 drivers (`IFDEF BANKED` where they differ).

A trap: the page 0/1 pointers that B85INIT sets while bank 0 is mapped
did not count until the first B85CALL set them again, so page zero went
to bank 0. COLD makes one empty B85CALL. (The reason: an OUT to the MMU at D5xx counts only
with I/O mapped; "MMU registers from the Z80", above.)

## Licences

| Files | May go on a public image? |
| --- | --- |
| DRI's CP/M 3 (BDOS, CCP.COM, PIP, ...) | Yes. DRDOS, Inc., 2022: use, distribute, modify "CP/M and its derivatives" (text: github.com/davidgiven/cpmish, third_party/dr/COPYING.md) |
| Commodore's own (BIOS, KEYFIG, CONF, FORMAT, ...) | Not used: no licence found. Our BIOS replaces them |
| ZPM3 (Simeon Cran) | Free if no money is made, but only "in the form that you found it", nothing changed or added (zpm3.txt). A CPM3.SYS that contains it is not that form |
| ZCCP (Simeon Cran's CCP for ZPM3) | "may be freely distributed and used for your own private use", nothing commercial (read.me) |

So the CP/M 3 image can be committed. The **ZPM3 image should be built
by the user** (`make zpm3`: fetch the original archive, build locally),
not committed, unless its author allows it.

ZPM3 replaces the two BDOS .SPR files at the same size: the same BIOS
serves both systems.

## Memory map (as built)

![CP/M 3 and ZPM3: bank 0 and bank 1](pictures/map-cpm3.svg)

Printed by tools/cpm3sys.py. The TPA is 60 KB (Commodore's 58.25, our
2.2 52.25).

| Where | What |
| --- | --- |
| Bank 1, 0100-F0FF | the TPA |
| Common, F100-F6FF | the resident BDOS and the SCB |
| Common, F700-FAFD | the resident BIOS (BIOS3_ORG in config.mk), with the settings programs change (MODEBLK, KBDBLK, FDDEV); GENCPM puts the data buffer after it, to FBF5 |
| Common, FC00-FFFF | our common area, as in 2.2 (RCR 0Ah: E000 up is common) |
| Bank 0, 8800-DFFF | the banked BDOS and the banked BIOS (from 8800 now: no page left) |
| Bank 0, 0400-07FF | BIOS8502's low part (only the 8502 can: the Z80 sees its ROM below 1000) |
| Bank 0, 1000-10FF | MouseText, for colour mode |
| Bank 0, 1100-12FF | the clipboard (clip.z80, twclip.inc) |
| Bank 0, 1300-1BFF | the BDOS's directory buffers (GENCPM's MEMSEG00) |
| Bank 0, 1C00-1F1F | the mouse's copy and paste (docs/CONSOLE.md) |
| Bank 0, 3800-86FF | the sector cache, 79 sectors (159 in 2.2) |
| Bank 0, 8700-87FF | the function keys (fkeys.inc), when there are any |
| Bank 0, 1F20-37FF | the cache's tables, the drive lights (2200), BIOS8502 (2600), the font copy (3000), sounds (3400) |
| Bank 1, E000-EFFF | hidden: the CCP copy for warm boots (RCR 09h while it is copied) |

What has to change from the 2.2 BIOS:

- **Common memory 1 KB -> 8 KB.** Nothing of ours in bank 0 may sit above
  DFFF: the CCP+BDOS copy (E000) and the bank 0 part (F600) move.
- **BIOS calls arrive with bank 0 mapped**, most of them. The drivers in
  bank 0 can then be called without a bank switch.
- **Disk data goes to the caller's bank** (SETBNK): through the common
  buffer, as M: does today.
- **DPBs with 256-byte physical sectors** and no deblocking
  in the BIOS: CP/M 3's BDOS does it, with its own buffers.
- **New calls:** MOVE, XMOVE, SELMEM, SETBNK, MULTIO, FLUSH, TIME, DEVTBL,
  DRVTBL. TIME reads the CIA clock.
- CONMODE goes to USERF's slot, BIOS entry 30, where our programs already
  look (src/test/cpm/c128.inc).

## The one risk for speed

CP/M 3's BDOS sends every character through CONOUT with a bank switch
around it. Commodore's does 263 characters a second, ours on 2.2 1236.
Measured 2026-12-26 (SPEED.md, "At a glance"): ours on DRI's CP/M 3 743,
on ZPM3 1031, on 2.2 1347 now.

## Steps

1. The SPR tool (done: from its file GENCPM makes the same CPM3.SYS as
   from LINK's, with Commodore's BIOS).
2. A BIOS that boots to `A>` in VICE: console, keyboard, 1581 (done).
3. The rest of the drives: 1571, B:, M:; the clock (done).
4. Our programs on it (MODE, FONT, TWDESK, ...: done); `make images`
   writes images/cpm3.d81.
5. ZPM3, built locally (done).
6. The speed comparison (done: SPEED.md).
