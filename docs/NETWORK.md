# The Internet: NET and a WiC64

NET.COM fetches files from web servers and is a terminal for telnet and
BBSs. It needs a **WiC64**, a small WiFi board on the user port that does TCP/IP
itself. It is on the CP/M 2.2, ZSDOS and CP/M 3 disks (and ZPM3's).

    NET                         the WiC64's firmware, network and address, then NET>
    NET GET url [name]          a file from the web to the disk
    NET GET url m:              the same, on another drive, with the address's name
    NET GET url [name] [T]      a text file: its lines end as CP/M's do
    NET TYPE url                show it
    NET TERM host port          a terminal; without a port 23, telnet's
    NET BBS                     choose one from a list
    NET TIME                    the time from the network
    NET TIME SET [+h[:mm]]      ... and the clock set by it

    NET>get example.com/files/game.com
    GAME.COM: 96 records

- **Upper and lower case**: many web servers care, and CP/M makes a command line upper
  case. So after `NET` all letters become small, and `^` before one keeps it
  big: `NET GET host/^READ^ME.TXT`. At `NET>` everything stays as you type it.
- `http://` can be left out; `https://` works too: the WiC64 does it.
- Without a name, the file gets the end of the address, cut to 8 and 3 characters;
  other characters than letters and digits become `-`. An old file of the same name is replaced.
- CP/M files are whole records of 128 bytes: the rest of the last one is ^Z.
- **^C** stops, and the unfinished file goes.
- The WiFi's name and password are set once with the WiC64's own C64 programs; it
  remembers them.

## The clock

`NET TIME SET` puts the network's time into the C128's clock; on CP/M 3 and ZPM3 the
date as well (`DATE`, date stamps). CP/M 2.2 and ZSDOS keep no date, so there `TWCLOCK NET`
asks for time and date itself. On CP/M 3 it sets the system's clock too.

- **The time zone** is the WiC64's own setting. Its firmware adds one fixed offset and
  handles summer time by its own rule (seen in its source, clock.cpp; not tried on a real
  one), so it may be an hour off for part of the year. `+1`, `-1` or `-3:30` after either
  command corrects it, over midnight and New Year too.
- Just after power on the WiC64 has no network yet: both ask again for about 20 seconds.
  ^C stops that. Without a WiC64 they say so at once, and nothing is set.
- At each start: `SHELL=NET TIME SET` in CONFIG.INI's `[SYSTEM]` (CONFIG.md).

## BBSs from a list

`NET BBS` shows the boards of BBS.LST (user area 4) with a letter each; any other key
leaves. All of them answered on 2026-12-27; boards come and go. The list is text, a line
each, 22 at most, so change it with `VI`:

    host port text
    host port [R] text          as NET TERM's [R]
    ; a remark

RC-BOX is a CP/M 2.2 machine itself, with an RBBS from 1985. MODE CO80 before calling
gives the colours and frames.

![Black Flag's picture](pictures/bbs.png)

## The terminal

`^A Q` leaves, `^A E` turns the echo of your own typing on or off, `^A A` sends a ^A.

- **ANSI** sequences, as BBSs and Unix use them, become this terminal's: cursor,
  clearing, inserting and deleting lines, underline, reverse, colours (after MODE CO80).
  The screen has only one background, so text on a coloured one is shown reverse
  in that colour, and blocks and shades keep their own.
- Questions about the cursor and the terminal are answered: boards find ANSI by them.
- The PC's characters (frames, shades) are loaded for the call in colour mode, from
  CP437.FN1; your font comes back at the end. In monochrome mode, or without the file, the
  nearest ASCII is shown.
- Copy and paste work as everywhere (MODE MOUSE ON).
- `[E]` after the address: for servers that wait for whole lines and do not echo;
  shows what you type and sends CR LF.
- `[R]`: no translation, for a system that knows an ADM-3A or a Kaypro.
- Telnet's questions are answered: echo and character mode yes, the rest no.
- The cursor keys send ANSI's codes, and so do ^E ^X ^S ^D, the same keys in CP/M;
  `^A ^S` sends a real ^S. With `[R]` they go as they are.

Nothing is encrypted in the terminal: no SSH.

## In VICE

    x128 -userportdevice 23 ...

VICE's WiC64 uses the computer's own network, so NET works without setting
anything up. The user port has one device: with the WiC64, no RS-232.

## How it works

The Z80 does all of it from NET.COM; the BIOS has no part in it, so it costs no
memory. It works CIA2 itself: 8 data lines, PA2 for the direction, and a
handshake for every byte (PC2 from us, FLAG2 from the WiC64).

- A request is `R`, a command, 2 bytes of length and data; the answer a status, 2 bytes
  of length and data. NET GET uses the form with 4 bytes, `E`, for files over 64K.
- A file comes in pieces of 8K, and the WiC64 waits while the disk writes. It gives
  up after a second as a rule, so NET asks for 60 (command 2Dh). Its two timeouts
  each hold for only the next request, so asking for both would lose the first.
- The terminal asks for what has come (8K at most; VICE gives 240 bytes at a time)
  and looks at the keyboard between two characters.
- `tests/test_net.py` runs NET.COM on the host with a made-up WiC64 in
  `tests/z80run.c`.

Sources for the protocol: the WiC64 team's
[wic64-library](https://github.com/WiC64-Team/wic64-library) and
[firmware](https://github.com/WiC64-Team/wic64-firmware), and VICE's
`userport_wic64.c`. The code is ours.

**Seen in VICE only**, with the firmware version it imitates (2.1.0). No real WiC64 yet:
what to look for there is the handshake at the C128's speed and a slow disk.
