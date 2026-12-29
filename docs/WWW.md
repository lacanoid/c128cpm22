# TWWW: a web browser

`TWWW` shows today's web pages as text in colour, with links and forms, on CP/M
2.2 and CP/M 3, in 80 or 40 columns. It needs a WiC64 on the user port
(docs/NETWORK.md), or VICE's (`-userportdevice 23`), and a **proxy**: a program
on another computer that fetches the pages, understands HTTPS and HTML, and lays
them out for our screen. The C128 only shows what it gets.

    TWWW                    the start page
    TWWW text.npr.org       a page

The proxy is [cbmproxy](https://github.com/lacanoid/cbmproxy), a project of its own
in Python that needs nothing else. It is meant for other computers, too. It fetches nothing
inside your home and answers only computers there. TWWW finds it by a
line in CONFIG.INI (user area 14, or 0):

    [NET]
    PROXY=192.168.1.10:8064

Without the line it is 127.0.0.1:8064, which is right for VICE with the proxy
on the same computer.

| Key | |
| --- | --- |
| TAB, cursor keys | the next or the last link, field or button |
| RETURN | follow, type into the field, press |
| DEL | back (16 pages, each at its old place) |
| SPACE, B, <, > | a screen on, back; the first, the last |
| G, H, R | an address; the start page; load again |
| ?, Q | the keys; quit |

In a field RETURN sends the form and TAB only goes on. The mouse: a click
follows a link or is the key in the bottom row, the arrows at the top right turn
the screens, the right button goes back.

The proxy sees everything that is read or typed, and between it and the C128
nothing is encrypted: use your own, on your own network, and type no passwords.

## How it works

- A page is a number of screens of 23 rows. One request brings as many as fit
  into memory (24K, about 20 screens). The first is shown when it is there; the
  others come in while nothing else happens, and a key interrupts that.
- A screen that is not in memory is asked for by the page's name and its number;
  the proxy keeps the last 100 pages.
- The format (its FORMAT.md, version 1) has styles, not colours, and a table of
  the places on each screen. `styles` in twww.hz says what a style looks like.
- All of it is in the program; nothing is in the BIOS.

Tests: `tests/test_twww.py` runs it on the host's Z80 with a made-up VDC and a
small proxy. Seen in VICE; not tried with a real WiC64.

Not there: pictures, packing, bookmarks, saving a page, pages in the REU.
