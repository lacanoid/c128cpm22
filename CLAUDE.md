# Working notes: CP/M 2.2 for the C128

Read this first when continuing the project. It records what was decided,
why, what is verified and what is not. Update it at the end of each session.

## The project in one paragraph

A non-banked CP/M 2.2 for the Commodore 128: stock DRI CCP + BDOS
(`refs/cpm22`, assembled at our addresses), a new Z80 BIOS, and an 8502
helper (BIOS8502) for what the Z80 can't easily do (IEC disk I/O, the
REU's DMA trigger). Commodore's CP/M 3 BIOS (`refs/c128cpm/cpm/cx*.asm`)
is the hardware reference: copy its solutions, not its banked structure.
The user's motivation: faster, nicer console I/O than CP/M 3, plus
hard-disk and REU support.

## Decisions so far

- **Toolchain**: `asl` (Macroassembler AS) for all Z80 and 8080 code (the
  DRI sources in refs/cpm22 are formatted for it); `ca65`/`ld65` for the
  8502 side; VICE `x128` to run, `c1541` to inspect; `tools/mkd64.py`
  (ours, stdlib Python) makes bootable images. No other build deps.
- **make config** (the user, 2026-12-26: "an interactive unix program for
  user to (re)configure the build"): tools/config.py, a curses menu; only what
  differs from config.mk goes to local.mk (git-ignored). `make images` leaves
  it out (STOCK=1). A new build option: config.mk, OPTIONS in config.py,
  `$(B)/options.txt` in the Makefile; rules that use one depend on `$(CFG)`.
  M:'s light is one (LIGHTM, the user); so are LIGHTS, LOWRES, MOUSE and SMOOTH (the
  user, 2026-12-27; default 1): IF in the drivers; without the mouse the draw
  lock (CONMODE 10 E = 2, 3) must stay. The all-in build is byte-identical to
  the one before the options: compare after changes.
- **Memory map** (`config.mk`, docs/DESIGN.md): CP/M in **RAM bank 1**
  (as CP/M 3's TPA: no Z80 ROM at 0000h there). CCP D200, BDOS DA00,
  BIOS E800-FBFF (5 KB), common page area FC00-FFFF. TPA 52.25 KB (2 KB
  down from the first map; it went 1 KB lower for a while and came back
  once the cold-boot code left the resident BIOS: docs/DESIGN.md). CCP, BDOS,
  BIOS must stay contiguous (CCP+800h = BDOS, BDOS+0E00h = BIOS).
- **Common area** (FC00-FFFF, RCR 08h; src/bios/b85.z80 lists it), as
  CP/M 3's (cxequ.lib) where it can be:
  - FC00-FD00: IM 2 table, all FDh.
  - FD08: the BIOS8502 mailbox. It sits above the table, so not at
    CP/M 3's FD00.
  - FD20: B85CALL, with its stack below FDF0.
  - FDFD: JP KINT.
  - FE00: the 256-byte disk buffer.
  - FFD0-FFFF: the switch routines (FFD0 enable_z80, FFDC return_z80,
    FFE0 enable_6502, FFEE return_6502).
- **Disks** (docs/STORAGE.md, src/bios/diskdefs.z80): hard-disk partitions
  (C:, D:; `NHDPART` in config.mk, 0 for now: no driver yet and the
  resident BIOS needed the 512 bytes; at most 4) are fixed 8 MB DPBs (4K blocks, DSM 2047, 1024 dir entries, CKS 0,
  OFF 0), 512-byte device sectors, LBA = base + track*64 + sector/4.
- **REU RAM disk** (src/bios/reu.z80, docs/STORAGE.md): to 512K **CP/M
  3's layout** (the user: "as compatible with CP/M 3 as possible"):
  CP/M 3's DPBs and its label " ERTWINE VON" in entry 0 as the format
  key: kept if there, else E5h and the label (last).
  - **The EBR is honoured** (the user, 2026-12-25: "cp/m should honour
    EBR (and add an entry there, if it finds CP/3 ram disk)"): M: = its
    CPM partition; an EBR without one gets an entry for the free space
    from 0 (at most 512K). No EBR: over 512K a new one, else the whole
    REU, none written. Other partitions are never changed.
  - **Up to 4 MB** (the user: bigger than 512K): 256 blocks of 4-16K,
    label " C128CPM22  " (byte 15 = BSH), so CP/M 3 won't take it for
    its own. New partitions: REUNEW K (config.mk, 1024 since v0.9, the user; REU INSTALL offers a larger M:, INSROOM; a
    build option, the user); REU SIZE n changes it, files kept if they
    can (reu.z80 KEEP).
  - **Start on M:** (the user): label byte 14 = 'M' (REU BOOT
    ON; REU INSTALL, the user, copies A: to M: first); the C128 still boots from drive 8 and the BDOS logs in A: each warm boot.
  - REUINIT's buffers are EQUs at 1000h in the TPA, not in CPM22.SYS.
    BOOT is gone from the resident BIOS: COLD jumps to GOCPM.
  - Transfers through REUBUF (FF10-FF8F), not FE00 (the 1581's host
    sector); BIOS8502 command 4 starts the DMA.
  - The old design's CCP+BDOS copy on M:'s system track is gone.
- **Console** (src/bios/vdc.z80, docs/DESIGN.md, docs/CONSOLE.md):
  the VDC only (the user: leave the VIC alone; the boot shows a note on
  the VIC screen for 2 s if booted in 40 columns, then blanks it, as
  the user asked), ADM-3A/ADM-31/Kaypro
  sequences as cxem.asm. Monochrome or colour and 80 or 40 columns are
  switched at run time by MODE.COM (the user asked for MS-DOS-like
  MODE MONO/CO80/CO40 + help) via BIOS entry 18 CONMODE + 'C128',1 at
  BIOS+54. `VDCATTR` (config.mk) is only the mode at cold boot: 0 =
  monochrome (R25 bit 6 clear, colour from R26, no attribute RAM);
  1 = per-cell colour, blink, underline, half intensity. 40 columns:
  rgb64's horizontal values (the user's run64 repo), KERNAL's vertical.
- **CKTERM L** (the user, 2026-12-27: "in a loop, unattended, for fun
  displays"): all tests in colour, over and over; Q or ^C ends the program, ESC
  goes to the menu, in any test (KEYQ).
- **Fonts**: FONT.COM (src/test/cpm/font.hz) loads/saves the VDC font
  through CONMODE 3/4 (8 bytes a glyph; 1K file = 00-7F + reverse,
  2K = all 256); FONT DEFAULT = CONMODE 5, from a copy of 00-7F
  cold boot keeps at D000 in bank 0 (bios.z80 FONTCPY; 80-FF = its inverse). CONMODE version 4.
  Checked in VICE. Planned next (the user's idea): in colour mode
  reverse from the attribute bit so 80-FF are free glyphs (done: MouseText
  is in the second set).
- **No mode wider than 80 columns**: the user wants every console mode
  to work in VICE, and VICE draws nothing under 8-pixel characters and
  shows at most 81 columns correctly (its row buffer wraps at 82 back to
  41). Tried 132 (6-pixel) and 100 columns, both dropped
  (docs/CONSOLE.md "No wider screen").
- **User areas on the system disk** (the user: "arrange all these
  nicely in users"; option 1 chosen): 0 everyday programs + HELP, the
  CK* tests there with the SYS attribute; 1 assemblers (ASM, LOAD,
  DDT, MAC, RMAC, LINK, XREF, ZSID, Z80.LIB, SAMPLE.ASM); 2 applications
  and 3 games later (Makefile SYSFILES; mkd64 `U:NAME.EXT`, `/S`).
  - So the **DRI CCP is no longer stock**: tools/ccppatch.py makes the
    assembled copy (refs/ untouched). A command not in the current user
    area runs from user 0 of the same drive; $$$.SUB is read in user 0,
    so USER inside a submit file works; DRI's serial check is gone (for
    room). 5 bytes free in the CCP.
  - ZCPR 1.0 (make zsys) runs commands from user 0 itself (DEFUSR 0)
    but reads $$$.SUB in the current user area: USER in a submit file
    ends it there (17 bytes free in ZCPR; not patched for the release).
  - **ZSDOS's PIP bug fixed** (2026-12-27): PIP copies FCB byte S1, where
    ZSDOS has the user number; close now tries the current user area too
    (tools/zsys2asl.py CLOSU; 1 byte left in ZSDOS). tests/bdosrun.c runs a
    program on a real BDOS on the host (TR=1 traces the calls): use it first.
  - HELP looks for HELP.HLP in user 0 too.
  - **User 4 = the system's data files** (the user, 2026-12-26: "put
    fonts and similar system files in it's own user"): *.FN1, *.SFX, on
    the CP/M 3 disks too. FONT and SOUND try the current area, 4, 0
    (sysopen.inc); CONFIG and SETUP 0 and 4 for fonts. HELP.HLP
    stayed in 0.
  - **13 = TWDESK's trash, 14 = settings, 15 = kept for programs** (the
    user, 2026-12-26; ZPM3's disk has 10 help, 14 settings, 15 programs).
    CONFIG.INI and DESKTOP.INI are in 14; every reader tries 14, then 0, and
    writes where it found it.
- **WBOOT** reloads CCP+BDOS from the copy cold boot keeps in bank 0
  (E000, under the KERNAL ROM; CKZAP.COM tests it) and enters the CCP
  at CCP+3 (clear the buffer: CCP+0 re-ran the 4th word of the last
  command line). VDCINIT rebuilds the font at 2000h as ASCII + reverse
  (80-FF) from the KERNAL's set at 3000h. Colour: ESC ESC ESC 20h+n
  (char) / 30h+n (background), n = RGBI, as read from cxem.asm/cxkey.asm.
- **Keyboard** (src/bios/kbd.z80, docs/DESIGN.md): interrupt driven, as
  the user asked (CP/M 3 also scans in its interrupt, an 8-key state
  machine, and still loses keys when you type fast: docs/CPM3.md).
  - The interrupt: CIA1 timer B at ~60 Hz (the KERNAL leaves timer A
    stopped), Z80 IM 2. KINT runs on its own stack and scans CIA1 + VIC
    D02F into a 16-byte type-ahead buffer. CONST and CONIN only read the
    buffer.
  - KBINIT switches the VIC raster interrupt off: all sources share the
    IRQ line.
  - B85CALL runs with interrupts off and turns them back on if B85IEN = 1.
    It uses a flag, not `LD A,I`, because of the NMOS Z80's IFF2 bug.
  - Keys: key = col*8+row (CP/M 3 numbering), our own 2-byte table.
    CAPS LOCK is the 8502's port $01 bit 6, read through CAPSRD every
    tick (BIOS8502 command 1). C= is ignored.
- **Cold boot** (docs/DESIGN.md): each BIOS module has a resident part
  and a cold-boot part (`BIOSPART` 1 / 2; undefined = both, for the test
  programs). The cold-boot part (VDCINIT, the font, KBINIT, REUINIT and
  its buffers) is assembled at INIT_ORG = BC00 (config.mk), below the CCP,
  runs once, then programs overwrite it. New cold-boot-only code goes
  in the cold-boot part.
- **Loader** (src/boot/loader.s, docs/DESIGN.md "The CP/M loader"): the
  system disk is a CBM-DOS disk. BIOS8502
  is a file too (since v0.5; bank 0, loaded at 2200 (drive lights, drive code), runs at 2600). `CPM22.SYS` (C800 up to the end of the BIOS)
  is loaded by KERNAL LOAD into bank 1.
  - MMU: PCRs 3F/7F/3E/7E, RCR 08h (top 1 KB common).
  - CR is 7Fh while CP/M runs, 3Eh while BIOS8502 runs.
  - Page 0 and 1 point at bank 1 for the Z80 and at bank 0 for the
    8502, switched by B85CALL (src/bios/b85.z80, copied to FD20).
  - FFD0-FFFF hold CP/M 3's switch routines. The first start goes
    through FFEE: `LD (0FF02h),A`, `JP INITORG`.
- **BIOS top level** is src/bios/bios.z80 (lint.z80 is gone): the jump
  table, BOOT/WBOOT (WBOOT flushes the disk buffer, reloads CCP+BDOS),
  stubs for the missing drivers.
- **Disk I/O is burst (U0) already** (commit a76a10f, 2026-12-19): the
  1571 in CP/M 3's double-sided format next to the 1581 (picked per
  drive by a burst INQUIRE at login), burst reads and writes at 2 MHz,
  a **sector cache** in bank 0 (the user, 2026-12-25, was whole
  tracks: 160 sectors, 3000-CFFF, 4 places a position, LRU; tables
  1F20-213F; 8 sectors a miss, the rest of the track when sequential;
  writes go in too; docs/SPEED.md "The disk cache"). BIOS8502 may be
  2560 bytes at most (2600-2FFF; 2530 now, CP/M 3's 2557). 7-8 CBM blocks
  are free on the system tracks (INIT_ORG can go lower). A login (each warm boot) re-reads the key sector (the first
  cached after the last full login: the directory's first): the same as
  the cache = the same disk, the
  cache, type and DPB stay (no INQUIRE, no CBM-directory read); else
  a full login (INQUIRE, cache forgotten). Warm boot login 3.4 s ->
  0.66 s (CKWBOOT L, 2026-12-20). Risk accepted for now: a different
  disk whose sector is identical (a copy) keeps the old cache.
- **CP/M 3's 1581 disks** work in A:/B: too (the user: "make 1581 images
  compatible with each other"): at login a 1581 disk without our "CP/M
  AREA" partitions (CBM dir 40/3) gets CP/M 3's DPB (DSM 396, 128
  entries, OFF 0) and map (FDL3, type 2). Checked both ways in VICE;
  `make shots` cpm3disk.
- **cpmimg** (tools/cpmimg.c, `make cpmimg`): the C host tool the user
  asked for (dir/get/put/era/format; ours .d81, CP/M 3 .d64/.d71/.d81,
  `format -3`). tests/test_cpmimg.py checks it against the Python code.
- **XDIR.COM** (src/test/cpm/xdir.z80, the user asked for an extended
  directory): sorted, size in K from blocks, records (BDOS 35), RO/SYS/
  archive, totals, free space from the allocation vector; [S] = SYS
  files too; 1 column in 40-column mode (CONMODE NCOLS), pauses. On both
  disks. Checked in VICE on A:, B:, M:, 40 columns (2026-12-19).
- **CBM.COM** (src/test/cpm/cbm.z80, the user asked; c1541 the model):
  DIR/GET/PUT/CMD + c1541's names, a * prompt with no arguments (the
  user: "like pip"). BIOS8502 commands 6-9 (logical files 3 and 14,
  not 15: closing 15 would close CP/M's channels too); data through
  BKBUF (FF10), which is M:'s buffer too: copied out at once. Mailbox
  values are read before `kon` (the KERNAL hides FD08). A failed or
  ^C'd PUT scratches its file (the user: no splat files). Found under
  XSUB by its fixed address (BIOSAT E800; XSUB moves 0001's vector).
  Checked in VICE (2026-12-19). Not done (the user: later, when the
  BIOS has room): closing the CBM file at a warm boot mid-transfer.
  Queued (the user, 2026-12-20, after the warm boot fix): the prompt
  becomes `#8>` (the current IEC device: `#8>`, `#10>`; the user changed it from `8@`, 2026-12-20); typing a
  device number there switches drives.
- **REBOOT.COM** (the user, 2026-12-27): reboot.inc writes a 15-byte 8502
  stub over BIOS8502's entry (2600, bank 0) and calls it: the KERNAL's reset.
- **MAC, Z80.LIB, RMAC, LINK, XREF, ZSID** (the user asked,
  2026-12-19). MAC and ZSID: DRI's, from
  cpm.z80.de (mac-b.zip, zsid14.zip; downloaded with the user's OK,
  refs/macbin, refs/zsidbin, pinned; HTTP only, its HTTPS certificate
  has expired). ZSID is the unpatched one (the patch only changes the
  dump display). RMAC, LINK, XREF (not on that site) from RomWBW's
  Source/Images/d_cpm22/u0 (refs/drilink, the user's OK). RomWBW's
  MAC.COM differs from mac-b.zip's; ours (mac-b) is the one tested.
  Checked in VICE: MAC SAMPLE, a Z80.LIB program, RMAC x2 + LINK +
  running it, XREF, ZSID disassembly.
- **DUMP.COM** is ours (src/test/cpm/dump.z80: hex + characters); DRI's
  DUMP.COM is no longer on the disk.
- **1581 first, then the 1571** (the user's order). A:/B: = devices 8/9,
  src/bios/fd1581.z80, format in docs/STORAGE.md "1581":
  - Our own format: CP/M 3's half-track mapping, but OFF 4 (DOS tracks
    1-2 = system tracks, so the CP/M disk is the boot disk) and all of
    DOS track 40 skipped. The CP/M area is used in the BAM and covered by
    two CBM partition entries. Not CP/M 3 compatible (its OFF 0 puts the
    CP/M directory on the boot track).
  - DRI deblocking on 256-byte host sectors, FE00 as the host buffer.
  - BIOS8502 commands 2/3 (read/write a DOS sector) through the KERNAL's
    U1/U2 and B-P on channels 15 and 2, kept open (as fast8502.asm).
  - With CR = 00h the 8502 sees ROM at FC00-FFFF: copy the mailbox (and
    FE00) before switching the KERNAL in. That was the first bug: SETLFS
    got device FFh.
- **Starting CP/M from BASIC**: `CPM`, the first file on the system
  disk (src/boot/cpmprg.s, at 1C01), shares
  src/boot/startcpm.inc with the boot sector. `mkd64.py` without
  `--boot` makes a disk that can't boot (build/cpmrun.d81, for the
  `run"cpm"` test).
- **docs/CPM3.md**: how Commodore's CP/M 3 works (sources + what we
  checked on its disks): BIOS8502 commands, interrupts, disk formats
  and login, USERF, SCB, and what we take from it. MFM formats: left
  out for now (the user).
- **CP/M 3 for comparisons**: Commodore's 28 May 87 boot disk from
  zimmers.net (the user's choice) in disks/ (git-ignored).
  tools/cpm3d64.py puts files on it; its 1541 layout is in
  docs/STORAGE.md. PROFILE.SUB runs a test at boot (needs SUBMIT.COM,
  which is on that disk). Compare in 80 columns only (the user).
- **Utilities**: DRI's CP/M 2.2 .COM files from cpm22-b.zip (the user
  agreed to the download; refs/cpm22bin via tools/fetch-refs.sh, sha256
  pinned, not committed). Its DUMP.ASM is damaged (one record all E5h),
  so it is left out; src/help/sample.asm is the ASM example. HELP.COM
  (src/test/cpm/help.hz) shows src/help/help.hlp: an introduction,
  then "@TOPIC" lines. Long topics page after 22 lines (not tested: no
  topic is that long yet).
- **SamaruX, BBC BASIC, C as build options** (the user, 2026-12-27): SAMARUX (0: not on
  the images), BBCBASIC, BDSC (whether make builds the C disks). help.hlp's lines and
  topics marked {SX}, {BBC} go with them (tools/mkhelp3.py -o).
- **SamaruX** (2026-12-20, the user: "add SamaruX to 0.2"): user 2,
  SX.COM + .X commands, our src/samarux/profile.sx / profcpm.sx (TERM
  adm, BINDIR/MANPATH a2:), source zip in images/. SX2.COM (all built
  in) breaks in our TPA (fortune/man with a 4.5K+ file kill the
  console; our system survives B000-D9FF overwritten: SamaruX's own
  heap/stack). It is slow (~300 chars/s, ~5000 cycles a character,
  measured by PC sampling: its C runtime and CONST, not our disk).
  CP/M mode (SX cmd) gets the CCP's upper case: options fail there.
- **Fonts** (the user, 2026-12-20): font 1 (first set 80-FF) is
  reserved for the user (Latin-n, other 8-bit sets). Ours go in font 3
  (second set 80-FF): CP437 frames and shades at B0-DF, the Atari ST's
  close/full/size boxes at AD-AF (our own drawings), maybe signs at
  80-AC: the user chose a big bullet, a note and solid triangles (also
  for disclosure), at A7-AC; the rest left out (in Latin-1 or MouseText). Done 2026-12-20:
  the glyphs are loaded by TWIN's TWINIT (not the BIOS: the user wants
  VDI/AES out of it), VBOX/VFRAME styles (TWFRM), TWDEMO and FILES use
  them; FONT CHARS (was MODE CHARS, the user, 2026-12-25) shows all four fonts (CONF's map; CONF itself is
  CP/M 3 only: it pokes bank 0 and patches Commodore's BIOS). Not done:
  ESC M 2 (print 80-FF from font 3): the resident BIOS has 1 byte.
  Reserved for applications (the user, 2026-12-20): font 2's 60-7F and
  font 3's E0-FE (TWIN's TWAPPG loads them); font 2's 00-3F and font
  3's 80-A6 are kept for the system (95-A6 TWIN's Atari ST frames, bars
  and scroll arrows, 2026-12-20; 80-94 free).
  Language sets for font 1 (the user, 2026-12-20): Latin-1, Latin-2,
  Latin-9, CP437 first, loaded by FONT; then Arabic (ISO 8859-6: all
  glyphs our own, isolated forms first; right-to-left and shaping not
  planned unless the user asks). Made by tools/mkfn1.py from
  refs/fonts: font8x8 (public domain) for LATIN1 and CP437, kbd 2.9.0's
  console fonts (GPL) for the rest (the user said "look for fonts on
  the internet"; downloads OK'd 2026-12-20). Greek
  (ISO 8859-7, font8x8 + our accented capitals) and APL (IBM 907's upper
  half, our own glyphs: tools/aplfont.py, docs/APL.md) done 2026-12-26
  (the user: "do add greek and APL fonts").
  FILES's startup screen, "Reading A0:..." and the top-line drive/
  user buttons done 2026-12-20 (no hourglass: the BIOS has no such
  shape yet; the clicks not tested, only drawn). Was: the user, 2026-12-20, after the CONOUT profiling): draw the
  screen at once at startup, then say what it is doing in slow work
  ("Reading A:..." in the status line, the hourglass pointer) while it
  reads a directory or a file; clickable drive and user buttons (a
  row of A: B: M: ... and 0-15 to click, besides the keys).
  TWIN redraws (the user, 2026-12-20): raising a window draws only that
  window (nothing covers it then); closing, moving or lowering one
  redraws only the uncovered areas, and only the windows under them.
  Less flicker in TWDEMO. Raising done 2026-12-20 (RAISE);
  closing/moving done too (UNCOV: the desktop in the old rectangle,
  then the windows over it and over those, back to front).
  Off-screen drawing (twin.z80 TWOFF/TWBLIT, VDC 1000-1FFF, refused
  while VSAVE holds something): each cell changes once. Menu moves
  change attributes only. Next (the user, 2026-12-20): the window
  manager (records, z-order, frames, raise/close/move with these
  redraws) moves from TWDEMO into twin.z80 as the AES's: "AES
  should handle the window frames anyway, so it can redraw them
  quickly"; programs draw only the insides (a callback per window).
  Icons (the user, 2026-12-20, after the Atari ST's 4-glyph man with a
  pipe at 1C-1F): application-defined icons, 2x2 glyphs each, in font
  2's 00-3F (the system's: 16 icons); icon 0 "the icon" of the
  program (title bar, alerts). Ours drawn, not the ST's (Atari's font,
  a SubGenius image). Not built yet: TWIN call to load / draw one.
  Mouse ideas (the user, 2026-12-20, later): a pointer two cells
  wide (an option, for finer shapes); a busy pointer from MouseText's
  hourglass (second set 43h).
