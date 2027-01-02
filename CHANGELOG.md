# Changelog

What changed, newest first. Each release gets a section; what is not
released yet is under "Unreleased". Dates are when the work was done.

## Unreleased

### Programs

- **CP/M 3: the programs of user area 0 run from every user area**, as with our CP/M 2.2 (HELP, MODE, XDIR ... were "not there"). Only .COM files; the other files stay
  where they are (docs/CPM3BIOS.md).
- **GSXDRAW opens large plots on CP/M 2.2**: a surface of GSXPLOT's lost its title and labels, as the program that reads the file took 12K of the memory. The picture
  now waits in the video chip's memory until that has gone.
- **The GSX driver: an area in black, or in any colour, over another one changes its own points only.** It could take the row above or below along at its edges.

### Disks

- **An SD2IEC is read and written by JiffyDOS's protocol**, by our own code: no JiffyDOS ROM is needed. Nine times as fast as the plain serial bus in VICE. Burst goes first where a drive has
  it, and the code stays in memory only if a drive needs it. Tried in VICE only, not with a real one yet: docs/SD2IEC.md says what to try.
- **`sdcpm.prg`, for the SD2IEC's card**: it lists the disk images there and starts CP/M from the one you choose, from device 9 too.
- **Drives without burst use the disk cache**, and a warm boot knows their disk again. What was read once comes from memory.
- `make config` has "SD2IEC (JiffyDOS)"; `FD81CODE=0` builds again.

## v0.11 (2027-01-01): GSXDRAW with menus and files for other programs, plots, a Tektronix terminal, games

### Programs

- **New pictures with the release**: CKTERM has the tarot's XI, Strength, with her lion, its cub and a butterfly; TWCLOCK a castle over a lake through the year.
- **New examples for GSXDRAW**: TRAIN, DESERT, TOUCAN, and three in black and white, WAVE, CUBES and PLAN. A picture saved in monochrome opens so.
  (TRAIN, DESERT, TOUCAN, CUBES and PLAN are on the CP/M 3 and desktop disks only.)
- **GSXDRAW opens `.GEM` pictures**, the drawings of GEM Draw and Ventura's clip art: lines, areas, curves, circles, text. A double click in TWDESK does it too. It is read by
  a translator that is loaded only then (docs/FTL.md).
- **... and `.WMF` pictures**, 16-bit Windows' clip art: pale colours become halftones. Both are checked with files of our own making only, not yet with one
  from GEM or Windows.
- **`.APP` files describe programs**: NAME.APP beside NAME.COM, a text, says what types of files it opens, its emblem in TWDESK, whether it asks for
  arguments, the screen's mode, the font for the characters 80-FF, the terminal it was made for, its user area. `OPEN NAME.APP`, or a double click,
  installs it; OPEN and TWDESK then set all that up and put the usual back afterwards (docs/CONFIG.md, HELP OPEN).
- `OPEN 2:NAME` takes the program in user area 2.
- **Dragging a desk accessory moves an outline**, and the window is drawn where it is let go: much faster. Over a picture too.
- cpm128: the clock chip as it is: writing only the seconds does not stop it (TWCLOCK stood still on CP/M 3), and noon is not midnight.
- **Save boxes offer a name**: GSXPLOT the plot's own (HILLS.GEM, and HILLS2.GEM if that is there), GSXDRAW PICTURE.GEM for a new picture. It is marked: typing another
  one takes its place.
- **GSXPLOT has the desk accessories too**, over the plot, on CP/M 2.2 as well. In GSXPLOT and GSXDRAW they are left out of the menu when a picture leaves
  no room for them.
- **The free memory is shown** at the top right: in GSXDRAW and GSXPLOT what is left for the picture or plot, beside its name; in TWDESK what a program can have.
- **TAB in TWDESK goes on to the desktop** after the last window: the cursor keys then choose among its icons.
- **MEMORY.ACC, a desk accessory that looks at the memory** (CP/M 3 and desktop disks): in hex, as text or both; what programs see, the system's bank 0, the
  video chip's own; go to an address, find bytes or a text. It changes nothing.
- **Interlaced pictures are right in VICE now**: 640 x 400 in GSXDRAW, GSXPLOT and CKGSX 400, and CKHIRES's interlaced modes. The two fields were one row of letters apart:
  the video chip leaves a gap between the two halves of such a picture, and wants its colours twice (docs/VDCMODES.md "Interlaced").
- **GSXPLOT saves a plot as a `.GEM` picture**, and File > Open in GSXDRAW goes on there with it. It is done by a GSX driver, META.PRL, that draws into a file as GEM's
  metafiles do (workstation 31; docs/GRAPHICS.md), so other GSX programs can use it.
- **GSXPLOT shows that it is working things out**, with a line of dots: a plot with many sines looked stuck for half a minute. Grid, Names, Monochrome and 640 x 400 draw the
  points it has already, without new arithmetic. Points are drawn as GSX's markers, which is quicker.
- **The desk accessory used last opens again at once**, without reading the disk, unless its memory was needed meanwhile (not in GSXDRAW and GSXPLOT).
- **Folders in TWDESK show the number of their user area.**
- **Everything answers at once** (docs/TWIN.md "Answering at once"). GSXDRAW and GSXPLOT look for the desk accessories when they start, no longer when a menu is opened.
  A key or a click breaks into the drawing of a picture in GSXDRAW, is obeyed, and the drawing goes on. HELP, OPEN, TWDESK and the GSX loader say at once what
  they are doing when the disk takes a while.
- **Colors in GSXDRAW's Color menu** are shown as well as named; in black and white the halftones that stand for them.
- **The desktop disk has an icon that installs it on the RAM disk** (REUINST.APP): all of it is copied to M:, and the C128 starts from there. It asks before, and before the restart.
  `REU INSTALL RESTART` is the command; ^C stops any REU INSTALL between two files.
  Its window and icons are then those on M:: a drive `@` in DESKTOP.INI is the one TWDESK started from.
- GSXDRAW's example C128 is a real 128D now, with its mouse: proportions and every key are measured on photographs. New beside it: AMIGA, an
  Amiga 1000 showing Boing (the desktop disk).
- TWDESK starts when M: has an older TWDESK on it (an earlier REU INSTALL): it said "TWDESK.OVL is damaged, or of another TWDESK".
- REU INSTALL reminds you at the end to save the REU's contents, if this is an emulator.
- **An .APP file can be a command of its own**, without a program: `RUN=REU INSTALL RESTART`, with an icon in TWDESK (docs/CONFIG.md, HELP OPEN).
- The desktop disk has eight more plots for GSXPLOT, in Pictures: RIPPLE, SADDLE, EGGBOX, BELLS, BEATS, SPRING, MONTHS, HEART. CWORDLE made room for them.
- cpm128: `-reufile FILE` keeps the REU's contents from one run to the next.
- cpm128: `-answers` tells how long each key and click waits for an answer on the screen.
- TWDESK puts the text screen back if a program leaves another one on.
- **Desk accessories in GSXDRAW**: a Desk menu opens the calculator, notepad, calendar, puzzle and the others in a window over the picture, which is the same
  afterwards. The same .ACC files as on the text screen.
- **Tektronix graphics**: `TERM TEK PROGRAM` is a Tektronix 4010 in green on 640 x 200 points: lines, points, line types, text, and cross hairs moved by the
  cursor keys or the mouse. `TERM TEK PIP CON:=FILE` shows a drawing from a file (docs/CONSOLE.md "Tektronix"). **TEKDEMO** in user area 6 shows it, and has a
  page to draw on.
- **GSXDRAW saves .GEM files**, and does so if nothing else is said: GEM Draw and other programs can read them, and every element comes back exactly as it was. `.DRW` is still there,
  shorter; a .DRW stays one. `GSXDRAW NAME` and Open find NAME.GEM or NAME.DRW. If the disk is full, the old file is still there.
