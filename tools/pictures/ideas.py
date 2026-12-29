"""Drawn for v0.9, and not used yet: a harbour at night with a lighthouse, for the Moon
(XVIII). A release that takes it: copy it to a vN_N.py of its own (docs/SCREENS.md)."""
import math

from mkpic import (BLACK, BLUE, BROWN, CYAN, GREY, H, LBLUE, LCYAN, LPURPLE, LRED, PURPLE, RED, SILVER, W, WHITE,
                   YELLOW)

from pictures.draw import Canvas, dith
from pictures.v0_8 import LETTERS

HORIZON, QUAY = 58, 79
BEACH = {
    "sprites": {"LRUFO": (20, 26, 108), "LRBOAT": (4, 61, 140), "LRCAT1": (0, 88, 136), "LRCAT2": (60, 88, 136)},
    "stars": [(3, 88), (9, 97), (2, 106), (12, 91), (5, 115), (10, 122), (2, 126), (14, 110)],
    "twinkle": (WHITE, LCYAN, BLACK, YELLOW),
}


def beach():
    v = Canvas(1985)
    put, rnd = v.put, v.rnd
    sky = (BLACK, BLACK, BLUE, BLUE, PURPLE)
    for y in range(HORIZON):
        f = max(0, (y - 12) / (HORIZON - 12)) * (len(sky) - 1)
        for x in range(W):
            i = int(f)
            put(x, y, dith(x, y, f - i, sky[i], sky[min(i + 1, len(sky) - 1)]))
    for _ in range(60):
        x, y = rnd.randrange(W), rnd.randrange(36)
        if (y, x) not in BEACH["stars"]:
            put(x, y, rnd.choice((WHITE, SILVER, LCYAN, GREY, GREY)))
    mx, my, r = 84, 33, 13                      # the moon, with a halo
    for y in range(my - 19, my + 20):
        for x in range(mx - 22, mx + 23):
            d = math.hypot(x - mx, y - my)
            if d <= r:
                sea = any(math.hypot(x - mx - a, (y - my - b) * 1.2) < s
                          for a, b, s in ((-4, -4, 4.2), (3, -6, 2.6), (5, 2, 3.4), (-5, 5, 2.4), (0, 9, 2)))
                put(x, y, dith(x, y, .45, YELLOW, SILVER) if sea else WHITE if d < r - 1 else YELLOW)
            elif d < r + 6 and dith(x, y, (r + 6 - d) / 9, 0, 1):
                put(x, y, PURPLE if d > r + 3 else LPURPLE)
    for x0, x1, y in ((58, 80, 38), (66, 98, 40), (90, 112, 29)):   # clouds before it
        for x in range(x0, x1):
            t = math.sin((x - x0) / (x1 - x0) * math.pi)
            put(x, y, GREY if t < .5 else SILVER)
            if t > .4:
                put(x, y - 1, SILVER)
            if t > .7:
                put(x, y + 1, GREY)

    for x in range(W):                          # hills behind the town
        top = 50 + 4 * math.sin(x / 17 + 2) + 2 * math.sin(x / 7)
        for y in range(int(top), HORIZON):
            put(x, y, dith(x, y, .3, BLACK, BLUE))
    x = 0
    while x < 124:                              # the town: roofs and lit windows
        w, h = rnd.randrange(6, 12), rnd.randrange(6, 14)
        wall, top = rnd.choice(((GREY, RED), (BROWN, RED), (BLUE, GREY), (GREY, BROWN))), HORIZON - h
        v.box(x, top, x + w - 1, HORIZON - 1, wall[0])
        for i in range((w + 1) // 2):
            if i < 5:
                v.box(x + i, top - 1 - i, x + w - 1 - i, top - 1 - i, wall[1])
        for wy in range(top + 1, HORIZON - 2, 3):
            for wx in range(x + 1, x + w - 2, 3):
                if rnd.random() < .62:
                    v.box(wx, wy, wx + 1, wy + 1, rnd.choice((YELLOW, YELLOW, YELLOW, LRED, WHITE)))
                else:
                    v.box(wx, wy, wx + 1, wy + 1, BLACK)
        x += w
    v.box(37, 36, 42, HORIZON - 1, GREY)        # the church
    for i in range(9):
        v.box(37 + i // 3, 35 - i, 42 - i // 3, 35 - i, BLUE if i % 2 else LBLUE)
    v.box(39, 40, 40, 42, YELLOW)

    for y in range(HORIZON, QUAY):              # the water: lights of the town, the moon
        d = y - HORIZON
        for x in range(W):
            put(x, y, BLACK if y % 3 == 0 and (x // 5 + y) % 3 else BLUE)
        for _ in range(3 + d // 4):
            x, n = rnd.randrange(W), 2 + rnd.randrange(3 + d // 3)
            v.line(x, y, x + n, y, LBLUE if rnd.random() < .5 else CYAN)
        if d < 9:
            for x in range(124):
                c = v.pic[HORIZON - 2 - d][x]
                if c in (YELLOW, LRED, WHITE) and (x + d) % 2:
                    put(x + (d % 2), y, BROWN if c == YELLOW else c if c == LRED else YELLOW)
        for _ in range(3):
            half = 5 + d * .45
            x, n = mx + rnd.uniform(-half, half), 2 + rnd.randrange(5)
            v.line(x - n // 2, y, x + n // 2, y, WHITE if rnd.random() < .55 else YELLOW)

    for y in range(46, QUAY):                   # the rock
        half = 9 + (y - 46) * .62 + 1.5 * math.sin(y * 1.9)
        for x in range(int(143 - half), W):
            f = (x - 143 + half) / 22
            put(x, y, dith(x, y, f, SILVER if y < 49 else GREY, BLACK) if rnd.random() < .93 else BROWN)
    for y in range(17, 47):                     # the lighthouse
        half = 3.2 + (y - 17) * .085
        for x in range(int(143 - half), int(143 + half) + 1):
            f = (x - 143 + half) / (2 * half)
            band = ((y - 17) // 6) % 2
            put(x, y, dith(x, y, f * 1.3 - .35, WHITE if band else LRED, SILVER if band else RED))
    v.box(142, 34, 143, 36, YELLOW)
    v.box(142, 42, 144, 46, BROWN)
    v.box(138, 16, 148, 16, GREY)
    v.box(140, 11, 146, 15, lambda x, y: WHITE if x in (142, 143, 144) else YELLOW)
    for i in range(4):
        v.box(139 + i, 10 - i, 147 - i, 10 - i, RED if i else LRED)
    put(143, 6, SILVER)
    for side in (-1, 1):                        # its light
        for i in range(4, 60 if side < 0 else 14):
            for k in range(-(i // 9), i // 9 + 1):
                x, y = 143 + side * i, 13 + k + (i // 14 if side < 0 else -i // 14)
                if 0 <= x < W and y >= 0 and v.pic[y][x] in (BLACK, BLUE, PURPLE) and \
                        dith(x, y, .75 - i / 80, 0, 1):
                    put(x, y, YELLOW if i < 34 else BROWN)

    for y in range(QUAY, H):                    # the quay: an edge, stone, planks
        for x in range(W):
            if y == QUAY:
                c = SILVER if x % 13 else GREY
            elif y < QUAY + 5:
                row = (y - QUAY - 1) // 2
                c = BLACK if (x + row * 6) % 13 == 0 or (y - QUAY) % 2 == 0 and (x * 3 + y) % 4 == 0 else GREY
            else:
                p = (x - 80) / (1 + (y - QUAY) / 26)
                c = BLACK if int(p + 400) % 9 == 0 else BROWN if (int(p + 400) // 9 * 7 + y) % 5 else RED
            put(x, y, c)
    for x in (14, 58, 104, 150):                # bollards
        v.box(x, QUAY - 3, x + 3, QUAY, BLACK)
        v.box(x - 1, QUAY - 4, x + 4, QUAY - 3, SILVER)
    v.box(23, 52, 24, 86, BLACK)                # a lamp
    v.box(22, 84, 25, 87, GREY)
    for y in range(46, 58):
        for x in range(15, 33):
            d = math.hypot(x - 23.5, (y - 50) * 1.1)
            if 2 < d < 8 and dith(x, y, (8 - d) / 9, 0, 1):
                put(x, y, YELLOW)
    v.box(21, 48, 26, 52, lambda x, y: WHITE if 22 < x < 25 else YELLOW)
    v.box(20, 47, 27, 47, GREY)
    v.box(22, 46, 25, 46, GREY)
    for x in range(11, 37):                     # its light on the ground
        for y in range(QUAY + 5, 95):
            if dith(x, y, .55 - math.hypot((x - 23.5) / 24, (y - 87) / 14), 0, 1) and v.pic[y][x] != BLACK:
                put(x, y, YELLOW)
    for x, y in ((118, 74), (129, 74), (123, 66)):      # barrels
        for j in range(9):
            for i in range(9):
                wide = 0 if 1 < j < 7 else 1
                if wide <= i <= 8 - wide:
                    put(x + i, y + j + 5, GREY if j in (2, 6) else BROWN if i < 5 else RED if i < 8 else BLACK)
    v.box(84, 85, 85, 86, BLACK)

    bars = (WHITE, LCYAN, LCYAN, LBLUE, LCYAN, LCYAN, WHITE)
    for shadow in (1, 0):                       # the name, 3 x 2 a dot
        for i, ch in enumerate("CP/M"):
            for r_, row in enumerate(LETTERS[ch]):
                for c_, dot in enumerate(row):
                    if dot != ' ':
                        gx, gy = 6 + i * 18 + c_ * 3 + shadow, 4 + r_ * 2 + shadow
                        v.box(gx, gy, gx + 2, gy + 1, PURPLE if shadow else bars[r_])
    return v.pic
