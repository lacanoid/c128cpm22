# Planned films for v0.9

Five scripts (2026-12-29), about two minutes each, with the usual first and last screens. Nothing is recorded yet.
"A" and "B" are the two voices, which change from line to line. When a film is made its lines go to narration.txt, what is
typed to takes.py, and the scenes to films.py, with ABOUT for YouTube.

## 1. drawing: "Pictures, 1982 style"

GSX, GSXDRAW and DR Graph. To prepare: MODE CO80, the mouse, a picture HOUSE.DRW with five elements or so, and the
example graph SPEED on a disk with DR Graph.

| | On the screen | Said |
| --- | --- | --- |
| 1 | CKGSX, the filled boxes, the count running | A: How do you draw on a computer that knows only text? In 1982, Digital Research had an answer. |
| 2 | the string art, then the bars | B: It is called GSX. A program says "line", or "circle", and a driver draws it, on any computer. |
| 3 | the boxes again | A: This is our driver, for the Commodore 128. Six hundred and forty dots across, in sixteen colours. |
| 4 | the same | B: Its two processors share the work. The Z 80 runs the program, and the 8502 fills the boxes. |
| 5 | GSXDRAW, its Main Menu; Create, Add, Circle, by mouse | A: And this is GSXDRAW. You choose from a menu, and draw with the mouse. |
| 6 | Bar, Lines, Text: a house with a name (the redraws shown faster) | B: Bars, lines, polygons, and text in eight sizes. |
| 7 | Edit: Select, Move; then Change, Color | A: Everything you draw stays a thing of its own. So you can move it later, or give it another colour. |
| 8 | Copy, Scale | B: Or copy it, and make the copy smaller. Now there are two houses. |
| 9 | Save, Exit, TWDESK: a double click on HOUSE.DRW, the pencil | A: Save it, and it is a file on your desktop. A double click opens it again. |
| 10 | DR Graph: Recall SPEED, 9 | B: Old programs draw, too. This is DR Graph, from Digital Research. It never knew a Commodore 128. |
| 11 | the bars of five systems | A: Here it compares five versions of CP/M. The long bar is ours. |
| 12 | CKGSX M: a few lines by hand | B: The driver and GSXDRAW are on the disk. For DR Graph, bring your own copy. |

## 2. the-web: "The web, on a Commodore 128"

TWWW, with VICE's WiC64 and our proxy. Pages that are still there next year, and none that shows the caller's address.

| | On the screen | Said |
| --- | --- | --- |
| 1 | `TWWW`, the start page | A: This is a web browser. On a computer from 1985, with 128 kilobytes. |
| 2 | G, an encyclopedia's address, the page comes in | B: It shows the web of today. This page is from an encyclopedia, a second ago. |
| 3 | SPACE, SPACE, B | A: Text, headings and links, in colour. The space bar turns the page. |
| 4 | TAB from link to link, RETURN, DEL | B: TAB goes to the next link, RETURN follows it, and DEL goes back. |
| 5 | the mouse: a click on a link, the right button | A: Or just click. The right button takes you back. |
| 6 | a search page: the field, some words, RETURN | B: Forms work, too. So you can search for something. |
| 7 | the results, one of them opened | A: Like a question that was hard to answer in 1985. |
| 8 | a picture: C128, WiC64, a second computer, drawn as text | B: How can it do that? A small WiFi board is on the user port. And another computer makes the pages small. |
| 9 | the same | A: That one speaks to the modern web, with all its scripts and secret codes. The 128 gets what is worth reading. |
| 10 | GitHub: this project's page in TWWW | B: The helper is a small program of ours, free as well. It runs on your own computer. |
| 11 | MODE CO40, a page | A: It works in forty columns, too, for large letters. |
| 12 | Q, `NET TYPE` of a text | B: No pictures yet, and no passwords, please. But for reading, it is surprisingly nice. |

## 3. short-ways: "Less typing"

Function keys, OPEN, SET and SHOW, COMPILE. To prepare: PIP HELLO.ASM with one mistake in it, LETTER.TXT.

