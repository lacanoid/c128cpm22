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
  (C:, D:; `NHDPART` in config.mk, 2 by default, at most 4) are fixed 8 MB DPBs (4K blocks, DSM 2047, 1024 dir entries, CKS 0,
  OFF 0), 512-byte device sectors, LBA = base + track*64 + sector/4.
- **REU RAM disk** (src/bios/reu.z80, docs/STORAGE.md): **CP/M 3's
  layout** (the user: "as compatible with CP/M 3 as possible"):
  - from REU address 0, OFF 0, CP/M 3's DPBs (128K: 1K blocks, 64
    entries; 512K+: 2K blocks, 256 blocks, 128 entries; 256K: the 512K
    directory, 128 blocks); at most 512K, as CP/M 3.
  - CP/M 3's directory label " ERTWINE VON" in entry 0 is the format
    key: kept if there, else 4K of E5h and the label (last).
  - The EBR (sonido64/xdos64) only fits beside it on REUs over 512K:
    written there if missing (XDOS top bank, CPM 00-07). A valid EBR
    with another partition in M:'s banks: no M:. Never writes an
    existing EBR.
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
- **Fonts**: FONT.COM (src/test/cpm/font.z80) loads/saves the VDC font
  through CONMODE 3/4 (8 bytes a glyph; 1K file = 00-7F + reverse,
  2K = all 256); FONT DEFAULT = CONMODE 5, from a 2K copy cold boot
  keeps at D000 in bank 0 (bios.z80 FONTCPY). CONMODE version 4.
  Checked in VICE. Planned next (the user's idea): in colour mode
  reverse from the attribute bit so 80-FF are free glyphs.
- **No mode wider than 80 columns**: the user wants every console mode
  to work in VICE, and VICE draws nothing under 8-pixel characters and
  shows at most 81 columns correctly (its row buffer wraps at 82 back to
  41). Tried 132 (6-pixel) and 100 columns, both dropped
  (docs/CONSOLE.md "No wider screen").
- **WBOOT** enters the CCP at CCP+3 (clear the buffer): with no CCP
  reload, CCP+0 re-ran the 4th word of the last command line. VDCINIT rebuilds the font at 2000h as ASCII + reverse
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
  its buffers) is assembled at INIT_ORG = C800, below the CCP,
  runs once, then programs overwrite it. New cold-boot-only code goes
  in the cold-boot part.
- **Loader** (src/boot/loader.s, docs/DESIGN.md "The CP/M loader"): the
  system disk is a CBM-DOS disk. The boot sector's extra sectors are
  BIOS8502 (bank 0, 2600). `CPM22.SYS` (C800 up to the end of the BIOS)
  is loaded by KERNAL LOAD into bank 1.
  - MMU: PCRs 3F/7F/3E/7E, RCR 08h (top 1 KB common).
  - CR is 7Fh while CP/M runs, 3Eh while BIOS8502 runs.
  - Page 0 and 1 point at bank 1 for the Z80 and at bank 0 for the
    8502, switched by B85CALL (src/bios/b85.z80, copied to FD20).
  - FFD0-FFFF hold CP/M 3's switch routines. The first start goes
    through FFEE: `LD (0FF02h),A`, `JP INITORG`.
- **BIOS top level** is src/bios/bios.z80 (lint.z80 is gone): the jump
  table, BOOT/WBOOT (no CCP reload yet; WBOOT flushes the disk buffer),
  stubs for the missing drivers.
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
  disk (src/boot/cpmprg.s, at 1C01, carries BIOS8502), shares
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
  (src/test/cpm/help.z80) shows src/help/help.hlp: an introduction,
  then "@TOPIC" lines. Long topics page after 22 lines (not tested: no
  topic is that long yet).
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
  build/term.png`) shows the features; no automatic check.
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
- **Console speed** (2026-12-19, `make speed`, docs/SPEED.md): now 1002
  chars/s mono, 708 colour, CP/M 3 263; BDOS 43% / CONOUT 53% /
  scrolling 3%; timer interrupt 12% (CP/M 3 19.8%). The first
  CKSPEED.COM gave 1036 (CP/M 3 265); the 3% drop is not explained.
- BIOS size (2026-12-19, with M:): resident E800-F535 monochrome
  (code; with the zeroed DS area it ends ~F61x), F5A8 attributes; the
  cold-boot part to CF62 / CF7C (limit D1FF).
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

1. Console speed (docs/SPEED.md): CONOUT's VDC traffic (skip setting
   the update address when the next character follows the last), the
   timer tick (CAPS LOCK through the 8502 every tick: 12% of the CPU).
2. The 1571 format (C128 GCR CP/M, as CP/M 3) next to the 1581, picked
   per drive. WBOOT: reload CCP+BDOS from a copy (bank 0, the REU, or
   the system tracks) instead of re-entering the CCP.
3. Faster disk I/O: CP/M 3's burst (`U0`) commands instead of the
   KERNAL's byte-by-byte U1/U2.

## Conventions

- Z80 sources: Zilog mnemonics, upper-case, `EQU/DB/DW/DS`, `IF/ENDIF`,
  labels with colons; no assembler-specific macros unless needed.
- 8502 sources: ca65, `-t none` (no PETSCII translation: upper-case ASCII
  bytes are the same codes).
- Hex in config.mk without prefix; the Makefile adds `0...h`.
- Docs: one topic a file in docs/, decisions recorded here.
