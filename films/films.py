"""The films: what is cut from which take, and what is said over it.

A scene is (take, from, to, lines, options): the seconds are the C128's, as
in takes.py. A line is a name in narration.txt, or (name, at): not before so
many seconds of the scene. Options: fast=n, that many times as fast (then
without the C128's sound); crop, the part of the picture (cut.py CROP); vol,
the C128's volume."""

RELEASE = "v0.9"                # the CP/M in the films, for their names and texts

TITLES = {
    'desk-accessories': 'The desk accessories',
    'introduction': 'What it can do',
    'the-console': 'The console',
    'copy-and-paste': 'Copy and paste',
    'commodore-disk': 'Commodore disks',
    'calling-a-bbs': 'Calling a BBS',
    'the-desktop': 'The desktop',
    'c-compiler': 'Programming in C',
    'bbc-basic': 'BBC BASIC',
    'the-clock': 'A clock for the shop window',
    'power-on': 'From power on to work',
    'games-and-music': 'Games and music',
}

FILMS = {
    'introduction': [
        ('OA', 1.7, 10, ['i1']),
        ('OA', 29.6, 37.5, ['i2']),
        ('race', 0, 7, ['i3']),
        ('CA', 94.9, 101, ['i4'], {'crop': 'f'}),
        ('DA', 45, 52, ['i5']),
        ('DG', 45, 53, []),
        ('PA', 37.2, 46.5, ['i6']),
        ('KA', 41.8, 50, ['i7']),
        ('NA', 35.6, 45, ['i8']),
        ('FA', 43.4, 52, ['i9']),
        ('HF', 40.5, 46.6, ['i10']),
        ('HG', 42, 46.5, []),
        ('YB', 36.8, 41.5, ['i11']),
        ('YA', 37.3, 42.3, []),
        ('TC', 43, 49.5, ['i12'], {'crop': 'f'}),
        ('OB', 5, 20, ['i13', ('i14', 13.8)]),
    ],
    'the-console': [
        ('race', 0, 15.5, ['d1', 'd2']),
        ('CA', 37.3, 46.8, ['d3']),
        ('CA', 49.5, 63.9, ['d4', 'd5']),
        ('CA', 66.5, 74.8, ['d6']),
        ('CA', 77.5, 87.5, ['d7'], {'crop': 'b'}),
        ('CA', 93, 103, ['d8'], {'crop': 'f'}),
        ('CB', 65.8, 79, ['d9', 'd10']),
        ('CB', 88, 97, ['d11']),
        ('CC', 47, 54, ['d12'], {'crop': 'f'}),
        ('CC', 76.5, 88, ['d13']),
        ('CD', 31, 55, [('d14', 6)]),
    ],
    'copy-and-paste': [
        ('PA', 30.2, 54, ['b1', ('b2', 8), ('b3', 13.5)]),
        ('PA', 55, 69, ['b4', 'b5']),
        ('PA', 69.5, 88.8, ['b6', ('b7', 7.2)]),
        ('PB', 34, 41.5, [('b8', 1.5)]),
        ('PB', 41.5, 59.8, ['b9', ('b10', 7.5), ('b11', 15.3)]),
        ('PB', 67.5, 93, ['b12', ('b13', 18)]),
        ('PC', 47, 56.2, ['b14']),
        ('PC', 66.3, 75.2, ['b15']),
    ],
    'commodore-disk': [
        ('KA', 30.2, 41.8, ['c1', 'c2']),
        ('KA', 41.8, 50, ['c3']),
        ('KA', 50, 57, ['c4']),
        ('KA', 57, 66.5, ['c5']),
        ('KA', 66.5, 82, ['c6', 'c7']),
        ('KA', 82, 99.8, ['c8']),
        ('KB', 61.2, 79, ['c9', 'c10']),
        ('C64', 3.2, 14, ['c11'], {'crop': 'c'}),
        ('C64', 27.2, 40, ['c12', 'c13'], {'crop': 'c'}),
    ],
    'calling-a-bbs': [
        ('NA', 26, 35.6, ['a1']),
        ('NA', 35.6, 49.5, ['a2', ('a3', 6.4)]),
        ('NA', 53.5, 62, ['a4']),
        ('NA', 65, 78, [('a5', 2)]),
        ('NB', 34.2, 44, ['a6']),
        ('NB', 82.5, 97, [('a7', 1.5)]),
        ('NC', 31.5, 46, ['a8']),
        ('NC', 54, 69.5, [('a9', 4)], {'fast': 1.35}),
        ('NC', 69.5, 80, ['a10']),
        ('NC', 88, 96, ['a11'], {'crop': 'f'}),
    ],
    'the-desktop': [
        ('DA', 31.2, 45, ['e1', 'e2']),
        ('DA', 45, 61, ['e3', ('e4', 7.2)]),
        ('DF', 41, 56.5, [('e5', 1)]),
        ('DC', 42.5, 48.5, [('e10', 1)]),
        ('DC', 59.8, 66.4, ['e11'], {'crop': 'f'}),
        ('DD', 44, 55.6, ['e12', 'e13']),
        ('DD', 63, 70, ['e14']),
        ('DG', 41.5, 48, ['e15']),
        ('DG', 48, 58, ['e16']),
        ('DG', 60.3, 75.3, ['e17'], {'fast': 1.3}),
    ],
    'desk-accessories': [
        ('DB', 41, 56.8, [('e6', 5)]),
        ('DB', 61, 76.5, [('e7', 4)]),
        ('DE', 47.5, 61, ['e8', 'e9']),
        ('DH', 48.5, 60, ['e18']),
        ('DH', 67.5, 81, ['e19']),
        ('DI', 48.8, 55.8, ['e20']),
        ('DJ', 49.6, 61, ['e21']),
        ('DI', 64.2, 73, ['e22']),
    ],
    'c-compiler': [
        ('FA', 30.2, 43.4, ['f1', 'f2']),
        ('FA', 43.4, 52, ['f3']),
        ('FA', 56, 73, ['f4'], {'fast': 4}),
        ('FA', 73.5, 80, ['f5']),
        ('FA', 89, 96.5, ['f6']),
        ('FA', 98, 140, [], {'fast': 8}),
        ('FA', 140, 147, ['f7']),
        ('FD', 36.5, 44.5, ['f8']),
        ('FD', 49, 64, ['f9']),
        ('FD', 118, 128, [], {'fast': 2}),
        ('FB', 98.6, 107.6, ['f11'], {'crop': 'w'}),
        ('FE', 103, 115.5, [('f12', 0.8)], {'crop': 'w'}),
        ('FC', 101, 309, ['f13', 'f14'], {'fast': 14, 'crop': 'f'}),
    ],
    'bbc-basic': [
        ('HA', 28, 43.5, ['g1', 'g2']),
        ('HA', 45.5, 60, ['g3', 'g4'], {'fast': 1.4}),
        ('HA', 62.2, 70, []),
        ('HB', 36, 54, ['g5'], {'fast': 1.8}),
        ('HB', 57, 65, [('g6', 2.5)]),
        ('HF', 33.5, 45, ['g7']),
        ('HF', 54, 63.5, []),
        ('HE', 36, 50.5, ['g8', 'g9']),
        ('HG', 43.5, 50, ['g10']),
        ('HD', 36.3, 48.5, ['g11'], {'vol': 0.6}),
        ('HC', 34, 130, ['g12'], {'fast': 12, 'crop': 'f'}),
        ('HH', 35.2, 42, ['g13']),
    ],
    'the-clock': [
        ('NC', 79.8, 85.5, ['k1']),
        ('TG', 38.5, 47, ['k2'], {'crop': 'f'}),
        ('TB', 33, 58, ['k3', ('k4', 11), ('k5', 18)], {'crop': 'f'}),
        ('TC', 37, 61, ['k6', ('k7', 10), ('k8', 17)], {'crop': 'f'}),
        ('TD', 34, 45, ['k9'], {'crop': 'f'}),
        ('TF', 47.5, 58, ['k10'], {'crop': 'f'}),
        ('TE', 33, 44, ['k11'], {'crop': 'f'}),
        ('CC', 41.5, 49.5, ['k12'], {'crop': 'f'}),
        ('TF', 58, 71, [('k13', 1.5)], {'crop': 'f'}),
    ],
    'power-on': [
        ('OA', 0.7, 20, ['o1', 'o2', ('o3', 14.8)]),
        ('OA', 29.6, 37.5, ['o4']),
        ('OA', 37.5, 41, []),
        ('OA', 41, 139, ['o5'], {'fast': 14}),
        ('OB', 5, 21, ['o6', 'o7']),
        ('OB', 43.2, 59, [('o8', 1)]),
        ('OB', 61, 68.5, []),
        ('OC', 26, 53.5, [('o9', 2.5), 'o10', ('o11', 18)]),
    ],
    'games-and-music': [
        ('YA', 34.5, 53.5, ['y1', 'y2', ('y3', 12)]),
        ('YB', 34.5, 58, ['y4', ('y5', 9)]),
        ('HG', 40, 51.5, ['y6']),
        ('FE', 103, 116.5, ['y7'], {'crop': 'w'}),
        ('YC', 31.5, 61.5, ['y8', ('y9', 18.7)], {'vol': 0.6}),
        ('HD', 36.3, 51.5, ['y10'], {'vol': 0.7}),
    ],
}