- **Ideas the user raised, queued**: a Z80 build (the user: "build the
  z80 build as well", then CKSPEED on it into docs/SPEED.md): researched
  in docs/ZSYSTEM.md (ZSDOS GPL + ZCPR 1.0 fit our slots; ZPM3 needs a
  banked CP/M 3, which is also where more TPA would come from); the
  sources from github.com/wwarthen/RomWBW (Source/ZSDOS, Source/ZCPR)
  were downloaded with the user's OK (2026-12-19) to refs/zsystem/
  (commit 6ac9b1f, not committed, pinned in fetch-refs.sh).
  **Built** (2026-12-19): `make zsys` (ZSYS=1, build/zsys/), converted
  by tools/zsys2asl.py (refs/ untouched); boots, cpmtest and utiltest
  pass in VICE; CKSPEED 967 chars/s vs DRI 1051 (docs/SPEED.md,
  docs/ZSYSTEM.md). images/zsdos.d81 (the user asked, 2026-12-19; ZCPR's
  licence unclear, ZSDOS's source named in images/readme.txt). Sign-on
  "ZSDOS 1.1 + ZCPR 1.0" (bios.z80 ZSYS). ZSDOS's flag bit 6 (relaxed
  path) is off: with it PIP B:=X left B:X.$$$. ZSDOS tools in
  refs/zsystem/tools (user's OK); COPY ZXD ZSCONFIG FILEATTR RELOG on
  the disk; docs/ZSDOS.md "ZSDOS for CP/M people" (the user asked).
- **MODE VIC [n|OFF]** (CONMODE 6, version 5): the VIC in hires bitmap
  mode straight over the track cache in bank 0 (the user: "the disk
  buffers are the bitmap"), colours from whatever memory is under the
  matrix (accepted), BIOS8502 stays at 2 MHz (the user: "leave it in
  fast mode"), so the picture breaks up while it works. Tell the user files
  and sizes before downloading. ADM-31: ESC Q/W and ^_ added (vdctest row 13);
  ESC G n is now the ADM-31's mask (1 underline, 2 blink, 4 reverse;
  CP/M 3 differs on G1/G3). docs/CONSOLE.md compares us, CP/M 3 and
  the ADM-31 manual (DP-211, downloaded with the user's OK to
  disks/adm31/, git-ignored). ESC ? (read cursor) answers row+20h,
  col+20h, CR through the type-ahead buffer (KBPUT); CKCUR.COM checks it
  (passed in VICE, 2026-12-19). ^G rings CP/M 3's SID tone; ESC D/L
  skip their 4 bytes (CKBELL.COM; the skip seen in VICE).
  CKTERM.COM (src/test/cpm/ckterm.z80, `make
  build/term.png`) shows the features and the four fonts (chars.inc,
  shared with FONT CHARS); no automatic check.
- **TWFILES runs programs** (the user, 2026-12-25): RUNF appends two
  records to $$$.SUB on A: (user 0; ZCPR: the current user area) and
  sets 0004h; the second, `A:TWFILES d:NAME.COM Rduus`, comes back.
  Checked in VICE on both builds by keys.
- **GUI programs acknowledge an action at once** (the user, 2026-12-25:
  "otherwise the user has no idea what is going on because it seems the
  computer just froze"): a message and the hourglass before any disk
  access (twfiles.z80 BUSYF1, HGON; setup.hz show_message), and a line on
  the cleared screen while the CCP loads a program. Check it in real
  time (warp off), not in warp.
- **TWDESK.COM**, a prototype (the user, 2026-12-26: "a GEM desktop-like
  environment (shell). use good stuff from twdemo and twfiles"):
  src/test/cpm/twdesk.z80, docs/TWIN.md "TWDESK". TWDEMO's window manager
  is now twaes.inc, TWFILES's directory/viewer/run code twshell.inc
  (sections by TWSEC): change them for all their programs. Greys ("go
  easy on the color"), the trash = user area 13 (moved there without
  asking, "Empty trash" asks), Preferences only for the obscure options
  (how files are shown: the View menu), Save desktop as GEM's
  (A:DESKTOP.INI, user 14), user areas are folders in the windows only, a
  progress bar when copying, text view (T): the user. A real mouse works,
  copy and paste too (the user, 2026-12-26). 0.2 (same day): names for user
  areas, several files, rename and attributes in Info, files on the desktop,
  a file dropped on a program; seen in VICE, mouse faked; a real mouse:
  the user. On CP/M 3 programs start
  through TWRUN.COM from user areas other than 0 (docs/TWIN.md).
- **VI.COM** (src/test/cpm/vi.z80; the user, 2026-12-25: "a simple unix
  vi editor clone", RUN/STOP = ESC, cursor keys): gap in insert mode,
  one undo record, lines not wrapped. `make test` runs it on
  tests/z80run.c (a host Z80 + BDOS + ADM-3A screen; good for other
  .COMs too): the saved files against vim's (vi_expected.json,
  VI_VIM=1 makes it again), the screen against a ^L redraw, random keys.
  Seen in VICE too. Not there: :s, marks, named buffers.
- **Free programs** (the user, 2026-12-25): TE KCALC CAL (user 2),
  CWORDLE (user 3), GPL, refs/te kcalc cpmcal cwordle. Lighthouse of
  Doom dropped (the user): ANSI codes, and it writes D000-F75D (our
  CCP, BDOS, BIOS). All files now need ~600K: REU INSTALL copies user
  0 and 1 first and leaves out what does not fit of 2 and up.
- **Each language in its own user area** (the user, 2026-12-27: "put
  languages in separate users"): 1 assemblers, 5 BBC BASIC with samples,
  C later in another. BBCBASIC.COM is SYS there: TWDESK shows only the
  samples. BASIC.COM (ours) is in 0 and finds BBCBASIC.COM in
  the current area, 5, or 5 on A:, so TWDESK opens .BBC files anywhere.
- **BASIC samples** (src/basic/*.bas, the user, 2026-12-27): text without
  line numbers; tools/mkbbc.py tokenises (checked against the author's
  own test programs). A sample ends with QUIT, back to TWDESK.
- **BBC BASIC and cpmtris** (the user, 2026-12-26: "Download both";
  refs/bbcbasic, refs/cpmtris): BBCBASIC.COM is the author's file
  unchanged (the name "BBC BASIC" is not for forks); our BASIC.COM
  (src/test/cpm/basic.z80) loads it and puts our first page over its
  DIST page in memory (CIA2 timers A and B for TIME). Seen in VICE on 2.2
  and CP/M 3; its own tests pass but FILETEST stops at line 550 (EOF#
  while writing backwards), with the untouched original as well. It
  polls the keyboard as it prints and keeps one key: a pasted text loses
  characters. cpmtris: tools/mktris.py changes the source; without the
  changes it assembles to the author's .COM (tests/test_mktris.py).
- **Mouse hidden until it moves**: CONMODE 10 E = 4 (TWFILES, the
  user; TWDEMO stays with E = 1: "twdemo is fine").
- **README.md** (the user, 2026-12-27): features first; the introduction
  (YouTube) at the top, screenshots in docs/SCREENSHOTS.md since 2027-01-01 (the user; docs/pictures, taken in VICE), docs listed most important first;
  images/README.md says what each image is. Keep both up to date.
- **images/**: a built system disk (`make images`) and readme.txt are
  committed (the user asked); README.TXT is on the disk too.
- **Test disk**: `mkd64.py --cpm1581 --cpmfile ... --sub ...` writes CP/M
  files and a `$$$.SUB` for the CCP to run at boot, so CP/M itself is
  tested unattended. CP/M test programs go in src/test/cpm/ (a .COM's
  `DS` tail is not in the file: clear it; end with `JP 0`, as the CCP
  keeps the program's DMA address after a RET).
- **REU transfers**: as CP/M 3 (cxramdsk.asm): Z80 sets the REU registers
  with OUT, the 8502 fires the command, data bounces through the common
  buffer at FE00 (the DMA sees bank 0).

## Verified vs. not

Verified:
- `tools/mkd64.py`: unit tests (`make test`), .d64, .d71 and .d81 BAM
  layout. The smoke test image is a .d81 (1581 in drive 8).
- Smoke test (2026-12-18): asl builds `z80hello.z80`, ca65/ld65 build
  `smoke.s`, and `build/smoke.d81` boots in VICE 3.10 x128 with a 1581 on
  drive 8: boot message, Z80 hello on the VDC, `Z80 RAN AND CAME BACK: OK`.
  x128 is not on PATH here: `make run X128=/Applications/vice-x86-64-sdl2-3.10/bin/x128`.
- `make lint` assembles `src/bios/bios.z80` and all modules.
- **1581 driver** (2026-12-19, `make shots`): boots to `A>`; the
  cpmtest.d81 `$$$.SUB` run passes in VICE: DIR, TYPE (also a file in
  block 380, past DOS track 40), CKHELLO.COM, CKWRITE.COM (200 records
  written, read back, checked), SAVE, REN, ERA; tests/check_cpmtest.py
  finds the right data on the image afterwards. 27 host tests pass.
  Same with a JiffyDOS 1581 ROM (roms/JiffyDOS_1581.bin, the user's;
  `make shots` runs it when the file is there). Not tested: B: (device
  9), disk change, write errors / no drive.
- **JiffyDOS 1581** (2026-12-19): boot sector and `RUN"CPM"` (after
  FAST too) both boot, and the cpmtest run passes.
- **Utilities** (2026-12-19, `make shots`, utiltest): HELP, HELP PIP,
  an unknown topic, STAT, STAT DSK:, STAT *.*, PIP with [V], ASM + LOAD
  of SAMPLE.ASM and running it all work; tests/check_utiltest.py checks
  the files on the image.
- **Disk tests** (2026-12-19, `make shots`): B: on drive 9 (PIP [V]
  to it, a drive change inside `$$$.SUB`), a disk change mid-run
  (CKSWAP.COM + tools/vicetest-swap.py through VICE's monitor), and by
  hand: no drive 9, drive without disk, write-protected disk all give
  "Bdos Err On B: Bad Sector" and wait, no hang.
  - Found and fixed: the timer tick's CAPS LOCK call overwrote the
    mailbox while the BIOS was filling it for a disk call (device 73h,
    KERNAL hung): CAPSRD now saves and restores B85CMD/B85DAT.
  - Found and fixed: the resident BIOS's DS variables were not in
    CPM22.SYS, so they started as RAM garbage; the colour build could
    not read A: at all. A `db 0` after the last DS makes p2bin zero
    them. `make shots` now runs the CP/M test on the colour build too.
- **M:** (2026-12-19, `make shots`, tests/check_reu.py on VICE's REU
  image): 128K, 512K, 2 MB, 16 MB REUs; CP/M 3 lists, types and writes
  our M:, ours reads CP/M 3's; an EBR with XDOS in bank 7 of a 512K REU
  leaves M: off and the REU untouched.
- **Console speed** (2026-12-19, `make speed`, docs/SPEED.md): now 1232
  chars/s mono, 1000 colour (attribute runs, ATRFL), CP/M 3 263; timer interrupt 2.1% (CP/M 3
  19.8%): CAPS LOCK every 8th tick (KCAPEV; 30 was tried, the user
  wanted 8), no scan while no key is
  down, the cursor moved at the tick (VDCBSY/CURDRT: the tick never
  splits a VDC access; the mouse driver must keep that rule).
- **Never run two makes in one build dir** (2026-12-20): a `rm -rf
  build && make` while a background `make shots` ran gave a CPM22.SYS
  with an empty cold-boot part (the disk hangs at "BOOTING CP/M
  2.2..."). Wait for a test run before building. A build that
  failed (exit 2) and worked when run again made a disk that hung at
  "BOOTING" (2026-12-25): p2bin left bios-init.bin all zeros and make
  then took it as done. .DELETE_ON_ERROR now deletes such files; p2bin
  failed because its output went to /dev/null ("Not a typewriter"; found
  2026-12-27): the Makefile now calls it with -q.
- **Latent bug, not understood**: with no 8502 call in the tick at all
  the boot or CKSPEED crashes (Z80 halted in bank 0, SP near FF01).
  Some regular B85CALL (even command 0) prevents it; CAPS LOCK every
  8th tick (and 30th, tried) is enough. Don't remove the tick's 8502 call before this
  is found.
- **The CCP's stack is 8 words, right after its code** (JMP CCP is its last
  instruction). A program that goes back to the CCP by RET, without a warm
  boot, must not call the BIOS on it: CONFIG BOOT did (SETMOD 8 deep + the
  timer tick's return address = the JMP overwritten), a hang at a later
  command that came and went with the timing (found 2026-12-27, there since
  v0.4). VICE's monitor: its watchpoints and `chis` don't see the Z80;
  `break exec` on Z80 addresses and `r` do.
- **Sounds** (src/bios/sound.z80, docs/CONSOLE.md "Sounds"; the user
  asked for sonido64's KLING format): 48 slots of 12-byte effect rows
  in bank 0 (DC00, names DE40), the player ported from sonido64's
  snd_frame, run by the timer tick (every 6th skipped: 50 Hz). ^G =
  slot BELSLT (0), each key = CLKSLT (1, on by default as CP/M 3), ESC
  S n = slot n-20h. MODE SOUND VOL= (one SID volume; 0 = no SID writes),
  MODE BELL/CLICK n|OFF + PITCH= WAVE= LENGTH= ADSR. SOUND.COM lists,
  loads .SN64 (type SFX; ALARMS.SFX, GAME.SFX on the disk from
  src/sounds/, tools/mksfx.py) and plays. CONMODE version 7: 7/8 copy
  to/from bank 0, 9 play. Checked in VICE (the voice state plays a
  255-frame looping row to the end); the sound itself not heard (no
  audio in the tests).
- **Mouse** (2026-12-19, the user's spec; docs/CONSOLE.md "Mouse"): a
  1351 in port 1, explicitly enabled (MODE MOUSE ON|OFF COLOR=c
  SHAPE=ARROW|BLOCK|LINE|BOX|CROSS (the user asked for shapes),
  CONMODE 10, version 8), colour mode only, the pointer = alternate-set
  glyph FF (attribute bit 7) composited from the cell's glyph, its own
  colour (the user), whole cells (the user). Hidden only when needed
  (the user: "hiding and showing for each print will kill the
  performance"): typing, a character into its cell, fills/copies; shown
  again only by a move. Code in bank 0, run from the tick. Checked in
  VICE by moving it through the monitor (MX/MY in bank 0): drawing,
  moving, restoring the cell, typing-hide, colour. Real motion and the
  buttons: not tested yet (needs the user, by hand).
- **ESC G 8** line drawing (font 01-0B), **MouseText** (colour mode:
  the second set's 40-5F, attribute bit 7, ESC M 1; font 1's 80-FF
  blank and free, the user's idea, 2026-12-19), colour-mode reverse from the
  attribute bit: CKTERM's second screen, checked in VICE on both builds
  and across MODE MONO / CO80 (2026-12-19). GFXCPY D800 in bank 0.
- **Room (2026-12-27, the user: "Free up space first")**: resident BIOS
  about 300 bytes free after low-res (560 before), bank 0 part now at 1300-1BFF (292 free),
  BIOS8502 ~390 free at 2600 + 624 in its LOW segment (0400: the 8502
  only, the Z80 reads its ROM below 1000 in bank 0), CP/M 3's banked BIOS
  1.8 KB (limit 8800). The keyboard scan is kbscan.z80 in bank 0 (KBDB0).
  MXTAB must stay 13 bytes after MBUT (clip.z80; checked at build). Table:
  docs/DESIGN.md "Room". The older numbers below are history.
- BIOS size (2026-12-19, after the mouse; 2026-12-20: 1 byte free again after the CONOUT fast path; bank 0 part 4D3h with the copy/paste hook (2026-12-26), cold-boot part to D1EA: 22 bytes left below D1FF; after smooth scrolling 2026-12-26: 18 bytes free, bank 0 part 578h, INIT_ORG C200 with 102 left, 7 CBM blocks free): resident E800-FB79,
  **133 bytes free** (`NHDPART` 0); the cold-boot part C300-D128
  (limit D1FF), the bank 0 part 1000 bytes at F600 in bank 0 (limit
  FBC0; it travels in the cold-boot part, so it grows INIT_ORG down).
  The sound player skips its voices once all three are idle (SNDIDC):
  tick 2.1%, BDOS 1236 chars/s mono, 858 colour (docs/SPEED.md).
  Anything new in the BIOS needs rarely used code moved to bank 0 first.
- **Bank 0 part** (src/bios/bank0.z80, docs/DESIGN.md "The BIOS's bank
  0 part"): assembled for B0_ORG (1300) inside the cold-boot part, copied
  to bank 0 by COLD, called through B0CALL (common area, A = function,
  interrupts off, stack in bank 0). B85CALL now restores the caller's
  CR (B85CR FD1B), so bank 0 code may call BIOS8502. Bank 0 code can't
  see the resident variables: stubs pass them in registers. Moved so
  far: VICVW, FNTDEF/FNTHI (checked in VICE: MODE VIC n / OFF / status,
  FONT DEFAULT, MODE CO80 + CKTERM), FDLOGIN's CBM-directory scan
  (FDSCN0), the mouse. Next candidates: FNTPUT/FNTGET
  (need bank 1 data via BKBUF), SETMOD (uses many resident variables),
  FDLOGIN's CBM-directory scan (FE00 is common).
- **First boot** (2026-12-19, `make system shots`): the system disk
  boots in VICE.
  - Screen: the sign-on, then the DRI CCP's `Bdos Err On A: Select`
    (A: has no driver yet).
  - Checked live through VICE's remote monitor: the Z80 spins in
    CONIN, and the mailbox (FD08 since the IM 2 table) holds `01 73`.
    That value is written only by the timer interrupt's CAPS LOCK call
    to BIOS8502, so it shows both the interrupt and the 8502 round trip
    work, page 0/1 switching included. Also seen: I = FC, FC00-FD00 all
    FDh, `JP KINT` at FDFD.
  - Page zero holds `JP E803` and `JP DA06`.
  - CIA1 timer B counts.
- `make cpm22`: ccp.bin 2048 and bdos.bin 3584 bytes at D200/DA00. This
  asl rejects the DRI sources' `.cpu 8080`, so the Makefile assembles a
  copy in build/ with a plain `cpu 8080`.
- VDC console (`make vdctest shots`): both builds pass src/test/vdctest.z80
  in VICE (all 95 ASCII glyphs, reverse, cursor addressing, clear EOL/EOS,
  insert/delete line, scroll, wrap, blinking block cursor; attribute
  build: half intensity, underline, 16 colours).
- BIOS size before the 1581 driver: resident E800-F2BE. Cold-boot part
  room: D200 is the limit.
- Keyboard, interrupt driven (timer B, IM 2): tested by hand in x128
  by the user (2026-12-19, `make run-kbdtest`). Typing, CAPS LOCK
  through the 8502 (toggled several times) and auto-repeat all work.
  Type-ahead while a program is busy is not tested yet: it needs a
  real CP/M program.
- **macOS privacy blocks Claude's shell from ~/Documents** ("Operation
  not permitted"), where the user keeps ROMs and VICE's config points.
  x128 started from here then runs without them (a missing drive ROM =
  no drive; the user's own vicerc segfaults). Use `-default` and ROMs
  copied into roms/ (git-ignored: not ours to publish). The user's VICE
  has JiffyDOS drive ROMs, 256K RAM, a 16 MB REU, a function ROM.
- `make shots` / tools/vicetest.sh run x128 in the background
  (SDL_MAC_BACKGROUND_APP): checked that it never took the focus. Its
  watchdog (VICE_TIMEOUT, 180 s) kills a hung x128, including the
  detached real binary behind the macOS wrapper: tested with a 3 s limit.
- C128 facts with sources (docs/DESIGN.md has the citations): boot sector
  format; Z80 resumes at FFEE of the RAM it sees; Z80 ROM at 0000-0FFF in
  bank 0; CP/M 3's MMU table, common area and bank 0 layout (cxequ.lib).
- EBR layout read from sonido64's xdos64.s (P_TAB 16, B_TAB 80, entry =
  12-byte name + first page/bank + last page/bank, "XEBR",3).

**Not verified yet** (the first session could not run outside tools):
- Blink (ESC B 2) only seen in one frame, not seen blinking.
- Keyboard repeat timing: timer B's period KTICK = 16667 CIA cycles is
  about 60 Hz (61 NTSC, 59 PAL); repeat works, its rate not measured.

## Next steps

**v0.5 scope (the user, 2026-12-26):** our own 1581 drive code ("let's
try this to see how well it works": built the same day, 42.2 -> 28.8 s for
200K, docs/SPEED.md; src/boot/drv1581.s, config.mk FD81CODE, FD81CLK; the
clock faster than the ROM's needs a try on a real cable); drive activity lights (done); the build
number at boot (done: Makefile buildno.inc, the number of the commit;
in the sign-ons and CONFIG's); a few more free programs, such as BBC
BASIC (done); TWDESK: selecting several files, rename and file info, programs
on the desktop, dropping a file on a program (done, 0.2).
Smooth scrolling as a VT220's (the user): built 2026-12-26, off by default:
MODE SMOOTH ON|OFF|1|2|4, CONFIG.INI SMOOTH=, SETUP, CONMODE version 11
(bank0.z80 SMTH0, docs/CONSOLE.md); all four systems, seen in VICE only. No disk copy or format in
TWDESK; "New folder" ("huh?") only if the user wants it. ^S/^C jumping
the key queue on CP/M 3: dropped by the user.

**v0.6 released 2026-12-27** (build 77: BDS C with a vi menu, low-res graphics,
cpm22.prg and cpm3.prg, the desk accessories, CKTERM's loop, the new READMEs).
**K: reading is done** (2026-12-27, docs/CBMDISK.md; host tests and VICE on
CP/M 3 and ZPM3; 30K: 1581 5.5 s, 1571 11.0, 1541 86). RSX facts: linked for 0100h
(tools/mkrsx.py); the CCP writes the current drive into the SCB (3Eh), so keep no
copy; after a drive error the first INQUIRE fails: ask twice. The BIOS
does not know K:, so programs that ask it for drives need kdrive.inc. CBM's `#8>`
prompt is done too.
**v0.8 scope (the user, 2026-12-27):** writing to K: (**done**, below), networking
(WiC64), screenshot files, more short videos.
**K: writing** (2026-12-27; cbmrsx.z80, docs/CBMDISK.md): by sectors (command 3), the
BAM in memory, everything on the disk at FCLOSE; DROP (functions 13, 37, 98) forgets
what was not closed. TWDESK's trash there = type DEL (the user's idea), user area
13, BDOS call 96 (ours). Tests: tests/test_cbmrsx.py `check` looks at every block; VICE:
all three drives, VALIDATE changes nothing.
Since 2026-12-30 (the user) a CBM name without a type gets PRG, SEQ, USR as its CP/M type, both ways (cbmrsx.z80 MKNAME, TAKEN, FREN).
**NET.COM** (2026-12-27; net.z80, docs/NETWORK.md, tests/test_net.py with a WiC64 in
z80run.c -n): all in the TPA, CIA2 by the Z80, nothing in the BIOS. VICE: -userportdevice
23, only one device there. **NET BBS** (the user:
"include a list for easy selection", in a file of its own): src/help/bbs.lst, BBS.LST in user
4; the terminal keeps the cursor itself (TROW, TCOL), loads CP437 for the call and puts
the old glyphs back. README pictures: Bottomless Abyss prints the caller's address, so
not that one. Not tried: a real WiC64. NET TIME SET and TWCLOCK NET
(the user, same day): wic64.inc, systime.inc, shared; the WiC64's summer time is fixed in its
firmware, so +h corrects. Not there: uploading, the WiFi's password.
**LIGHTS=KEY** (2026-12-27): lopt 2; CONIN keeps 0 in KWAIT (FD07) while it waits; `Ready.`
first in the row (columns 0-7), then the even drive (9), the odd one (19), the REU (29).
**Pictures of the screen, TWCLOCK, sounds** (2026-12-27; docs/SCREENS.md): C= P (kbscan.z80,
request at FF9F, done by CONST: vdc.z80 SHOT; the copy at VDC C000, 64K VDC only), SCREEN.COM (SHOT until 2026-12-30, the user; HELP SCREEN was the codes, now HELP CODES),
.SCR files (scr.hz, tools/scr.py; sprites too), TWCLOCK.COM (twclock.hz, clkdate.inc,
tools/mkclock.py draws the four seasons; tests/test_twclock.py). **Pictures by release** (the user, 2026-12-29: "a different beach/clock picture
for each release. keep archive of old ones", "tarock themed, like cards ... or tarot. we could choose one for each
release", "even a different sprite animation in ckterm"): tools/pictures/vN_N.py, PICTURES in config.mk; v0.9 = IX, the
Hermit; **never name coming cards or their motifs in anything public** (the user, 2027-01-02; they are in the private memory, the files in build/secret); v0.10 = X, the Wheel of Fortune (2026-12-30: turns; a fair for TWCLOCK); docs/SCREENS.md. ZPM3's disk has 0K free since. MODE MOUSE ON finds the
key buffer by the first bytes of CONST (setmode.hz set_copying): C= P's code there broke pasting in
build 83 (fixed; tests/test_paste.py). CONMODE version 16. New
bell; slots 23-27 ASK OOPS READY DING GONG, 28-35 their further notes; SNDHSH before a
drive works (a sound hung). WBOOT keeps the key the BDOS had read ahead (tests/
test_bdoskey.py). Resident BIOS: 50 bytes free. Not on the ZPM3 disk (2K free): TWCLOCK (CLOCK until the user renamed it).
Movies, build/video/ (dated, not committed): console, disks and so on, the-desktop,
c-compiler, bbc-basic; each ends with the GitHub address (the user).
`make shots` checks no pictures of vdctest: it had crashed at the first scroll since
smooth scrolling, with rc 0 (fixed: B0CALL's stub). Look at the pictures too. CONMODE 13
wants B set (0: black drawn too): the clock's digits piled up without it.
**Found by filming (2026-12-27, build 85):** MODE MOUSE ON no longer knew CONST (build 83
only); the copied text was in the cache's tables since v0.5: now D500 (2.2), 1100 (CP/M 3),
clip.z80 CLTX. TWCLOCK ANALOG and A (the user). TWDESK looks for .ACC files on A:, its own
drive, M:, and runs one opened from a folder. **Films** (the user: 2 minutes, the same first
and last screens, © MMXXVI, cropped to the text and the status line, 4:3): ten, build/video/
*-long.mp4.
**TWDESK by keys** (the user, 2026-12-28; build 86, docs/TWIN.md): W, Z, Y, U; TWKBEG
(twin.z80): the cursor keys as the pointer in a drag. TWEVNT gives ^C as ESC. Accessories:
white frame, close box in the corner, ^W moves. Notepad's file grows by the page. REU
INSTALL: user 14 right after 0. `images/*.d81` the user has run in VICE differ from git:
keep a copy in build/ before `make images`.
**Clipboard and five accessories** (the user, 2026-12-28; docs/TWIN.md, docs/CONSOLE.md
"Copy and paste"): "CLP", text, 0 at D500 / 1100 in bank 0; twclip.inc, C= C/V/X in
kbscan.z80 (SHTREQ FF9F), key table in kbtab.z80. CONTROL, CALENDAR, PUZZLE, KEYCAPS,
SOUNDS.ACC (tests/test_accs.py). clip.z80 is 800 bytes, its limit; ZPM3's disk is full:
without ED, PUZZLE.ACC, two BBC samples.
**Low-res on and off without a flash** (2026-12-28, build 87; the user saw it in a film):
lores.z80 LRDARK makes the screen black (R26 = 0, attributes off), all widths are set in
one table (split up, VICE shifts a column in 40 columns), written as a frame starts
(LRWAIT: later, the VDC's row counter runs past the new height for some frames); lit at
the next one; off: SETMOD sets R26 last. INIT_ORG BA00. CP/M 3's banked part: ~10 bytes free. Test disks built without local.mk start in monochrome:
`MODE CO80` first, or the mouse is refused. The docs were checked against the code that
day; COPYING.TXT (GPL 2) had been missing from the disks without SamaruX.
**After v0.9** (the user, 2026-12-29; the order is in docs/PLAN.md "The order"): TERM.COM + VT52.PRL (src/term, docs/CONSOLE.md "TERM"; stands
in front of the BIOS's entries, so all printing passes it; seen in VICE on 2.2 and 3; prlload.hz is shared with GSX.COM). The BDOS measured
(tests/bdosprof.py): no rewrite, two small patches. No real C128 with a 1581 and 80 columns at the user's now, an SD2IEC only: a report tool for
others is planned. Drives without burst: test with `slow` = FFh in bios8502.s and true drive emulation; `-trapdevice8` shows rubbish. TWCALC, TWWRITE:
plans only. .APP or .INI for programs' descriptions: my proposal .APP, not decided. films/paper.py makes photographs of printed pages (the user's idea).
**cpm128** (the user, 2026-12-29: "unix version might help us debug programs faster"; unix/, docs/UNIX.md, tests/test_unix.py): the real disk
images on a simulated C128, BIOS8502's commands done on the host; scripts with keys, mouse, text, png, `rom` (did the Z80 stray into its ROM?). Try
programs there first, VICE last. In a terminal: the screen is one picture by kitty's protocol (iTerm2's own format asks the user about each picture; one picture
a row showed the last row only; q=2 is needed on every piece, or its answers are typed; mode 1016 gives the mouse by pixels,
in points or in finer ones: compared with the last cell). KEYTAB's address must be checked before each key: found while booting it is a copy in the disk cache. **v0.10 started** (docs/PLAN.md "v0.10"). It showed: a group of 1K of DDC128's bank 0 half went over the function keys' page (CF00 / 8700); KINT ends with
EI, RETI, so a second tick can come in a caller's stub before its DI (TRINT now points the vector to KINT meanwhile). Both are in v0.9's images. ddc128.hz has
9 bytes left below its page: own_ctl and own share their memory with fcb and bits.
**REPORT.COM** (2026-12-29; report.hz, askdrive.s, docs/REPORT.md, tests/test_report.py; diag.d81 only, form in .github/ISSUE_TEMPLATE): for people with a real C128. **The Z80 cannot
read bank 0 below 1000**: PALNTS (0A03) read that way made all C128s NTSC (fixed: SNDINI counts lines). Before `UI` or `UJ` to a 1581: go to another track (its track buffer is lost
otherwise), then an empty command 6 (BIOS8502 closes its channels, forgets its drive code). Raw sector reads use FE00, the 2.2 BIOS's own buffer: write out before, HOME after.
**CP/M 3's waiting commands** (`A ! B ! C`; 2027-01-01): a page below the BDOS; the SCB has it at 11h and the place reached at 15h (the done ones stay in front of it). handover.hz read
it from the start: SHOW in the middle of a line ran forever, 256 bytes lost each time. Fixed (test_several_commands; z80run.c's BDOS 49, file WAITING). Test lines of THREE commands.
Test disks fill up with the system disk: the ones that write use TESTSYS. Cards that jump at a won game: dropped (the user), a box and a fanfare instead.
**v0.11 released 2027-01-01** (build 152). Before images go out, `slow` = FFh in BIOS8502 (after the bytes 01 02 04 ... 80) on copies shows how a drive without burst, an SD2IEC, would do. Films: films/still.py for 640 x 400 (VICE's screenshots show it doubled), browser.py for .SVG.
**v0.9 released 2026-12-29** (build 104). The system disk has 74K free, the test disks
less: a full one looks like a failing driver (CKLEND.DAT short), so they leave the clock out. `SET=NET` works in VICE with
`-userportdevice 23` on 2.2 and 3. Film voices: Kokoro (Apache 2.0, on this Mac, British voices) instead of Isha and
Jamie: George and Emma, speed 1.00 (the user, 2026-12-31; Alice until v0.10). Sound crackles while several VICEs run (coreaudiod), the files are fine.
**v0.8 released 2026-12-28** (build 87). Its TWCLOCK
stands still on a clock that was never set, and asks the network twice: TODRUN had lost its last
line (JP SETTOD) and ran into ARGS; fixed the same day, not in build 87. CKTERM's low-res page no longer shows
the text in between (the user took it for a glitch). Next, the user's idea: TWWW, a browser with
a proxy shared with the C64's www64 (docs/PLAN.md); not TWWWW, "people will make error".
**TWWW** (2026-12-28, first version; docs/WWW.md, twww.hz, tests/test_twww.py): the proxy
is ~/src/cbmproxy (Python, FORMAT.md version 1; the user: one proxy, shared
with the C64 Ultimate's browser, shown there later; Node.js is fine too), so nothing of the
C128 goes into it. Published 2026-12-28 (0.2, github.com/lacanoid/cbmproxy, MIT; pushed over HTTPS with gh's login,
the SSH key is this repo's only); its DESIGN.md has the plan and the decisions (two ways in: HTTP for the WiC64, WWW64's TCP frames
for the Ultimate; video = KINO, ~/src/twplay/docs/KINO.md, another session's, for run64). The C64's browser, WWW64, comes first there (the user:
"www64 might be far more popular then twww"); TWWW is kept working well. z80run.c: `-v` a VDC, `-n http` real requests by curl. In VICE's warp a slow
page fails (the WiC64's 60 s run out): real speed for those. Not on ZPM3's disk (full).
**HZ/M, a language of our own** (named by the user; Zocky, a friend of the user):
**built** the same day (docs/LANGUAGE.md): tools/hzm.py (the source), hzmgen.py (registers,
instructions; tries places for locals), z80flow.py (checks assembler's promises; useful alone),
twin.hzi (TWIN for HZ/M). Tests: tests/test_hzm.py + hzmrandom.py (HZM_RANDOM=n puts locals
anywhere: fast, finds more). TWWW is in it (twww.hz; the user: "Use the HZ/M version"): 7699 bytes to 6832,
drawing 1.11 times, 54% of the lines; the assembler one is gone.
The user: comments in .hz sources, please. Pop-up
accessories on CP/M 3 (an RSX, the user: "try") are still to do.
**GSX and hi-res modes** (the user, 2026-12-28): docs/GRAPHICS.md. CKHIRES.COM (ckhires.hz, test disk) shows 12
modes and two test cards (the user's idea): 640 x 200 and 320 x 200 are exact in VICE, interlaced ones too since 2027-01-01. Next:
**DDC128.PRL is built** (2026-12-29; src/gsx/ddc128.hz, tests/test_gsx.py, GSXTEST in VICE on 2.2 and 3); our own
GSX.SYS + GSX.COM (loader, /A as GENGRAF) work too (gsx.hz, gsxload.hz, tests/test_gsxcore.py; same picture as DRI's; not on the disks yet); slanted lines by the 8502 measured: 1.3-1.8 times the Z80 (docs/GRAPHICS.md; sources in build/line8502), not built; **the driver runs in bank 0** (the user's idea, 2026-12-29): ddc128.hz (TPA, 2.6 KB) + ddcdraw.hz (bank 0, 9.4 KB), in 10 KB lent by the disk cache (NLINE at 2606, back at a warm boot by CACHEB; docs/DESIGN.md "Borrowing from the disk cache"; CKLEND checks it); z80run.c -v has bank 0 and a timer interrupt; asl: put parentheses around comparisons joined by `||`; next the 8502's lines there (880 bytes free), the mouse, DR Graph;  the user: a DR Draw clone, terminal translators, KEYFIG-like keys, Amstrad programs (docs/PLAN.md).
docs/VDCMODES.md: the modes with numbers (the user: like the IBM PC BIOS; for other projects, KINO too). Bugs fixed in HZ/M: `&a[0] + n` lost
the address; a value given to a local read only through `&v` was left out (2026-12-29; test_address_taken). DRI's guides and sources are in disks/gsx (never commit; confidential). In HZ/M a proc takes at most 3 words and a byte or so.
**TWDESK.OVL and user area 6** (the user, 2026-12-29): copying, viewer, preferences are read when needed (OVNEED, twdesk.z80's
end, docs/TWIN.md "TWDESK.OVL"); demos (TWDEMO, CKTERM, CKHIRES) in user 6. The full suite and the docs check only before a
release, in between what a change touches (the user, same day).
**OPEN.COM** (the user, 2026-12-29: "like the one on mac does", "could also setup users ... mode settings"): open.hz,
goread.inc (shared with GSX.COM), docs/CONFIG.md "OPEN", [RUN] in CONFIG.INI; .APP works with it only: ours stay .COM
(the CCPs know nothing else). TWDESK's icons for TWIN programs (TW*.COM, SETUP), .ACC, "..": by name (PKIND).
**Function keys** (2026-12-29): fkeys.inc, `[KEYS]`, MODE KEY; CONMODE version 17, KSVEC at FDDEV+2; the cache's last page (NLINE 159 / 79) is
theirs. FDDEV stays 16 bytes after CURDRV on CP/M 3 (K:). VICE: keys faked at KMAT.
**DUP, SCREEN PRINT / PLOT, CKOPS** (2026-12-29): dup.hz (docs/STORAGE.md "DUP"; tests/test_dup.py; it ends by forget(), or
the BIOS takes the last disk for the known one: a 1571 hung), scrprt.hz (printed bytes drawn from VICE's raw printer: `-busdevice4
-devicebackend4 1 -pr4drv raw -pr4output text -pr4txtdev 0 -prtxtdev1 FILE`), ckops.hz (test disk). Terminals compared:
docs/CONSOLE.md (a VT52-family translator first). ZPM3's disk is full: without DUP, TWWW, Snake. INSLIN is 3 times as slow as a
delete: worth improving. VICE's .d81 always has 10 sectors a track: 720K FAT needs a real 1581 (docs/PLAN.md).
**SET, SHOW, COMPILE** (2026-12-29): setshow.hz, compile.hz on shell.hz (what OPEN has too) and handover.hz (a line to the CCP); on
CP/M 3 DRI's are DRISET, DRISHOW. tests/bdosrun.c with CCP= and KEYS= runs the real CCP. TWFILES is gone (the user). The CK* tests are
only on build/diag.d81 (images/diag.d81) and the test disks; demos stay in user 6.
**GSX, 8502 part** (2026-12-29): src/gsx/ddcfast.s, BIOS8502's commands 13 (its entry 0D00) and 14 (code at the address in the mailbox).
**The Z80 can't write below 1000 in bank 0 either** (CONMODE 7 there does nothing): the 8502 has to copy. z80run.c has a small 8502
now. The mouse is the locator (MX = MBUT-7). CKGSX (user 6) with GSX.SYS and DDC128.PRL; not on ZPM3's disk (full). In VICE with
mp.py: `patch`, `at:c,r`, `btn:l` fake the mouse. **GSXDRAW** (2026-12-29, user 2: `DRW=2:GSXDRAW`, the user's idea that the config says where; src/test/cpm/gsxdraw.hz,
tests/test_gsxdraw.py, docs/GRAPHICS.md): DR Draw's menus, .DRW files; DRW=GSXDRAW in CONFIG.INI; GSX.SYS and DDC128.PRL are in user 0 (SYS) now.
Keep the driver's TPA part and GSX.SYS within their pages (test_gsxcore checks). Next: DR Graph
(WinWorld's CP/M-80 disk, 157.5 KB, OK'd), SETUP and MODE in HZ/M. HZ/M: "Hardly Zilog Mnemonics" (the user).
**MODE, CONFIG, SETUP in HZ/M** (the user, 2026-12-29): setmode.hz, keytext.hz, words.hz; docs/LANGUAGE.md has sizes and how they
were compared: `z80run -m` models CONMODE, tests/test_mode.py keeps the old answers (MODE_NEW=1 after a meant change). CONFIG runs at each cold
boot: look at its cycles. In zsh never leave a `$_` on a command line (it ran a source file as a script once). `make clean` keeps films (KEPT).
**TWDEMO and TWIN's menus in HZ/M** (the user, 2026-12-30; docs/TWIN.md "Menus, dialogs and windows in HZ/M"): twui.hz, twwin.hz, twacc.hz; twdemo.hz
is the example (accessories too), CKUI the test (diag disk); tests/test_twui.py, test_twdemo.py. TWCLOCK, FONT, SOUND, SCREEN, HELP
followed (same day; docs/LANGUAGE.md). TWDESK still has twaes.inc. In HZ/M `+` binds tighter than `&`. 132 columns: designed (2026-12-31, docs/WIDE.md: 5-point characters, one driver for the C128 and cpm128, "something to test"); not built, CKWIDE first.
**ANSI in TERM** (2026-12-30; src/term/ansi.hz, front.hz shared with vt52.hz): front.hz remembers where our cursor is (`at`, `on_row`): a move not needed is 1.5 ms saved.
`TERM H19 CKOPS H19` times a terminal (docs/SPEED.md "Terminals"). z80run.c: `CLOCKRUNS=1` a running clock, V64, PRT, MONO. Converted programs are compared with the old .COM on
the host, output, files, memory; look at how many outputs are distinct.
**File dialogs** (2026-12-30; docs/TWIN.md): filebox.hz (any program), hiui.hz (twui.hz's dialogs over a GSX picture, straight into the VDC: GSX's text takes
20 ms a letter). R24 back to fill after a block copy, or the GSX driver's fills are copies. Missing drives are tried first, no Bdos Err. Next for GSXDRAW: accessories, .GEM.
**GSXDRAW's example pictures** (the user, 2026-12-30): tools/mkdrw.py (DRAWINGS in the Makefile), user area 2, not on ZPM3's disk. Test disks are without
NOTTEST's files (they had become too full: CKWRITE, CKLEND failed). The disks do not depend on the Makefile: after changing its lists, `make -W tools/mkd64.py
DISK`. Why SCREEN grew in HZ/M: locals at fixed addresses, 3-4 bytes a use (docs/LANGUAGE.md).
**HZ/M parks locals on the stack** (the user, 2026-12-30; hzmgen.py Plan, Search): all 28 programs smaller, 1.9K. HZM_RANDOM parks at random too: count
what a random test really covers (the first version hardly parked). Next step there: a local that changes its register half way. REPORT's `raster()` counted lines
with a loop longer than a line: 311 or 312 by luck (fixed).
**GEM's desktop read** (the user, 2026-12-30: "study, if what we could use"): docs/GEM.md (its 16 kinds of program icons, what a program's record holds; first
candidate: a document's icon gets its program's emblem). The source is in disks/gem (GPL 2, not committed). The user chose GSXDRAW's eleven pictures in a
picker page; ZSDOS's disk has room for six only (8K free). C= P in GSX programs gives only the colours. README's pictures of the clock, low-res and
GSXDRAW are cpm128's (640 x 400, padded to 656 x 432). A `make -j4` runs hzm.py with 8 processes each: set HZM_JOBS=2.
**A small GEM, the VDI for GSX** (the user, 2026-12-31: "study, if we could implement gem", "we can perhaps replace gsx with vdi", "perhaps there is some harmonization
to be had here?", "twin text mode can be nicely mapped to bitmap mode"): studied, docs/GEM.md; next release: the driver gets quick text at whole cells, clipping, the
pointer, block copies; twui.hz and twwin.hz over hiui.hz. Downloads for it (SDCC, GEM's AES) want an OK.
**GSX driver, quick text and clipping** (2026-12-31; docs/GRAPHICS.md): ddcfast.s has 0800-09FF too (letters, what = 8); function 129 = vs_clip; the pointer an
XOR cross in the bitmap only (the user), in hiui.hz too. mkprl.py checks the bank 0 part's room
(polygons' tables are 1.2K, free while no polygon is drawn). ZPM3's disk: no BBC BASIC (the user), 32K free. Old films are deleted when
a newer cut is there; of the introduction and what-is-new only the newest (the user).
**GSX driver: nearly all drawing by the 8502** (2026-12-31, the user: "make graphics stuff run on faster 8502 if possible"; docs/GRAPHICS.md): ddcdraw.hz has 6502 code of its
own (`CPU 6502` in its asm; hex as `$7C` there, EQUs before it), called by mailbox byte 0 = 80h; build/ddcfast.inc has ddcfast.s's addresses. Block copies: function 109, on the host only
so far. 20 bytes free in bank 0's part; CROSS is in ROWS' page (0900). Compare pictures with one ink: with three colours in a cell the order of drawing decides. The next
room: larger letters by the 8502, instead of DRAW_GLYPH (374 bytes). z80run's 8502 stops at instructions it does not know: add them.
**TWIN's menus over a picture** (2026-12-31; docs/TWIN.md "Menus and dialogs on the hi-res screen"): hiui.hz has them, GSXDRAW uses them (row 0 the bar, row 1 the prompts,
function 129 keeps drawing out). `choose` in gsxdraw.hz is the example. README's and the films' pictures of GSXDRAW (docs/pictures, films/takes.py GC, GD: keys)
still show the old menus: make them again for the release. **CKDRAW, CKTWIN** (diag disk; timing.hz, twtime.hz; docs/SPEED.md "Drawing"): the host's cycle counts leave out the
VDC's waits, which are half or more of drawing: quote VICE's times only. A menu there opens in 0.25 s (hiui.hz: runs of a letter are fills, `hi_fresh`).
Compare the driver with the one before by random calls (one ink): after an upright line the pen's cell was wrong, no test had seen it. ddcfast.s: 3-4 bytes free in each piece.
The user runs build/cpm22.d81 in VICE at times (`ps`): make no disk over it then.
**ZCPR's line buffer is 80 bytes, the word COM behind it**: handover.hz copied 122, so SET, SHOW, SHELL= broke ZSDOS's disk (v0.9; fixed 2026-12-31).
Try new commands on all four systems in cpm128: it takes seconds.
**v0.10's films** (2026-12-31): whats-new-0.10, other-programs, on-a-mac, introduction again; films/mac.py makes takes from cpm128. Filming showed: a
button of ui_alert has room for 8 letters (GSXDRAW's "Forget it" was blank in v0.10, fixed after it); the VDC has one background for all cells, so
TERM CPC gives a window its own colour only by inverse letters. Real programs tried with TERM: TE (CPC, ANSI), cpmtris. Try keys in cpm128 before a take.
**TWDESK** (the user, 2026-12-31): menu Special (was Options) with Restart (the user's word; reboot.inc), Desk > Setup, DEL up a folder, SHIFT D the trash, no pointer when a
program starts (twshell.inc PTROFF: CONMODE 10 E = 4). cpm128's scripts go on after a REBOOT as if nothing was: see one in VICE.
**The desktop disk** (the user, 2026-12-31: "desktop disk, with gui programs", "zpm3 core", "like a mac, by clicking", "at least like atari st or pc gem", "twdesk a
proper shell, instead of ccp"): `make desktop`, build/desktop/desktop.d81, on our CP/M 3 and in images/ since 2027-01-01 (the user; ZPM3 before); docs/TWIN.md "The desktop disk". TWDESK asks a .COM for arguments, not GUI programs. After a change in
twdesk.z80 try a folder by double click (test_desk_folder): a routine put in front of a label broke the fall into it (pushed in 88ccb1a). For this release too (the user): `.GEM`
and then `.WMF` files in GSXDRAW, as loadable translators ("file translator libraries ... loadable"), perhaps modules made by HZ/M.
**TWDESK's picture back at once; document emblems** (2026-12-31; docs/TWIN.md): TWDESK.COM is a starter (twstart.z80), the program in TWDESK.OVL (15 pieces of 1536: 249
bytes left; texts of rare boxes go into the overlay parts). `make desktop DTDISK=FILE` while the user has the disk open; `make zsys` for ZSDOS's (not its path alone).
**GSX: two colours and mixed cells** (same day; docs/GRAPHICS.md): workstation 2 = patches in the .PRL (IF MONO: as many bytes either way), function 130. Bank 0's part has 1 byte left.
Rows sharing a cell (large letters, see-through fills) were wrong in colour: `careful` in ddcdraw.hz; compare by random calls. Known: an area over a full box in its own colour
leaves holes at its edge.
**BLOKI** (the user: "make our own tetris game ... like original tetris from russian PDP 11"; bloki.hz; that name because "Tetris" is a trademark). FTM only on the CP/M 3
disks now, CWORDLE not on ZSDOS's.
**File translators, 640 x 400, .APP** (the user, 2026-12-31; docs/FTL.md, docs/GRAPHICS.md, docs/CONFIG.md): `.GEM` and `.WMF` by GEM.FTD, WMF.FTD (src/ftl; shapes.hz is shared; 8192
bytes at most, or 2K more of disk). DDC400.PRL = the driver with TALL=1 (interlaced; the second half 16320 bytes behind the first, docs/VDCMODES.md "Interlaced": our mistake until 2027-01-01, not VICE's; diag disk, `CKGSX 400`). HZ/M drops `if CONST {}` at once: names in it need not exist.
`.APP`: appfile.hz (OPEN), APPT in twdesk.z80 (60 bytes left there), deskccp.inc's AFTER. `*x as *byte` is `*(x as *byte)` in HZ/M: put parentheses. A chained line with `!` replaces the waiting ones on
CP/M 3 (add_waiting). shell.hz's open_data never tried user 4 from user 0 (FONT CP437 at A> failed in v0.10): try programs from user area 0 AND another. CWORDLE is on CP/M 3's disk only.
**Faster BDOS, accessories over a picture, Tektronix** (2026-12-31): tools/bdospatch.py (BDOSFAST; the BDOS's inside addresses move: BDKEY, BDKEYI in bios.z80; its entry must stay a JP). hiacc.hz
(docs/TWIN.md): .ACC files over GSXDRAW, C000 borrowed meanwhile. src/term/tek.hz: TERM TEK, its own drawing into low-res's bitmap. twwin.hz over a picture and GSX's calls 122, 123: left out
(docs/PLAN.md). In a Tektronix place a new high x needs low y before it.
**TEKDEMO, XI Strength, new examples** (the user, 2026-12-31): tekdemo.hz (user 6) hands `TERM TEK TEKDEMO -` to the CCP. The desktop disk's shell (deskccp.inc) now keeps the drive and
user area of a program that chains (BDOS 47 with FF: SCB 3Eh, 44h). v0.11's pictures: tools/pictures/v0_11.py. A .DRW whose 11th byte is 1 opens in black and white; colour 0 is black.
**A build overwrote the user's open desktop-gem.d81**: gate on `lsof` BEFORE make, never print it and go on; trial builds of that disk go to desktop-test.d81.
**GSXDRAW saves .GEM** (the default; 2026-12-31): GEM.FTS (src/ftl/gemsave.hz; 4096 bytes, not one free) writes and reads ours exactly, by notes in GEM's call 5, 99 (docs/GEM.md "Ours");
GEM.FTD (5 bytes free) reads others'. tests/test_gemsave.py. **Several elements and groups** (2026-12-31): an element's bytes 6 and 7 are its group and its mark; tests/test_gsxselect.py has a model of it
(GSXSELECT=n random runs); several have handles, made by hiui.hz's hi_turn, as a short line costs the GSX driver 15,000 cycles to set up. `append` may move `ceiling`: `firm` when something is above it. gsxdraw.com has 800 bytes left of its limit.
**Next** (the user): `.WMF` and `.SVG` by .FTS files (docs/PLAN.md); colours as halftones in monochrome are done (`shades`), so is **zoom**: GSX.SYS's function 131 (4 bytes
left there), GSXDRAW cuts lines and polygons itself, exactly at the edge (the driver's quick 8502 path is for lines wholly on the screen only); HZ/M shifts by constants only: `closer`, `finer`. BLOKI has a second look (`DOS`, `BW`, `40`, `80`; keys L C W), cursor down turns.
**BLOKI DOS "EXACTLY like dos versions"** (the user, 2026-12-31): the screen of version 3.12 by its author's picture, cell by cell; only the name is ours; no picture
of an 80-column or monochrome one was found. **GSXDRAW, View > 640 x 400** (same day): hiui.hz `hi_screen(3)`, 8 rows of points a menu line "for now", properly sized menus in a
later release (the user). 480 bytes left in gsxdraw.com. DDC400.PRL: CP/M 2.2's and the desktop disk only. KCALC is on no disk any more (the user), only in images/free-src.zip.
**GPLOT, numbers with a point, more screen modes** (the user, 2026-12-31): gplot.hz (docs/GPLOT.md; user area 2 of CP/M 3's and the desktop disk), a small plotter after gnuplot,
Tektronix codes only ("it will test tektronix. later we'll want to make it a twin/gsx progam perhaps"); float.hz, float.inc, expr.hz (docs/LANGUAGE.md) are for others too. Real gnuplot
(6.0.6, built from source in the scratchpad, 7.6 MB with the user's OK) draws right on `TERM TEK`, point for point (tests/gnuplot.tek, test_tek_gnuplot); `ESC [ ...` is skipped since. CKHIRES has a menu, 19 modes, MODES.TXT:
**80 x 30 and 640 x 240 are right in VICE**, PAL and NTSC, 480 lines are not (docs/VDCMODES.md 15-21). TWWRITE: rich and plain modes as TextEdit, Markdown between them (docs/PLAN.md).
In an `asm proc` of HZ/M the RET is yours: without it the next routine runs. HZ/M: names ignore case, no routine may call itself, not even through others. Two of my VICE takes (films/record.py) must
not start at the same moment. The CP/M 2.2 disk has 6K free, CP/M 3's 16K.
**`.WMF`, `.SVG` saved; TWMINES** (the user, 2026-12-31): src/ftl/wmfsave.hz, svgsave.hz (page.hz is shared; SVG.FTS has no byte left in its 4K), docs/FTL.md, tests/test_saveothers.py;
the picture stays "not saved" after them. No Windows program has opened the .WMF yet. twmines.hz (docs/TWIN.md, tests/test_twmines.py) took the place of FTM, whose sources are out of
fetch-refs.sh and free-src.zip too; `UI_FULL` = 0 leaves lists and fields out of twui.hz. ED is off all disks for the room (2.2 had 0K left); TWMINES is not on ZSDOS's.
**TWSOL and GSXPLOT** (the user: "both in, for v0.11"; 2027-01-01): twsol.hz (docs/TWIN.md), gsxplot.hz over plotter.hz, GPLOT's engine (docs/GPLOT.md). On CP/M 3's disk, in CWORDLE's
place, and the desktop disk; 2.2's has 8K free, TWSOL needs 12. The desktop's help is helpdt.hlp. tests/test_gsxplot.py: turn the mouse on first; its save test drops a file: use a folder.
HZ/M bug found by the cards' colours: a local given a value while another was parked in its register, used only at a jump target behind a RET (hzmgen.py plan(), `live`; test_parked_left).
**White cards, MINES.ACC** (the user, 2027-01-01; docs/TWIN.md): TWSOL's screen has a white background, `PAPER` in twin.z80 turns TWIN's colours round for it; an accessory that wants its
squares told apart there uses colours, not greys (mines.z80). In hiui.hz the right button is ESC, but a button while an accessory runs (`hi_time`). In VICE the faked mouse clicks
too early for GSXPLOT's menus: the program draws some seconds after a key or a menu.
**Outlines for accessories, Q in CKHIRES** (the user, 2027-01-01): accwin.inc's DRAG moves an outline: attributes turned round on the text screen; over a picture by
AOUTL (accapi.inc, ACCVER 3; hiacc.hz): XORed points in black and white, XORed colours in colour. "It hung after the demo" was Q showing the mode Q (80 x 30): no mode has the
letter Q now. Room left: gsxdraw.com 17 bytes of its limit. Other sessions' VICEs slow everything (load 200): look at `uptime` before long runs.
**New bell and sounds** (the user chose each by ear, 2027-01-01; docs/CONSOLE.md "Sounds"): CONMODE version 18: 55 slots, names for the first 45 only (DE94), so a named sound must be below 45.
src/sounds/system.s is SYSTEM.SFX, loaded by CONFIG at each cold boot (`SOUNDS=`); the BIOS keeps four simple ones. TWSON, TWSOFF are gone. tests/test_sfx.py. CP/M 2.2's disk has 2K free, so
EFFECTS.SFX and GAME.SFX are on CP/M 3's only. TWDESK's folders have their user area's number (DIGAT); all glyph places of fonts 2 and 3 are used now. TWDESK: about 190 bytes free in its 15 pieces.
**Answering at once** (the user, 2027-01-01; docs/TWIN.md "Answering at once"): the rules after Tog's lists, for every program: something on the screen before any disk access or slow
drawing; menus never read the disk; keys and clicks break into a redraw. `cpm128 -answers` measures it. **REUINST.APP**, .APP with `RUN=` (docs/CONFIG.md), `REU INSTALL RESTART`; the
desktop disk has plots in user area 7, no CWORDLE. Since GSXPLOT and GSXDRAW read the accessories' names at the start, scripts must wait 8 s before the first key.
TWDESK: what must survive a program is in PICTB (twdesk.z80; APPT was missing until 2027-01-01: DESKTOP.INI got rubbish); a drive `@` in DESKTOP.INI = where TWDESK started, M: or A:.
cpm128 writes to the disk file with `-w` only.
**Starting from drive 9** (2027-01-01, the user's SD2IEC): docs/DESIGN.md; FFF4 = the drive CP/M came from. **cpm128 has a 512K REU unless told `-reu 0`, and does the disk
commands itself: try without an REU, type a command after the start, and boot `cpmtest.d81` in VICE (tools/vicetest.sh, tests/check_cpmtest.py) before images are pushed.** Images of
97746da to 3cff632 failed at the first command without an REU (SELDSK moved to a drive that is not there), and REU INSTALL could hang (HL lost): no test had seen either.
In films/record.py keep `self.opts` (change single entries): without -80col and -drive8type 1581 VICE stays black. gsxdraw.com: limit 26624 now.
**GSXPLOT saves .GEM** (the user, 2027-01-01: "you can use GSX metafile"; docs/GRAPHICS.md "A picture in a file"): META.PRL, GSX workstation 31, src/gsx/meta.hz; its whole
length with variables must stay within 0C00h (4 bytes left), the first driver's room. gemhead.hz is shared with GEM.FTS. With GSX loaded on CP/M 2.2 the CCP is overwritten: go on through `$$$.SUB`
(handover.hz submit), not to_ccp. Plots stay in memory, so Grid, Names, saving only draw again. "It started when I moved the mouse": it was computing in silence (BEATS 35 s in VICE);
it shows dots now. Test scripts: give a surface 50 s before the next key, or the keys land in its title.
**Offered names, accessories over a plot, M: at boot, MEMORY.ACC** (the user, 2027-01-01): a save box always offers a name (filebox.hz `file_offer`; `ui_fresh`: marked, a letter
replaces it). GSXPLOT on 2.2 has accessories by `acc_keep` (hiacc.hz): HZEND must stay <= B4FC there, or six curves no longer fit (test_styles). HZ/M puts page-aligned arrays first
and fills the gap before them. CONFIG asks about M: only when nothing says START= (config.hz offer_m; 9077 of 9216 bytes). TWDESK: 56 bytes left in its 15 pieces. CP/M 2.2's disk is
full: MEMORY.ACC is on CP/M 3's only. MODE PAL / NTSC for 30 and 25 rows: planned (docs/PLAN.md). lsof's exit code is 1 when ANY listed file is not open: gate on its
output (`[ -n "$(lsof ...)" ]`), a wrong gate overwrote the user's open desktop.d81.
**Pictures C128 and AMIGA** (the user, 2027-01-01; tools/mkdrw.py): measured on photos (docs/REFERENCES.md); C128 has 9 bytes left of its 2K, AMIGA (4K) is on the desktop disk only.
In colour, black drawn over one row of a white cell (two rows) turns the other row black too: a weakness of ddcdraw.hz, so black edges go at multiples of 4 (of 400). GSXDRAW selects the last
element touched by the cursor when it opens: the dashed frame is not in the picture.
Two colours mix only in cells without a third (white counts), and the driver's halftones have black between their dots: the Amiga's tick (mkdrw.py `tick`, the user's choice) is 8 points wide and its dots are small areas. Dotted lines as a beige tint: the user did not like them.
**Next features** (the user, 2026-12-29; the first ones in the coming release; docs/PLAN.md): DUP (whole disks, "like on rt-11 or run64"), print screen,
PC disks ("perhaps another rsx?"), other CP/M formats later.
**v0.12 started** (2027-01-02): its pictures are ready and secret until the release (build with PICTURES=v0.12); the three bugs: CP/M 3 opens .COM files of user area 0 from everywhere (bdos3patch.py USER0),
GSXDRAW's translators hand over into the VDC (C000), areas in the GSX driver look at each row's colours (copy a .prl as `ddc128.prl` into a folder of its own to test an old one:
under another name it draws nothing, and every comparison "passes"). **docs/SD2IEC.md**: the JiffyDOS driver's design, its steps, a CMD HD; **built** the same day (bios8502.s `sread`, `jprobe`, jiffy.s in the cache's
first three places while a drive needs it; src/boot/sdcpm.s for the card: BOOT_CALL with our LOAD at 0330). Tests in VICE: `make NOBURST=255` (bit 0 = device 8 ...) with the 1581's JiffyDOS ROM, and LOOK
whether `jmask` is set (the first version never used it, all tests "passed"). cpm128 runs none of this. Before drive code goes into a "1581", ask `UI` who it is. For the CMD HD its ROM must be
in roms/ (the user's is in ~/Documents) and CMD's utilities disk is needed.
**Demos from TWDESK, emblems, DR Graph, joystick, [CLOCK]** (2026-12-29): TWDESK's program icons are one body (kind 9) + a
16-byte emblem by name (PKAPP, APEMB, font 2's 01-1E: full); back from a program it asks ESC ? for the cursor and waits for a key only if
something was printed (RTKEY). DR Graph runs from a disk of one's own (disks/gsx/drgraph80, never commit); our graphs for it: src/gsx/graphs.
Joystick (JOYSTICK in config.mk, 0: the user, until a real one was tried) in port 2 = keys 58h-5Ch, KMAT's 12th column (kbscan.z80; tests/test_joystick.py, z80run.c KEYMAT). `[CLOCK] SET=NET`: CONFIG starts
`NET TIME SET ! shell` (2.2: NET goes on by ccprun.inc; CP/M 3: its own `!`, ZPM3 `;`). CP/M 3's banked BIOS fits to the byte or so:
bios0.bin 11124, 11130 was too much. `.PIF` files (the user) are for the release after: docs/PLAN.md. The user asked about GEM's icon set for
kinds of applications: not found in readable sources; the GEM 3.0 desktop source (seasip.info/Gem/desktops.html, 156K) needs an OK.
**Films** (the user, 2026-12-28): the films go on YouTube, never on GitHub; their scripts are in films/
(README.md there; work in build/film/, films in build/video/). README gets links once they are online.
**v0.7 released 2026-12-27** (build 78; MANDEL and PAINT on 2.2 and K: with
cpm3.prg checked in VICE too): K:, the
`#8>` prompt, low-res samples, the Desk menu, SHELL= and PATH= (docs/CONFIG.md; on
ZPM3 STARTZPM runs first, `;` separates there), TWDESK's disk emblems (the user's
idea: one body, 2 glyphs of label; ICDRAW, 3 places F8-FD), the printer and
RS-232 (docs/DEVICES.md; options PRINTER, RS232; CONMODE version 15; settings at
2201-2206 in bank 0). The whole suite passes,
images built (2026-12-27). Demo video: VICE has no movie command without its
menus, so frames come by the monitor's `screenshot` with `sw` cycle times, sound
with `-sounddev wav` (silent here, in step), ffmpeg cuts; build/video/ (not
committed). Voices: Isha and Jamie (the user), line by line. RS-232: RTS and real hardware
untested. Resident CP/M 3 BIOS: 4 bytes free; BIOS8502's LOW: 47.
Networking later (the user: "we'll need this when we add networking"): the WiC64
(VICE's user port device 23) does TCP/IP itself and takes requests, so a TCP
connection could be AUX: and a small program could fetch URLs; also in VICE:
RS-232 to a TCP address (works now), Ethernet cartridges (we would need a TCP/IP
stack). Nothing tried yet but RS-232.
**v0.7 scope (the user, 2026-12-27), in this order:** `K:`, a CBM disk as a
CP/M 3 drive through an RSX, reading first (src/test/cpm/cbmrsx.z80, CBM
MOUNT); CBM's `#8>` prompt; low-res graphics in the BASIC samples (MANDEL,
PAINT); TWDESK's Desk menu built from the .ACC files on the disk (names from the
directory only: "only if you don't need to open .acc files, because that's slow",
else the list in the .ini file); printer and
serial port ("this is kind of expected"; "make it compile optional": config.mk
and make config, one option each), then PRT, BAUD, PARITY in CONFIG.INI.
Then a demo video recorded in VICE ("nice video ... demonstrating some of the
features"; captions added afterwards; VICE "can record video with sound,
aac i think"; as .avi: "i think mp4 can't find ffmpeg")
The first one a short example, 1 minute at most, with a voice (the
Mac's `say`, "a nice voice. i recommend Veena or Markus"; "they
should alternate a bit");
others about single features may follow. SHELL= in CONFIG.INI, the user's "preferred
environment" (TWDESK, TWFILES or any command) at each cold boot, all systems,
"without the need for profile.sub and setdef.com"; PATH= in CONFIG.INI ("add path from
setdef to config then"), CP/M 3 only, before the drivers. Printer: programs
send ASCII, Epson codes mostly: convert to PETSCII for a Commodore printer, or
send as is (a setting).

**v0.5 released 2026-12-27** (faster 1581 reads, drive lights, smooth
scrolling, TWDESK 0.2, BBC BASIC, REBOOT, make config; build 69). **v0.4 released 2026-12-26** (CP/M 3, TWDESK, VI, mouse copy/paste,
CONFIG.INI, M: and the EBR, sector cache). **v0.3 released 2026-12-20** (TWIN keys, sounds, less flicker, the CONOUT fast path, c128.inc, speed charts). **v0.2 released 2026-12-20** (TWIN, FILES, SamaruX, font 3 glyphs,
language sets, MODE CHARS); the rest of this list is what was planned
for it. **Release 0.2 (the user, 2026-12-19):** console speed (colour mode:
attributes written in runs, ATRFL), MouseText and line drawing moved to
the alternate fonts 2/3 so 80-FF are free (both done, 2026-12-19), and
a first part of TWIN (the user: "twin in 0.2"), before the 1581 drive
code, and SamaruX (the user: "add SamaruX to 0.2"; github.com/MiguelVis/
samarux, GPL-2.0, v3.01 commit 4ce8d5f812fa, 2025-07-26: SX.COM 23K
with external .x commands or SX2.COM 44K all built in; C for MESCC;
ship its source and copying.txt beside it).

The user's order (2026-12-19): the CBM DOS copy utility (done), HELP topics
for the utilities that lack one, then commit and push (the user asked
for it before the disk work), then 1581/1571 disk speed. CHANGELOG.md:
keep it updated; each release gets a section (the user).

1. Console speed (docs/SPEED.md): CONOUT's VDC traffic (skip setting
   the update address when the next character follows the last).
   Rarely used BIOS code into bank 0 when convenient (the user, to
   free resident room).
2. (Done: the 1571, WBOOT reload, burst I/O and the track cache.)
3. Faster 1581 (2026-12-19, measured in VICE with CKDISK): ours 5.3
   KB/s (a 30K file 5.8 s, 200K 39 s), CP/M 3 3.5 KB/s (8.7 s, 58 s).
   A raw burst read takes 43 ms a sector even when the drive has it in
   its buffer: the 1581 ROM's burst send (~160 us a byte) is the
   limit, not rotation.
   - Tried: physical mode (CP/M 3's): one U0 command, 512-byte sectors
     1-20 (both sides), physical track = DOS track - 1. Only 5% faster
     (30K 5.5 s vs 5.8), passes make shots: a build option, FD81PHYS
     in config.mk (the user), off by default (whole tracks only; 1%
     faster since the sector cache, short reads twice as slow).
   - The 1581 ROM shifts a byte in 56 us (CIA timer A = 6) but its
     per-byte handshake (wait for CLK, debounce, ATN) makes ~170 us.
   - **Queued (the user: "yes, later, after some console and mouse
     work")**: our own drive code (M-W, M-E): fill the track cache
     $0C00-$1FFF per side (job $80, JSR $FF54), stream 20 pages with a
     handshake per page, ~3x faster; resend after a drive reset or
     disk change. Writes stay on the ROM's burst. Sources: Commodore's
     1581 DOS (github.com/mist64/cbmsrc DOS_1581: burstc.src,
     mrout.src, mcntl.src), cadaver.github.io/rants/drives.html.
4. Bank 0 move (started 2026-12-19: B0CALL + 163 bytes freed; then
   the mouse driver, the user's next): lay the drivers out so a later build option can wrap
   them in CP/M 3's (and ZPM3's) banked BIOS (the user, 2026-12-19). The
   goal (the user): "leave commodore's bios behind in the dust", so
   banking must not cost the lead over Commodore's CP/M 3 BIOS (CKSPEED
   against the 28 May 87 disk: now 1236 vs 263 chars/s, tick 2.1% vs
   19.8%).
5. Console idea (the user, 2026-12-19, after the warm boot fix): use
   the 2 MHz 8502 more for code that must be fast, e.g. console output:
   the Z80 collects text and attributes in a small buffer, BIOS8502
   writes each run to the VDC in one call (fewer update-address
   changes). A handoff costs ~0.36 ms (no-op B85CALL): the user, as
   few handoffs as possible. CONOUT collects characters and attributes
   in a common-area buffer, flushed when it fills, when the cursor
   jumps or a scroll is due, before keyboard input, and at the tick:
   one handoff per line or burst of text. Prototype, compare (CKSPEED).
   **First after v0.2 (the user, 2026-12-20: "measure the potential 8502
   speed")**: measure in VICE first, no prototype yet: a test BIOS8502
   command writes N characters + attributes to the VDC at 2 MHz, timed
   by a CIA timer, against the same loop on the Z80; then add the
   0.36 ms handoff per run (10/40/80 characters). Only a clear win
   goes on to a CONOUT prototype and CKSPEED.
   **Measured 2026-12-20** (CKVDC.COM, VDCTEST build, docs/SPEED.md):
   the 8502 writes the VDC 1.4x as fast as the Z80 (26.7K vs 18.8K
   chars/s, the VDC's waits the limit), a handoff is 0.43-0.54 ms; but
   VDC writes are only 52 of CONOUT's 430 cycles a character, so the
   8502 buffer would gain ~2%: not built. Next instead: profile
   CONOUT's Z80 bookkeeping (~380 cycles a character).
   **Profiled and built 2026-12-20**: CONOUT's fast path (monochrome:
   CONOUT +20%, BDOS 2 +9%; colour unchanged; docs/SPEED.md). Room
   from the font calls moved to bank 0. The resident BIOS has 1 byte
   free again, and only ~70 bytes more can move to bank 0: the cold-boot
   part (which carries it) is near D1FF and the system tracks have 0
   CBM blocks free. A colour-mode fast path needs room first.
   Checked 2026-12-26: a 26th row works in VICE (R6 = 26, mono and
   colour). Its cells 48-79 are at 0800, the attributes of row 0: only
   0-47 can be used; in colour the rest is hidden by attributes 0 at
   1000-101F (TWIN's TWOFF starts there: move it up 32 bytes), in mono
   0800-081F must be blank. BIOS8502 runs with interrupts off, so the light
   is switched on before a disk command and off by the tick.
5a. Drive activity lights (the user, 2026-12-20): **built 2026-12-26**; since
   2026-12-27 off at start, on by LIGHTS=ON in CONFIG.INI, named after the hardware:
   8, 9, REU (a mounted K: is its drive's number: the user)
   (docs/CONSOLE.md "Drive lights"): a 26th VDC row only while a drive works,
   all in bios8502.s (`light`, `ltick`), MODE LIGHTS, LIGHTS=, SETUP; green
   reading, red writing, M: too, out after half a second (the user). BIOS8502
   has 1 byte left on CP/M 3 (28 on 2.2), the lights' pages 32;
   VDCBSY moved to FD04. A smooth scroll hides the row (the user: the two
   are "probably incompatible"; it comes back at the next drive command).
5d. A console window (the user, 2026-12-20, "like c128 can"; for TWIN:
   a program's output into the topmost window): output, wrap, scroll,
   clears and cursor addressing kept inside a rectangle. Not there yet
   (vdc.z80 knows only the whole screen). Needs resident room (1 byte
   free) or the slow path in bank 0; a narrow region scrolls a row
   at a time (block copy per row). ESC T/B are taken (Kaypro clear
   EOL ...): a CONMODE call first, a sequence later.
5k. SETDEF (CP/M 3) and CONFIG.INI (the user asked, 2026-12-27): not in ours:
   the command search path (up to 4 drives), the temporary drive, .COM or .SUB
   first, showing the name found, paging. PATH= is in v0.7's scope, for CP/M 3;
   on 2.2 the CCP has no room for it.
5j. Screenshot files (the user, 2026-12-27, an idea, not built): a standard,
   compressed file for a screen dump with its mode (40, 80, low-res) and other
   metadata; a viewer (TWIN) that TWDESK opens; "perhaps a .rsx for making
   screenshots". Ours, to weigh: a small header (mode, colours, size, maybe the
   font), run lengths; the hot key as a small hook in the keyboard driver, as
   not all programs ask the BDOS for keys (would do for 2.2 too).
5i. Low-res graphics (the user, 2026-12-27: "apple-2 like", plotting by
   printing, "try it in vice", "as bios routine so they can be faster",
   "include some awesome blocky pixel graphics"): **built** the same day
   (docs/CONSOLE.md "Low-res"): ESC V n, CONMODE 11-14 (version 13),
   src/bios/lores.z80 (bank 0 F600), 160 x 100 in 16 colours, all four
   systems, 64K VDC only. CKTERM's page: lores.inc + tools/mkpic.py;
   CKLORES (cpmtest.d81) checks it against a copy. Seen in VICE only.
   - Cold boot sets R28 bit 4 on a 64K VDC before the fonts are made (VDC64):
     changing it later scrambles the VDC's memory.
   - LORES <> 0: VDCBSY stays 1, so tick, mouse and lights keep off.
   - INIT_ORG BC00; CPM22.SYS goes on on DOS track 40, sectors 20-39.
   - Not wider than 80 text columns (VICE). BASIC's MANDEL and PAINT could
     use it (not done). A 16K VDC: nothing (a one-colour-a-cell 80 x 50 was
     only an idea).
5c. A build number in the boot or sign-on message (the user,
   2026-12-20; queued after the TWIN/FILES work): the version + git
   commit or a build count, set by the Makefile; the text in the
   cold-boot part (the resident BIOS has 1 byte).
5b. Console idea (the user, 2026-12-19): several switchable screens,
   virtual consoles as in Linux, switched with ALT (or C=) + a function
   key. The VDC's 64K holds several 80x25 screens + attributes (about 4K
   each): a switch is a start-address change. Needs resident room for
   each screen's cursor state and the key handling: after the bank 0
   move, with the 1351 mouse design.
   Later (the user, 2026-12-20): switchable by control codes too (an
   escape sequence, so programs can switch), and each console keeps
   its own settings: columns (80/40), colours, mono or colour mode.
5e. Mouse copy/paste (the user, 2026-12-25): **built 2026-12-26**
   (docs/CONSOLE.md "Copy and paste", src/test/cpm/clip.z80): an
   extension MODE MOUSE ON loads to bank 0 1C00, hooked at MXHOOK; both
   systems. Its offsets from MBUT must match bank0.z80's variables. Checked
   in VICE with the buttons faked through the monitor; a real mouse: the
   user. A double click copies a word. Not
   there: marking in monochrome.
5f. CONFIG.INI (CONFIG.SYS until 2026-12-26: "windows .ini files", the
   user) + SETUP.COM (the user, 2026-12-25): **built** the same
   day (docs/CONFIG.md): COLD puts "A:CONFIG BOOT" in the CCP's buffer
   (CCP+7), CONFIG.COM (config.hz with setmode.hz, for the boot
   time: small, and back to the CCP by RET) reads the file, TWFILES its OPEN lines, SETUP edits it.
   Starting a command from a program: DRI's CCP also needs its pointer
   (CCP+88h) reset, ZCPR not. Not done: the REU disk's size for a new
   M: (M: is made before a file can be read; never touch an M: with
   files); the number of disk buffers (left out for now: nothing else
   needs that part of bank 0).
   Next (the user, 2026-12-26, "see conf.com"): [DRIVES] as far as CP/M
   3's CONF: DRVC=, DRVD= and the second drive of a dual unit (8-1). Now
   only A= and B= (8-30) and START=: C: and D: need BIOS drives (room).
   Of CONF's others only PRT, BAUD and PARITY, once there are printer and
   serial drivers (the user).
   No new programs if it can be avoided, "patches can perhaps go in
   config.com" (the user).
5g. CP/M 3 images (the user, 2026-12-25: "for cp/m 3, we shall build
   another set of images, cpm3 and zpm alongside those we already
   have"): images/ gets a CP/M 3 and a ZPM3 disk next to
   cpm22.d81 and zsdos.d81, both on our own banked BIOS (item 4,
   docs/CPM3.md, docs/ZSYSTEM.md). Before they go in the public repo:
   check the licences of CP/M 3's and ZPM3's files.
   Then the speed comparison (the user: "it will be interesting to
   see"): CKSPEED and CKDISK on our 2.2, our CP/M 3 and ZPM3, and
   Commodore's CP/M 3, into docs/SPEED.md with its charts.
   **Started 2026-12-25** (docs/CPM3BIOS.md: licences, memory map,
   steps): `make cpm3ref` builds Commodore's CP/M 3 with DRI's tools on
   the host (tests/z80run.c -t), identical to the released CPM+.SYS.
   **`make cpm3` boots to A> in VICE** (same day; src/bios/bios3.z80,
   tools/mkspr.py, tools/cpm3sys.py, mkd64 --shared; state, memory map
   and gaps in docs/CPM3BIOS.md). The 2.2 binaries stayed byte-identical:
   compare them after changes to the shared drivers (IFDEF BANKED).
   Same day: 1571, B:, M:, the clock, our programs (one .COM for both
   systems: c128.inc CMV3, cpm3.inc; settings blocks in common memory).
   images/cpm3.d81 too. `make zpm3` (ZPM3 + ZCCP as the default
   CCP, the user, + RomWBW's Z-System programs, 2026-12-26) works in VICE:
   docs/CPM3BIOS.md "ZPM3". The Z80's OUT to the MMU (D5xx) needs I/O
   mapped. The speed comparison of all five systems is done (2026-12-26,
   docs/SPEED.md "At a glance"). Type-ahead fixed 2026-12-26: DRI's BDOS
   and ZPM3's overwrote a waiting key (tools/bdos3patch.py changes a few
   bytes; docs/CPM3BIOS.md). Next: LIST/AUX.
   1581 reads sped up 2026-12-26 (48.7 -> 45.2 s for 200K, 2.2 42.2:
   docs/SPEED.md "Why CP/M 3 reads a 1581 slower"). The banked BIOS is
   roomy again (2026-12-27): the banked part must start at 8800, above
   the sector cache (cpm3sys.py now fails the build below that).
   CP/M 3 may be redistributed (DRDOS 2022); ZPM3 only in its
   original form, so no ZPM3 image in the repo: `make zpm3` locally.
5h. CP/M as one .prg (the user, 2026-12-25): **built 2026-12-27**
   (cpm22.prg, src/boot/onefile.s, docs/DESIGN.md): with M: the start drive,
   A: is the RAM disk and M: drive 8 (SELDSK's DSWAP; our choice, so that all
   that wants A: works). CP/M 3 too (cpm3.prg, same day; seen in VICE). VICE's -autostart hangs before
   READY. with a disk in the drive: test with RUN"CPM" from a disk.
6. TWIN (design and state: docs/TWIN.md; first part done 2026-12-20:
   draw lock CONMODE 10 E=2/3 v9, twin.z80, TWDEMO.COM, FILES.COM (a
   file browser, the user asked); their mouse and keys not tested by
   hand yet; the user: VDI and AES out of the BIOS,
   in the TPA with the program or a loadable extension, "only mouse
   driver in bios"), Textmode WINdow (the user's idea, 2026-12-19; after the 1351
   mouse driver, which comes first, the user): a text-mode window
   system for user-friendly "GUI" programs, "sort of like GEM+VDI, but
   for text mode", inspired in part by Twin (Linux, M. Ghilardi, GPL:
   a window manager, mouse, terminal emulator and attachable displays
   in text mode). The user's proposal: GEM's split, VDI (drawing) and
   AES (GUI and application services: events and the like), "nice
   split"; Atari TOS as a reference too (GEMDOS is CP/M-like; its
   BIOS/XBIOS and GEM's APIs are worth studying). Our side, to weigh:
   - VDI-like layer in the console driver: rectangles, frames with
     ESC G 8 / MouseText, VDC block copy, saved screen areas in spare
     VDC RAM (1000-1FFF on a 16K VDC, much more on 64K).
   - AES-like layer: windows, menus, dialogs, an event loop as GEM's
     evnt_multi (one call waits for keys, mouse, messages, a timer).
   - Maybe a viewport, so a plain CP/M program runs inside a window.
   - **Desk accessories: a start built 2026-12-27** (docs/TWIN.md: CALC.ACC,
     twacc.inc, accapi.inc; modules at C000), then CHARMAP.ACC and NOTEPAD.ACC
     (the user, same day; accwin.inc, tests/test_notepad.py).
     TWDESK's Desk menu is made from the directory since then (MKDESK: user 4, 0;
     8 at most).
     RSXs (the user asked, 2026-12-27: "for desk accessories or other
     things?"): CP/M 3 only; an idea, not built: a pop-up notepad or
     calculator on a hot key over any program. The .ACC files stay. The user's idea:
     run from within a TWIN program, in a window on top of it. The main
     program does not run meanwhile: a screenshot is the background, so the
     accessory's window can be dragged over it; closing it returns to the
     main program. "perhaps ... small loadable modules inside the main twin
     apps". Ours, to weigh: the program keeps a few KB free, loads the
     module from disk (a menu), a small table of calls into the program's
     TWIN code; modules need relocation (or one fixed address); a screen is
     4 KB, kept in spare VDC RAM on a 64K VDC.
7. After the release (the user: "start with extra programs after the
   release"): free programs for the disk, user 2 applications, user 3
   games. Licences researched 2026-12-19:
   - Simple ones first: TE 1.73 (GPL, TE_C128.COM + .CF, ship its
     source), Lighthouse of Doom (GPL), Kevin Boone's kcalc, cal,
     cwordle, life (GPL), NSWP 2.07 (PD, never sold). The user said yes
     to these downloads.
   - **C: BDS C 1.60 and C.COM built 2026-12-27** (docs/CLANG.md; the user:
     its own disk; a menu "like turbo pascal" with vi, ZZ back to it, R runs; a
     hint how to leave and get help, its help in a file of its own, C.HLP).
     build/bdsc.d81, and build/cpm3/bdsc.d81 (CP/M 3, the user: "Make it work";
     ZPM3 too, as B:); examples in src/c. vi.z80 has `IFDEF CIDE`: VI.COM must stay
     byte-identical without it. HI-TECH C 3.09 was the second choice.
   - Unix-like tools (researched 2026-12-19, web pages only): ls
     (Kevin Boone's cpm-ls, GPLv3), cat/cp/mv/find/du (his cpmbox,
     GPLv3), grep/more/head/sort + a shell with pipes and redirection
     (SamaruX, github.com/MiguelVis/samarux, GPLv2+, Z80); wc/tail
     (jayacotton/cpmtoolbox, MIT per GitHub, LICENSE unread). Missing
     small ones (tee, touch, ...) we would write in Z80. Not shippable:
     MicroShell (commercial), the CUG/SIG-M Software Tools (doubtful),
     RomWBW's LS/WC (no licence). The user said yes to downloading
     SamaruX, cpm-ls and cpmbox later; still state names and sizes.
   - Later: BBC BASIC Z80 (zlib; needs our own DIST.Z80 for CLS, cursor,
     TIME), BDS C (PD) and HI-TECH C 3.09 on a development disk.
   - Not shippable: Turbo Pascal for CP/M (never freed; a user's own
     copy runs, installed as Kaypro/ADM-3A), the original Ladder.
     Doubtful: VDE/ZDE (no modified copies), Colossal Cave builds (no
     licence stated), Vezza (source not out yet).
8. Hard disks: **later** (the user, 2026-12-19: "delay hard disks for
   later ... we will go the REU route"). First C: (and D:) as 8 MB
   areas in the REU after M:'s 512K, entered in the EBR, kept by VICE's
   `-reuimage FILE -reuimagerw`; the REU DMA path of reu.z80. Needs 256
   bytes of ALV in bank 1 a drive (the TPA or room made first). A CMD
   HD / native-partition IEC driver maybe after that: the user has a
   CMD HD ROM (not in roms/ yet) but no images; how to make one for
   VICE was researched (report only).
   - An SD2IEC with a big file (the user, 2026-12-27: real hardware, probably
     no REU): a .DNP image through U1/U2, JiffyDOS for speed; docs/STORAGE.md
     "SD2IEC". Not built. The user's: firmware 1.0.0atentdead0, no JiffyDOS
     in the C128, so its protocol from BIOS8502 (our own code).
9. Later, after some of the bugs are fixed (the user, 2026-12-19): a
   read-only drive that shows a plain C64 disk's CBM files as CP/M
   files (CP/M directory entries built from the CBM directory, names
   cut to 8.3, the file read along its sector chain). Needs BIOS room.
   - Or an **RSX** on CP/M 3 (the user, 2026-12-27: "perhaps this could be
     useful for reading cbm dos drives?"; not built): it sees the BDOS's file
     calls for one drive letter and does them with CBM.COM's BIOS8502 commands
     6-9 (whole files in order), so writing would work too, and no BIOS room is
     needed. Reading better by sectors: follow the file's chain and
     remember it, so seeking and several open files work, with the sector
     cache. The DOS's `P` seeks in REL files only; an SD2IEC's also in plain
     files on its card (from memory: try it on the user's). To solve: DIR's
     own calls.
     On 2.2 the same code would have to stay resident as XSUB does.

## Conventions

- Z80 sources: Zilog mnemonics, upper-case, `EQU/DB/DW/DS`, `IF/ENDIF`,
  labels with colons; no assembler-specific macros unless needed.
- 8502 sources: ca65, `-t none` (no PETSCII translation: upper-case ASCII
  bytes are the same codes).
- Hex in config.mk without prefix; the Makefile adds `0...h`.
- Docs: one topic a file in docs/, decisions recorded here.
