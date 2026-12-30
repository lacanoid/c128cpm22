#!/usr/bin/env python3
"""mkclock.py [-p RELEASE] OUT.SCR OUT.inc [PREVIEW.png] - the pictures of TWCLOCK.COM
(src/test/cpm/twclock.z80, docs/SCREENS.md): one place in spring, summer,
autumn and winter as a .SCR file of four frames, and sprites (asl source). Each
release has a place of its own, tools/pictures/.

Colour 0 is see-through: the sky, and the lake, where the program puts the
sky upside down. LRED (9) is a window: dark by day, yellow at night."""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pictures
import scr
from mkpic import (BAYER, BLACK, BLUE, BROWN, GREY, H, KEY, LBLUE, LCYAN, LRED, PURPLE, RED,
                   SILVER, W, WHITE, YELLOW, bytes_of, db)
from pictures.v0_8 import SPRITES

WINTER = 3
LARGEST = 0x7C00 - 0x3300               # twclock.z80: FILE to FILEND
SHORE = 58                              # the water: rows 58-71


def disc(w, h, f):
    """a round sprite: f(x, y, r) = its colour"""
    out = []
    for y in range(h):
        row = []
        for x in range(w):
            u, v = (x + .5 - w / 2) / (w / 2), (y + .5 - h / 2) / (h / 2)
            row.append(f(x, y, u, v) if u * u + v * v <= 1.02 else 0)
        out.append(row)
    return out


def moon(k):
    """k = 0 new, 4 full, 7 the last crescent"""
    def f(x, y, u, v):
        edge = math.sqrt(max(0, 1 - v * v))
        c = math.cos(2 * math.pi * k / 8) * edge
        lit = u > c if k <= 4 else u < -c
        if not lit:
            return GREY if k else (GREY if (x + y) % 2 else 0)
        return SILVER if (x, y) in ((4, 3), (5, 3), (8, 6), (9, 6), (4, 8), (5, 8), (7, 2)) else WHITE
    return disc(14, 12, f)


CLOUD1 = """
......sswww...............
....sswwwwwww....sww......
...swwwwwwwwwwsswwwww.....
.sswwwwwwwwwwwwwwwwwwwww..
swwwwwwwwwwwwwwwwwwwwwwwww
.ssswwssssswwwwsssswwwwss.
....sss...sssss....ssss...
"""
CLOUD2 = """
.......wwww.......
..wwwwwwwwwwww....
wwwwwwwwwwwwwwwww.
.ssswwwwsssswwwsss
...ssss....sss....
"""
BIRD1 = """
gg....gg
..gggg..
...gg...
"""
BIRD2 = """
...gg...
.gggggg.
gg....gg
"""


# 3 x 5 a character; the clock's are the same, larger
LETTER = """
0 ### #.# #.# #.# ###|1 .#. ##. .#. .#. ###|2 ### ..# ### #.. ###|3 ### ..# .## ..# ###
4 #.# #.# ### ..# ..#|5 ### #.. ### ..# ###|6 ### #.. ### #.# ###|7 ### ..# ..# .#. .#.
8 ### #.# ### #.# ###|9 ### #.# ### ..# ###|A .#. #.# ### #.# #.#|B ##. #.# ##. #.# ##.
C .## #.. #.. #.. .##|D ##. #.# #.# #.# ##.|E ### #.. ##. #.. ###|F ### #.. ##. #.. #..
G .## #.. #.# #.# .##|H #.# #.# ### #.# #.#|I ### .#. .#. .#. ###|J ..# ..# ..# #.# .#.
K #.# #.# ##. #.# #.#|L #.. #.. #.. #.. ###|M #.# ### ### #.# #.#|N ##. #.# #.# #.# #.#
O .#. #.# #.# #.# .#.|P ##. #.# ##. #.. #..|Q .#. #.# #.# .#. ..#|R ##. #.# ##. #.# #.#
S .## #.. .#. ..# ##.|T ### .#. .#. .#. .#.|U #.# #.# #.# #.# ###|V #.# #.# #.# #.# .#.
W #.# #.# ### ### #.#|X #.# #.# .#. #.# #.#|Y #.# #.# .#. .#. .#.|Z ### ..# .#. #.. ###
"""


def font():
    """0-9, then A-Z: 5 bytes each, bit 2 the left dot"""
    out = b""
    for g in LETTER.strip().replace("\n", "|").split("|"):
        out += bytes(int(r.replace(".", "0").replace("#", "1"), 2) for r in g.split()[1:])
    assert len(out) == 36 * 5
    return out


