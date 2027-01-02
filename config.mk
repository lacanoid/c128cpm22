# The build's settings. "make config" changes the options (from NHDPART
# on) in a menu, into local.mk; here are the defaults.
#
# Memory map of the CP/M 2.2 system (hex, no prefix). See docs/DESIGN.md.
#
# CP/M runs in RAM bank 1 (as Commodore's CP/M 3 TPA does: no Z80 ROM
# at 0000h there). The CCP, BDOS and BIOS must be contiguous: the CCP
# finds the BDOS at CCP+800h, the BDOS finds the BIOS at BDOS+0E00h.
#
#   0000-00FF  page zero
#   0100-D1FF  TPA (52.25 KB)
#   D200-D9FF  CCP  (2 KB)
#   DA00-E7FF  BDOS (3.5 KB)
#   E800-FBFF  BIOS (5 KB)
#   FC00-FFFF  common page area, shared with bank 0 (MMU top common):
#              mailbox, disk buffer, the CPU switch code at FFD0-FFEF
#
# To move the system down by n pages, lower all four *_ORG/_END values
# by the same amount and keep the CCP/BDOS/BIOS spacing.

CCP_ORG   = D200
CCP_END   = D9FF
BDOS_ORG  = DA00
BDOS_END  = E7FF
BIOS_ORG  = E800
COMMON    = FC00
# cold-boot code (VDCINIT, the font, KBINIT, REUINIT): runs once from
# the TPA, then CP/M overwrites it (src/bios/bios.z80). Just below the
# CCP, so CPM22.SYS is one range: INIT_ORG .. end of the resident BIOS.
# It also carries the bank 0 part of the BIOS (src/bios/bank0.z80),
# which cold boot copies to B0_ORG in bank 0. Lower it in 256-byte
# steps as the cold-boot part grows: each costs a block of CPM22.SYS
# on the system disk's CBM side (tracks 1-2, then track 40).
# Without low-res (LOWRES, below) 4 blocks less.
INIT_ORG  = $(if $(filter 0,$(LOWRES)),BE00,BA00)
INIT_END  = D1FF
# BIOS8502 (src/boot/bios8502.s) in RAM bank 0, as CP/M 3's
B85_ORG   = 2600
# where its file is loaded: the drive lights, the drive code and the
# 40-column note first
B85_LOAD  = 2200
# CP/M 3 (make cpm3, docs/CPM3BIOS.md): where GENCPM puts the resident
# BIOS; tools/cpm3sys.py says so if it changes
BIOS3_ORG = F700
# The BIOS's bank 0 part (src/bios/bank0.z80): rarely used code, called
# through B0CALL (b85.z80). 1300-1BFF in bank 0 (BASIC's, free here); its
# stack is under FC00. Bank 0's F600-FB7F has its second part (lores.z80),
# above the copy of CCP + BDOS (E000-F5FF) that WBOOT reloads.
B0_ORG    = 1300

# Hard-disk partitions C:, D:, ... (src/bios/diskdefs.z80): 8 MB each,
# each costs 256 bytes of BIOS RAM for its allocation vector. 0-4.
# 0 until there is a hard-disk driver: the resident BIOS needs the room.
NHDPART   = 0

# Console (src/bios/vdc.z80), the mode at cold boot (MODE.COM changes it
# later): 0 = monochrome, no attribute RAM (fastest); 1 = colour:
# per-character colour, blink, underline, half intensity
VDCATTR   = 0

# The RAM disk M: (docs/STORAGE.md): how many K a new one gets in a REU over
# 512K, if that much is free. 1024: the whole system disk fits (REU INSTALL);
# 1024, 2048, 4096 are our own format, 512 = Commodore's CP/M 3 can read it.
# Not less: a CP/M 3 RAM disk found there must fit. One that exists keeps its
# size: REU SIZE n changes it, and REU INSTALL offers to.
REUNEW    = 1024

# Drive lights (bios8502.s light, docs/CONSOLE.md "Drive lights"): 1 = yes,
# 0 = left out
LIGHTS    = 1

# A light for the RAM disk M: too (with LIGHTS = 1). 1 = yes,
# 0 = only the real drives (each 128 bytes from M: a little faster)
LIGHTM    = 1

# Low-res graphics (src/bios/lores.z80, docs/CONSOLE.md "Low-res"): 1 = yes,
# 0 = left out: ESC V does nothing, CONMODE 11 says there is none
LOWRES    = 1

# The 1351 mouse (src/bios/bank0.z80, docs/CONSOLE.md "Mouse"), with copy and
# paste: 1 = yes, 0 = left out: the programs work by keys
MOUSE     = 1

# A joystick in port 2 as the cursor keys and RETURN (kbscan.z80,
# docs/CONSOLE.md "The joystick"): 1 = yes, 0 = left out, until it has
# been tried with a real one
JOYSTICK  = 0

# DRI's BDOS with two short cuts (tools/bdospatch.py, docs/SPEED.md "The BDOS's
# own time"): 1 = yes, 0 = as DRI made it
BDOSFAST  = 1

# 1: a drive without burst that knows JiffyDOS's protocol, an SD2IEC, is spoken to that way (src/boot/jiffy.s, docs/SD2IEC.md); the
# code stays in memory only if such a drive is there. 0: left out. NOBURST is for tests: devices not asked for burst, bit
# 0 = device 8 and so on (255: none)
JIFFY     = 1
NOBURST   = 0

# The pictures of CKTERM's low-res page and of TWCLOCK: a release's, a file in
# tools/pictures/ (docs/SCREENS.md). `make PICTURES=v0.8` has the old ones
PICTURES  = v0.11

# Smooth scrolling (bank0.z80 SMTH0, docs/CONSOLE.md "Smooth scrolling"):
# 1 = there, off until MODE SMOOTH ON; 0 = left out
SMOOTH    = 1

# A printer on the serial bus as LST: (bios8502.s c_prt, docs/DEVICES.md):
# 1 = yes, device 4 until MODE PRT says another; 0 = left out
PRINTER   = 1

# RS-232 on the user port as RDR:, PUN: and TTY:, CP/M 3's AUX: (bios8502.s
# c_stx, c_srx, docs/DEVICES.md): 1 = yes; 0 = left out
RS232     = 1

# What goes on the disks: 1 = yes, 0 = left out
# BBC BASIC with its samples (user area 5), CP/M 2.2 and CP/M 3
BBCBASIC  = 1
# the C disks, bdsc.d81 for CP/M 2.2 and cpm3/bdsc.d81, with make system and
# make cpm3 (docs/CLANG.md)
BDSC      = 1
# SamaruX, a Unix-like shell with its commands (GPL), user area 2, CP/M 2.2
SAMARUX   = 0

# 1581 reads (src/boot/bios8502.s cfill): 0 = logical mode, burst reads
# of up to 40 256-byte sectors; 1 = physical mode (CP/M 3's), always
# the whole track: 20 512-byte sectors, both sides, in one command. In
# VICE 1 reads a long file 1% faster, a 2K one takes twice as long.
FD81PHYS  = 0

# 1581 reads through our own code in the drive (src/boot/drv1581.s,
# docs/SPEED.md "Our own code in the 1581"): 1 = yes, 0 = the ROM's burst
# only (also with FD81PHYS = 1). FD81CLK: the drive's serial port takes
# FD81CLK + 1 us a bit: 6 is the ROM's own; 4 and 3 are faster in VICE,
# not tried on a real cable.
FD81CODE  = 1
FD81CLK   = 6
