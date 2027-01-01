# CONFIG.INI

`CONFIG.INI` is a text file on A:, user 14, with settings for each cold
boot. `SETUP.COM` edits it with windows and the mouse; any editor will
do too (`USER 14`, `VI CONFIG.INI`; on CP/M 3 from TWDESK's Settings
folder). Up to v0.4 it was in user 0: one there is still used, and kept
there by SETUP, if user 14 has none. TWDESK's `DESKTOP.INI` is in 14 too,
in the same way (docs/TWIN.md).

## The file

A Windows-style `.ini` file (the user's idea, 2026-12-26; it was
`CONFIG.SYS` before): sections, and one `KEY=value` a line; `;` starts a
comment, small letters are fine. At most 4K.

```
[DISPLAY]
SCREEN=CO80
COLOR=WHITE,DBLUE

[KEYBOARD]
DELAY=20
```

| Section | Line | What |
|---|---|---|
| `[DISPLAY]` | `SCREEN=CO80` | `MONO`, `CO80`, `BW40` or `CO40` |
| | `COLOR=WHITE,DBLUE` | text and background |
| | `CURSOR=LINE,BLINK` | `BLOCK` `LINE`; `BLINK` `FAST` `NOBLINK` `OFF` |
| | `SMOOTH=ON` | smooth scrolling: `ON`, `OFF`, or `1` `2` `4` pixel rows a frame |
| | `LIGHTS=ON` | the drive lights below the screen: `ON` (so on our disks), `OFF` (as without the line), or `KEY`: and one while a program waits for a key |
| | `FONT=LATIN1` | a `.FNT` or `.FN1` file on A:, user 0 or 4 (the disk's own are in 4); `.FN1` needs colour mode |
| `[KEYBOARD]` | `DELAY=20`, `RATE=20` | repeat after 20/60 s, 20 a second |
| `[KEYS]` | `F1=DIR^M` | what a key types (docs/CONSOLE.md "Function keys") |
| `[SOUND]` | `VOL=8`, `BELL=0`, `CLICK=OFF` | as MODE's |
| | `SOUNDS=ALARMS` | a `.SFX` file on A:, user 4 or 0, instead of SYSTEM.SFX, the programs' sounds (docs/CONSOLE.md "Sounds"); `SOUNDS=OFF`: the BIOS's own few |
| `[MOUSE]` | `MOUSE=ON`, `SHAPE=ARROW`, `COLOR=RED` | the pointer appears when it first moves; `COPY=OFF` leaves out copy and paste |
| `[DRIVES]` | `A=8`, `B=10` | the devices of A: and B: |
| | `START=M:` | the first drive; without it, as `REU BOOT` says, or the question about M: (below) |
| `[SYSTEM]` | `SHELL=TWDESK` | a command to start with, instead of the `A>` prompt (below) |
| | `PATH=M:,A:` | CP/M 3: the drives where commands are looked for (below) |
| | `PRT=4` | the printer's device; `PRT=4,ASCII`, `PRT=OFF` ([DEVICES.md](DEVICES.md)) |
| | `BAUD=1200` | the serial port; `PARITY=EVEN`, `CTS=OFF` too |
| `[CLOCK]` | `SET=NET` | the clock from the internet, through a WiC64; `SET=NET +1`, an hour later (below) |
| `[OPEN]` | `TXT=VI` | OPEN and TWDESK open `.TXT` files with VI |
| `[COMPILE]` | `PAS=PC *!LINK *` | how COMPILE makes a program from a `.PAS` file (below) |
| `[RUN]` | `CWORDLE=CO40` | what OPEN sets up before it starts that program: `CO80`, `CO40`, `BW80` (`MONO`), `BW40`, `USER 5` |

The lines are MODE's words: a section only puts its word before each of
its lines (`KBD`, `SOUND`, `MOUSE`, `DRIVE`, `OPEN`), so `DELAY=20` in
`[KEYBOARD]` is `MODE KBD DELAY=20`. All of MODE's other words work too
(`HELP MODE`); spaces, commas and `=` all separate words. Lines before the
first section are whole MODE settings: an old `CONFIG.SYS` works as it is
after `REN CONFIG.INI=CONFIG.SYS`. A section with another name is left
alone.

**Start from M:?** When the system starts from A:, nothing says `START=` and there are programs (`.COM`, user area 0) on the RAM disk, CONFIG asks (the user,
2027-01-01). Y goes on from M:; any other key, or none for 5 seconds, from A:. `START=A:` turns the question off. `REU BOOT ON` starts from M: without asking.

**[CLOCK]** sets the system's clock at each cold boot (the user, 2026-12-29). `SET=NET` asks the WiC64 for the time (docs/NETWORK.md),
as `NET TIME SET` does; the hours after it (`+1`, `-3:30`) correct it, as the WiC64 does not know about summer time everywhere. CONFIG starts
`NET TIME SET`, and SHELL's command after it, also when there was no time to get. With no WiC64 on the user port that takes
2 seconds more; NET.COM has to be on A:. The word after `SET=` names the source, so others can follow.

**SHELL** is the environment you like to work in: `TWDESK`, or any
command with its words (`SHELL=TWDESK M:`). It runs once, after the other
settings, at each cold boot; when it ends there is the prompt. SETUP has it as
"Start with". With `START=M:` a command without a drive is A:'s; `SHELL=M:TWDESK`
takes it from M: (REU INSTALL puts it there). On CP/M 3 a PROFILE.SUB still works, after it; on ZPM3
STARTZPM runs before it.

**PATH** is what CP/M 3's `SETDEF M:,A:` does, up to four drives, `*` for the
current one. So neither PROFILE.SUB nor SETDEF.COM is needed for it. Drives
that are not there (M: without a REU) are left out. CP/M 2.2 ignores the line, as
its command line has no path; ZPM3 has its own (SETPTH, in STARTZPM).

A line with an error is reported with its number, and the others are
used. A program in an `OPEN` line is taken from A: (or the drive it
names, `M:VI`), from the file's user area or user 0; one that is in another area is written with it,
`DRW=2:GSXDRAW` or `DRW=A2:GSXDRAW`: TWDESK lets OPEN start it then, a second or so slower. In TWDESK, V
still views a file with the built-in viewer.

## OPEN

A command as the Mac's (the user, 2026-12-29; `src/test/cpm/open.hz`):

| | |
| --- | --- |
| `OPEN LETTER.TXT` | the file with its program, from `[OPEN]` |
| `OPEN CWORDLE` | a program from any user area, which is the current one while it runs; then you are back where you were |
| `OPEN TE LETTER.TXT` | with something after the name the user area stays, as the file is there |
| `OPEN 2:TE` | the one in user area 2, as CONFIG.INI can say it |
| `OPEN B:`, `OPEN .` | TWDESK with that drive, or the current one |
| `OPEN TE.APP` | installs a program by its description (below) |

- It looks in the current user area, 0, then the others from the lowest (not in the trash), on the
  drive given, else on the current one and then A:. One pass through the directory finds all of them.
- Programs are `.COM`. `NAME.APP` beside one describes it.
- `[RUN]` can set the screen mode and the user area. The mode stays after the program: OPEN is gone by then.
- It loads the program itself, from a few bytes below the BDOS (`goread.inc`), so programs may be as long as
  with the CCP, less 200 bytes. On CP/M 3 the CCP starts those with an RSX, and Z-System's.
- SETDEF is not needed for this. On CP/M 3 `PATH=` does what is left of it.
- tests/test_open.py runs it on a real BDOS on the host.

## .APP files

`NAME.APP` beside `NAME.COM` is a text that says what the program is and what it needs (the user, 2026-12-31: "make them
sensible, take GEM ideas", "which font", "and terminal settings"; `src/test/cpm/appfile.hz`). Every line but `[APP]` can be left out:

```
[APP]
NAME=TE, a text editor
ICON=TEXT
OPENS=TXT DOC
ASKS=NO
SCREEN=CO80
FONT=CP437
TERM=ANSI
USER=2
```

| Line | Means | Who does it |
| --- | --- | --- |
| `NAME=` | what the program is | shown when it is installed |
| `ICON=` | its emblem in TWDESK: TEXT DRAW PAINT GRAPH CALC CARDS TIME GAME WORDS SOUND NET FONT BASIC RAM, or 1-15 | TWDESK |
| `OPENS=` | types of files it opens | CONFIG.INI's `[OPEN]`, when it is installed |
| `ASKS=NO` | TWDESK does not ask for arguments | TWDESK |
| `SCREEN=` | CO80 CO40 BW80 BW40 | OPEN, each time |
| `FONT=` | the characters 80-FF: a .FN1 file, looked for as FONT does (.FNT: all of them); colour mode only | OPEN |
| `TERM=` | the terminal it was made for: TERM runs it | OPEN |
| `USER=` | the user area it runs in | OPEN |
| `RUN=` | there is no NAME.COM: this command is done | OPEN |

- **OPEN NAME** (and TWDESK, for an installed one) does the last four, starts the program, and **puts the usual back when it has
  ended**: the screen's mode, and the font from CONFIG.INI's `FONT=`, or the built-in one. If the program left text on a screen that is
  about to be cleared, it waits for a key first. Typing only the program's name does none of this: the CCP knows no .APP.
- **OPEN NAME.APP installs it**, a double click in TWDESK too (`APP=OPEN` in `[OPEN]`): a line for each type in CONFIG.INI (it asks if
  another program has the type), and `APP=NAME,emblem,1` in DESKTOP.INI's `[ICONS]` (1: no arguments). TWDESK reads that at its
  start only, so it need not open a file for each icon; 16 programs at most.
- `[RUN]` in CONFIG.INI is done as well, first; the .APP's `SCREEN=` and `USER=` count then.
- How it comes back: OPEN has the CCP do two commands, `OPEN *NAME ...` (the `*`: all is set up already) and `OPEN *=18F`,
  the old mode and font in short. On CP/M 2.2 they are records of `$$$.SUB`, on CP/M 3 a chained line; the commands that wait there already are
  put behind them (handover.hz `add_waiting`), as a chained line with a `!` takes their place. The desktop disk's shell does the second
  one itself (deskccp.inc).
- **A command with an icon** (the user, 2027-01-01: "making an icon for "reuinst" program, which just runs reu install"): an .APP with `RUN=` and no
  program beside it. `OPEN REUINST`, or a double click, does the command, arguments and all; the other lines but `NAME=` do nothing then. TWDESK shows it as a
  program with an emblem if DESKTOP.INI has `APP=REUINST,2,2` (the emblem's number, 2: it is a command), which one writes by hand, as it opens no file to
  draw an icon. The desktop disk has REUINST.APP (src/app): `RUN=REU INSTALL RESTART`.
- From GEM: name, icon, types, graphics or text, "takes parameters" are what its desktop keeps of a program (docs/GEM.md). Not
  there: a picture of one's own (font 2's places for emblems are full), the memory it wants.
- TE.APP is in user area 2 as an example; src/app has KCALC's as well.

## COMPILE

`src/test/cpm/compile.hz` (the user, 2026-12-29: "make an executable from a source"). `COMPILE HELLO.ASM` runs ASM and
LOAD, `COMPILE HELLO.C` runs CC and CLINK; without a type it takes the first there is of .ASM .C .PAS .FOR
.Z80 .MAC. It looks at no dates: it always makes the program.

- A source with MACLIB or MACRO goes to MAC. Other types, or other compilers: `[COMPILE]` in CONFIG.INI,
  `TYPE=STEP *!STEP *` (`*` is the name, with its drive if one was given).
- The compilers need the memory, so COMPILE ends for each step and is started again after it (`COMPILE *1 HELLO.ASM`):
  through `$$$.SUB` on A:, on CP/M 3 by one command line. Programs in other user areas start with OPEN.
- After the first step it looks whether there were mistakes: ASM and MAC put a letter before such a line in the .PRN
  file; CC makes no .CRL. Then it stops, and what else was in `$$$.SUB` is not done. The old .COM is
  deleted only before the last step. In the end .HEX, .PRN, .SYM and .CRL are deleted, but not with a rule
  of your own.
- MAC looks for Z80.LIB only in the current user area.

## SET and SHOW

One word for each thing, whatever program does it (the user: "set could be entry for mode and font at least"):
`src/test/cpm/setshow.hz`, one source for the two, with a table of words and commands. They end by handing the
command to the CCP (`handover.hz`), so MODE, FONT and the others stay as they are.

| | |
| --- | --- |
| `SET SCREEN CO80`, `MOUSE ON`, `KEY F1=DIR^M`, `VOLUME 8` ... | MODE |
| `SET FONT LATIN1`, `SHOW FONT` | FONT, `FONT CHARS` |
| `SET TIME 14:30` | TWCLOCK |
| `SET X.TXT [RO]`, `SHOW B:` | Digital Research's SET and SHOW on CP/M 3 (on the disk as DRISET and DRISHOW), STAT on 2.2 |
| `SHOW TERM` | all of the terminal's settings: MODE |
| `SHOW MEM` | where programs, CCP, BDOS and BIOS are; then the REU |
| `SHOW FILES`, `SHOW *.TXT` | XDIR |
| `SET PATH`, `SHOW PATH` | SETDEF (CP/M 3) |

`SET ?` and `SHOW ?` list the words. On 2.2 a file gets one attribute at a time, as with STAT.
tests/test_compile.py runs all three with the real CCP and BDOS on the host.

## How it works

- The BIOS has no part in it but one line: cold boot (COLD in
  bios.z80) puts `A:CONFIG BOOT` into the CCP's command buffer (CCP+7:
  length, text, 0; the same place in DRI's CCP and ZCPR 1.0) and enters
  the CCP at CCP+0. A `$$$.SUB` runs after it. The copy of the CCP that
  a warm boot reloads is made before, so this happens once.
- CP/M 3: the BIOS loads CONFIG.COM with the tail BOOT before the CCP
  first starts (BOOT in bios3.z80); START goes to the SCB; SETUP's "Use"
  and TWDESK start programs with BDOS 47.
- CONFIG BOOT (CONFIG.COM: config.hz; the settings themselves are in setmode.hz, which
  MODE has too) reads the file twice: the first pass is quiet and
  collects the settings, which are applied together; the second one
  prints the errors, after a new screen mode has cleared the screen.
  Then the font and START. `CONFIG` does the same by hand, without
  START. No file: CONFIG BOOT says nothing.
- It adds about 2.5 s to a cold boot from a 1581 (measured in VICE; 5 s
  when MODE.COM did it and ended with a warm boot). CONFIG goes back to
  the CCP with a RET; only START ends with a warm boot.
- TWDESK reads the `OPEN` lines when a file is opened.
- SETUP writes only what was changed, in its section (made at the end of
  the file if it is not there). Comments, empty lines and lines it does
  not know stay; a line with words it does not know (`BELL=0 PITCH=500`)
  is kept and the new setting follows it. It writes `CONFIG.$$$` first, then
  renames it. "Use" starts `CONFIG` through the CCP's buffer.

Not here: the size of the REU disk (M: is made before a file can be
read: `REU SIZE`), and the number of disk buffers (fixed).
