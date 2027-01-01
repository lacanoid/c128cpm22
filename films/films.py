"""The films: what is cut from which take, and what is said over it.

A scene is (take, from, to, lines, options): the seconds are the C128's, as
in takes.py. A line is a name in narration.txt, or (name, at): not before so
many seconds of the scene. Options: fast=n, that many times as fast (then
without the C128's sound); crop, the part of the picture (cut.py CROP); vol,
the C128's volume."""

RELEASE = "v0.11"               # the CP/M in the films, for their names and texts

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
    'drawing': 'Pictures, 1982 style',
    'the-web': 'The web, on a Commodore 128',
    'short-ways': 'Less typing',
    'disks-and-paper': 'Copy a disk, print a picture',
    'whats-new-0.9': 'What is new in 0.9',
    'whats-new-0.10': 'What is new in 0.10',
    'whats-new-0.11': 'What is new in 0.11',
    'other-programs': "Other people's programs",
    'on-a-mac': 'The same disk, on a Mac',
}

# As one would watch them (playlist.py): what it is, using it, disks, pictures, the net, programming, fun.
ORDER = ['introduction', 'whats-new-0.11', 'whats-new-0.10', 'whats-new-0.9', 'power-on', 'the-desktop', 'desk-accessories', 'copy-and-paste', 'short-ways',
         'commodore-disk', 'disks-and-paper', 'the-console', 'drawing', 'calling-a-bbs', 'the-web', 'c-compiler',
         'bbc-basic', 'other-programs', 'games-and-music', 'the-clock', 'on-a-mac']

