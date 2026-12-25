# Our own CP/M 3 (and ZPM3): the plan

A banked CP/M 3 on our drivers, on its own disk images next to
cpm22.d81 and zsdos.d81 (the user, 2026-12-25). The goal: "leave
Commodore's BIOS behind in the dust", then compare 2.2 with 3.

**State (2026-12-25):** the tools that build a CP/M 3 run on the host and
are proven. The BIOS itself is not written yet. How Commodore's works is in
CPM3.md.

## Building it on the host

`tests/z80run.c -t` runs DRI's RMAC, MAC, LINK and GENCPM on the Mac.
`make cpm3ref` (tools/cpm3ref.py, 14 s) builds Commodore's CP/M 3 from its
sources with them: the CPM+.SYS is **the same as the released one, all
25600 bytes** (`cpm+128.d71` in refs/c128cpm). So a fault in our system
will be in our BIOS, not in the tools.

Ours, planned:

1. Our modules, assembled by asl as now. A CP/M 3 BIOS has to be
   relocatable (an SPR file: the code and a bit map of the bytes GENCPM
   must relocate). tools/mkspr.py (built, tests/test_mkspr.py) makes it
   from two assemblies, one 100h higher: the bytes that differ are the
   ones to relocate. The SCB's address (FE00h in the source) has to move
   with the origin too, because GENCPM relocates it.
2. GENCPM.COM joins it with RESBDOS3.SPR and BNKBDOS3.SPR into CPM3.SYS.
3. Our loader loads that instead of CPM22.SYS. ADDBIOS and the ROM's
   own CPM+.SYS loader are not needed.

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

## Memory map (a proposal)

Commodore's CPM+.SYS has 12h resident pages below FC00, so its TPA ends
at EA00: 58.25 KB, against 52.25 KB in our 2.2. Ours should not be less.

| Where | What |
| --- | --- |
| Bank 1, 0100-E9FF or higher | the TPA |
| Common, E000-FFFF (RCR: 8 KB) | from the top down: our common area FC00-FFFF as now; the resident BIOS; the resident BDOS (1.5 KB) and the SCB |
| Bank 0, up to DFFF | the banked BDOS (11.5 KB) and the banked BIOS (about 6 KB: the VDC, keyboard, disk, REU, sound and mouse code) |
| Bank 0, below them | the BDOS's directory buffers and hash tables, our sector cache (about 24 KB left of the 40 KB it has now) |
| Bank 0, 2200-2FFF | the cache's tables and BIOS8502, as now |
| Bank 1, E000-FFFF under the common area | hidden: the CCP copy for warm boots |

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
2. A BIOS that boots to `A>` in VICE: console, keyboard, 1581.
3. The rest of the drives: 1571, M:, the sector cache, warm boot.
4. Our programs on it (MODE, FONT, TWFILES, ...); `make images` writes
   images/cpm3.d81.
5. ZPM3, built locally.
6. The speed comparison.
