#!/usr/bin/env python3
"""mkclock.py OUT.SCR OUT.inc [PREVIEW.png] - the pictures of TWCLOCK.COM
(src/test/cpm/twclock.z80, docs/SCREENS.md): one place in spring, summer,
autumn and winter as a .SCR file of four frames, and sprites (asl source).

Colour 0 is see-through: the sky, and the lake, where the program puts the
sky upside down. LRED (9) is a window: dark by day, yellow at night."""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scr
from mkpic import (BAYER, BLACK, BLUE, BROWN, CYAN, GREEN, GREY, H, KEY, LBLUE,
                   LCYAN, LGREEN, LPURPLE, LRED, PURPLE, RED, SILVER, W, WHITE,
                   YELLOW, bytes_of, db, SPRITES)

SPRING, SUMMER, AUTUMN, WINTER = range(4)
SHORE, BANK = 58, 72                    # the lake: rows 58-71


def scene(season):
    rnd = random.Random(7)
    pic = [[0] * W for _ in range(H)]

    def put(x, y, c):
        x, y = int(x), int(y)
        if 0 <= x < W and 0 <= y < H:
            pic[y][x] = c

    def dith(x, y, f, a, b):
        return b if f * 16 > BAYER[y % 4][x % 4] + .5 else a

    def ridge(points, light, dark, snow, foot=SHORE):
        for (x0, y0), (x1, y1) in zip(points, points[1:]):
            for x in range(x0, x1):
                t = (x - x0) / (x1 - x0)
                top = y0 + (y1 - y0) * t + math.sin(x * 1.7) * .8 + rnd.random() * .7
                for y in range(int(top), foot):
                    lit = y1 < y0
                    f = (y - top) / 22
                    c = dith(x, y, f, light if lit else dark, dark)
                    line = snow + (x * 7 % 5) + (2 if lit else 0)
                    if y < line:
                        c = WHITE if lit else SILVER if (x + y) % 3 else LBLUE
                    put(x, y, c)

    snow = [38, 33, 36, 60][season]
    ridge([(0, 47), (18, 36), (34, 46), (50, 33), (72, 50), (92, 40), (112, 51), (134, 37), (160, 50)],
          PURPLE if season == AUTUMN else CYAN, BLUE, 0 if season != WINTER else 44)
    ridge([(38, 58), (62, 40), (78, 26), (92, 41), (100, 38), (124, 58)], SILVER, GREY, snow)

    wood = [(GREEN, LGREEN), (GREEN, GREEN), (BROWN, RED), (GREY, WHITE)][season]
    for x in range(W):                          # the woods on the far shore
        h = 3 + abs(math.sin(x * .9) * 2.2) + abs(math.sin(x * .31)) * 2
        if 62 < x < 96:
            h *= .5
        for y in range(int(SHORE - h), SHORE):
            c = wood[1] if (x * 5 + y * 3) % 7 < 2 else wood[0]
            if season == AUTUMN and (x // 3) % 5 == 1:
                c = YELLOW if (x + y) % 2 else BROWN
            put(x, y, c)
    for y in range(SHORE, BANK):                # glints; the rest is see-through
        for _ in range(2 + (y - SHORE) // 4):
            x, n = rnd.randrange(W), 2 + rnd.randrange(5)
            for i in range(n):
                put(x + i, y, WHITE if season == WINTER else LBLUE if y % 2 else CYAN)
    if season == WINTER:                        # ice along the bank
        for y in range(BANK - 6, BANK):
            for x in range(W):
                if dith(x, y, (y - BANK + 7) / 7, 0, 1):
                    put(x, y, LCYAN if (x + y) % 5 else WHITE)

    grass = [(LGREEN, GREEN), (GREEN, GREEN), (BROWN, YELLOW), (WHITE, SILVER)][season]

    def bank(x):
        return BANK - 2 + 3 * math.sin(x / 19 + 1) + 3 * math.exp(-((x - 74) / 14) ** 2) - 3 / (1 + math.exp((100 - x) / 4))
    for x in range(W):                          # the meadow
        for y in range(int(bank(x)), H):
            f = (y - BANK) / 30 + .25 * math.sin(x / 11 + y / 5)
            c = dith(x, y, min(max(f, 0), 1), *grass)
            if season == SUMMER:
                c = LGREEN if rnd.random() < .13 else c
            put(x, y, c)
        put(x, bank(x), {SPRING: LGREEN, SUMMER: LGREEN, AUTUMN: BROWN, WINTER: WHITE}[season])
    for i in range(300):                        # the path to the house
        t = i / 300
        cx, y = 96 + 27 * t ** 1.6 + 5 * math.sin(t * 5), 99 - 17 * t
        for x in range(int(cx - 5 + 4 * t), int(cx + 5 - 4 * t) + 1):
            put(x, y, SILVER if season == WINTER and (x + int(y)) % 2 else
                BROWN if (x + int(y)) % 3 else SILVER)

    if season in (SPRING, SUMMER):              # flowers
        for _ in range(70 if season == SPRING else 34):
            x = rnd.randrange(W)
            y = rnd.randrange(BANK + 5, H - 2)
            if pic[y][x] in (GREEN, LGREEN):
                put(x, y, rnd.choice((WHITE, YELLOW, LPURPLE, PURPLE) if season == SPRING
                                     else (YELLOW, YELLOW, RED, WHITE)))
                put(x, y + 1, GREEN)
    if season == AUTUMN:
        for _ in range(110):
            put(rnd.gauss(28, 17), rnd.uniform(BANK + 8, H), rnd.choice((RED, YELLOW, BROWN, RED)))

    # the house
    hx, hy = 112, 84
    for y in range(hy - 16, hy):
        for x in range(hx, hx + 30):
            put(x, y, SILVER if x < hx + 1 or x > hx + 28 or y == hy - 1 else
                WHITE if (x + y) % 9 else SILVER)
    roof = WHITE if season == WINTER else RED
    for i in range(12):
        for x in range(hx - 3 + i, hx + 33 - i):
            y = hy - 16 - i
            put(x, y, (roof if i > 1 or season != WINTER else RED) if (x + i * 2) % 6 or season == WINTER
                else BROWN)
    for y in range(hy - 32, hy - 23):           # the chimney
        for x in range(hx + 20, hx + 24):
            put(x, y, BROWN if (x + y) % 3 else RED)
    if season == WINTER:
        for x in range(hx + 19, hx + 25):
            put(x, hy - 33, WHITE)
    for wx in (hx + 3, hx + 21):                # windows, the door
        for y in range(hy - 12, hy - 6):
            for x in range(wx, wx + 6):
                put(x, y, BROWN if x in (wx, wx + 5) or y in (hy - 12, hy - 7) else LRED)
    for x in range(hx + 13, hx + 17):
        for y in range(hy - 21, hy - 18):
            put(x, y, LRED)
    for y in range(hy - 10, hy):
        for x in range(hx + 12, hx + 18):
            put(x, y, YELLOW if (x, y) == (hx + 16, hy - 5) else BROWN)
    for x in range(hx + 32, W):                 # a fence
        for y in (hy - 5, hy - 3):
            put(x, y, WHITE if season != WINTER else BROWN)
        if x % 4 == 0:
            for y in range(hy - 7, hy):
                put(x, y, WHITE if season != WINTER else BROWN)

    # the tree
    tx, ty = 26, 92

    def limb(x, y, a, n, w, depth):
        for i in range(int(n)):
            for k in range(max(1, round(w))):
                put(x + k - w / 2, y, BROWN if k or depth else GREY)
            if season == WINTER and depth and abs(math.cos(a)) > .45:
                put(x, y - 1, WHITE)
            x += math.cos(a)
            y += math.sin(a)
            a += rnd.uniform(-.05, .05)
        if depth < 4:
            for s in (-1, 1):
                limb(x, y, a + s * rnd.uniform(.35, .65), n * rnd.uniform(.62, .8), w * .55, depth + 1)
    limb(tx, ty, -math.pi / 2, 19, 6, 0)
    for k in range(-5, 6):
        put(tx + k, ty + abs(k) // 3, BROWN)
    if season != WINTER:
        tone = [(LPURPLE, WHITE, PURPLE), (LGREEN, LGREEN, GREEN), (YELLOW, YELLOW, RED)][season]
        blobs = [(tx, 52, 15, 11), (tx - 13, 60, 11, 8), (tx + 13, 59, 12, 8), (tx - 4, 44, 10, 7),
                 (tx + 7, 46, 9, 7), (tx, 64, 12, 6)]
        for bx, by, rx, ry in blobs:
            for y in range(by - ry, by + ry + 1):
                for x in range(bx - rx, bx + rx + 1):
                    d = ((x - bx) / rx) ** 2 + ((y - by) / ry) ** 2
                    if d + rnd.random() * .35 > 1.1:
                        continue
                    if season == AUTUMN and rnd.random() < .16:
                        continue
                    f = ((x - bx) / rx + (y - by) / ry) / 2 + .55
                    c = dith(x, y, f, tone[0], tone[2])
                    if rnd.random() < .10:
                        c = tone[1]
                    if season == AUTUMN and rnd.random() < .2:
                        c = BROWN
                    put(x, y, c)
        if season == SUMMER:
            for _ in range(16):                 # apples
                x, y = rnd.gauss(tx, 11), rnd.gauss(55, 6)
                if pic[int(y)][int(x)] in (GREEN, LGREEN):
                    put(x, y, RED)
                    put(x + 1, y, RED)
        if season == AUTUMN:
            for px, py in ((106, 86), (147, 87)):       # pumpkins
                for y in range(-2, 3):
                    for x in range(-3, 4):
                        if x * x / 10 + y * y / 5 <= 1:
                            put(px + x, py + y, YELLOW if x % 3 == 0 and abs(y) < 2 else RED)
                put(px, py - 3, GREEN)
    else:
        sx, sy = 76, 92                         # a snowman
        for cy, r in ((sy, 6), (sy - 8, 4), (sy - 14, 3)):
            for y in range(-r, r + 1):
                for x in range(-r - 1, r + 2):
                    if (x / 1.15) ** 2 + y * y <= r * r + .5:
                        put(sx + x, cy + y, WHITE if x < r / 2 else LCYAN if (x + y) % 2 else SILVER)
        for x in range(-4, 5):
            put(sx + x, sy - 17, GREY)
        for x in range(-2, 3):
            for y in range(18, 22):
                put(sx + x, sy - y, RED if y == 18 else GREY)
        put(sx - 1, sy - 15, GREY)
        put(sx + 2, sy - 15, GREY)
        for k in range(4):
            put(sx + 1 + k, sy - 13, BROWN)
        for x in range(-4, 5):
            put(sx + x, sy - 11, RED)
        put(sx + 4, sy - 10, RED)
        put(sx + 4, sy - 9, RED)
        for k in range(7):
            put(sx - 5 - k, sy - 7 - k // 2, BROWN)
            put(sx + 5 + k, sy - 7 - k // 2, BROWN)
        for y in (9, 6, 2):
            put(sx, sy - y, GREY)
    return pic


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
    pics = [scene(s) for s in range(4)]
    data = scr.lowres(pics, True, "clock")
    with open(sys.argv[1], "wb") as f:
        f.write(data)
    out = "; made by tools/mkclock.py: bytes, rows, pixels (0 see-through)\n"
    for name, rows in sprites():
        b = bytes_of(rows)
        out += f"{name}:\n" + db(bytes([len(b[0]), len(b)]) + b"".join(b))
    out += "SPFONT:\n" + db(font())
    spots = [(x, y) for y in range(34, 74) for x in range(2, 50) if pics[WINTER][y][x] == BROWN]
    out += "SPTREE:                         ; lights for the tree: column, row\n"
    for x, y in random.Random(3).sample(spots, 14):
        out += f"        DB   {x},{y}\n"
    rnd = random.Random(5)
    out += "SPSTAR:                         ; stars: column, row, colour\n"
    for _ in range(44):
        out += f"        DB   {rnd.randrange(160)},{rnd.randrange(46)},{rnd.choice((15, 14, 7, 14, 1))}\n"
    with open(sys.argv[2], "w", encoding="ascii") as f:
        f.write(out)
    print(f"{sys.argv[1]}: {len(data)} bytes")
    if len(sys.argv) > 3:                       # 2 x 2, about as the program draws them
        skies = [(LBLUE, LBLUE, LCYAN, WHITE), (BLUE, PURPLE, LRED, YELLOW),
                 (LBLUE, LCYAN, LCYAN, WHITE), (BLACK, BLACK, BLUE, BLUE)]
        big = [[0] * (2 * W) for _ in range(2 * H)]
        for s, p in enumerate(pics):
            sky = [[skies[s][y // 20 + (y % 20 * 16 // 20 > BAYER[y % 4][x % 4])] for x in range(W)]
                   for y in range(58)]
            for y in range(H):
                for x in range(W):
                    c = p[y][x]
                    if not c:
                        c = sky[y if y < SHORE else 57 - (y - SHORE) * 3][x]
                    elif c == LRED:
                        c = YELLOW if s == 3 else GREY
                    big[y + H * (s // 2)][x + W * (s % 2)] = c
        scr.write_png(sys.argv[3], big, 5, 6)


if __name__ == "__main__":
    main()
