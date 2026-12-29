Diagnostics for CP/M on the Commodore 128
=========================================

The test programs, on a disk of their own. It starts CP/M 2.2 (drive 8); or
put it in another drive and run them from there, with CP/M 2.2 or 3.
Most print OK, or what was wrong. ^C ends the long ones.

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
  CKLORES    draws in low-res and compares with a copy (a VDC with 64K)
Pictures to look at are in the demos of the system disk: CKTERM, CKHIRES.

GRAPHS FOR DR GRAPH, in user area 2: MEMORY, SPEED, DAYS
  For Digital Research's DR Graph, which is not on our disks
  (docs/GRAPHICS.md)

KEYBOARD, MOUSE, SOUND
  CKMOUSE    where the mouse is, and its buttons (80 columns, colour); any key
             ends it
  CKBELL     prints "CKBELL: ABC", then rings three times
