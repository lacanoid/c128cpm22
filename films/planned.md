# Planned films

The five for v0.9 are made (2026-12-29): drawing, the-web, short-ways, disks-and-paper, whats-new-0.9. Their lines are
in narration.txt, the scenes in films.py.

## With each release

- **The introduction** (`introduction`, 3 to 4 minutes): its takes recorded again, its lines looked through, a scene or
  two of what is new.
- **The changelog as a film** (the user's idea, 2026-12-29): "What is new in N", from that version's part of CHANGELOG.md.
  `whats-new-0.9` is the first and the pattern: a short line to each thing, scenes from the release's other films.

## For v0.10 (written 2026-12-30, not recorded)

When they are recorded, the lines go to narration.txt, the scenes to films.py, with `RELEASE = "v0.10"`; takes and lines that say
SHOT become SCREEN (takes.py CC, UD, UF; narration u8, u10).

**What is new in 0.10** (`whats-new-0.10`, a minute and a half)

| | Voice | Said | Seen |
| --- | --- | --- | --- |
| v1 | George | CP/M for the Commodore 128 has a new version. The wheel has turned. | CKTERM's low-res page: the Wheel of Fortune turns |
| v2 | Alice | It speaks other computers' languages now. This program thinks it is on an Amstrad. | `TERM CPC CKOPS` |
| v3 | George | The drawing program has learned some manners. You choose a picture from a list. | GSXDRAW, Recall: the file dialog, by mouse |
| v4 | Alice | And there are eleven to begin with. | HOUSE, SPACE, CITY, BALLOONS, a second or two each |
| v5 | George | It asks before you lose one. | Quit with a changed picture: the question |
| v6 | Alice | No Commodore 128 at hand? The same disks start on a Mac, or on Linux, in a terminal window. | cpm128 in iTerm2: TWDESK, mouse and all |
| v7 | George | Commodore files show what they are. | DIR of `K:` with .SEQ, .PRG |
| v8 | Alice | The clock has gone to the fair. | TWCLOCK by day, then at night with the lit wheel |
| v9 | George | And for those with a real 128, there is a small program that asks: does it all work? | REPORT on the diagnostics disk, its first page |
| v10 | Alice | If you have one, please run it. We would love to know. | REPORT.TXT, then the address |

**Other people's programs** (`other-programs`, two minutes)

| | Voice | Said | Seen |
| --- | --- | --- | --- |
| t1 | George | CP/M ran on hundreds of computers. The programs were the same. The screens were not. | a program for a VT52 without TERM: stray letters all over |
| t2 | Alice | Each terminal had its own secret codes. To clear the screen, or to move the cursor. | the same line of codes, big, in the text viewer |
| t3 | George | So this is what you got, with a program from next door. | the garbled screen again, closer |
| t4 | Alice | Put one word in front of it. Term, and the name of the machine. | `TERM VT52 ...`: the same program, right |
| t5 | George | The Amstrad, with its windows and colours. | `TERM CPC` |
| t6 | Alice | The Heathkit, the MSX, and the VT 100, that everybody copied later. | `TERM H19`, `TERM MSX`, `TERM ANSI` |
| t7 | George | How does it work? It listens in on every letter on its way to the screen. | HELP TERM |
| t8 | Alice | And translates while it goes past. It costs a tenth of a millisecond a letter. | CKOPS timing the same screen with and without |
| t9 | George | When the program ends, the translator goes home, too. | back at `A>` |
| t10 | Alice | So keep those old disks. Some of them just learned to speak Commodore. | XDIR of a disk of programs |

**The same disk, on a Mac** (`on-a-mac`, two minutes; filmed from cpm128's own pictures, not from the Mac's screen)

| | Voice | Said | Seen |
| --- | --- | --- | --- |
| n1 | George | This is not a Commodore 128. | TWDESK in a terminal window |
| n2 | Alice | It is a terminal window, on a Mac. The disk inside is the real one. | the window, and the command that started it |
| n3 | George | The Z80 is simulated, and so is the video chip. The rest is the same CP/M, letter by letter. | the prompt, DIR |
| n4 | Alice | It doesn't wait for a drive. So a compiler that took a minute is done before you look up. | COMPILE HELLO.C |
| n5 | George | The mouse works. | TWDESK: windows, a file dragged to the trash |
| n6 | Alice | And so does drawing, point by point. | GSXDRAW, a polygon |
| n7 | George | We use it to test our own programs. A script types, clicks, and looks at the screen. | a script beside what it does |
| n8 | Alice | It found two bugs on its first day. | the changelog's lines |
| n9 | George | You can put your own files on the disk, edit them there, and take them back to the 128. | cpmimg put, then the file in VI |
| n10 | Alice | Or just look around, before you find a 128. | the desktop again |

The introduction gets v2 and v3's scenes instead of WC's second one, and the new card and clock.

## Other ideas

- **Two processors, one computer**: how the Z80 and the 8502 share the work: the disk, the screen, the boxes with and
  without the 8502 side by side. For those who like to know.
- **CP/M 2.2 or 3?** The two disks next to each other: speed, room for programs, the clock, drive K:.
- **A new language**: HZ/M, with a small program from its text to its machine code. Best after more of our programs are in it.
