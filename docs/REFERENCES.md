# References

## Sources fetched into refs/ (tools/fetch-refs.sh, pinned)

These three came first; tools/fetch-refs.sh lists all sources, with their commits or
checksums.

| Dir | Repository | Commit | Use |
| --- | --- | --- | --- |
| `refs/cpm22` | https://github.com/brouhaha/cpm22 | 01018abb | DRI CP/M 2.2 CCP + BDOS for asl, verified against original binaries |
| `refs/c128cpm` | https://github.com/csoren/c128cpm | bf6a9c44 | Commodore's C128 CP/M 3 BIOS sources (cxkrnl, cxio, cx80, cxvt, cxkey, cxdisk, cxramdsk, fast8502, cxequ.lib) and a cpmfast build |
| `refs/sonido64` | https://github.com/lacanoid/sonido64 | b7aea46d | xdos64's REU partitions and EBR: docs/XDOS.md, xdos/xdos64.s |

Toolchain source: https://github.com/Macroassembler-AS/asl-releases
(branch `dev/cjs/current`, d3e06c24; Makefile.def from `main`, 8c9f87fc).

## Reading

- *Commodore 128 Programmer's Reference Guide*: the MMU, the
  boot sector and BOOT_CALL (KERNAL $FF53), CP/M 3 on the C128 (chapter
  14), Appendix K (BIOS and 8502 BIOS calls).
- c128lib reference pages: https://c128lib.github.io/Reference/D500 (MMU,
  $D505, the FFEE resume point), .../StartupSequence, .../E000 (BOOT_CALL),
  .../0B00 (boot buffer).
- *CP/M 2.2 Alteration Guide* (DRI): BIOS entry points, DPB/DPH, the
  DEBLOCK algorithm; in the CP/M 2.2 manuals at http://www.cpm.z80.de/
  (The Unofficial CP/M Web Site).
- CP/M 2.2 sources and licence: http://www.cpm.z80.de/source.html;
  Unix builds: https://seasip.info/Cpm/software/dri.html
- C64 CP/M cartridge: a CP/M 2.2 where the 6510 does all I/O, a useful
  model for the 8502 mailbox.
- Z80 + 8502 switching examples: VICE bug #1987 (sourceforge.net/p/vice-emu/bugs/1987),
  commodore-128.org forum "Z80 program I've written" (JP at FFEE, bank 2 to
  avoid the Z80 ROM).
- D64/D71/D81 formats: https://ist.uwaterloo.ca/~schepers/formats/D64.TXT, D71.TXT and D81.TXT
