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
CP437 single, 2 double. TWDEMO: the front window double, the others
single, the close box G_CLOSE, the "Shade" desktop pattern; FILES:
double, its details box single.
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
- **TWDEMO.COM** (src/test/cpm/twdemo.z80, on the system disk in user
  0; HELP TWDEMO): a menu bar with a clock, four windows (text, the 16
  colours, MouseText and the line glyphs, the mouse live), pull-down
  menus with check marks and lines, alert boxes, a desktop pattern,
  its own sounds (slots 36-47, put back at the end), a tour at the
  start. Windows: to the front, closed by their box, moved by their
  title (an outline while dragging) or the cursor keys.
- **FILES.COM** (src/test/cpm/files.z80; HELP FILES; the user asked,
  2026-12-20): a file browser, the library's second program. It finds
  the drives with the BIOS's SELDSK (E = 1: no login; the BDOS's drive
  selected again after), so picking one can't end in "Bdos Err ...
  Select". A viewer: RETURN or a second click, text (LF ends a line,
  tabs, ^Z ends the text) or hex (16 or 8 bytes a row) with the
  characters; the file read whole into the TPA above FILES (the CCP's
  room too), about 47K. `FILES NAME.TYP [H]` views one at once. Checked
  in VICE: 80 and 40 columns, system files on, a text and a hex view.
- **Speed**: the VDC's register accesses are the cost. A whole redraw
  (desktop, four windows) is about 0.34 s (`TWDEMO B`: 20 redraws,
  timed with CKWBOOT S / CKWBOOT; `TWDEMO C` the same with no windows).
  Found and fixed: VPOS multiplied by adding (now a table, TWROWS),
  VTEXT selected R31 a byte (now once), a frame row's middle was
  written a byte (now a block fill). So a drag moves an outline (save
  the area, draw the frame, put it back) and redraws once at the end.
- **Partial redraws** (twdemo.z80, 2026-12-20): raising a window
  (RAISE) draws only it and the old front one (its frame turns
  single). Closing or moving one (UNCOV) draws the desktop in the
  rectangle it left, then, back to front, the open windows over that
  rectangle, the front one, and every window over one of those (else
  it would be painted over). With four windows this is one pass.
- Checked in VICE (screenshots of the tour: windows, the menu, the
  alert, the move). **Not checked yet**: the mouse and the keys after
  the tour (the user, by hand: `-controlport1device 3 -mouse`).

Next: fewer register accesses per cell (VCELL sets the address twice),
a .REL for RMAC/LINK, dialogs with
fields.
