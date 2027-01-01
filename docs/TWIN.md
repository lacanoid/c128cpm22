# TWIN: Textmode WINdows (design, 2026-12-19)

The user's idea: a text-mode window system for user-friendly "GUI"
programs, "sort of like GEM+VDI, but for text mode", inspired in part by
Twin (Linux, M. Ghilardi). GEM's split: **VDI** (drawing) and **AES**
(windows, menus, dialogs, events). Atari TOS is a reference too (GEMDOS
is CP/M-like; its BIOS/XBIOS and GEM's APIs are worth studying).

## Where it lives (the user)

"VDI and AES can stay out of main bios ... rather in the TPA with the
program, or perhaps some kind of loadable extension, or perhaps in bank
0, but kind of separate from standard bios. Only mouse driver in bios."

So:

- **The BIOS keeps only the mouse driver** (docs/CONSOLE.md "Mouse") and
  a small **draw lock** so code outside the BIOS can use the VDC safely:
  - begin: write out the attributes CONOUT owes (ATRFL), hide the
    pointer, set VDCBSY (the tick then leaves the VDC alone);
  - end: forget the VDC's update address (VDUA), clear VDCBSY; the
    pointer comes back at the next mouse move.
  - Proposed as CONMODE 10 sub-functions (E = 2 begin, 3 end), a few
    bytes of resident code.
- **VDI and AES are a library in the TPA, linked with the program**
  first: a Z80 source (`twin.z80`) that programs include (asl), later
  maybe a .REL for RMAC/LINK. Direct VDC access from the program, inside
  the draw lock; keys through the BIOS (CONST/CONIN), the mouse through
  CONMODE 10 (read), time from CIA1's time-of-day clock or a tick count.
- **Later, a loadable extension**, keeping the same calls: the library
  loaded once, either just below the BDOS as an RSX (as XSUB does: move
  0006's vector down, BDOS calls pass through) or into bank 0 (free
  1C00-25FF, or part of the track cache) behind a common-area entry.
  Bank 0 code can't see the TPA, so strings would be copied through the
  common area; the TPA library avoids that.

## VDI: drawing (in the library)

All in character cells; colours as the console's attributes (RGBI,
reverse, underline, blink; bit 7 = the second set, MouseText).
TWINIT puts TWIN's own glyphs in font 3 (the second set's 80-FF):
a big bullet, a note and solid triangles at A7-AC (G_BULL, G_NOTE,
G_UP, G_DOWN, G_LEFT, G_RIGHT; G_RIGHT/G_DOWN for disclosure),
close/full/size boxes at AD-AF (G_CLOSE, G_FULL, G_SIZE), CP437's
shades, frames and blocks at B0-DF (G_SH1-3, G_TL1 ... G_BR2, G_BLK).
VBOX and VFRAME draw in the style TWFRM: 0 the BIOS's line glyphs, 1
CP437 single, 2 double, 3 the Atari ST's thin lines at the cells' edges
(95-9C), which all windows have (twaes.inc, twwin.hz).
A program's own glyphs go in font 2's 60-7F and font 3's E0-FE, the
applications' codes (TWAPPG: C glyphs from HL to code E of the second
set); the other free codes are kept for the system.

- fill a rectangle with a character and an attribute (VDC block write);
- frame a rectangle (the line-drawing glyphs, font 01-0B);
- text at column, row with an attribute, clipped to a rectangle;
- copy a rectangle (VDC block copy; moving, scrolling a window);
- save / restore a rectangle's characters and attributes in spare VDC
  RAM: on a 16K VDC 1050-17FF and 1850-1FFF (about 3.9K: a few
  windows), much more on a 64K VDC (needs detection).

## AES: events and windows (in the library)

- **evnt_multi**-like call: wait for any of a key, a mouse button,
  mouse movement, a timer; return what happened plus the mouse column,
  row and buttons.
- windows: a list with titles and frames, top window, move by dragging
  the title, close box;
- a menu bar with pull-down menus;
- alert/dialog boxes with buttons.

### Window kinds (design, 2026-12-20; the user: "windows need a bunch
of flags: close, max, resize, vscroll, hscroll...")

When the window manager moves from TWDEMO into the AES, each window
gets a 16-bit kind, as GEM's wind_create, and the AES draws (and hits)
the parts in the frame itself, so the insides lose no cells:

| Bit | Part | Where (text cells) | Glyph |
| --- | --- | --- | --- |
| 0 | title | top row, centred | text |
| 1 | close | the top left corner | AD (font 3) |
| 2 | full (maximise / back) | the top right corner | AE |
| 3 | move | the title row (drag): a bar, a 1/4 halftone in it when in front | 9D-9F, A0-A2 |
| 4 | info line | the first inside row | text |
| 5 | size | bottom-right corner (drag) | AF |
| 6 | vertical scroll | the right frame column below the info line: up, track, thumb, down | A3 / A4, B1, DB |
| 7 | horizontal scroll | the bottom row from the left corner: left, track, thumb, right | A5 / A6, B1, DB |
| 8 | modal (alerts, dialogs: nothing else takes clicks) | | |
| 9 | no frame (a plain area, e.g. a viewport) | | |

The program gives the thumbs as position and size (0-255 of the
whole, like GEM's 0-1000) and gets messages for each part (closed,
full, moved, sized, arrowed a line / a page, thumb dragged), as GEM's
WM_ messages through the event wait. A frame redraw after a change
(the front one double, the others single, a thumb moved) draws only
the frame cells, never the insides.

