# Our own CP/M 3 (and ZPM3): the plan

A banked CP/M 3 on our drivers, on its own disk images next to
cpm22.d81 and zsdos.d81 (the user, 2026-12-25). The goal: "leave
Commodore's BIOS behind in the dust", then compare 2.2 with 3.

**State (2026-12-25):** `make cpm3` builds build/cpm3/cpm3.d81, which
boots to `A>` in VICE (1581, 80 columns, monochrome). How Commodore's
works is in CPM3.md.

Checked in VICE:

- DIR, TYPE, PIP with [V], SHOW, ERASE, CKHELLO, CKWRITE; files copied
  with PIP compared with the originals on the host.
- Warm boot (back to `A>` after each program); no drive 9 gives
  "CP/M Error On B: Disk I/O" and `A>`.
- CKSPEED: BDOS 743 characters a second (Commodore's 263, our 2.2 1236),
  CONOUT 2162; the timer interrupt 3.0%.

Not there yet, or not tried:

- M:, the clock (TIME does nothing), LIST and AUX.
- MODE, FONT, CONFIG, TWIN programs. XDIR's free space is wrong (388K for
  about 550K): it reads the allocation vector itself, which is in bank 0
  now; it should use BDOS function 46.
- Commands typed ahead while a program runs can get lost (SHOW, then
  CKHELLO: only its RETURN arrived). Probably the BDOS's own key check;
  not looked into.
- The 1571, a second drive, disk changes, colour, a real C128.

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

The PRG (25.6 KB) does not fit the system tracks. `mkd64.py --shared`
puts it in the CP/M area: its sectors belong to the CBM file CPM3.SYS and
to the blocks of a CP/M file of that name (SYS), so neither side uses
them for something else. Don't erase or copy over CPM3.SYS from CP/M.

The source is src/bios/bios3.z80: resident part, then the banked part,
which includes the 2.2 drivers (`IFDEF BANKED` where they differ).

A trap: the page 0/1 pointers that B85INIT sets while bank 0 is mapped
did not count until the first B85CALL set them again, so page zero went
to bank 0. COLD makes one empty B85CALL (seen in VICE; why is not known).

## Licences

| Files | May go on a public image? |
| --- | --- |
| DRI's CP/M 3 (BDOS, CCP.COM, PIP, ...) | Yes. DRDOS, Inc., 2022: use, distribute, modify "CP/M and its derivatives" (text: github.com/davidgiven/cpmish, third_party/dr/COPYING.md) |
| Commodore's own (BIOS, KEYFIG, CONF, FORMAT, ...) | Not used: no licence found. Our BIOS replaces them |
| ZPM3 (Simeon Cran) | Free if no money is made, but only "in the form that you found it", nothing changed or added (zpm3.txt). A CPM3.SYS that contains it is not that form |
| ZCCP (Randy Winchester's CCP for ZPM3) | "used by permission", no terms stated |

So the CP/M 3 image can be committed. The **ZPM3 image should be built
by the user** (`make zpm3`: fetch the original archive, build locally),
not committed, unless its author allows it.

ZPM3 replaces the two BDOS .SPR files at the same size: the same BIOS
serves both systems.

## Memory map (as built)

Printed by tools/cpm3sys.py. The TPA is 60 KB (Commodore's 58.25, our
2.2 52.25).

| Where | What |
| --- | --- |
| Bank 1, 0100-F0FF | the TPA |
| Common, F100-F6FF | the resident BDOS and the SCB |
| Common, F700-FA6E | the resident BIOS (BIOS3_ORG in config.mk); GENCPM puts the data buffer after it, to FB6E |
| Common, FC00-FFFF | our common area, as in 2.2 (RCR 0Ah: E000 up is common) |
| Bank 0, 9700-DFFF | the banked BDOS and the banked BIOS |
| Bank 0, 9000-96FF | the BDOS's directory buffers |
| Bank 0, 4000-8FFF | the sector cache, 80 sectors (160 in 2.2) |
| Bank 0, 2200-3FFF | the cache's tables, BIOS8502, font copies, sounds |
| Bank 1, E000-EFFF | hidden: the CCP copy for warm boots (RCR 09h while it is copied) |

What has to change from the 2.2 BIOS:

- **Common memory 1 KB -> 8 KB.** Nothing of ours in bank 0 may sit above
  DFFF: the CCP+BDOS copy (E000) and the bank 0 part (F600) move.
- **BIOS calls arrive with bank 0 mapped**, most of them. The drivers in
  bank 0 can then be called without a bank switch.
- **Disk data goes to the caller's bank** (SETBNK): through the common
  buffer, as M: does today.
- **DPBs with 512-byte or 256-byte physical sectors** and no deblocking
  in the BIOS: CP/M 3's BDOS does it, with its own buffers.
- **New calls:** MOVE, XMOVE, SELMEM, SETBNK, MULTIO, FLUSH, TIME, DEVTBL,
  DRVTBL. TIME reads the CIA clock.
- CONMODE goes to USERF's slot, BIOS entry 30, where our programs already
  look (src/test/cpm/c128.inc).

## The one risk for speed

CP/M 3's BDOS sends every character through CONOUT with a bank switch
around it. Commodore's does 263 characters a second, ours on 2.2 1236.
The tests decide: CKSPEED and CKDISK on our 2.2, our CP/M 3, ZPM3 and
Commodore's, into SPEED.md.

## Steps

1. The SPR tool (done: from its file GENCPM makes the same CPM3.SYS as
   from LINK's, with Commodore's BIOS).
2. A BIOS that boots to `A>` in VICE: console, keyboard, 1581 (done).
3. The rest of the drives: 1571, B:, M:; the clock.
4. Our programs on it (MODE, FONT, TWFILES, ...); `make images` writes
   images/cpm3.d81.
5. ZPM3, built locally.
6. The speed comparison.