| | On the screen | Said |
| --- | --- | --- |
| 1 | an empty `A>`; F1: DIR | A: CP/M is all about typing. So let us type less. |
| 2 | F3, then HELP | B: F 1 shows the disk. F 3 shows it with sizes. And the HELP key does what it says, at last. |
| 3 | `SET KEY F5=TYPE LETTER.TXT^M`, then F5 | A: You can give a key any text you like. Here, a whole command. |
| 4 | F5 | B: One press, and it runs. It works in every program, because the program thinks that you are typing. |
| 5 | `OPEN LETTER.TXT`: vi | A: With OPEN, you don't have to know which program goes with a file. A letter opens in the editor. |
| 6 | :q, `OPEN COLOURS.BBC` from user area 5 | B: A BASIC program starts in BASIC. |
| 7 | `OPEN CWORDLE`: 40 columns ([RUN]) | A: And a game is found wherever it is. This one even asks for large letters. |
| 8 | `SHOW TERM` | B: How was that setting called? Now there are two words to remember. SHOW, and SET. |
| 9 | `SET COLOR YELLOW,BLUE`, `SET FONT GREEK`, `SET FONT DEFAULT` | A: SET COLOR. SET FONT. SET MOUSE. They know who does the work. |
| 10 | `SHOW MEM` | B: And SHOW MEM draws a map of your memory. |
| 11 | `COMPILE HELLO.ASM`: it stops at the mistake | A: From source to program used to be three commands. Now it is one. It stops where the mistake is. |
| 12 | vi, corrected; `COMPILE HELLO`, `HELLO` | B: Correct it, compile it again, and there is your program. |
| 13 | SETUP, or CONFIG.INI in vi, the [KEYS] part | A: All your keys and settings are in one text file. The computer reads it each time it starts. |

## 4. disks-and-paper: "Copy a disk, print a picture"

DUP and print screen. The printer is VICE's MPS-801, its paper as a picture (its output file).

| | On the screen | Said |
| --- | --- | --- |
| 1 | `DUP COPY A: B:`, its question, Y | A: How old are your floppy disks? Then perhaps it is time for a copy. |
| 2 | the copy (shown faster) | B: DUP copies a whole disk. The new one need not even be formatted. DUP does that, too. |
| 3 | its end, `DUP COMPARE A: B:` | A: And it can tell you if the two are really the same. |
| 4 | `DUP COPY A: A:`, "put in the other disk" | B: Only one drive? Then the RAM disk keeps the data while you change disks. |
| 5 | the wrong disk in, it says so | A: And if you put in the wrong one, it notices. |
| 6 | `DUP VERIFY` of a Commodore 64's disk in a 1541 | B: It copies Commodore disks as well. And it checks if a disk can still be read. All of it. |
| 7 | TWCLOCK or CKTERM's picture, C= P | A: Now for paper. Any program, any screen. Press the Commodore key and P. |
| 8 | `SHOT PLOT`, the printer's paper growing | B: SHOT PLOT sends it to the printer. Dot by dot, as in the old days. |
| 9 | the paper: the picture in greys | A: Sixteen colours become shades of grey. On a Commodore printer, or an Epson. |
| 10 | a directory on the screen; `SHOT PRINT`, the paper | B: If it is only text, SHOT PRINT is much quicker. |
| 11 | both sheets, side by side | A: Hang it on the wall. Nobody else has one. |

Before filming: how VICE writes the MPS-801's paper to a file.

## 5. whats-new-0.9: "What is new in 0.9"

One minute and a half, from the takes of the other four and two of its own, so it is cut last.

| | On the screen | Said |
| --- | --- | --- |
| 1 | a cold boot to the desktop | A: CP/M for the Commodore 128 has a new version. Here is what's new. |
| 2 | TWWW, a page | B: A web browser. Really. |
| 3 | GSXDRAW, a circle grows | A: A drawing program, with a mouse. |
| 4 | DR Graph, a pie | B: And Digital Research's own DR Graph draws your charts. |
| 5 | F1, F3, HELP | A: Function keys that do something. |
| 6 | `OPEN LETTER.TXT` | B: OPEN finds the right program for a file. |
| 7 | DUP, faster | A: DUP copies whole disks, even with a single drive. |
| 8 | the MPS-801's paper | B: Your screen, on paper. |
| 9 | TWDESK, the icons of user areas 0, 2 and 5 | A: The programs have got their own little icons. A pencil, a clock, and an owl. |
| 10 | user area 6, a demo starts and comes back | B: And there is a folder full of demos. Start with those. |
| 11 | a cold boot with SET=NET, `DATE` | A: The clock can set itself from the Internet. |
| 12 | the desktop | B: Download it, try it, and tell us what is still missing. |

## Other ideas

- **Two processors, one computer**: how the Z80 and the 8502 share the work: the disk, the screen, the boxes with and
  without the 8502 side by side. For those who like to know.
- **CP/M 2.2 or 3?** The two disks next to each other: speed, room for programs, the clock, drive K:.
- **A new language**: HZ/M, with a small program from its text to its machine code. Best after more of our programs are in it.