# For YouTube (describe.py): what the film is about, and its chapters: the
# number of the scene each begins with, and its name.
ABOUT = {
    'introduction': (
        "A Commodore 128 from 1985, and a new CP/M for it: five times as fast on the screen as Commodore's own, "
        "with colour, a desktop, copy and paste, Commodore disks as drives, the Internet, C and BASIC.",
        [(0, "A new CP/M"), (2, "Speed and colour"), (4, "The desktop, copy and paste"),
         (7, "Commodore disks and the Internet"), (9, "C and BASIC"), (12, "Games and a clock"),
         (15, "How to start it")]),
    'the-console': (
        "The 80-column screen of the Commodore 128 under CP/M: more than 1300 characters a second, sixteen colours, "
        "smooth scrolling, four character sets, pictures, and one clipboard for all programs.",
        [(0, "Next to Commodore's CP/M"), (1, "Attributes, codes, smooth scrolling"), (3, "Characters and 40 columns"),
         (5, "Pictures by printing"), (6, "Fonts, drive lights"),
         (8, "Pictures of the screen"), (10, "The clipboard")]),
    'copy-and-paste': (
        "Mark text with the mouse and paste it: on this Commodore 128 that works in every CP/M program, even in "
        "those from the seventies.",
        [(0, "Copy a command and run it"), (1, "A word by double click"), (2, "In the editor"),
         (3, "Several lines into a new file"), (5, "In a program from the seventies"),
         (6, "Between the calculator and the notepad")]),
    'commodore-disk': (
        "A disk from a Commodore 64 becomes a CP/M drive: every CP/M program can read its files and write new ones, "
        "and a Commodore 64 reads them. For the 1541, 1571 and 1581.",
        [(0, "A Commodore 64's disk"), (1, "It becomes drive K:"), (4, "Writing to it"),
         (6, "On the desktop"), (7, "Back in a Commodore 64")]),
    'calling-a-bbs': (
        "A Commodore 128 calls today's bulletin boards from CP/M, with a WiC64 on the user port. It also reads the "
        "web, saves files, and asks the Internet for the time.",
        [(0, "Choosing a board"), (1, "Black Flag"), (2, "Your own list, The Pharcyde"),
         (4, "RC-BOX, and one just for fun"), (6, "Reading the web, saving a file"),
         (8, "The time from the Internet")]),
    'the-desktop': (
        "TWDESK, a desktop for CP/M on the Commodore 128: windows, icons, folders and a trash can, with a mouse or "
        "with the keys alone.",
        [(0, "Windows and icons"), (1, "Copying a file"), (2, "The trash"), (3, "Pictures"), (5, "Icons or a list"),
         (7, "Without a mouse")]),
    'desk-accessories': (
        "Small programs that run on top of the desktop, on a Commodore 128 with CP/M: a calculator, a notepad, "
        "a character map, a calendar, a control panel, key caps, sounds and a puzzle.",
        [(0, "Calculator"), (1, "Notepad"), (2, "Characters"), (3, "Calendar"), (4, "Control panel"),
         (5, "Key caps and sounds"), (7, "Puzzle")]),
    'c-compiler': (
        "Programming in C on a Commodore 128: BDS C, a classic from 1979, with a menu and a vi editor around it. "
        "A mistake is found and corrected, and there are examples to learn from.",
        [(0, "The menu and the editor"), (2, "Compiling, and a mistake"), (4, "Correcting it"), (7, "Help and examples"),
         (10, "Life and Snake"), (12, "The Mandelbrot set")]),
    'bbc-basic': (
        "BBC BASIC (Z80) by R. T. Russell on a Commodore 128, and why it is good: loops, named procedures, and a "
        "Z80 assembler inside. With games, music and pictures.",
        [(0, "Loops"), (1, "Procedures"), (3, "The assembler inside"), (5, "How much faster?"), (7, "Menus and a curve"),
         (9, "Music"), (10, "The Mandelbrot set")]),
    'the-clock': (
        "A clock for the shop window, on a Commodore 128: a landscape through the four seasons, day and "
        "night, with the real moon. The time comes from the Internet.",
        [(0, "The time from the Internet"), (2, "Spring"), (3, "Summer"), (4, "The cat"), (5, "With hands"),
         (6, "Winter"), (8, "Day and night")]),
    'power-on': (
        "How CP/M starts on a Commodore 128: from one disk, from the RAM disk, or as a single program, and how to "
        "set it up as you like it.",
        [(0, "Starting from the disk"), (2, "The RAM disk"), (4, "CP/M as one program"), (7, "Settings")]),
    'games-and-music': (
        "Games and music under CP/M on a Commodore 128: falling blocks, a word game, Snake in BASIC and in C, "
        "sounds, and some Beethoven.",
        [(0, "Falling blocks"), (1, "A word game"), (2, "Snake in BASIC"), (3, "Snake in C"), (4, "Sounds"),
         (5, "Beethoven")]),
}

# The speed comparison: (take, when its text begins), ours and Commodore's.
# Not in takes.py: it needs Commodore's CP/M disk (README.md).
RACE = ("race-new", 23.55), ("race-commodore", 210.41)