The look is the Atari ST's (the user: "the entire Atari ST window
decorations"; TWDEMO's F shows it, win_frame in twwin.hz): thin lines
at the cells' outer edges (frame style 3, glyphs 95-9C), so they meet
the boxed parts; close (an X), full (a diamond) in the top corners,
size (a diagonal) in the bottom right; the title bar a bar (lines top
and bottom, 9D-9F), the front one's with a 1/4 halftone in it (A0-A2)
and to the corners where there is no close or full box; the title
plain in the middle; boxed arrows (A3-A6), a shaded track (B1) and a
solid thumb (DB). As GEM, a window not in front shows only its frame,
title and info line.

The kind also picks the frame (the user: "these can be used to draw
different frames"): each part that is on puts its glyph in its frame
cell, a part that is off leaves the plain frame line there. An alert
(no title, close or scroll bars) is a plain box, an editor window
shows them all; the style (line glyphs, single, double; the front
window double) stays TWFRM's.

## First part, v0.2 (the user: "twin in 0.2")

1. The draw lock in the BIOS (CONMODE 10, E = 2 / 3).
2. `twin.z80`: the VDI calls and the event call.
3. Windows, a menu bar and an alert box, as far as time allows.
4. TWDEMO.COM showing it with the mouse.

Not in v0.2: running plain CP/M programs inside a window (a viewport),
virtual consoles, the loadable extension.

## What is done (2026-12-20)

- **The draw lock**: CONMODE 10, E = 2 begin, E = 3 end (version 9).
  VDCBSY counts now (CONMODE adds one and takes it off again), so the
  lock keeps it 1 between the two calls. The end draws the pointer
  again at once (bank0.z80 MLKEND), so it is off only while drawing. 21 bytes of resident code:
  the resident BIOS is full (1 byte free).
- **src/test/cpm/twin.z80**, the library (INCLUDE it; asl): VDI calls
  VBAR, VBOX, VFRAME, VTEXT, VCELL, VSAVE / VREST (a stack of 8 in the
  spare VDC RAM), TWCOLS; AES calls TWEVNT (key, button down / up,
  pointer to another cell, a tenth of a second from CIA1's time-of-day
  clock), TWMOUS, TWSND (CONMODE 9), TWDLY. Its header lists the
  registers.
- **TWDEMO.COM** (then twdemo.z80; in HZ/M since 2026-12-30, "Menus, dialogs and
  windows in HZ/M" below; on the system disk in user
  6; HELP TWDEMO): a menu bar with a clock, five windows (text, the 16
  colours, MouseText and the line glyphs, the mouse live, a soundboard), pull-down
  menus with check marks and lines, alert boxes, a desktop pattern,
  the system's sounds, a tour at the
  start. Windows: to the front, closed by their box, moved by their
  title (an outline while dragging) or the cursor keys.
- **TWFILES.COM**, a file browser, was the library's second program (2026-12-20). It is gone since 2026-12-29 (the
  user: "we can get rid of twfiles entirely"): TWDESK does all of it, with the same code, `twshell.inc`. From it:
  the drives are found with the BIOS's SELDSK (E = 1: no login; the BDOS's drive selected again after), so picking
  one can't end in "Bdos Err ... Select"; a directory is read in one pass, sizes and sorting included (4.9 s to
  0.4 s for the system disk's user 0); opening a .COM runs it and comes back (two commands at the end of
  $$$.SUB, RUNF).
- **Speed**: the VDC's register accesses are the cost. A whole redraw
  (desktop, four windows) is about 0.34 s (`TWDEMO B`: 20 redraws,
  timed with CKWBOOT S / CKWBOOT; `TWDEMO C` the same with no windows).
  Found and fixed: VPOS multiplied by adding (now a table, TWROWS),
  VTEXT selected R31 a byte (now once), a frame row's middle was
  written a byte (now a block fill). So a drag moves an outline (save
  the area, draw the frame, put it back) and redraws once at the end.
- **Partial redraws** (now in twaes.inc and twwin.hz, 2026-12-20): raising a window
  (RAISE) draws only it and the old front one (its frame turns
  single). Closing or moving one (UNCOV) draws the desktop in the
  rectangle it left, then, back to front, the open windows over that
  rectangle, the front one, and every window over one of those (else
  it would be painted over). With four windows this is one pass.
- **Off-screen drawing** (twin.z80 TWOFF / TWBLIT, 2026-12-20): TWOFF
  copies the screen and its attributes (0000-0FCF) to 1020-1FEF and
  VPOS adds TWBASE (1020h) from then on; TWBLIT copies a rectangle
  back a row at a time with the VDC's block copy and sets TWBASE 0. A
  cell is written once on the screen: no blank-then-text. The save
  area is the same RAM, so TWOFF refuses (C = 1) while VSAVE holds
  something, and the program draws on the screen as before. TWDEMO's
  raise draws the old front window's frame only (WFONLY: VFRAME, the
  title; its insides stay) and the raised one off the screen; UNCOV
  draws off the screen and copies rows 1-23 back. A menu selection
  move rewrites the two items' attributes only (VFILL on the
  attribute RAM; a check mark cell keeps bit 7).
- Checked in VICE (screenshots of the tour: windows, the menu, the
  alert, the move). **Not checked yet**: the mouse and the keys after
  the tour (the user, by hand: `-controlport1device 3 -mouse`).