- **GSXDRAW selects several elements**: SHIFT and a click (or `*`) adds one, dragging draws a box round some, ^A takes all. Move, Copy, Scale, Front, Back, Delete, Color
  and Style work on all of them, and Undelete brings all back. ^G makes them a group, ^U takes it apart; groups are kept in the file.
- KCALC is no longer on the CP/M 2.2 disk, to make room (44K); `kcalc.com` is in images/free-src.zip. The picture TRAIN is on the CP/M 3 and desktop disks only.
- **TERM TEK checked with the real gnuplot**: its plots come out point for point. The escape sequences around them (`set term vttek`, `xterm`) are no longer printed.
- **GPLOT, a small plotter after gnuplot** (CP/M 3 disk, user area 2; docs/GPLOT.md): `plot sin(x)/x, x**2`, data files, own functions, titles, grid, surfaces with hidden lines
  left out, script files. It draws on a Tektronix terminal and starts one by itself. `GPLOT HILLS` is an example.
- **CKHIRES has a menu**: pick any of 19 screen modes and say whether it looks right (Q or ESC ends); `W` writes the answers to MODES.TXT. New are text in 80 x 30, 80 x 50 and 80 x 60, and
  pictures of 640 x 240 and 640 x 480, to try out (docs/VDCMODES.md).
- **CWORDLE is on no disk any more** (its word list and license are large): `cwordle.com` is in images/free-src.zip. KCALC is no longer on ZSDOS's.
- **640 x 400 points in two colours for GSX programs**, a first try: a second driver, DDC400.PRL, on the CP/M 2.2 and diagnostics disks; `CKGSX 400` there shows it. The
  picture is interlaced; it was not seen on a real C128 yet (docs/GRAPHICS.md).
- **TWDESK says "Loading ..."** in the middle of the screen when a program starts, and again as soon as its picture is back.
- **TWDESK**: its menu Options is called Special now and has **Restart** (it asks first); Settings in the Desk menu is called Setup, as the program is.
  When it starts a program the mouse pointer goes away until the mouse moves.
  DEL goes up a folder now; SHIFT D puts files in the trash.
  The boxes for what takes a while ("Reading A0:...", "Starting ...", copying) have an hourglass before the text,
  and none is drawn on top of a larger one.
  **It asks for arguments** when a program is opened, as GEM does for a .TTP; not for window programs (TWCLOCK, GSXDRAW, SETUP and so on).
  After a program a click brings the desktop back too, not only a key, and the window is where it was saved.
  A click on a desktop file's name counts as one on its icon. The text viewer has a close box.
  **Documents have emblems** as programs do: a pencil for pictures, an owl for BBC BASIC, braces for sources, notes, letters, a camera and so on.
  **Its picture is back at once** after a program (64K video chip): after 3 s from a 1581 instead of 9, on the desktop disk after half a second; then
  it reads the rest.
- **BLOKI**, falling blocks as they first were on a Soviet PDP-11, in user area 3: blocks of `[]`, the Russian texts in Cyrillic letters, the old keys (7 left,
  9 right, 8 turn, 5 or SPACE drop) and the cursor keys. The question at the end wants Д or Н, in English Y or N. E changes to English, `BLOKI E` starts so.
  `BLOKI DOS`, or the key L, has the screen of the PC version of 1988, down to the letters, the statistics and the keys (4 drop, 6 faster, F1), in colors or white (BW, C), on 40 or 80 columns (40, 80, W). Cursor down turns too.
- **Zoom in GSXDRAW**: `+` and `-` make the picture larger and smaller round the cursor, 1, 2 and 4 so many times as large as the whole; H or View > Look elsewhere moves the view. Everything works there, with a finer
  grid; a picture is up to 2560 x 800 points that way. GSX programs can do the same: function 131 of our GSX.SYS (docs/GRAPHICS.md).
- Text in 640 x 400 is no longer twice as wide as it should be. Larger .GEM and .WMF pictures can be opened: 4K of memory were set aside twice.
- **Colors as halftones** in GSXDRAW's Monochrome and 640 x 400: a solid filling is as light as its color, from dark blue to light yellow. Until now all were white.
- **640 x 400 in GSXDRAW**: View > 640 x 400, twice the rows, in black and white, interlaced (DDC400.PRL); the menus are half as high there.
- **GSX in two colours**: View > Monochrome in GSXDRAW, workstation 2 for other programs; lines, areas and letters are drawn 14 to 27% faster.
- **Some hundred colours in GSX programs**: cells of two colours mixed with a halftone (function 130 of our driver). CKGSX in user area 6 shows a sunset with it.
- **A desktop disk**, `desktop.d81`: it starts in TWDESK in colour with the mouse on, programs and pictures in named folders, and TWDESK is its
  shell: a program ends in the desktop at once, with no CCP in between. On CP/M 3 with our BIOS.
- **Menus and dialogs over a picture open in half the time** they took at first: a menu in 0.25 s.
- **GSXDRAW has pull-down menus** at the top of the picture: File, Edit, Add, Color, Style, View, for mouse and keys, with shortcuts, check marks,
  and grey for what cannot be done now. A click on an element makes it the current one, TAB goes to the next. DR Draw's two lines of menus are gone.
- **TWIN's menus work over a GSX picture**, from the same source as on the text screen (docs/TWIN.md).
- **Nearly all drawing in GSX programs is the 8502's now** (DR Graph, GSXDRAW, CKGSX). Against v0.10, in VICE: text 4 to 6 times as fast (upright, of the
  smallest size), lines in XOR 1.5 times, filled areas and circles 1.2 to 1.3, upright lines and boxes with a pattern too, cell arrays 14.
