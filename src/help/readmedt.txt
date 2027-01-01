The desktop disk
================

This disk starts in TWDESK, a desktop with windows and icons, and is made
to be used with a mouse: a Commodore 1351 in port 1. The system under it is
ZPM3, a CP/M 3, with the new BIOS from https://github.com/lacanoid/c128cpm22.

With the mouse
--------------
- Click an icon to choose it. A double click opens it: a disk, a folder, a
  program, a picture or a text such as this one.
- Drag an icon to a folder, a disk or another window to copy it, to the
  trash to delete it, to a program to open it with that program, or to an
  empty place on the desktop to keep it at hand there.
- Drag a window by its title. The box at its left end closes it, the one at
  its right end makes it full size, the one in the corner below sizes it.
- Draw a frame from an empty place to choose several files.
- The menus: Desk has the accessories (a calculator, a notepad, a calendar
  and others) and Setup. Special has Restart.
- After a program that leaves text on the screen: click, or press a key.

Without a mouse: HELP TWDESK at the A> prompt lists the keys (Q leaves the
desktop, F7 at the prompt starts it again).

What is where
-------------
Applications   GSXDRAW draws, GSXPLOT plots functions, surfaces and data,
               TWCLOCK is a clock with a picture, TWWW a web browser (it
               needs a WiC64 and a proxy: HELP TWWW)
Games          TWSOL and TWMINES, with the mouse; BLOKI and CPMTRIS, with keys
Pictures       for GSXDRAW, and plots (.PLT) for GSXPLOT: open one with a
               double click
BBC BASIC      programs to run
Demos          what the screen can do
System data    fonts, sounds, the accessories
Settings       CONFIG.INI, DESKTOP.INI

The icon REUINST.APP copies all of this to the RAM disk M: (a REU of 1 MB or
more) and restarts the C128, which then works from there, much faster. The
disk has to stay in drive 8 for starting.

The commands for the A> prompt are here too, but not shown: View > System
files shows them.

CPMTRIS is a free program, GPL 3 (GPL3.TXT beside it);
their sources are free-src.zip in the project's images folder. BBC BASIC is
(C) R.T. Russell. ZPM3 is by Simeon Cran: pass it on only as it was found,
so keep this disk to yourself.