def text(s):
    return [[KEY[c] for c in r] for r in s.split()]


def sprites():
    def sun(x, y, u, v):
        r = u * u + v * v
        return WHITE if r < .35 else YELLOW
    def low(x, y, u, v):
        return YELLOW if v < 0 and (x + y) % 2 else LRED if v < .5 or y % 2 else RED
    yield "SPSUN", disc(20, 17, sun)
    yield "SPSUNL", disc(22, 19, low)
    for k in range(8):
        yield f"SPMOO{k}", moon(k)
    yield "SPCLD1", text(CLOUD1)
    yield "SPCLD2", text(CLOUD2)
    yield "SPBRD1", text(BIRD1)
    yield "SPBRD2", text(BIRD2)
    for n in ("LRBOAT", "LRCAT1", "LRCAT2"):
        yield "SP" + n[2:], text(SPRITES[n])


def main():
    p, args = pictures.choose(sys.argv[1:])
    pics = [p.clock(s) for s in range(4)]
    data = scr.lowres(pics, True, "clock")
    if len(data) > LARGEST:                     # (its last rows would be left out)
        raise SystemExit(f"{args[0]}: {len(data)} bytes, TWCLOCK takes {LARGEST}: less dither, larger areas")
    with open(args[0], "wb") as f:
        f.write(data)
    out = "; made by tools/mkclock.py: bytes, rows, pixels (0 see-through)\n"
    for name, rows in sprites():
        b = bytes_of(rows)
        out += f"{name}:\n" + db(bytes([len(b[0]), len(b)]) + b"".join(b))
    walker = p.CLOCK["walker"]                  # who walks by at night, else the cat
    if walker:
        legs = walker.split()[:-1] + p.CLOCK["walker2"].split()
        for name, rows in (("SPWLK1", text(walker)), ("SPWLK2", text(" ".join(legs)))):
            b = bytes_of(rows)
            out += f"{name}:\n" + db(bytes([len(b[0]), len(b)]) + b"".join(b))
    else:
        out += "SPWLK1  EQU   SPCAT1\nSPWLK2  EQU   SPCAT2\n"
    out += f"WALKY   EQU   {p.CLOCK['walk']}\n"
    out += "SPFONT:\n" + db(font())
    for name, value in zip(("LEAFX", "LEAFY", "CHIMX", "CHIMY", "SMOKTOP", "BOATY", "CATY"),
                           (*p.CLOCK["leaves"], *p.CLOCK["chimney"], p.CLOCK["smoke"], p.CLOCK["boat"], p.CLOCK["cat"])):
        out += f"{name:<7} EQU   {value}\n"
    spots = [(x, y) for y in range(*p.CLOCK["tree"][1]) for x in range(*p.CLOCK["tree"][0]) if pics[WINTER][y][x] == BROWN]
    out += "SPTREE:                         ; lights for the tree: column, row\n"
    for x, y in random.Random(3).sample(spots, 14):
        out += f"        DB   {x},{y}\n"
    rnd = random.Random(5)
    out += "SPSTAR:                         ; stars: column, row, colour\n"
    for _ in range(44):
        out += f"        DB   {rnd.randrange(160)},{rnd.randrange(46)},{rnd.choice((15, 14, 7, 14, 1))}\n"
    with open(args[1], "w", encoding="ascii") as f:
        f.write(out)
    print(f"{args[0]}: {len(data)} bytes")
    if len(args) > 2:                       # 2 x 2, about as the program draws them
        skies = [(LBLUE, LBLUE, LCYAN, WHITE), (BLUE, PURPLE, LRED, YELLOW),
                 (LBLUE, LCYAN, LCYAN, WHITE), (BLACK, BLACK, BLUE, BLUE)]
        big = [[0] * (2 * W) for _ in range(2 * H)]
        for s, land in enumerate(pics):
            sky = [[skies[s][y // 20 + (y % 20 * 16 // 20 > BAYER[y % 4][x % 4])] for x in range(W)]
                   for y in range(58)]
            for y in range(H):
                for x in range(W):
                    c = land[y][x]
                    if not c:
                        c = sky[y if y < SHORE else 57 - (y - SHORE) * 3][x]
                    elif c == LRED:
                        c = YELLOW if s == 3 else GREY
                    big[y + H * (s // 2)][x + W * (s % 2)] = c
        scr.write_png(args[2], big, 5, 6)


if __name__ == "__main__":
    main()
