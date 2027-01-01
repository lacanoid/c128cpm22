Diagnostics for CP/M on the Commodore 128
=========================================

The test programs, on a disk of their own. It starts CP/M 2.2 (drive 8); or
put it in another drive and run them from there, with CP/M 2.2 or 3.
Most print OK, or what was wrong. ^C ends the long ones.

A REPORT FOR US: type REPORT
  Most of this CP/M was only seen in an emulator. REPORT looks at your C128,
  asks a few questions and writes REPORT.TXT. Please send it to us:
      github.com/lacanoid/c128cpm22, Issues, "Report from a real C128"
  Getting it there: from a disk image with cpmimg; or CBM PUT REPORT.TXT
  [T D9] copies it to a Commodore disk in drive 9; or
  TYPE REPORT.TXT and take photos of the screen.
  If it hangs, the file ends with the check that hung: that is what we want
  to know. REPORT 9 leaves out check 9. REPORT A asks nothing. REPORT S
  writes no file.

DISKS AND MEMORY
  CKHELLO    prints a line: programs load and run
  CKWRITE    writes CKWRITE.DAT (200 records), reads it back, checks each byte
  CKLEND     the same while 10K of the disk cache is lent to a program:
             CKLEND.DAT
  CKZAP      overwrites the CCP and the BDOS: the warm boot after it must
             bring them back
  CKTOP      what is at the top of memory, and the stack a program gets
  CKWBOOT    CKWBOOT S starts a clock, CKWBOOT later shows the time since

THE SCREEN
  CKSPEED    characters a second through the BDOS and the BIOS, and what the
             timer interrupt (keyboard, cursor, sounds) costs
  CKOPS      the time of each operation: scrolling, clearing, the cursor ...
  CKCUR      asks for the cursor's place (ESC ?) and checks the answer
  CKGSX      pictures with GSX; CKGSX 400: 640 x 400 points in two colours
  CKDRAW     how long GSX's drawing takes, and menus over a picture (80 columns)
  CKTWIN     how long the same menus take on the text screen
  CKUI       menus, a dialog, a list, alerts (80 or 40 columns, colour)
  CKLORES    draws in low-res and compares with a copy (a VDC with 64K)
Pictures to look at are in the demos of the system disk: CKTERM, CKHIRES.

GRAPHS FOR DR GRAPH, in user area 2: MEMORY, SPEED, DAYS
  For Digital Research's DR Graph, which is not on our disks
  (docs/GRAPHICS.md)

KEYBOARD, MOUSE, SOUND
  CKMOUSE    where the mouse is, and its buttons (80 columns, colour); any key
             ends it
  CKBELL     prints "CKBELL: ABC", then rings three times