Next: fewer register accesses per cell (VCELL sets the address twice),
a .REL for RMAC/LINK.

## Menus, dialogs and windows in HZ/M (2026-12-30)

For new programs, and for ours as they move from assembler (docs/PLAN.md). The files; the program `uses` those it needs, in this order (twacc.hz wants shell.hz before it); TWDEMO is the
example (src/test/cpm/twdemo.hz) and CKUI.COM on the diagnostics disk the test.

| File | What |
| --- | --- |
| `twin.hzi` | twin.z80: drawing, events, the mode of the screen |
| `twui.hz` | the menu bar, dialogs, alerts |
| `twwin.hz` | windows: order, frames, dragging, drawing only what changed. As twaes.inc, which TWDESK keeps for now |
| `twacc.hz` | the desk accessories on the disk as menu items, and running one |
| `acclist.hz` | finding them; `twacc.hz` and `hiacc.hz` use it |
| `hiui.hz`, `hiacc.hz` | drawing and accessories over a GSX picture, below |

**Menus.** A menu is a table of labels and keys. Choosing an item *is* typing its key: `ui_menu` returns the key, and the program has one place
that does things, for keys and menus alike. The key's name is shown at the right by itself. Items without a key get a number from 80h on. The
program's `item_state(key)` says what has a check mark and what can't be chosen now (grey, and passed over).

    data window_items: Item[] = {
        { "Close", 'X' },
        { "", 0 },                      // a line
        { "Tidy up", TIDY },
    }

SPACE or a letter opens a menu, as the program likes; in it the cursor keys, TAB, RETURN or SPACE, ESC, an item's key or first letter. With
the mouse: click and click, or hold the button down and let go on the item.

