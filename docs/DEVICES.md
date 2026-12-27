# Printer and serial port

Both are build options (`make config`, or `PRINTER` and `RS232` in config.mk),
on in the images. Settings: MODE, and the same words in CONFIG.INI
(`[SYSTEM]`), for each start.

## Printer

A printer on the serial bus (IEC) is `LST:`: ^P in the command line, `PIP
LST:=FILE.TXT`, and all programs that print.

    MODE PRT 4            device 4, a Commodore printer (as it is at first)
    MODE PRT 4 ASCII      one that takes ASCII: an Epson with an interface
    MODE PRT 5 ASCII SEC=1    another secondary address (0-15)
    MODE PRT OFF          what is printed is lost
    PRT=4,ASCII           the line in CONFIG.INI

- CP/M programs print ASCII. For a **Commodore printer** it becomes PETSCII, with
  secondary address 7 (upper and lower case); the line feed after a carriage
  return goes, as the printer makes its own; `\ _ { | } ~` print as the
  nearest graphics character.
- **ASCII** sends every byte as it is, with secondary address 0, so the codes for
  bold and the like, which programs mostly know for Epson, get to the printer. If the
  interface changes them, it has its own secondary address or switch for that:
  see its manual.
- Without a printer nothing stops; the text is lost.
- While a printer is busy, the computer waits for it, keys too.

## Serial port

RS-232 on the user port with an adapter for the KERNAL's device 2 (VIC-1011A and
the like, or a modem that plugs in there).

    MODE BAUD 1200        300 600 1200 2400 4800 9600; 1200 at first
    MODE PARITY EVEN      or ODD: 7 bits and parity; NONE: 8 bits
    MODE CTS OFF          send without asking the other side (three wires)
    BAUD=1200             in CONFIG.INI; PARITY=, CTS= too

- **CP/M 2.2**: `RDR:` receives, `PUN:` sends: `PIP PUN:=FILE.TXT`,
  `PIP FILE.TXT=RDR:` (a ^Z ends the file, or ^C here). `STAT LST:=TTY:` prints
  on a serial printer.
- **CP/M 3**: `AUX:` for both, the device `RS232`: `DEVICE LST:=RS232` for a
  printer; `DEVICE AUX:=RS232[2400]` sets the rate as well. Terminal programs that ask the
  BDOS about AUX: (functions 7 and 8) can use it.
- **RTS must be connected, and the other side must obey it.** There is no
  interrupt for the port: CP/M listens only while a program asks for a
  character, and RTS is on only then. What comes at other times is lost.
- The screen and keys wait while characters come, at most 0.1 s at a time.

## How they work

- Both are commands of BIOS8502 (10 print, 11 send, 12 receive), in its LOW
  segment; the BIOS has only the device's entry. Their settings are the bytes at
  2201 and 2204 in bank 0, after the drive lights'; MODE writes them with CONMODE 7.
- The printer: LISTEN, the secondary address, one character, UNLISTEN, through the
  KERNAL.
- The serial port: the 8502 makes and reads the bits itself, at 2 MHz with
  interrupts off, timed by CIA1's timer A. Receiving turns RTS on, takes up to
  2-64 characters (by the baud rate), turns it off, takes what is still
  on its way, and keeps all of it at 0C00 for the next calls.
- DEVICE and MODE set the same rate: DEVINI copies it from the BIOS's table to
  the setting, MODE writes both.

Seen in VICE only: the printer written to a file with both settings, on both
systems; the serial port against a program on the other end of VICE's RS-232, at 300
(even parity), 1200 and 9600 baud, 656 bytes each way without a mistake. VICE's
RS-232 does not obey RTS, so that is not tested. No real printer, adapter or modem yet.