FILMS = {
    'introduction': [                           # renewed with each release
        ('OA', 1.7, 11, ['j1']),
        ('OA', 29.6, 38, ['j2']),
        ('race', 0, 8, ['j3']),
        ('CA', 51, 58, ['j4']),
        ('LI', 46, 52.5, [], {'crop': 'f'}),
        ('XB', 44, 58, ['j5'], {'fast': 1.5}),
        ('DH', 48, 57, ['j6'], {'fast': 1.5}),
        ('DP', 44, 50, []),
        ('PA', 37, 46.5, ['j7']),
        ('SA', 76, 95, ['j8'], {'fast': 2.5}),
        ('LB', 97, 145, ['j9'], {'crop': 'f', 'fast': 7}),
        ('LA', 70, 82, ['j23'], {'crop': 'f', 'fast': 3}),
        ('LC', 146, 168, ['j26'], {'crop': 'f', 'fast': 4}),
        ('KA', 71, 97, ['j11', 'j12'], {'fast': 2.3}),
        ('UB', 184, 235, ['j13'], {'fast': 9}),
        ('UP', 0, 5, ['j14'], {'crop': 'p'}),
        ('NA', 30, 48, ['j15'], {'fast': 2}),
        ('WC', 47.5, 54, ['j16']),
        ('FA', 38, 53, ['j17'], {'fast': 2.5}),
        ('HF', 40.5, 46.5, ['j18']),
        ('SD', 143, 162, [], {'fast': 4}),
        ('YA', 36, 50, ['j19'], {'fast': 2.5}),
        ('LF', 63, 70, [], {'fast': 1.5}),
        ('LE', 62, 77, [], {'fast': 3}),
        ('QD', 43, 49.5, ['j24']),
        ('MA', 3, 9.8, ['j25'], {'crop': 'p'}),
        ('TH', 36, 40, ['j20'], {'crop': 'f'}),
        ('TI', 37, 41, [], {'crop': 'f'}),
        ('OB', 5, 21, ['j21', 'j22']),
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
    'drawing': [
        ('GA', 41, 50, ['q1'], {'crop': 'f'}),
        ('GA', 57.5, 72, ['q2'], {'crop': 'f', 'fast': 1.5}),
        ('GA', 73, 86, ['q3'], {'crop': 'f', 'fast': 1.4}),
        ('GA', 88.6, 97.4, ['q4'], {'crop': 'f'}),
        ('DA', 72, 84, ['q20'], {'crop': 'f', 'fast': 2}),
        ('DA', 84, 100, ['q21'], {'crop': 'f', 'fast': 3}),
        ('DA', 100, 203, [], {'crop': 'f', 'fast': 14}),
        ('DA', 213, 237, ['q22'], {'crop': 'f', 'fast': 5}),
        ('DA', 237, 249, ['q23'], {'crop': 'f', 'fast': 4}),
        ('DA', 252, 275, ['q24'], {'crop': 'f', 'fast': 3.5}),
        ('DA', 290, 299, ['q25'], {'crop': 'f', 'fast': 2.2}),
        ('DT', 0, 4.5, ['q26'], {'crop': 'p'}),
        ('DB', 50, 64, ['q27'], {'fast': 3.5}),
        ('DB', 94, 104, [], {'crop': 'f', 'fast': 3}),
        ('LB', 146, 164, ['q28'], {'crop': 'f', 'fast': 3.4}),
        ('LA', 114, 130, [], {'crop': 'f', 'fast': 5}),
        ('LB', 184, 190, ['q29'], {'crop': 'f', 'fast': 2}),
        ('LS', 0, 8, [], {'crop': 'p'}),
        ('LC', 86, 96, ['q30'], {'crop': 'f', 'fast': 1.7}),
        ('LC', 146, 168, [], {'crop': 'f', 'fast': 6}),
        ('LS', 8, 12, [], {'crop': 'p'}),
        ('GD', 56, 100, ['q10'], {'fast': 5}),
        ('GD', 110, 126, ['q11'], {'crop': 'f', 'fast': 2}),
        ('GE', 59, 92, ['q12'], {'crop': 'f', 'fast': 3.5}),
    ],
    'the-web': [
        ('WA', 27, 37, ['w1']),
        ('WA', 38, 53, ['w2'], {'fast': 1.5}),
        ('WA', 60, 75.5, ['w3'], {'fast': 1.5}),
        ('WA', 76, 87, ['w4']),
        ('WB', 38, 46, [('w5', 1.5)]),
        ('WB', 62, 67.5, []),
        ('WC', 37.5, 55.5, ['w6', ('w7', 11.5)]),
        ('WC', 57.5, 71, [], {'fast': 2}),
        ('WE', 29.5, 46.5, ['w8', 'w9']),
        ('WF', 28, 40, ['w10'], {'fast': 2}),
        ('WF', 58, 69, [], {'fast': 1.8}),
        ('WD', 39, 57, ['w11'], {'fast': 3.8, 'crop': 'w'}),
        ('WD', 57, 81, ['w12'], {'fast': 3, 'crop': 'w'}),
    ],
    'short-ways': [
        ('SA', 26.5, 34.5, ['s1']),
        ('SA', 36, 70, ['s2'], {'fast': 4}),
        ('SA', 75, 90, ['s3'], {'fast': 2}),
        ('SA', 88.2, 95.7, ['s4']),
        ('SB', 28, 44, ['s5'], {'fast': 1.9}),
        ('SB', 56.5, 87.5, ['s6'], {'fast': 3.8}),
        ('SB', 107.5, 137, ['s7'], {'fast': 3.7, 'crop': 'w'}),
        ('SC', 28, 42, ['s8'], {'fast': 2.2}),
        ('SC', 43, 65, ['s9'], {'fast': 3}),
        ('SC', 69.4, 81, ['s10'], {'fast': 1.8}),
        ('SD', 36.5, 78, ['s11'], {'fast': 5}),
        ('SD', 78, 97, [], {'fast': 3}),
        ('SD', 102.5, 156, ['s12'], {'fast': 8}),
        ('SD', 157, 164.5, [], {'fast': 1.5}),
        ('SE', 29, 51.5, ['s13'], {'fast': 3}),
    ],
    'disks-and-paper': [
        ('UA', 26, 36, ['u1']),
        ('UA', 36, 308, ['u2'], {'fast': 32}),
        ('UE', 26, 40, ['u3'], {'fast': 2.5}),
        ('UE', 296, 318, [], {'fast': 5}),
        ('UB', 27, 184, ['u4'], {'fast': 20}),
        ('UB', 184, 222, ['u5'], {'fast': 5}),
        ('UC', 26, 209, ['u6'], {'fast': 24}),
        ('UD', 48, 58, ['u7']),
        ('UD', 64, 90, [], {'fast': 3}),
        ('UP', 0, 7.5, ['u8'], {'crop': 'p'}),
        ('UP', 7.5, 15, ['u9'], {'crop': 'p'}),
        ('UF', 26, 48, ['u10'], {'fast': 2.5}),
        ('UQ', 0, 3.5, [], {'crop': 'p'}),
        ('UR', 0, 6, ['u11'], {'crop': 'p'}),
    ],
    'whats-new-0.9': [
        ('XA', 27, 34, ['x1']),
        ('WA', 41, 53, ['x2'], {'fast': 1.5}),
        ('WC', 47.5, 55, []),
        ('GB', 97, 121, ['x3'], {'crop': 'f', 'fast': 4}),
        ('GB', 160, 199, [], {'crop': 'f', 'fast': 5}),
        ('GD', 110, 126, ['x4'], {'crop': 'f', 'fast': 2}),
        ('SA', 28, 50, ['x5'], {'fast': 3.3}),
        ('SB', 57, 87, ['x6'], {'fast': 4}),
        ('UB', 184, 260, ['x7'], {'fast': 9}),
        ('UD', 69, 89, ['x8'], {'fast': 5}),
        ('UP', 1, 8, [], {'crop': 'p'}),
        ('XB', 44, 58, ['x9'], {'fast': 1.5}),
        ('XB', 68, 78, ['x10']),
        ('XC', 23, 33, ['x11'], {'fast': 1.5}),
        ('GA', 88.6, 96, ['x12'], {'crop': 'f'}),
    ],
    'whats-new-0.11': [
        ('LI', 46, 53, ['z1'], {'crop': 'f'}),
        ('LA', 70, 86, ['z2'], {'crop': 'f', 'fast': 3}),
        ('LA', 108, 130, ['z3'], {'crop': 'f', 'fast': 3.6}),
        ('LB', 97, 145, ['z4'], {'crop': 'f', 'fast': 9}),
        ('LB', 184, 190, ['z5'], {'crop': 'f', 'fast': 1.1}),
        ('LS', 0, 8, [], {'crop': 'p'}),
        ('LC', 86, 96, ['z6'], {'crop': 'f', 'fast': 2.4}),
        ('LC', 146, 168, ['z7'], {'crop': 'f', 'fast': 4.5}),
        ('LC', 225, 241, [], {'crop': 'f', 'fast': 5}),
        ('LS', 8, 12, [], {'crop': 'p'}),
        ('LG', 87, 97, ['z8'], {'crop': 'f', 'fast': 1.45}),
        ('LG', 69, 84, [], {'crop': 'f', 'fast': 3.5}),
        ('LD', 50, 75, ['z9'], {'fast': 6}),
        ('LE', 60, 78, ['z10'], {'fast': 4}),
        ('LF', 44, 58, ['z12'], {'fast': 2.3}),
        ('LF', 63, 72, ['z13'], {'fast': 2}),
        ('LH', 49, 73, ['z14'], {'fast': 4}),
        ('TH', 36, 46, ['z15'], {'crop': 'f', 'fast': 2}),
        ('TI', 37, 42, ['z16'], {'crop': 'f'}),
    ],
    'whats-new-0.10': [
        ('CA', 98.5, 105.5, ['v1'], {'crop': 'f'}),
        ('QD', 42.5, 52.7, ['v2']),
        ('GF', 86, 98, ['v3'], {'crop': 'f', 'fast': 1.6}),
        ('GG', 48, 51, ['v4'], {'crop': 'f'}),
        ('GG', 99, 102, [], {'crop': 'f'}),
        ('GG', 150, 153, [], {'crop': 'f'}),
        ('GG', 217, 220, [], {'crop': 'f'}),
        ('GF', 149, 156, ['v5'], {'crop': 'f'}),
        ('MA', 1, 9.8, ['v6'], {'crop': 'p'}),
        ('KA', 62, 75, ['v7'], {'fast': 1.8}),
        ('TH', 36, 41.5, ['v8'], {'crop': 'f'}),
        ('TI', 37, 43, [], {'crop': 'f'}),
        ('XR', 29, 60, ['v9'], {'fast': 3.5}),
        ('XR', 109, 116, ['v10']),
    ],
    'other-programs': [
        ('QG', 29, 37.5, ['t1']),
        ('QA', 32.5, 48, [('t2', 4.8), 't3']),
        ('QB', 32, 42.5, ['t4'], {'fast': 1.3}),
        ('QB', 42.5, 61, ['t5'], {'fast': 1.5}),
        ('QC', 32, 46.5, [('t6', 5.6)], {'fast': 1.3}),
        ('QD', 32, 42.5, [], {'fast': 2}),
        ('QD', 42.5, 52.8, ['t7']),
        ('QE', 46, 58, ['t8']),
        ('QF', 29.8, 44, ['t9', 't10']),
        ('QB', 61, 70, ['t11']),
        ('QG', 32.5, 39, ['t12']),
    ],
    'on-a-mac': [
        ('MA', 1, 9.8, ['n1', 'n2'], {'crop': 'p'}),
        ('MB', 1, 11.9, ['n3'], {'crop': 'p', 'fast': 1.4}),
        ('MB', 11.9, 23.5, ['n4'], {'crop': 'p'}),
        ('MC', 1, 8.7, ['n5'], {'crop': 'p', 'fast': 1.2}),
        ('MC', 8.7, 17.5, ['n6'], {'crop': 'p'}),
        ('MD', 1, 12.5, ['n7'], {'crop': 'p'}),
        ('ME', 1, 11.8, ['n8'], {'crop': 'p'}),
        ('MF', 1, 9.7, [('n9', 2)], {'crop': 'p'}),
        ('MG', 1, 13.3, ['n10'], {'crop': 'p', 'fast': 1.3}),
        ('MG', 13.3, 22.6, ['n11'], {'crop': 'p'}),
        ('MA', 4, 9.5, ['n12'], {'crop': 'p'}),
    ],
}

# For YouTube (describe.py): what the film is about, and its chapters: the
# number of the scene each begins with, and its name.
ABOUT = {
    'introduction': (
        "A Commodore 128 from 1985, and a new CP/M for it: five times as fast on the screen as Commodore's own, "
        "with colour, a desktop, copy and paste, Commodore disks as drives, the Internet, C and BASIC.",
        [(0, "A new CP/M"), (2, "Speed and colour"), (5, "The desktop, copy and paste"), (10, "Drawing and charts"),
         (13, "Commodore disks, copies, paper"), (16, "The Internet"), (18, "C, BASIC, assembler"), (21, "Games, and other computers' programs"),
         (25, "On a Mac, and a clock"), (28, "How to start it")]),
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
    'drawing': (
        "Graphics under CP/M on a Commodore 128: GSX, Digital Research's graphics system of 1982, with a driver for the "
        "C128's 80-column chip; GSXDRAW, a drawing program with menus and a mouse; GSXPLOT, a plotter; and DR Graph, unchanged from the 1980s.",
        [(0, "What GSX is"), (4, "Drawing a house"), (7, "A copy, a file, black and white"), (12, "From the desktop, zoom, a web browser"), (18, "A plotter, and DR Graph")]),
    'the-web': (
        "A web browser for CP/M on a Commodore 128. It uses a WiC64 (WiFi on the user port) and cbmproxy, a small free "
        "program on another computer: https://github.com/lacanoid/cbmproxy",
        [(0, "The first page"), (3, "Links"), (6, "Searching"), (8, "How it works"), (11, "Forty columns")]),
    'short-ways': (
        "Shorter ways to work with CP/M on a Commodore 128: function keys, OPEN, SHOW and SET, and COMPILE.",
        [(0, "Function keys"), (4, "OPEN"), (7, "SHOW and SET"), (10, "COMPILE")]),
    'disks-and-paper': (
        "Copying whole disks with one drive or two, and printing the screen on a Commodore printer, under CP/M on a "
        "Commodore 128.",
        [(0, "Two drives"), (4, "One drive"), (7, "Print the screen"), (11, "As text")]),
    'whats-new-0.11': (
        "New in version 0.11 of CP/M for the Commodore 128: a better drawing program that saves pictures for today's web browsers, "
        "a plotter for functions and landscapes, a Tektronix terminal, mines, solitaire and falling blocks, and more.",
        [(0, "Strength"), (1, "Drawing, and a calculator on top"), (4, "For a web browser"), (6, "The plotter"), (9, "A Tektronix terminal"),
         (11, "Mines, solitaire, falling blocks"), (15, "The desktop, a castle clock")]),
    'whats-new-0.10': (
        "New in version 0.10 of CP/M for the Commodore 128: programs made for other computers' screens, a drawing program with "
        "file dialogs and pictures, the same disks on a Mac or on Linux, and more.",
        [(0, "The wheel has turned"), (1, "Speaking Amstrad"), (2, "Drawing"), (8, "On a Mac; Commodore files"), (10, "A new clock"),
         (12, "Do you have a real 128?")]),
    'other-programs': (
        "CP/M programs for other computers show stray letters on a Commodore 128, as each screen had its own codes. TERM translates "
        "them: for the Amstrad CPC and PCW, MSX, Heathkit H19, VT52, VT100 and ANSI. Seen here: cpmtris by Russell Marks and the "
        "editor TE by Miguel I. Garcia Lopez, both free software.",
        [(0, "Same programs, other screens"), (2, "TERM"), (4, "An editor for the Amstrad"), (7, "Windows and colours"),
         (8, "The others, and how it works")]),
    'on-a-mac': (
        "No Commodore 128 at hand? cpm128 starts the same disks on a Mac or on Linux, in a terminal window, with colours, "
        "pictures and a mouse. We test our programs with it.",
        [(0, "Not a Commodore 128"), (1, "One command builds it"), (3, "A program in C"), (5, "Drawing"),
         (6, "Programs tested by a script"), (8, "Your own files on the disk")]),
    'whats-new-0.9': (
        "New in version 0.9 of CP/M for the Commodore 128: a web browser, drawing with a mouse, function keys, disk "
        "copies, printing, and more.",
        [(0, "The desktop"), (1, "The web"), (3, "Graphics"), (6, "Shorter ways"), (8, "Disks and paper"), (11, "Icons and demos")]),
}

# How a film was made, if not in VICE (for the YouTube text)
SEEN = {'on-a-mac': "What is in the window is cpm128's own picture. How to build it: "
                    "https://github.com/lacanoid/c128cpm22/blob/main/docs/UNIX.md"}

# The speed comparison: (take, when its text begins), ours and Commodore's.
# RC needs Commodore's CP/M disk (README.md).
RACE = ("RN", 31.9), ("RC", 48.9)