- **How fast all this is**, with graphs: docs/SPEED.md "Drawing"; measured by CKDRAW and CKTWIN, new on the diagnostics disk.
- **The GSX driver copies blocks of the screen**, also to the video chip's spare memory and back (function 109), for windows and menus over a picture.
- **The GSX driver can keep drawing inside a rectangle** (function 129, GEM's `vs_clip`): the first step to windows over a picture.
- **The pointer in GSX programs and their dialogs** is a cross everywhere, and is drawn in half the time.
- **The front window's title bar** is white down to its last row again, not only under the title (TWDESK, TWDEMO, the accessories).
- **TWMINES** finds mines, in a TWIN window: three sizes, the mouse (left uncovers, right flags) or keys, a clock, the desk accessories. User area 3, not on ZSDOS's
  disk, which has no room.
- **MINES.ACC**, the same as a desk accessory: 12 x 12 squares in a small window over any TWIN program, or over a picture in GSXDRAW.
- **TWSOL** is solitaire for TWIN, with white cards that show as many signs as they say, and jacks, queens and kings: cards dragged with the mouse, the right button sends one to its pile, or all by keys; moves can be taken back, one or three cards
  are turned over. On CP/M 3's disk and the desktop disk, user area 3.
- **GSXPLOT**: GPLOT with menus, dialogs and colours, on the graphics screen: functions, surfaces turned by the cursor keys, files of data, monochrome, 640 x 400.
  Every menu makes one of gnuplot's commands. On CP/M 3's disk and the desktop disk, user area 2.
- **GPLOT saves**: `save "FILE.PLT"` writes the settings and the last plot; `set style function boxes` sets the style for all curves.
- **GSXDRAW saves `.WMF` and `.SVG`** for other programs: Windows' clip art, and web browsers and drawing programs of today. Type the name with it: `HOUSE.SVG`. The picture
  itself stays what it was, and is still to be saved. (By WMF.FTS and SVG.FTS; not on ZPM3's disk.)
- **`ED` is no longer on the disks**, to make room: `VI` is there.
- **ZSDOS's disk** has all the pictures for GSXDRAW that CP/M 2.2's has; CWORDLE and its word list made room for them.
- **ZPM3's disk is without BBC BASIC and its samples**, to have some room again.

### System

- **CP/M can be started from any drive**: A: is the drive it was started from (`BOOT U9`, `RUN"CPM",U9`), and B: is drive 8 then. Until now A: was always
  drive 8. `cpm22.prg` and `cpm3.prg` may be on any disk, so they use drive 8 if there is one, and else the drive they came from.
- **With programs on the RAM disk M:, the boot asks whether to start from there** (Y; any other key or 5 seconds: no). `START=A:` in CONFIG.INI turns it off.
- **A softer bell and new sounds**: ^G is one soft note. Programs have 24 sounds to play, for opening, closing, done, the trash, a question, a warning, won and lost,
  and laser, sonar, explosion, teleport and others for games. They are in SYSTEM.SFX (user area 4), loaded at each start; `SOUNDS=NAME` in CONFIG.INI takes another file.
  TWDESK now says when a copy is done or a file is in the trash. EFFECTS.SFX has 53 more sounds on the CP/M 3 disk: `SOUND EFFECTS`. GAME.SFX is there only now, too.
- **CP/M 2.2's BDOS is faster**, by short cuts in DRI's own (`BDOSFAST` in config.mk): text printed a character at a time by 16%, opening a file
  in a full directory by 24 ms, a login by 50 ms (docs/SPEED.md "The BDOS's own time").

### Fixed

- **CP/M 2.2 without an REU said "Bad Sector" at the first command**, since the start asks about M: (not in a released version).
- **`REU INSTALL` could hang** before the first file, or get M:'s size wrong, since `REU INSTALL RESTART` was added (not in a released version).
- **`FONT CP437` and other fonts, and `SOUND` with a file, said "no such file"** when typed in user area 0, the usual one. In v0.10.
- **On CP/M 3 and ZPM3 the commands waiting behind OPEN, SET, SHOW or COMPILE** (`COMPILE X.ASM!X`) could get lost.
- **A short message of a program started from TWDESK** on CP/M 3 was gone before it could be read.
- **An unneeded warm boot at start** on CP/M 2.2, with `SET=NET` in CONFIG.INI and no NET.COM on the disk. In v0.10.
- **In GSX programs, text, dashed lines and XOR over a box in the same colour** did not show, or lost their background; a line over a cell array's
  black cells lit whole cells; a dashed level line spoiled the row beside it in a box.
- **In GSX programs, large letters and see-through hatches** could spoil the colours of the row of dots next to them.
- **GSXDRAW's question before a changed picture is lost** had an empty button in the middle ("forget the picture"), and drawing it wrote
  over some memory. In v0.10.

## v0.10 (2026-12-31): programs for other screens, file dialogs, the same disks on a Mac or Linux

### Fixed

- **A key pressed in a GSX program could crash CP/M 2.2** (GSXDRAW, CKGSX, DR Graph). The driver's last kilobyte was copied over the
  function keys' code. In v0.9: leave out the lines under `[KEYS]` in CONFIG.INI.
- **A long drawing with GSX could hang CP/M 2.2**, when two of the timer's ticks came right after each other.
- **SET and SHOW did not work on ZSDOS's disk**, and after them no program was found until the next ^C or reset; `SHELL=` in
  CONFIG.INI had the same fault there. In v0.9.
- **PAL machines were taken for NTSC ones**, by all versions so far. Their clock ran 20% slow (TWCLOCK, TWDESK, CP/M 3's DATE) and sounds were a
  little low.
- **A level line, or a box, over a filled box left a black line next to it** in GSX programs. (A cell of 8 x 2 points has two
  colours; with a third one something still has to give way.)
- **`SHOT PLOT` of a low-res picture** taken with C= P printed its left and right half over each other. In v0.9:
  save it first, `SHOT SAVE CARD`, then `SHOT PLOT CARD`.

### Programs

- **GSXDRAW has file dialogs**: Recall and Save show the pictures there are, with other drives and user areas beside them, for mouse and keys. It asks before
  an unsaved picture is lost, and can save it then. A drive that does not answer gives a message now; before, the program could end there and
  the picture was lost. Recalling a name that does not exist keeps the picture you have.
- **Eleven example pictures for GSXDRAW** in user area 2: HOUSE, HARBOUR, SPACE, CITY, BALLOONS, C128, SYSTEM (a diagram of this CP/M),
  BUSINESS (bars and a pie), HAT (a surface), STAR and STYLES (all fillings, lines, markers, colours); six of them on ZSDOS's disk, which is full. `GSXDRAW HOUSE`, or a double click in TWDESK.
- **TERM** runs programs made for another machine's screen: `TERM CPC PROGRAM`, or MSX, H19, VT52, and VT100 or ANSI. Their codes for the cursor,
  erasing, windows, colours and frames become ours, on CP/M 2.2 and CP/M 3 (docs/CONSOLE.md "TERM", HELP TERM).
- How fast each of these terminals is, against our own codes: docs/SPEED.md "Terminals". Text takes 0.1 ms a character more, and the first
  measurement made clearing and deleting through TERM two to three times as fast.
- **TWDEMO is new**, written again in HZ/M: the desk accessories in its Desk menu, dialogs (all settings, the desktop's
  colour from a list, a new title for a window), and items that can't be chosen are grey. Its menus open with SPACE or D W S O.
- **SHOT is called SCREEN now**: `SCREEN`, `SCREEN PRINT`, `SCREEN PLOT` and so on, and it saves as SCREEN01.SCR. In a CONFIG.INI of your own,
  change `SCR=SHOT` to `SCR=SCREEN`. The screen's codes, HELP SCREEN before, are in HELP CODES.
- **K: shows a Commodore file's type** when its name has none: LETTER.SEQ, GAME.PRG, .USR. A new or changed X.SEQ is a SEQ file X again, so that
  a C64 finds it. `K:LETTER` still works. If two files look alike, deleting takes only the first (both before).
- **GSX boxes with patterns** (halftones and hatches) are drawn by the 8502 as well now: 9 boxes a second in CKGSX, 5 before. CKGSX's boxes use them,
  in whole cells, so that no colour spills over an edge.
- **New pictures**, after trump X: CKTERM's low-res page has the Wheel of Fortune, which turns, with three riders; TWCLOCK stands at a fair by a river,
  with a big wheel whose windows are lit at night. The earlier ones stay: `make PICTURES=v0.9`.

### A real C128

- **REPORT.COM on the diagnostics disk**: looks at a real C128 (video chip, memory, REU, drives, speeds), asks a few questions and writes
  REPORT.TXT, to send to us as an issue on GitHub. After a hang the file says what hung (docs/REPORT.md).

### Building and programming

- **cpm128** boots our disks on a Mac or another Unix, in a terminal with mouse and colours (in iTerm2 with the C128's own fonts and
  graphics), or by a script that types, clicks, takes pictures and checks (`make unix`, docs/UNIX.md). The Mac's own mouse pointer is the only one there, and GSX follows
  it by pixels where the terminal can say them. It found the two faults above.
- **Menus, dialogs, alerts and windows for programs in HZ/M** (twui.hz, twwin.hz, twacc.hz; docs/TWIN.md): tables instead of code.
- HELP, FONT, SOUND, SCREEN and TWCLOCK are written in HZ/M now; they do what they did.
- HZ/M's compiler keeps values on the stack while they wait: every program in it is a little smaller (1.9K in all; docs/LANGUAGE.md).
- The BDOS measured: where its time goes, and which two small patches would help (docs/SPEED.md).

## v0.9 (2026-12-29): a web browser, drawing with GSX, function keys, copies of whole disks

### Programs

- **New pictures**: CKTERM's low-res page is a tarot card now, IX, the Hermit, with an
  owl, a wolf and mist; TWCLOCK shows a windmill by a canal, and at night the Hermit
  walks by. Each release gets its own from now on; the old ones stay
  (`make PICTURES=v0.8`, docs/SCREENS.md)
- **A new M: has 1024K** if the REU has the room (512K before), so `REU INSTALL` takes the whole system disk.
  An M: that exists stays as it is; if the files don't fit it, `REU INSTALL` offers to make it larger first.
  For Commodore's CP/M 3: `REU SIZE 512 ERASE`, or `REUNEW` in `make config`. HELP REU.
- **SET and SHOW**, one word for each setting: `SET SCREEN CO80`, `SET FONT LATIN1`, `SET MOUSE ON`,
  `SHOW TERM` (all of the terminal's settings), `SHOW MEM`, `SHOW KEYS`, `SHOW FONT`. They start MODE, FONT and
  the others. Digital Research's options work too: `SET X.TXT [RO]`, `SHOW B:`. docs/CONFIG.md, HELP SET.
- **COMPILE** makes a program from its source: `COMPILE HELLO.ASM` (ASM or MAC, then LOAD), `COMPILE HELLO.C`
  on the C disk; other languages by a line in CONFIG.INI. It stops at mistakes. HELP COMPILE.
- **A diagnostics disk**, diag.d81, has the test programs; they are no longer on the other disks (the demos
  CKTERM and CKHIRES stay there).
- **TWFILES is gone**: TWDESK does what it did.
- **Function keys**: any key can type a text, in all programs: `[KEYS]` in CONFIG.INI, or
  `MODE KEY F1=DIR^M`. On the disks HELP, F1 (DIR), F3 (XDIR) and F7 (TWDESK) have one.
  docs/CONSOLE.md "Function keys", HELP KEYS.
- A joystick in port 2 as the cursor keys and RETURN: a build option, `JOYSTICK` (`make config`), off until it has
  been tried with a real one.
- **The clock from the internet at each start**: `SET=NET` in `[CLOCK]` in CONFIG.INI, with a WiC64 (docs/CONFIG.md).
- **DUP**, for whole disks, named after RT-11's: copies (with one drive too, through the RAM disk), formats,
  makes a disk start CP/M, checks and compares. 1541, 1571 and 1581. docs/STORAGE.md "DUP", HELP DUP.
- **Print screen**: after C= P, `SHOT PRINT` prints the picture as text and `SHOT PLOT` as it looks, on a
  Commodore MPS-801/803 or an Epson; .SCR files too, low-res ones in greys.
- **TWDESK reads what is rarely needed only when it is used**: copying, moving to the trash, the
  viewer, Preferences and saving the desktop are in `TWDESK.OVL`. TWDESK.COM is 2.7 KB
  shorter, and copying has 1.6 KB more to work with. Both files are needed.
- **Icons with a picture** for our programs in TWDESK: a pencil for GSXDRAW, a clock for TWCLOCK, an owl for
  BBC BASIC and a dozen more. After a program that leaves an empty screen the desktop comes back without a key.
- TWDESK: the folder above (`..`) has an icon of its own, a folder with an arrow up;
  programs with windows (TW*.COM, SETUP) and desk accessories have theirs too.
- **OPEN**, as the Mac's: `OPEN LETTER.TXT` starts the program for that type (`[OPEN]` in
  CONFIG.INI), `OPEN CWORDLE` a program from any user area, `OPEN B:` TWDESK. `[RUN]` in
  CONFIG.INI sets the screen mode and user area for a program (docs/CONFIG.md).
- **User area 6, "Demos"**: TWDEMO, CKTERM and CKHIRES (hi-res modes and test cards), to
  start from TWDESK. The first two were in user area 0.
- **`TWWW`, a web browser** (a first version): today's pages as text in colour,
  with links, forms and search, by keys or mouse, in 80 or 40 columns, through a
  WiC64 and a proxy on another computer. docs/WWW.md, HELP TWWW.
- `TWCLOCK` starts the C128's clock when it stands: started right after
  power-on without a time, it stood still. `TWCLOCK NET` asks the network
  once, not twice.
- **A screen driver for GSX**, Digital Research's graphics extension (DR Graph, DR Draw):
  640 x 200 in 16 colours, on CP/M 2.2 and 3 alike. With a core and
  loader of our own: `GSX PROGRAM` starts a program that draws with GSX. The driver
  draws from bank 0, so it takes only 3 KB from the program; the 8502 draws slanted lines and
  filled boxes (a big one 5 times as fast as the Z80). The mouse is GSX's pointer. docs/GRAPHICS.md.
- **GSXDRAW**, a drawing program with GSX that works as DR Draw did: lines, bars, circles, arcs, polygons, markers and text
  that stay elements to move, copy, scale and colour, by mouse or keys. A double click on a .DRW file in TWDESK opens it. HELP GSXDRAW, docs/GRAPHICS.md.
  GSX.SYS and DDC128.PRL are in user area 0 now, found from everywhere.
- **DR Graph works** with our driver, from a disk of your own; three example graphs for it are on the diagnostics
  disk. docs/GRAPHICS.md "DR Graph".
- A program for a type of file can be in any user area: `DRW=2:GSXDRAW` in CONFIG.INI, for OPEN and TWDESK (docs/CONFIG.md).
- **CKGSX**, a demo of it, in user area 6: boxes, lines, bars and charts; M: draw with the mouse.

### For those who build it

- **MODE, CONFIG and SETUP are in HZ/M** now, checked against the assembler ones on thousands of command lines and files
  (docs/LANGUAGE.md). SETUP keeps up to 17 file types; it lost those after the 14th when it saved.
- `make clean` keeps what make cannot build again: films, trials, disks that were used.
- **CKOPS** on the diagnostics disk times the console's operations (docs/SPEED.md "Operations"); docs/CONSOLE.md compares
  other terminals (VT52, H19, Amstrad, MSX, Televideo, VT100) with ours.
- **A program can borrow 10 KB of bank 0** from the disk cache until the next warm boot:
  docs/DESIGN.md "Borrowing from the disk cache". `CKLEND` on the diagnostics disk checks it.
- **HZ/M, a small language for our programs**, suggested by Zocky: the compiler
  (`tools/hzm.py`) chooses registers, and checks what assembler routines promise to
  keep. TWWW is written in it. docs/LANGUAGE.md.
- `CKHIRES` (user area 6) shows the VDC's hi-res modes with test pictures. **docs/VDCMODES.md** lists
  the modes with numbers, memory and registers, for other projects too.
- Links to the manuals we use: docs/REFERENCES.md.

## v0.8 (2026-12-28): writing to Commodore disks, the Internet, pictures of the screen

### Console

- **One clipboard for everything**: text marked with the mouse can be pasted into the
  desk accessories, and what they copy at the prompt. C= C copies, C= V pastes, C= X
  cuts (with MODE MOUSE ON). C= with another key types nothing now.
- **Pictures of the screen**: C= P takes one in any program, `SHOT` saves it as a .SCR
  file, `SHOT name` shows it, and TWDESK opens it. Text with its colours and glyphs, or
  low-res; also sprites. docs/SCREENS.md, HELP SHOT. (64K video chip.)
- **A real bell**: ^G sounds like a small bell, not a buzzer. More sounds for programs
  and MODE BELL are built in: ASK, OOPS, READY, DING, GONG (`SOUND`
  lists them, `SOUND PLAY GONG`, ESC S n).
- **Fixed: a sound got stuck while a drive worked**, as when TWDESK opened a desk
  accessory. A short sound is finished first now.
- **Fixed: the first key typed as a program ended was lost** (CP/M 2.2 and ZSDOS):
  the BDOS had read it already, and a warm boot threw it away.
- **Fixed: copied text got damaged** by a disk access before it was pasted (since v0.5:
  its place in memory had become the disk cache's), and a long copy could disturb the
  disk cache. Up to 1788 characters now, 508 on CP/M 3.
- **Fixed: a flash of garbage** as a low-res picture came or went (since v0.6): the
  screen is black for that moment now.
- **CKTERM's low-res page** goes straight from the picture to its animation; before, a line
  of text came in between and looked like a fault.
- **Drive lights** are off when the system starts and come on with `LIGHTS=ON` in
  CONFIG.INI, as on our disks; an older CONFIG.INI needs that line (SETUP: "Drive
  lights"). M:'s light says `REU`.
- **A light for the keyboard**: `LIGHTS=KEY` (or `MODE LIGHTS KEY`) also shows `Ready.`
  while a program waits for a key.

### Disks

- **`K:` can be written to** (CP/M 3 and ZPM3): PIP, VI, ERASE, RENAME, SET, TWDESK
  and all other programs make, change and delete files on a 1541, 1571 or 1581
  disk. New files are PRG, with `[T]` SEQ text in PETSCII; `CBM MOUNT [R]` is read
  only as before. docs/CBMDISK.md, HELP MOUNT.

### Programs

- **TWDESK**: the window in front has a white frame, desk accessories too; the window
  behind an open accessory is grey. Dragged files tick when they are over something
  that takes them.
- **TWCLOCK**: a clock for the shop window: a lake and a house through the four seasons,
  day and night, with the real moon, a calendar, snow, and a cat; digits, or a face
  with hands (A). HELP TWCLOCK.
- **The time from the Internet** with a WiC64: `NET TIME SET` sets the clock (CP/M 3: the
  date too), `TWCLOCK NET` shows it. `+1` or `-3:30` corrects the time zone.
- **NET.COM, the Internet with a WiC64** on the user port: `NET GET address` fetches a
  file from the web, `NET TYPE` shows it, `NET TERM host port` is a terminal for
  telnet and BBSs with ANSI colours. In VICE it uses the computer's own network
  (`-userportdevice 23`). docs/NETWORK.md, HELP NET.
- **NET BBS**: boards to choose from a list, BBS.LST, which you can change. The terminal
  shows them better: frames and shades without loading a font, coloured backgrounds,
  cursor keys, and answers to a board's questions about the terminal.
- **TWDESK finds desk accessories on more disks**: on A:, else on the drive it was
  started from, else on M:. Opening an .ACC file from its folder runs it, too.
- **Five more desk accessories**: Calendar with a line for each day, Control (pointer,
  sound, keys, lights, time), Keycaps, Puzzle, Sounds. The Desk menu holds 12.
- **Copy and paste in desk accessories**: ^K copies, ^V pastes, ^Y cuts, in Notepad with
  a mark (^B, or drag), in Calc, Calendar, Charmap and Keycaps too.
- **TWDESK without a mouse**: W moves a window with the cursor keys, Z sizes it, Y
  carries the chosen files to a drive, a folder, the trash, a program or the desktop, U
  goes to the icons on the desktop.
- **ESC, RUN/STOP and ^C close desk accessories**, menus and questions; ^W moves an
  accessory. (RUN/STOP, which is the Esc key in VICE, did nothing there.) Accessories have
  a white frame, and their close box is in the corner.
- **The notepad saves faster**: about 3 s for the first note on a 1581, not 10.
- **REU INSTALL copies the settings** (CONFIG.INI, user 14) before the big files: on a 512K
  M: there was no room left for them.
- **TWDESK's trash on `K:`**: a file in it becomes type `DEL` and keeps its blocks
  until the trash is emptied.

### Build

- The VDC console test (`make run-vdctest`) works again: it stopped at the first scroll.
- **BBC BASIC, the C disks and SamaruX are build options** (`make config`). SamaruX is
  off, so it is no longer on the CP/M 2.2 and ZSDOS disks: more room for your files.

## v0.7 (2026-12-27): Commodore disks as a drive, a printer, a serial port

### System

- **CONFIG.INI**: `SHELL=TWDESK` starts TWDESK, or any other command, at each cold
  boot (SETUP: "Start with"). `PATH=M:,A:` is CP/M 3's command search path, without
  PROFILE.SUB and SETDEF.

### Disks

- **Commodore disks as a drive** (CP/M 3 and ZPM3): `CBM MOUNT [D9]` makes the
  1541, 1571 or 1581 disk in drive 9 `K:`, to read. DIR, TYPE, PIP, VI, TWFILES
  and all other programs see its files, and programs run from it; `[T]` turns
  PETSCII text into ASCII. `CBM UNMOUNT` ends it. docs/CBMDISK.md, HELP MOUNT.

### Devices

- **Printer**: LST: is a printer on the serial bus, device 4 or another: a Commodore
  one (ASCII becomes PETSCII) or one that takes ASCII. `MODE PRT`, `PRT=` in
  CONFIG.INI; a build option. docs/DEVICES.md, HELP PRINTER.
- **Serial port**: RS-232 on the user port, 300 to 9600 baud: RDR: and PUN:, AUX: on
  CP/M 3. `MODE BAUD`, `PARITY`, `CTS`, also in CONFIG.INI; a build option.

### Programs

- **CBM's prompt** shows the drive, `#8>`; a number typed there goes to
  another one, and `CBM 9` starts at drive 9.
- **BASIC's MANDEL and PAINT** draw in low-res, 160 x 100 in 16 colours, when the
  C128 has 64K for its 80-column screen. The mouse call (CONMODE 10) gives the
  low-res pixel too.
- **TWDESK's Desk menu** lists the .ACC files on the disk (user 4 or 0): copy one
  there and it is in the menu.
- **TWDESK**: `K:` has a disk icon of its own, with Commodore's mark on the label.
- **Fixed**: `USER 5`, `BASIC MANDEL` said "BASIC?" on CP/M 3.

## v0.6 (2026-12-27): a C compiler, low-res graphics, CP/M as one program

### System

- **CP/M as one program**: `cpm22.prg` has the whole system in it, `LOAD` and
  `RUN` it from anything; `cpm3.prg` is CP/M 3. With the files in the REU (`REU INSTALL`) it needs
  no diskette: the RAM disk is A: then, and drive 8 is M:.
- **Fixed: CP/M could hang at a later command after boot**, now and then.
  CONFIG, which runs at cold boot, switched the screen mode on the CCP's
  small stack; a timer tick at the wrong moment then wrote over the CCP's
  code. It has a stack of its own now. v0.4 and v0.5 have this bug too.
- **Room for new drivers**: the resident BIOS had 560 bytes free after this
  (19 before; about 300 now, with low-res graphics),
  the 8502's part about 390 more, CP/M 3's banked BIOS about 1.8 KB. The
  keyboard's scan and its tables are in bank 0, the CBM file commands at
  0400, and only half of the built-in font is kept (docs/DESIGN.md "Room").

### Console

- **Low-res graphics**: 160 x 100 pixels in 16 colours on the 80-column
  screen, drawn by printing (`ESC V 1`, then `0` to `?` are pixels; `ESC V 0`
  brings the text back untouched), and faster by CONMODE 12-14: boxes,
  blocks, sprites, reading a pixel. For a VDC with 64K. CKTERM has a picture
  with moving sprites; docs/CONSOLE.md "Low-res", HELP LOWRES.
- **Fixed: garbage on the screen for a moment at `MODE CO80`**, most of it in the
  drive lights' row. The screen is cleared before the mode changes now.

### Disks

- **Each language has its own user area**: 1 the assemblers, 5 BBC BASIC.
  The command `BASIC` is in user 0, so it works everywhere.

### CP/M 3

- **CP/M 3 without a disk** says "No CCP.COM on A: - press a key" and goes on
  when there is one; it crashed before.

### Programs

- **A C compiler**: BDS C 1.60 (public domain) on a disk of its own,
  `bdsc.d81`, which starts CP/M too (`bdsc-cpm3.d81`: CP/M 3), with examples:
  a guessing game, a snake, Life, a Mandelbrot set. **C.COM** makes it work like Turbo
  Pascal: a menu, vi as the editor (ZZ goes back to the menu), R compiles and
  runs, a mistake opens the editor at its line. docs/CLANG.md.
- **CKTERM** has a menu of its tests, and goes on to the next one or back; `L`
  (or `CKTERM L`) shows them all over and over, unattended. ESC leaves a test,
  Q or ^C the program.
- **Desk accessories** in TWDESK's Desk menu: a calculator, decimal and hex; a
  character map of the fonts on the screen, with the chosen one enlarged; a
  notepad of eight pages that remembers what is on them.
- **Fixed: `PIP X=X[G1]` on ZSDOS** (a copy from another user area) ended in
  "CANNOT CLOSE DESTINATION FILE".
- **`CLS`** clears the screen; it also ends low-res and leftover attributes.
- **Samples for BBC BASIC**: colours, a menu, the Mandelbrot set, music on
  the SID, snake, painting with the mouse, a sieve in BASIC and Z80 code, a
  phone list (src/basic, as text; tools/mkbbc.py makes the .BBC files).
  TWDESK and TWFILES open .BBC files with BASIC and come back after
  (`BBC=BASIC` in CONFIG.INI: add it to a CONFIG.INI of your own).

### Build

- **`make config`: drive lights, low-res graphics, the mouse and smooth
  scrolling** can be left out of the system, which gives the BIOS more room.
  They are in by default. MODE says what a system was built without.

## v0.5 (2026-12-27): faster 1581 reads, drive lights, smooth scrolling

### System

- The sign-on ends with a build number: the number of the commit.
- BIOS8502 is a file on the system disk now, no longer in the boot
  sectors and in `CPM` as well. A disk needs `CPM`, `BIOS8502` and
  `CPM22.SYS` to start CP/M from BASIC.

### Console

- **Drive lights**: ` Drive 8 ` on a row below the screen while a drive
  works, green reading, red writing (monochrome: ` Read 8 `, ` Write 8 `),
  off about half a second after; for M: too. On all the systems; `MODE
  LIGHTS OFF`, `LIGHTS=OFF` in CONFIG.INI or SETUP turn them off
  (docs/CONSOLE.md "Drive lights").
- **Smooth scrolling**, as a VT220's: `MODE SMOOTH ON` (or 1, 2, 4 pixel
  rows a frame; `OFF`), `SMOOTH=ON` in CONFIG.INI, a line in SETUP. Off by
  default; on all the systems, in monochrome and colour. Seen in VICE, not
  on a real C128 (docs/CONSOLE.md "Smooth scrolling").

### Disks

- **`REU SIZE n` keeps M:'s files** when it can (the same format, no file
  past the new end) and says so before it asks; `REU SIZE n ERASE` empties
  M:. Before, it always erased. The size of a new M: is a build option
  (`make config`: 512K, 1, 2 or 4 MB).
- The language sets (`.FN1`) and sounds (`.SFX`) moved to their own user
  area, 4. FONT, SOUND, CONFIG.INI's `FONT=` and SETUP find them there
  from any user area.
- **1581 disks read about a third faster** (in VICE: 200K in 28.8 s, was
  42.2; CP/M 3 31.8 s, was 45.2): our own code in the drive sends a
  sector in one go and reads the next track ahead. JiffyDOS drives too.
  If a sector's checksum is wrong, the drive's own burst reads it
  (docs/SPEED.md "Our own code in the 1581").
- **CONFIG.INI and DESKTOP.INI moved to user area 14.** One in user 0 still
  works if there is none in 14.

### Programs

- **`REBOOT`** starts the C128 again, as its reset button: it boots the disk
  in drive 8. `REU SIZE` offers it.
- **CKTERM** shows smooth scrolling too: the same lines at each speed.
- BBC BASIC (Z80) 5.00 by R. T. Russell (zlib licence): `BASIC` in user
  area 1, on the CP/M 3 disk in user 0. His BBCBASIC.COM is unchanged; our
  BASIC.COM starts it with this system's clear screen, cursor, clock
  (`TIME`, `INKEY`) and cursor keys.
- CPMTRIS by Russell Marks (GPL): falling blocks, in user area 3, changed
  for our screen and the cursor keys.
- TWDESK 0.2:
  - User areas can have names: `[USERS]` in DESKTOP.INI (`1=Programming`),
    or Info on a folder.
  - Several files at once: the right button, a frame drawn around them, `+`
    and `*`; then copy, delete or put them back together.
  - Info changes a file's name and its read-only and system attributes.
  - Files and programs on the desktop: drag them there (8 at most).
  - A file dropped on a program opens with it.
- **The trash is user area 13 now** (was 15, where the ZPM3 disk has its
  programs: "Empty trash" would have deleted them). Files deleted with v0.4's
  TWDESK are in the folder of user 15.

### Build

- **`make config`**: a menu of the build's options (screen at boot, a light
  for M:, how the 1581 is read, VICE's path); docs/TOOLCHAIN.md. `make`
  alone now lists what can be made; `make all` builds what it did.

## v0.4 (2026-12-26): CP/M 3, a desktop, mouse copy and paste, vi

CP/M 3 on our own BIOS, TWDESK (a desktop prototype), copy and paste with
the mouse, VI, settings in CONFIG.INI, a larger RAM disk that shares the
REU, faster disks.

### Disks
- M: honours the REU's EBR: it is the CPM partition, wherever that is.
  An EBR without one gets an entry for the free space at the start (up
  to 512K), so a CP/M 3 RAM disk there is kept and entered. Before, a
  partition in the first 512K meant no M:.
- M: can be up to 4 MB. Over 512K the format is ours (CP/M 3 can't read
  it); to 512K it stays CP/M 3's. New partitions are still 512K.
- REU.COM: shows the REU, its partitions and M:; REU SIZE n sets M:'s
  size (erases it); REU BOOT ON|OFF: cold boot starts on M: or A:;
  REU INSTALL copies all of A: (every user area) to M: and turns that
  on. User areas 0 and 1 go first; what does not fit of the others is
  named and left out (all of the system disk needs about 600K).
- The disk cache holds 160 single sectors instead of 4 tracks, and
  writes go into it: a 2K file reads in 0.87 s (was 1.91) on a 1581, a
  verified copy takes 14% less, 1571 reads 14-22% less for 30K and
  more; a 200K read from a 1581 takes 4% more (docs/SPEED.md).

### Console
- Copy and paste with the mouse, in any program: drag with the left
  button to copy, or double-click a word; the right button types it. On with MODE MOUSE ON
  (colour mode); COPY=OFF leaves it out. CP/M 2.2 and 3.
- CKTERM also shows the four fonts, as FONT CHARS does.

### CP/M 3
- `make cpm3`: a banked CP/M 3 with our own BIOS (docs/CPM3BIOS.md).
  It boots to A> from a 1581 in VICE and runs DRI's utilities; 60 KB TPA,
  743 characters a second (Commodore's CP/M 3: 263). images/cpm3.d81.
- Its drives: 1581 and 1571, M: on the REU (REU INSTALL and starting on M:
  too); disks can be changed at the prompt without ^C. The clock (DATE).
- Our programs run on both systems and are on the CP/M 3 disk: MODE FONT
  REU SOUND XDIR CBM VI TWFILES TWDESK TWDEMO SETUP CONFIG HELP DUMP;
  CONFIG.INI is used at cold boot as on 2.2.
- `make zpm3` builds a disk with ZPM3, ZCCP and Z-System programs, for local
  use only (their terms).
- It reads a 200K file from a 1581 in 45.2 s (CP/M 2.2: 42.2, Commodore's
  CP/M 3: 58.0).
- The boot message, the sign-on and the note on the 40-column screen name
  the system on the disk: CP/M 2.2, ZSDOS, CP/M 3 or ZPM3.
- docs/SPEED.md compares five systems, screen and disk: CP/M 2.2, ZSDOS,
  our CP/M 3, ZPM3 and Commodore's CP/M 3.
- Keys typed while a program runs are kept, as on CP/M 2.2 (DRI's BDOS
  and ZPM3's keep only the last one; tools/bdos3patch.py).

### Build
- A build step that fails no longer leaves its damaged file for the next
  make to use (once: a system disk that hung at "BOOTING").

### Programs
- TWDESK.COM, a prototype: a desktop in GEM's manner with drives, user
  areas and a trash can as icons, up to 4 windows of files (icons or
  text), copying (with a progress bar) and deleting by dragging, menus,
  running programs; a trash can (user area 15) that can be emptied,
  preferences, and "Save desktop" (in DESKTOP.INI, a text file). HELP TWDESK.
- TWDESK and TWFILES start programs from every user area and come back to
  it, on CP/M 3 and ZPM3 too.
- TWFILES and SETUP say at once what they are doing: "Starting ...",
  "Opening ...", "Reading ..." in a box with the hourglass, "Saving...".
  Before, nothing changed on the screen for over 5 s when a program was
  started from a 1581.
- CONFIG.INI, a Windows-style .ini file: settings for each cold boot
  (screen, colours, cursor, keys, sounds, mouse, font, first drive), and the
  programs TWFILES opens files with, by type (docs/CONFIG.md).
  CONFIG.COM applies it, at boot or by hand; SETUP.COM edits it, with windows and
  the mouse. In TWFILES, RETURN on a .TXT now starts VI; V views it.
- VI.COM, a small vi: motions, d c y with counts, p, u, ., J, r, ~,
  / ?, : commands; RUN/STOP is ESC, the cursor keys work (HELP VI). Its
  tests run on the host (tests/z80run.c) against what vim does.
- Free programs: TE, KCALC and CAL in user 2, CWORDLE in user 3, with
  their source in images/free-src.zip.
- TWFILES shows no mouse pointer until the mouse moves.
- TWFILES reads a directory in one pass: 0.4 s instead of 4.9 for the
  system disk's 27 files. Opening a .COM runs it, then TWFILES comes
  back to the same file (through $$$.SUB on A:); V views any file; DEL
  goes a page back in the viewer, as in less.
- FONT CHARS shows all characters as tables; MODE CHARS is gone.
- FONT CYRILLIC: ISO 8859-5 in codes 80-FF (from kbd's console fonts).
- FONT GREEK: ISO 8859-7. FONT APL: APL's symbols, mapped as IBM's code
  page 907, our own drawings (docs/APL.md).
- TWDEMO: choosing a menu item with the mouse works again (the item
  test read the pointer's column after MGEO had overwritten HL). A
  menu opened from the keyboard lights the item that was lit when it
  last closed.
- The mouse: in 80 columns a vertical move counts half, in 40
  columns a horizontal one (the cells are twice as tall or as wide);
  the odd half step is kept (bank 0 part).
- TWDEMO: the windows you drag around have the Atari ST frames too
  (close box in the top left corner, a title bar to move them). The
  focused window's bar is white and inverted, with a 1/8 halftone, its
  title black on white; the close and full boxes are not inverted.
  The other windows' bars are white lines on black, no halftone.
  Scroll bars run to the corner when there is no size box.
- TWDEMO: a soundboard (window 5, key 5 or the Sound menu): a button
  for each sound, in light grey; a click plays it.
- TWIN's click is a short pulse with a falling pitch: the old one (2
  frames of soft noise) played but was too quiet to hear, on a drop
  as well as on a raise (measured in a VICE recording).
- TWDEMO: closing or moving a window draws only the area it left (the
  desktop there and the windows over it), not the whole screen. Its
  version (0.3) on the menu bar and in About.
- TWIN: drawing off the screen (TWOFF, TWBLIT: VDC 1000-1FFF, then a
  block copy back), so each cell on the screen changes once. TWDEMO
  uses it: a raised window no longer blanks before its text comes, the
  old front window gets only its frame again, closing and moving show
  no blank area. Moving the selection in a menu changes only the
  attributes of the two items.
- FILES is now TWFILES (TWFILES.COM, src/test/cpm/twfiles.z80; HELP
  TWFILES), as a TWIN program.
- TWDEMO: F (or Window, Frame kinds) shows example windows whose frames
  are drawn from their flags (title, close, full, move, info line,
  size, scroll bars), with the Atari ST's decorations: close and full
  in the top corners, boxed scroll arrows (A3-A6), a shaded track, a solid
  thumb, the size box in the corner; a window not in front shows only
  its frame, title and info line, as GEM. Thin frames at the cells'
  edges (TWIN frame style 3), the title bar a bar with a 1/4 halftone
  on the front window, to the corners without close or full; full a
  diamond, size a diagonal (font 3 95-A2 new).
- TWIN: loading glyphs (TWAPPG, TWINIT) holds the draw lock: the timer
  tick moved the VDC's address mid-glyph and left a glyph half old.
- TWFILES: the user area buttons are two cells wide; while a
  directory is read, a box in the middle says "Reading A0:..." and the
  pointer is an hourglass (then the old shape again).
- The mouse pointer: SHAPE=HOURGLASS (MODE MOUSE, CONMODE 10 E = 25h);
  CONMODE 10 E = 2Fh reads the shape (bank 0 part).
- TWFILES (then FILES): the screen at once, then "Reading A0:..." while it reads a
  directory. The window's top line has buttons: the drives (80
  columns) and the user areas 0-15, the current ones lit.

## v0.3 (2026-12-20): TWIN keys and sounds, faster console

TWIN programs work fully from the keyboard and make sounds; less
flicker; monochrome console output 20% faster; speed charts in
docs/SPEED.md.

### Console
- The mouse pointer comes back at once after TWIN draws (the end of the
  draw lock), not only at the next move: in TWDEMO it was hidden by
  every clock and mouse-window redraw. After a key press it still stays
  hidden until the mouse moves.
- Faster console output in monochrome mode: plain characters take a
  short path through CONOUT (20% faster, BDOS output 9%; docs/SPEED.md).
  The font calls (CONMODE 3/4, FONT.COM) moved to the BIOS's bank 0
  part to make room.

### Documents
- docs/SPEED.md "At a glance": charts and a table of ours against
  Commodore's CP/M 3 (console output, the timer interrupt, 1581 reads).

### Programs
- MODE, FONT, SOUND, XDIR, CBM, TWIN (TWDEMO, FILES), CKTERM and
  CKMOUSE find the BIOS's CONMODE through one shared routine
  (c128.inc), which also knows where a CP/M 3 build will put it. On
  another BIOS (Commodore's CP/M 3) they say so and stop.
- TWDEMO: SPACE opens the first menu and picks a menu item, TAB goes to
  the next menu, alert buttons are lit with TAB or left/right and
  pressed with RETURN or SPACE. Moving between menu items redraws only
  the two that change (the pointer flickered). More sounds: dropping a
  window, each key move (a bump at the edge), closing a menu, keys
  that do nothing.
- TWDEMO: raising a window (a click, 1-4, TAB, opening one) draws only
  that window and the one that was in front, not the whole screen:
  less flicker. Closing and moving still draw everything.
- TWDEMO, FILES: a lit menu item, menu title or button is the inverse
  of the menu (white on black), for contrast.
- FILES: , and . page up and down, < and > the first and last file,
  / and a letter the next file starting with it. Sounds (TWIN's set,
  now in twin.z80 for every TWIN program: TWSON / TWSOFF): a tick for
  each move, a swoosh for a new directory, open and close for the
  viewer and the details box, a bump when a key does nothing.

## v0.2 (2026-12-20): TWIN, SamaruX, language sets

Text-mode windows (TWIN) with a mouse, a file browser, SamaruX, glyphs
and language sets for the console, faster colour mode and warm boots.

### System
- The BIOS has a bank 0 part (src/bios/bank0.z80, at F600 in bank 0,
  called through B0CALL in the common area): MODE VIC and the font
  restore moved there, freeing 163 bytes of resident BIOS (was 1).
  The cold-boot part starts at C300 (was C800). The 1581 login's CBM
  directory scan moved there too.

### Console
- TWIN, text-mode windows, a first part (docs/TWIN.md): the BIOS's
  draw lock (CONMODE 10, E = 2 / 3, version 9), the library twin.z80
  (drawing, saved areas, events) and TWDEMO.COM: a menu bar, windows,
  pull-down menus, alert boxes and sounds, with the mouse or the keys.
- FILES.COM, a file browser with TWIN: drives, user areas, system
  files on or off, sorted columns (4 or 2) with sizes, colours by type,
  free space, a file's details, a viewer (text or hex); mouse or keys.
- The ZSDOS disk boots with "BOOTING ZSDOS 1.1...".
- SamaruX 3.01 (Miguel Garcia, GPL v2), a Unix-like shell, in user 2:
  SX.COM and its commands (.X), the manual, our PROFILE.SX (TERM adm,
  names for the user areas); its source beside the image
  (images/samarux-3.01.zip). SX2.COM (all built in) is left out: in a
  52K TPA its fortune and man break the console.
- HELP USERS: what is in each user area; HELP SX.
- TWIN's own glyphs in font 3 (the second set's 80-FF, colour mode):
  a big bullet, a note and solid triangles at A7-AC, close/full/size
  boxes after the Atari ST's at AD-AF, IBM code page
  437's shades, frames and blocks at B0-DF. TWIN frames in three styles
  (line glyphs, CP437 single, double); TWDEMO and FILES use them.
  Font 2's 60-7F and font 3's E0-FE are for applications' own glyphs
  (TWIN's TWAPPG loads them).
- Language sets for codes 80-FF (font 1, colour mode): FONT LATIN1,
  LATIN2, LATIN9, CP437, ARABIC (ISO 8859-1, -2, -15, the IBM PC's
  code page 437, ISO 8859-6 in isolated forms). Made by tools/mkfn1.py
  from font8x8 (public domain) and Linux's kbd console fonts (GPL; the
  sources in images/fonts-src.zip).
- MODE CHARS shows all characters: the four fonts as tables.
- The mouse pointer: two bytes a move (its glyph made once, no longer
  merged with the character under it, which the user found
  unreadable); BLOCK reverses the cell's own character; light red.
- TWDEMO: calmer colours (grey windows on dark grey), and the arrow or
  block pointer from its Desktop menu.
- Monochrome mode ignores the character-colour code (ESC ESC ESC
  20h+n): it used to colour the whole screen. MODE COLOR still does.
- MouseText is in the second character set (attribute bit 7) in colour
  mode, so codes 80-FF of the font are free for your own glyphs. Print
  it with ESC M 1 (bytes 80-9F no longer show MouseText).
- Colour mode is faster: 1000 characters a second through the BDOS
  (was 858). Attributes are written in runs, by the VDC's block fill.
- A 1351 mouse in port 1: MODE MOUSE ON / OFF / COLOR=c / SHAPE=s,
  colour mode only. The pointer moves by character cells, in its own
  colour, as an arrow, block, line, box or cross drawn over
  the character under it; typing hides it, moving the mouse shows it.
  Programs read it through CONMODE 10 (version 8); CKMOUSE.COM tries
  it. HELP MOUSE.

### Disks
- Faster return to the CCP: a warm boot's login keeps the track cache
  when the disk is the same (BIOS8502 re-reads one sector and compares
  it with the cached copy) and skips the burst INQUIRE and the CBM
  directory check then. A login: 3.4 s before, 0.66 s now (CKWBOOT.COM).
- FD81PHYS (config.mk, off by default): 1581 track reads in physical
  mode (CP/M 3's), one burst command for both sides of a track. Only
  about 5% faster: the 1581 ROM's per-byte handshake is the limit.

## v0.1 (2026-12-19): the first release

### System
- The system disk is sorted into user areas: 0 everyday programs and
  HELP, 1 programming (ASM, LOAD, DDT, MAC, RMAC, LINK, XREF, ZSID,
  Z80.LIB, SAMPLE.ASM). The CK* test programs stay in user 0, hidden
  from DIR (SYS attribute).
- The CCP runs a command from user 0 when the current user area has
  none, and reads $$$.SUB in user 0, so USER works inside a submit
  file (ZCPR in the Z80 build did both already). HELP and SOUND find
  their files in user 0 too.

### Utilities
- DRI's development tools on the system disk: MAC (with Z80.LIB),
  RMAC, LINK, XREF and ZSID (cpm.z80.de's mac-b.zip and zsid14.zip,
  RomWBW's RMAC, LINK and XREF, all pinned in tools/fetch-refs.sh);
  HELP MAC, RMAC, LINK, XREF, ZSID.
- HELP topics for every program on the disk (HELP itself, the CK*
  tests, CBM), for the ZSDOS disk's tools (COPY, ZXD, ZSCONFIG,
  FILEATTR, RELOG) and ZCPR's commands (GO, GET, JUMP, LIST, DFU). The
  topic list is denser: 8 a line.
- CBM.COM: files between CP/M and Commodore DOS disks (any drive the
  KERNAL reaches, or the CBM side of our 1581 disks): DIR, GET, PUT,
  CMD and c1541's DELETE, RENAME, VALIDATE, FORMAT, READ, WRITE, LIST;
  [T] text conversion, [P] PRG, [O] replace, [Dn] drive; a * prompt
  when run alone. A PUT that fails or is stopped leaves no splat file.
- BIOS8502 commands 6-9 (open, read, write, close a CBM file). The
  CPM program copies BIOS8502 last page first, as the two now overlap.

### Console
- Sounds: sonido64's KLING effect rows (12 bytes: voice, waveform,
  pitch, slide, length, envelope, pulse width, loop, next) in 48 slots,
  played by a port of sonido64's player from the timer interrupt.
  ^G plays the bell's slot, each key the key click's (new: CP/M 3's
  click), ESC S n any slot.
- SOUND.COM: lists the slots, loads sonido64 `.SN64` tables (type SFX),
  plays a slot. ALARMS.SFX and GAME.SFX are on the system disk.
- MODE SOUND VOL=n, MODE BELL n / MODE CLICK n (OFF: none) and PITCH=,
  WAVE=, LENGTH=, ATTACK=, DECAY=, SUSTAIN=, RELEASE= for that slot.
- ESC G 8: the ADM-31's line-drawing characters.
- MouseText (the Apple IIe's 32 symbols) at codes 80-9F in colour mode,
  or at 40-5F after ESC M 1.
- Colour mode: reverse video is the attribute bit, so codes 80-FF are
  glyphs of their own. MODE MONO / CO80 put the right set at 80-FF.
- Faster: 1236 characters a second through the BDOS in monochrome
  (was 1051), 858 in colour (was 708); the timer interrupt takes 2.1%
  of the CPU (was 11-12%), the sound player included: it skips its
  voices while none plays. CAPS
  LOCK is read every 8th tick, the keyboard is not scanned while no
  key is down, the cursor moves at the next tick.
- MODE CURSOR NOBLINK (another name for STEADY).
- CKTERM: a second screen with line drawing, MouseText and sounds.
- CONMODE version 7 (functions 7-9: bank 0 copies, play a sound).

### Disks
- The Z80 build fits again (its cold-boot part was 5 bytes too long).
- No hard-disk partitions (C:, D:) for now (`NHDPART` 0): there is no
  driver yet, and the BIOS needed the room.

## 2026-12-19

- The Z80 build (ZSDOS 1.1 + ZCPR 1.0, `make zsys`, images/zsdos.d81)
  and its tools; docs/ZSDOS.md.
- XDIR.COM, DUMP.COM, cpmimg (the host tool), MODE VIC, CP/M 3's 1581
  disks in A:/B:, loadable fonts (FONT.COM), ESC ?, the ^G bell, a note
  on the VIC screen at boot.
- The 1571, burst disk I/O, a track cache, warm boot from a copy of
  CCP+BDOS in bank 0, MODE.COM; the REU RAM disk M: in CP/M 3's layout.
- Starting CP/M from BASIC (RUN"CPM"), DRI's utilities, HELP, CKSPEED.
- The 1581 driver: boots to A>, reads and writes A:/B:.
- The 8502 loader, BIOS8502 calls, the interrupt-driven keyboard.

## 2026-12-18

- The VDC console driver (ADM-3A/ADM-31/Kaypro codes), monochrome and
  colour builds.
- The toolchain, the first BIOS, a boot smoke test; MIT licence.