**Dialogs.** A table of parts: text, button, check box, radio button, field, list. `ui_open` shows it, `ui_ask` waits and returns the key of
the button (0 for ESC), `ui_close` puts back what was under it. The values are the program's own bytes and texts, changed in place. A part with a
key also comes back from `ui_ask` when it was changed, so the program can act at once (TWDEMO's colour list). An alert may
come over an open dialog.

- RETURN is the chosen button, or the first one in the table. TAB and the cursor keys go from part to part; letters press what begins with them, except in a
  field. In a field: left, right, DEL, ^U. In a list: up, down, letters, the bar at its right; a click on the chosen line is RETURN.
- What is under menus and dialogs is kept in the VDC's spare memory: 1968 cells for all that is open.
- Tables cost little: TWDEMO's Settings dialog is 110 bytes of parts and 20 lines. twui.hz itself is about 5K.

### Menus and dialogs on the hi-res screen

A GSX program can have the same menus, dialogs and alerts: it says `uses "hiui.hz"` in place of twin.hzi (menus since 2026-12-31, GSXDRAW uses them). That
file has the calls twui.hz draws with (VTEXT, VCELL, VBOX, VSAVE, VREST, `wait_event`), for the GSX driver's picture: the same 80 x 25 cells, letters and
colours. Around menus and dialogs the program calls `hi_begin` and `hi_end`: a cross (the GSX driver's) is the mouse's pointer in between.

- **The bar** is the program's row 0. It draws it with `ui_write` and `ui_bar` after each clearing of the screen (`hi_letters_ready()` once before),
  and keeps the driver's drawing out of it by function 129 (clipping).
- **Outside of menus GSX's locator has the mouse.** The program looks whether a click was in the bar (`ui_title_at`) and calls `ui_menu(n, false)`; for a key
  `ui_menu(n, true)`. The next place for the locator is where the mouse went meanwhile: `choose` in gsxdraw.hz does all of this.
- **Speed**: a menu over a picture takes 3 times as long as in text, 0.25 s to open (docs/SPEED.md "Drawing").
- It writes into the VDC itself, not through GSX, whose text takes 20 ms a letter: a dialog would need several seconds. So it is for our driver only.
- What a dialog covers goes to C000 in the VDC's memory and comes back to the point, 1365 cells in all. A picture of the screen
  (C= P) that was not saved yet is gone then.
- **The VDC's R24 must be left at "fill"** (bit 7 = 0): the driver sets it only once. Left at "copy", its fills became copies (found 2026-12-30).

### Accessories over a picture

The .ACC files open over a picture too (2026-12-31; `uses "hiacc.hz"`, GSXDRAW's and GSXPLOT's Desk menus): the same files. `acc_find` makes the menu's items,
`acc_run(n, room)` runs one.

- An accessory is code for C000, where GSX.SYS and its driver may be, or the program's own things. BFC0-D1FF, 4672 bytes, go to `room`, memory that the program can spare just
  then, and come back afterwards. Meanwhile BDOS calls go past GSX, and GSX is not called.
- A program that needs its memory only up to an address sets `acc_keep` to it: what is above is not kept, so less `room` does. GSXPLOT keeps what is below GSX;
  on CP/M 2.2 that is 2.5K instead of 4.6. `acc_fits(room)` says whether it goes: if not, the menu shows no accessories (the user: "it should hide them").
- It calls TWIN by a table of jumps (accapi.inc). Here the table leads to hiui.hz's drawing: letters and frames go into the bitmap, from the video chip's own font.
- What the window covers is kept in the video chip's memory and is the same to the point afterwards (tests/test_unix.py compares).
- **^W, then the cursor keys**, or the mouse on the title, moves the window: an outline (table entry AOUTL, version 3), a thin XORed
  rectangle in black and white; in colour only the colours along the edge are XORed, the bitmap is left alone (the user). KEYCAPS draws all its keys again at each key: 0.7 s here.

### The file dialog

`uses "filebox.hz"`: `file_box("Save the picture", "Save", "DRW")` gives true and the FCB `file`, ready to be opened, in its user area. A name can be typed
(with a drive too) or chosen from the list, which is sorted, 128 names at most; drives and user areas have lists of their own. For
TWIN's screen as well as the hi-res one, though only GSXDRAW uses it so far. Several types are written one after another, `"DRWGEM"`: all are listed, and the first is
added to a name without one.

**The name it offers** is marked, and the first letter typed takes its place. A program says what: `file_offer("PLOT", "GEM", true)` before the box; `true`: a name
that is not there yet, so PLOT2, PLOT3 ... to 9. Never begin with an empty field when saving (the user, 2027-01-01), nor with a name of another type.

A drive is tried before the BDOS reads it: "Bdos Err On B:" can't be seen over a picture, and the key after it would end the program. On CP/M 2.2 it
reads the directory's first sector through the BIOS, on CP/M 3 the BDOS gives errors back (function 45). Not covered on 2.2: a disk
that is write-protected, or taken out before a save.

TWDEMO: 15.5K, 9K in assembler, with three dialogs, a list, the accessories and check boxes more.

**A smaller one**: `const UI_FULL = 0` leaves lists and text fields out of the dialogs, 1K less, for programs that have none (TWMINES).

### TWMINES (2026-12-31, the user: "twin minesweeper")

src/test/cpm/twmines.hz, user area 3, 12K. A program with one window, menus, accessories and glyphs of its own, shorter than TWDEMO:

- 9 x 9 squares with 10 mines, 16 x 16 with 40, 30 x 16 with 99. A square is two cells wide, as wide as high. `TWMINES 2` begins with the middle size.
- The mines are laid after the first square is chosen, not there and not beside it. What follows from an empty square is found with a list, not by recursion.
- A cell has one colour, so a flag is cut out of a red square. The cursor for keys is the square in reverse, and is not shown while the mouse is used.
- The clock stands still while a menu or an accessory is open. The best times are kept until the program ends.
- tests/test_twmines.py loses a game to see all the mines, checks each number against them, then wins the same game.

### TWSOL (2027-01-01, the user: "solitaire!")

src/test/cpm/twsol.hz, user area 3, 14K: Klondike in one window.

- **White cards** (the user: "make them look like cards", "make them white, with many symbols"). A cell of the VDC has one ink of its own and the background of the whole
  screen. So the screen's background is white here; red and black signs are ink on it, and the table is cells full of green. A card is 8 x 6 cells: its rank and suit
  in the first row, which is all that is seen of a covered one, then as many signs as it says, where real cards have them. The middle ones of a ten are half a row lower,
  so they have glyphs of their own. Jack, queen and king are drawn once, the left half of the upper half, and turned by the program.
- **TWIN on a white background**: a program that defines PAPER (twin.z80, TWPAPR) has the colours of menus, dialogs and accessories turned round as they are drawn.
  Reverse white becomes black on white, grey and white text white on black, light colours dark ones. Other programs have not one byte of it.
- `TWSOL` turns one card over at a time, `TWSOL 3` three. The stock can be gone through as often as one likes.
- With the mouse: drag a card with those on it; or click it, then its place; the right button sends it to its pile. With keys: the cursor keys and SPACE, H, A, T, U,
  N (`HELP TWSOL`). The cursor of the keys is not shown while the mouse is used.
- 256 moves can be taken back. A move is one record: from, to, how many cards, and whether one was turned over.
- The clock stands still while a menu or an accessory is open. A won game says how long it took; a key or the button deals again.
- tests/test_twsol.py has a model of the game that gets the same keys and must have the same cards after each; it plays six random games, and wins one.

## Answering at once

The user, 2027-01-01: "check tog's list of pandemic bugs. we want to avoid those", "our system is very slow", "instant acknowledge of user actions, as much as possible".
Bruce Tognazzini's lists are in REFERENCES.md. What we take from them, for every program:

1. **Each key and click changes something on the screen at once**, before any disk access and before any slow drawing: a highlight, the menu, a word, the hourglass.
   Tog's limit is a tenth of a second; measured, ours take 0.01 s, and a click 0.1.
2. **A menu never waits for the disk.** What it shows is read when the program starts (GSXDRAW looked for accessories at the first click on a menu).
3. **Slow drawing can be broken into** by a key or a click, which is obeyed first; then the drawing goes on where it was (GSXDRAW `draw_rest`). Calculations end with ^C.
4. **What takes more than a second says what it is**, and a copy how far it is.
5. **A question only where something would be lost**, or takes minutes. Nothing typed is thrown away.
6. All works by keys alone. Messages say what is missing and what to do. "1 file", "2 files", never "file(s)".

`build/cpm128 -answers -s SCRIPT DISK` measures 1, 2 and 4 (UNIX.md): use it on each new program. Gone through this way: TWDESK, SETUP, HELP, TWCLOCK,
GSXDRAW, GSXPLOT, TWWW, BLOKI, TWMINES, TWSOL, TWDEMO.

Not as Tog would have it: dimmed menu items do not say why (no room in most programs), dialogs cannot be resized, TWDESK asks before each copy, as GEM does,
and before it is left, as coming back takes long; its viewer, preferences and copying are read from the disk when first wanted (it says so). A program loaded by the
CCP itself shows only the cursor in the next line.

## Desk accessories (a start, 2026-12-27)

The user: small programs run "from within" a TWIN program, in a window over
it; the program waits, and is there again when the window closes; "perhaps
accessories could be made as small loadable modules inside the main twin
apps". The first is **CALC.ACC**, a calculator (TWDESK's Desk menu): 32-bit
whole numbers, decimal and hex side by side.

- **A module** is NAME.ACC, code at C000 (accapi.inc), 4.5K at most, in user
  area 4 (system data). A fixed address, so no relocation: TWDESK has its
  viewer's buffer there, which is free when no file is shown. It starts with
  a `JP`, "TWAC", the version, its name.
- **It draws with the program's TWIN**, through a table of jumps at BFC0
  (twacc.inc fills it): the draw lock, bars, boxes, text, VSAVE and VREST,
  events, sounds. So CALC.ACC is 1.5K.
- **No picture of the whole screen** is needed: VSAVE keeps what is under
  the window (in spare VDC memory, so a 16K VDC will do). Dragging moves an
  outline only (the user: "full window is too slow"): accwin.inc turns the attributes along
  the edge round, twice leaves no trace. Let go, it puts back what was under the window
  and draws it at the new place. The window is at most about 1960 cells.
- **A program that wants them** includes sysopen.inc and twacc.inc, keeps
  BFC0-D1FF free at that moment and calls ACCRUN with a name.
- Tests: tests/test_calc.py runs CALC.ACC on the host (tests/accrun.c)
  against Python's arithmetic. Seen in VICE on CP/M 2.2 and 3, the mouse
  faked.
- **CHARMAP.ACC** (the user, 2026-12-27: "charmap, where you can browse loaded
  fonts"): the two sets of 256 as tables, TAB changes; the chosen character
  enlarged, from the font in the VDC's memory, with its code. Keys or mouse.
- **NOTEPAD.ACC** (the user: "a fancy one: notepad, like on classic map, mini
  editor with few pages, but which remembers stuff written"): 8 pages of 12
  lines of 40, wrapped at words, black on white. A page is read when it is
  shown and written when it changed and another is shown, or at the end:
  NOTEPAD.TXT on A:, user 14 (made when something is written; it grows by the
  page and is closed once: a first save took 10 s with all 8 pages; 4 records a page,
  text with CR LF and zeros, so TYPE shows it), with the page and the window's
  place in its last record. A page whose words no longer fit after a deletion
  hides its last line until there is room; nothing is lost.
- accwin.inc is the window the three share. tests/test_notepad.py types at
  random on both and compares with a model.
- **The one used last is not read again** (the user, 2027-01-01): twacc.inc takes a sum of its name and its memory (0.1 s) when it ends and when one is
  wanted; if both are the same it is started as it is. So an accessory must set all its variables at its start, not count on what the file has in them.
  Over a picture (hiacc.hz) it is read each time, as the program's own memory goes back there.
- **MEMORY.ACC** (the user, 2027-01-01: "memory inspector ... shows hex, ascii or mixed. go-to address. search"): looks only, changes nothing. Three
  memories (M or TAB): bank 1, what programs see; bank 0, the system's, by CONMODE 8; the VDC's own. Three views (V): 16 bytes a row in hex and as text, 32 in
  hex, 64 as text. G: an address; F: bytes in hex (`C3 03`), else a text, capitals or not (`'` in front: what follows is a text, `'FACE`); N: the next one.
  Cursor keys: a row, a page. C000-D1FF of bank 1 is the accessory itself, left out when finding. Below 1000 bank 0 shows the Z80's ROM; on CP/M 3
  DC00-DFFF shows the sounds, as CONMODE does. On CP/M 3's and the desktop disk: CP/M 2.2's is full.
- **Where TWDESK looks** (the Desk menu is made from the directory, 12 at most):
  user areas 4 and 0 on A:, else on the drive TWDESK was started from, else on
  M:. An .ACC file opened from a folder runs too (2026-12-27).
- **Keys** (the user, 2026-12-28): ESC, RUN/STOP and ^C close all of them. TWEVNT
  gives ^C as ESC in all TWIN programs, as VICE's Esc key is the C128's RUN/STOP.
  ^W moves an accessory's window: twacc.inc makes it a press on the title bar
  (ACCEVT), so accessories need no code for it.
- **The look** (the user, same day: "invert them"): the frame is a black line on
  white, as the menus', and the close box is the corner, as a TWDESK window's.
- **The clipboard** (the user, same day: "clipboard and copy paste, of course!"):
  the mouse's own text in bank 0 (docs/CONSOLE.md), so what an accessory copies
  can be pasted at the prompt and the other way round. AVCPUT and AVCGET in
  the table (accapi.inc, version 2; twclip.inc), and ACONMD for the BIOS's
  CONMODE. ^K copies, ^V pastes, ^Y cuts. Notepad marks with ^B and the
  cursor keys or by dragging; without a mark ^K copies the whole page and ^Y cuts the line. Calc copies
  its result and pastes a number, Charmap copies the character.
- **Five more** (the user, same day: "control panel (only items that make sense
  desktop). calendar. puzzle. key caps. sound board"), each its own source:
  - CONTROL.ACC: the pointer, volume, key click, key repeat, drive lights,
    smooth scrolling, the time. They change at once and until the power is off;
    CONFIG.INI is SETUP's (Desk > Setup).
  - CALENDAR.ACC: a month and a line for each day, in CALENDAR.TXT on A:,
    user 14: 64 bytes a line, "2027-01-01 text", so TYPE and VI read it; 254
    notes. The first line is the day shown last, where CP/M 2.2 (no date)
    opens. 1978 to 2077, as CP/M 3's dates.
  - PUZZLE.ACC: 15 tiles, shuffled by 400 legal moves, so it can be solved.
  - KEYCAPS.ACC: the keyboard drawn from the BIOS's own table (src/bios/
    kbtab.z80, shared with kbscan.z80), so it can't be wrong. SHIFT and CONTROL
    are read from the keyboard's matrix ten times a second.
  - SOUNDS.ACC: the sound slots that have a name as buttons; B and K choose
    the bell and the key click.
  - MINES.ACC (2027-01-01, the user: "twmines could be a desk accessory"): 12 x 12
    squares, 15 or 24 mines; TWMINES has the large fields. No glyphs of its own,
    as they would take the place of the program's. The right button is a button for
    accessories over a picture too (hiui.hz `wait_event`), where it is ESC otherwise.
  tests/test_accs.py runs these six on the host (the calendar against Python's).
- TWDEMO has them in its Desk menu too (2026-12-30), by twacc.hz.
- Not there: accessories in SETUP.

## TWDESK, a desktop (a prototype, 2026-12-26)

The user: "a GEM desktop-like environment (shell). use good stuff from
twdemo and twfiles". src/test/cpm/twdesk.z80; HELP TWDESK.

- **Shared code**: TWDEMO's window manager, menus, frames and alerts are
  now `twaes.inc`, TWFILES's directory reader, viewer and program start
  `twshell.inc`. A program INCLUDEs a file once for each section (TWSEC).
- **Windows**: twaes.inc's records plus 16 bytes each (WXT: drive, user
  area, first row, full size, totals). Each window keeps its files (200 at
  most) as 16-byte records in WTAB, so redrawing never reads the disk.
- **Icons**: 4 x 2 cells, 10 kinds, in the applications' glyphs (font 2's
  60-7F, font 3's E0-F7) and font 2's 20-37. Programs with windows (TW*.COM but TWRUN, SETUP) have two
  windows, desk accessories (.ACC) a calculator (the user); by the name only (PKIND). Greys only (the user: "go easy on the color").
  Disks share one body, the diskette; its label is a place for an emblem of 2
  glyphs that says what kind of disk it is (the user's idea). K:, a CBM disk,
  has Commodore's mark. The folder above (`..`) is a folder with an arrow up, in
  the same place (the user). F8-FD hold three emblems, two are used (ICDRAW, EM_CBM, EM_UP).
  A folder shows the number of its user area there (the user, 2027-01-01): the digits' ten glyphs (DIGAT) are in
  the places never seen otherwise, such as the middle of the windows that emblems always cover; so the font pages are full.
- **Programs' emblems** (the user: "make some cute icons! by using emblems"): an empty window with a picture
  of 16 x 5 points in it, two glyphs (16 bytes) each: a pencil for GSXDRAW, a RAM chip for REUINST.APP, a curve for DR
  Graph's GRAPH.COM, an owl for BBC BASIC, a globe for NET and TWWW and so on. PKAPP lists the names, by the start of
  the name; APEMB has the 15 pictures, in font 2's 01-1E (00 would end a text), which is all there is room for.
- **Documents' emblems** (the user, 2026-12-31: "document icons need emblems too"; GEM's desktop did it): the sheet of paper has a picture for its
  type (DKEXT, by the name alone): .BBC .BAS the owl, .DRW .GEM .WMF a pencil, .SCR a camera, .FN1 letters, .SFX notes, .GRF a chart, .INI sliders, .SUB a
  prompt, sources (.C .HZ .ASM .MAC .Z80 ...) braces, .SYS .PRL .OVL and such a cog. They are made from the programs' pictures at the start (DKLOAD)
  and are in font 3's 80-93; the empty page is in font 2's 38-3F.
- **Back from a program**: TWDESK waits for a key, so that what the program printed can be read. It asks the
  console for the cursor first: with nothing on the screen but its own command (a program that drew and cleared up,
  as GSXDRAW, CKGSX), it comes back at once.
- **User areas**: the BDOS search with '?' as the drive byte gives the
  entries of all user areas in the one pass LOAD makes; those with files
  become folders in user 0's window. (They were icons on the desktop too
  for a day; the user: "not needed".) The start reads only DESKTOP.INI.
- **Clicks**: a click on what is chosen already opens it (no double-click
  timing), so a drag can start on the first click.
- **BBC BASIC programs** (.BBC, 2026-12-27) have a program's icon and open
  with BASIC (`BBC=BASIC` in CONFIG.INI), in any user area. No "a key: back
  to TWDESK" after them: BASIC ends only when told to.
- **Copying** reads as much as fits below the BDOS (about 18K), then
  writes; the bar counts records read and written. It gives the copy no
  attributes. A copy that runs out of room is deleted again.
- **The trash** (the user) is user area 13 of the file's drive (15 up to
  v0.4: ZPM3's disk has its programs there; the user: programs stay in 15,
  settings go to 14). CP/M 2.2:
  MVDIR changes the user byte of the file's directory entries through the
  BIOS (no data is copied), then the drive is logged in anew, as the
  BDOS's checksums are of the old directory. CP/M 3's BDOS keeps the
  directory in its own buffers, so there the file is copied and the old
  one deleted (it needs the room for both meanwhile). A file of the same
  name already in the trash is replaced. Moving does not ask, "Empty
  trash..." does; it takes the front window's drive. On `K:` its files are `DEL`
  files (CBMDISK.md).
- **Frames** (the user, 2026-12-27): the window in front has a white frame, desk
  accessories too; while an accessory is open the program's front window is grey
  (UNFOC). **A tick** when dragged files come over something that takes them.
- **.SCR files** open with SCREEN, and it comes back without asking for a key
  (docs/SCREENS.md).
- **Preferences** (the user: only the more obscure options; how files are
  shown is in the View menu): trash or not, sounds, pattern, colour,
  the clock. It is in the menu Special (the user; Options until 2026-12-31), with Save desktop and **Restart**, which asks, then does
  what REBOOT.COM does (reboot.inc).
- **DEL goes up a folder**, back to user area 0; **SHIFT D** puts files in the trash (the user, 2026-12-31: DEL did it, too easily hit; ^D is the
  cursor key right). A small d opens drive D:, so with CAPS LOCK down D is the trash.
- **An hourglass** (MouseText's, BUSYHG in twshell.inc) stands before the text in the boxes for slow work (the user). A new one is as large as the
  one it replaces at least (BUSYSZ), so that no ends of the old one stick out.
- **No pointer when a program starts** (the user): PTROFF in twshell.inc, CONMODE 10 with E = 4; the mouse stays on if it was on, and the
  pointer comes back when it moves.
- **The clock** (TWDEMO's too) is CIA1's time of day, started at 00:00:00
  only if it was stopped: until 2026-12-26 TWTOD set it to 1:00 each time,
  which also set CP/M 3's system time.
- **Save desktop** (the user, after GEM's): A:DESKTOP.INI, user area 14
  (0 is tried after it, and one found there stays there; an .ini file,
  the user): `[DESKTOP]` with a `KEY=word` for each setting,
  `[WINDOWS]` with a `WINDOW=drive,user,row,column,height,width,0` for each
  open window. What it does not know is left out; saving writes all of it. Read at the start; `TWDESK d:` leaves the saved windows
  closed (the way out when a saved window's drive has no disk).
- **Starting programs** (twshell.inc RUNF): 2.2 and ZSDOS through $$$.SUB;
  CP/M 3 with one command line (BDOS 47). DRI's CCP finds a program of
  user 0 from another user area only if it is a SYS file, so from there
  the line is `A:TWRUN 03B A:VI B:NOTES.TXT!A:TWDESK ...`: TWRUN.COM
  (twrun.z80) loads the program itself with user 3 and B: current. ZCCP
  (ZPM3; known by the Z3ENV its HL points at) separates commands with `;`
  and takes `A0:VI`.
- **Coming back from a program** opens only that drive's window, where it was
  saved, else at its usual place; the settings are the saved ones. What the program printed stays until a key or a click:
  the cursor's place (ESC ?) tells whether it printed anything. On CP/M 3 LEAVE begins a new line first, as DRI's CCP does not.
- **Arguments** (the user, 2026-12-31, as GEM's .TTP): ASKARG asks before a .COM starts, 35 characters, not `!` or `;`. NOASK lists the
  window programs that are not asked. INDLG's box, with INMX = ARGMAX.
- **Names for user areas** (the user): `[USERS]` in DESKTOP.INI,
  `1=Assemblers`, 12 characters; under the folder, and in the title after
  the number (`A1: Assemblers`). Info on a folder changes its name.
- **Several files** (the user): a bit in the item's flags (MARK), NMARK of
  them, always of one window. The right button, a frame drawn with the left
  button from an empty place, `+` and `*`. MFST / MNXT give them one by one
  to copying, deleting and Info. On CP/M 2.2 moving to the trash first
  deletes all those of the same names there, then changes the directory
  entries, as the BDOS must not write its directory in between.
- **Info** is also rename and the attributes (BDOS 23 and 30).
- **Files on the desktop** (the user): up to 8 (LKT), only a way to the
  file; `[ICONS]` in DESKTOP.INI, `ICON=drive,user,row,column,file`; a drive `@`, here and in `WINDOW=`, is where TWDESK started, M: or else A: (the desktop disk's: after
  REU INSTALL its icons are those on M:), and is saved as `@` again; `APP=NAME,emblem,1` there is an installed program (docs/CONFIG.md ".APP files"). Changes of
  names and icons write only these two sections, at once; the rest of
  the file stays.
- **A file dropped on a program** opens with it: RUNF with the program
  as OPPRG. In a window it asks first (a drop beside a folder must not start
  something). The program must be in user 0 or the file's user area, where
  the CCP looks.
- **Without a mouse** (the user, 2026-12-28: "TWDESK should be operatable without a
  mouse"): what was only done by dragging has keys: W moves the window, Z sizes it, Y
  carries what is chosen (to a drive, a folder, a window, the trash, a program, the
  desktop), U goes to the desktop's icons. TWKBEG (twin.z80) makes the cursor keys the
  pointer until RETURN, or ESC, which goes back first; TWEVNT gives EVMOVE and EVUP, so
  DRAG, SIZE and FDRAG are the mouse's. The status line shows the keys meanwhile (HINT).
- Not there: disk copy and format,
  a mouse-dragged scroll thumb, 40 columns.
- BDOS errors (no disk, write-protected) are the BDOS's own text over the
  desktop.

## The desktop disk, and TWDESK as the shell (the user, 2026-12-31)

`make desktop` builds `build/desktop/desktop.d81`, which is images/desktop.d81: our CP/M 3 (on ZPM3 at first; the user, 2027-01-01), TWDESK at the start, the mouse on, folders with names, four programs
and REUINST.APP on the desktop. Its settings, text and icons: src/help/configdt.ini, desktpdt.ini, readmedt.txt. In
user area 0 only README.TXT, SETUP and REUINST.APP are to be seen; the rest has the SYS attribute (View > System files). A `.TXT` has no program in `[OPEN]`, so it
opens in TWDESK's viewer, which the mouse can use; VI is there for the prompt.

**The shell** ("instead of ccp": TWDESK, program, TWDESK). The CCP.COM of that disk is ours (src/test/cpm/deskccp.inc in twrun.z80,
1.3K). The BIOS keeps CCP.COM in memory for warm boots, so it is there at once and reads nothing. It is never seen:

| What it finds | What it does |
| --- | --- |
| no command, at the start | runs TWDESK |
| TWDESK's own line, `A:TWRUN 03B A:VI B:X.TXT!A:TWDESK ...` | loads the program itself; TWDESK when it has ended |
| one command from a program (SHOW runs REU) | runs it, then TWDESK |
| no command, TWDESK has ended (Quit) | DRI's CCP (DRICCP.COM), an ordinary prompt from then on; `TWDESK` goes back |
| anything else: several commands, a program with RSXs | DRI's CCP does it |

- TWDESK is the same program as on the other disks: what it must be told when it starts again (drives, user areas, the kind of file) fits in the four
  bytes the SCB keeps for users, 06h-09h, and comes back as its command tail.
- The command that waits: bit 7 of the SCB's byte 17h, the line at 0080h, as BDOS 47 leaves them.
- After several commands in one line that did not come from TWDESK, the prompt stays. No SHELL= is needed.
- Coming back: "Coming back at once" below. The BIOS's CCP.COM has TWDESK's starter in it (4K together), so nothing has to be read for the picture. That
  CCP.COM and the TWDESK.OVL on a disk are of one build.
- Programs may be 48K at most this way (the loader is at C000).

tests/test_unix.py clicks through it (test_desktop_disk), if the disk is there.

## Coming back at once (the user's idea, 2026-12-31)

"when twdesk starts another programs it stores it's own screenshot there. when program ends, the screenshot is restored as soon as possible".

- **The picture**: text and attributes, 4K, at A100-BFFF of the video chip's memory; behind it what TWDESK has to know again and a sum over it all. A 64K VDC
  only. No program of ours writes there but C= P's 7 bytes at A000; if one did, the sum is wrong and TWDESK starts as before.
- **TWDESK.COM is a starter** (twstart.z80, 1.5K): it checks the sum, puts the picture back, then reads TWDESK itself, which is in TWDESK.OVL now, in
  pieces of 1536 bytes (15 at most, 23040 bytes; 22995 are used). tools/mkovl.py makes both files.
- **"Loading ..."** (the user's idea): a box in the middle when a program starts, and only then is the picture kept. So when it comes back it says already what goes
  on, until TWDESK itself is there and draws its windows over it.
- **In VICE, 1581**: the picture is back 3.2 s after the program's end, on the desktop disk after 0.5, and TWDESK answers after 6.3 s (9 before).
- The user's idea was a function of the terminal for it, for all programs. The resident BIOS has no room for one; the starter does it without.

## TWDESK.OVL (the user's idea, 2026-12-29)

What is not needed each time is read when it is: part 1 copying and moving (COPYO, MOVEF, MVDIR), 2 the viewer, 3
Preferences, Save desktop and the names and icons saved. Not in .ACC files: the parts are assembled together
with TWDESK (end of twdesk.z80) and call its routines by name, so there is no table of calls.

- OVNEED: part A is there (Z), or it has been said that it is not (NZ). All parts go to the same 1408 bytes, before
  VBUF, and one stays until another is wanted: ten files copied read it once, before the question.
- Each part is an asl SECTION: only what is PUBLIC can be called from outside, and only after OVNEED. A forgotten call is an
  error when it is assembled.
- It is looked for on the accessories' drive, the drive TWDESK was started from, and M:, in the current user area, 4 and 0. Its first
  record has some of TWDESK's addresses: another build's is refused.
- With one drive and another disk in it, copying and viewing say that TWDESK.OVL is not here. For that reason Info stayed in the program.
- tools/mkovl.py cuts the two files.

**Another version's file** (2027-01-01): M: can hold an older TWDESK.OVL (REU INSTALL from an earlier disk), while the desktop disk's shell always starts the
TWDESK in its own CCP.COM. So both TWDESK.COM and OVNEED try the next place when the file is not theirs: the drive it came from, the current one, A:, M:. Only
then comes "damaged, or of another TWDESK". In twstart.z80 keep variables out of the table behind "TWST": tools/mkovl.py writes there.
