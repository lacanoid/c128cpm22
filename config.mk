# Memory map of the CP/M 2.2 system (hex, no prefix). See docs/DESIGN.md.
#
# CP/M runs in RAM bank 1 (as Commodore's CP/M 3 TPA does: no Z80 ROM
# at 0000h there). The CCP, BDOS and BIOS must be contiguous: the CCP
# finds the BDOS at CCP+800h, the BDOS finds the BIOS at BDOS+0E00h.
#
#   0000-00FF  page zero
#   0100-D9FF  TPA (54.25 KB)
#   DA00-E1FF  CCP  (2 KB)
#   E200-EFFF  BDOS (3.5 KB)
#   F000-FBFF  BIOS (3 KB)
#   FC00-FFFF  common page area, shared with bank 0 (MMU top common):
#              mailbox, disk buffer, the CPU switch code at FFD0-FFEF
#
# To move the system down by n pages, lower all four *_ORG/_END values
# by the same amount and keep the CCP/BDOS/BIOS spacing.

CCP_ORG   = DA00
CCP_END   = E1FF
BDOS_ORG  = E200
BDOS_END  = EFFF
BIOS_ORG  = F000
COMMON    = FC00
