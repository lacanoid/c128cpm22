# Our system on Unix: cpm128

`cpm128` boots our disk images on a Mac or another Unix, in a terminal window or by a script. It is for trying out and debugging our
programs: a start and a `DIR` take 0.05 s, where VICE needs minutes.

    make unix                               builds build/cpm128 (a C compiler is enough)
    make run-unix                           CP/M 2.2 in this terminal
    build/cpm128 build/cpm3/cpm3.d81        any of our 1581 images; a second one is drive 9

It is no other CP/M: the CCP, BDOS, BIOS and programs are the ones on the disk, not one byte changed. The computer around them is simulated
([unix/cpm128.c](../unix/cpm128.c)): the Z80 ([unix/z80.h](../unix/z80.h)), both RAM banks and the MMU, the VDC with 64K, the keyboard's
matrix, the 1351 mouse, the timers and the clock, the REU. Only the drives are not: what the BIOS asks its 8502 half (BIOS8502, by the
mailbox at FD08) is done here at once, on the image. 8502 code of our programs (the GSX driver's) does run.

## In a terminal

- A terminal of 80 x 25 or more, with 256 colours and UTF-8.
- **iTerm2, WezTerm, kitty and Ghostty** get real pictures: our own fonts, icons, the pointer, low-res and hi-res as on the C128. The
  screen is sent as one picture, when something in it changed. cpm128 knows them by their environment variables; `-show iterm`,
  `-show kitty` or `-show text` says it itself. iTerm2 needs version 3.6 or later and gets kitty's format: with its own, it asks before each
  picture. (iTerm2 3.7 works, tried by hand; WezTerm, kitty and Ghostty: not tried.) Not in tmux.
- **Other terminals**, Apple's Terminal among them, show characters in their own font: icons by quarters of a cell, low-res and hi-res
  pictures as half blocks, so coarse. Font files loaded with FONT are not seen there.
- The mouse is the C128's (`MODE CO80` and `MODE MOUSE ON`, or a program that turns it on). The
  terminal's own pointer shows where it is; the C128's is left out, but for the hourglass. Its place
  comes by pixels where the terminal can say them (mode 1016: iTerm2, kitty and others), so GSX's cross moves in single points of the
  mouse's 320 x 200; else by characters.
- Alt with a key is C= with it. F1-F8, HOME and the cursor keys are themselves, Insert is HELP.
- **To quit: F10, Ctrl-\\, or `REBOOT` in CP/M.**
- It runs as fast as this computer can while a program works. While a program only waits for a key it gets the C128's own time, so its clock
  goes right and nothing here is kept busy. Demos and games that don't wait are therefore too fast: `-speed 1` is a C128's speed, `-speed 5`
  five times that.

## Options

| Option | What |
| --- | --- |
| `-s FILE` | do a script (below), `-s -` from standard input |
| `-w` | changes go to the image files; without it they are forgotten at the end |
| `-reu K` | the REU's size, 0 none (512) |
| `-reufile FILE` | what the REU holds at the start, if the file is there (VICE's format); with `-w` it is written back at the end: two runs are two cold boots |
| `-speed N` | in a terminal: N times a C128's speed, see above |
| `-show HOW` | in a terminal: `text`, `iterm` or `kitty`, see above |
| `-print FILE` | what is printed |
| `-chargen FILE` | the character ROM. Without it cpm128 looks in roms/ and in VICE's folder; without any, text still works, pictures have no letters |
| `-ntsc` | 60 Hz |
| `-stats` | time, instructions, disk accesses at the end |
| `-profile` | the 30 addresses where most time went |
| `-answers` | after each key and click: how long until something on the screen changes (`SLOW`: over 0.25 s), disk commands before it (`DISK n`); `STILL n`: so many disk commands with nothing new to see. The disks take no time here: count a 25th of a second for each |

## Scripts

One command a line, `#` a comment. The exit code is 1 when something was not as expected; the screen is printed then.

| Command | What |
| --- | --- |
| `type TEXT` | type it and wait until the program wants the next key. `\r` RETURN, `\e` ESC, `\t` TAB, `\xNN` any code (a space at the end: `\x20`) |
| `send TEXT` | the same, but don't wait |
| `key NAME ...` | keys by name: `UP DOWN LEFT RIGHT F1`-`F8 HELP HOME ESC TAB RETURN DEL STOP`, a letter; before it `C= CTRL- ALT- SHIFT-` |
| `wait [S]` | until the program waits for a key and nothing goes on; at most S seconds (300) |
| `run S` | S seconds of the C128's time |
| `until TEXT` | until it is on the screen |
| `echo TEXT` | say so on standard output |
| `quit` | end here |
| `expect TEXT`, `without TEXT` | is it on the screen? |
| `move C R`, `click`, `dclick`, `rclick` | the mouse to a column and row, and its button |
| `drag C R C2 R2`, `down`, `up` | |
| `hold SHIFT`, `hold RSHIFT`, `hold` | a SHIFT key stays down while the mouse does something; up again |
| `text [FILE]`, `png FILE` | the screen as text or as a picture (640 x 400) |
| `disk DEVICE IMAGE` | another disk in a drive |
| `break ADDR`, `watch LO [HI]`, `go [S]` | stop there; tell what is written there; go on |
| `regs`, `dump ADDR LEN BANK`, `time` | addresses and lengths in hex |
| `poke ADDR BYTE BANK` | a byte of memory, in hex: what a real C128 may have there at power-on, where cpm128 has 0 (without BANK: 1) |
| `rom` | fails if the Z80 was in its own ROM: then a program has lost its way |

    printf 'wait\ntype MODE CO80\\r\ntype TWDESK\\r\ndclick 3 3\npng a.png\n' | build/cpm128 -s - build/cpm22.d81

`make test` runs [tests/test_unix.py](../tests/test_unix.py) with it.

## How far it can be trusted

- Its Z80 and the older one of tests/z80run.c, written apart, agree on 20,000 random instructions (tests/z80cmp.c).
- After the CP/M disk test (cpmtest.d81) the screen is VICE's dot for dot, but for the blinking cursor, and the files on the image
  pass the same check (2026-12-29).
- Speeds measured on it mean little: the drives take no time, the VDC's waits are only roughly there. For speed, use VICE.
- It found two faults in v0.9's GSX driver on its first day (CHANGELOG).

Not there: 1571 images as start disks (not tried), CBM's own files (CBM.COM, `K:`), the WiC64 and RS-232, CAPS LOCK, sound, disks of
Commodore's CP/M 3, pictures as sixels (xterm, foot), folders of this computer as drives. VICE is still the last word before a release.
