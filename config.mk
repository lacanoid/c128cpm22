# Memory map of the CP/M 2.2 system (hex, no prefix). See docs/DESIGN.md.
#
# CP/M runs in RAM bank 1 (as Commodore's CP/M 3 TPA does: no Z80 ROM
# at 0000h there). The CCP, BDOS and BIOS must be contiguous: the CCP
# finds the BDOS at CCP+800h, the BDOS finds the BIOS at BDOS+0E00h.
#
#   0000-00FF  page zero
#   0100-CDFF  TPA (51.25 KB)
#   CE00-D5FF  CCP  (2 KB)
#   D600-E3FF  BDOS (3.5 KB)
#   E400-FBFF  BIOS (6 KB)
#   FC00-FFFF  common page area, shared with bank 0 (MMU top common):
#              mailbox, disk buffer, the CPU switch code at FFD0-FFEF
#
# To move the system down by n pages, lower all four *_ORG/_END values
# by the same amount and keep the CCP/BDOS/BIOS spacing.

CCP_ORG   = CE00
CCP_END   = D5FF
BDOS_ORG  = D600
BDOS_END  = E3FF
BIOS_ORG  = E400
COMMON    = FC00

# Hard-disk partitions C:, D:, ... (src/bios/diskdefs.z80): 8 MB each,
# each costs 256 bytes of BIOS RAM for its allocation vector. 0-4.
NHDPART   = 2

# Console (src/bios/vdc.z80): 0 = monochrome, no attribute RAM (fastest);
# 1 = attributes on: per-character colour, blink, underline, half intensity
VDCATTR   = 0
