"""The pictures of v0.8 and before: a beach at sunset (CKTERM, since v0.6), and a
lake with a house and a tree below the mountains (TWCLOCK, v0.8)."""
import math
import random

from mkpic import (BAYER, BLACK, BLUE, BROWN, CYAN, GREEN, GREY, H, LBLUE, LCYAN, LGREEN, LPURPLE,
                   LRED, PURPLE, RED, SILVER, W, WHITE, YELLOW)

HORIZON, SAND = 58, 80
SPRING, SUMMER, AUTUMN, WINTER = range(4)
SHORE, BANK = 58, 72                    # the lake: rows 58-71

SPRITES = {
    'LRUFO': """
........CCCCCC..........
......CCwwCCCCcc........
.....CCwwCVVCCCcc.......
.....CCwCVgVgCCcc.......
...ssssssssssssssggg....
.sssssssssssssssssgggg..
swwRRsswyyssRRsswyygggg.
.gggggggggggggggggggg...
....ggg..PPPP..ggg......
""",
    'LRBOAT': """
.........w..........
........wwR.........
.......wwwRR........
......wwwwRRR.......
.....wwwwwRRRR......
....wwwwwwRRRRR.....
...wwwwwwwRRRRRR....
.........n..........
nnnnnnnnnnnnnnnnnnn.
.nnyynnyynnyynnnnn..
..nnnnnnnnnnnnnnn...
...BBwBBBBwBBBwB....
""",
    'LRCAT1': """
...............g..g...
g..............gggg...
gg.............gVgVg..
.gg............gggwg..
..ggggggggggggggggg...
...gsggsggsggggggg....
...gsggsggsgggggg.....
...gggggggggggggg.....
..gg.gg......gg.gg....
.gg...gg....gg...gg...
""",
    'LRCAT2': """
...............g..g...
...............gggg...
ggg............gVgVg..
..gg...........gggwg..
...gggggggggggggggg...
...gsggsggsggggggg....
...gsggsggsgggggg.....
...gggggggggggggg.....
....gggg....gggg......
.....gg......gg.......
""",
}

# CKTERM: sprite: (column, row, the column to begin again at); stars: (row, column),
# in these colours by turns (the third: the sky's)
BEACH = {
    "sprites": {"LRUFO": (20, 24, 134), "LRBOAT": (4, 61, 140), "LRCAT1": (0, 87, 136), "LRCAT2": (60, 87, 136)},
    "moves": {"LRUFO": (("bob",), 1, None), "LRBOAT": (("alone",), 8, None), "LRCAT1": ((), 2, "LRCAT2"),
              "LRCAT2": ((), 2, "LRCAT2")},
    "stars": [(3, 92), (8, 104), (2, 117), (10, 126), (4, 135), (9, 147), (2, 154), (14, 88)],
    "twinkle": (WHITE, LCYAN, BLUE, 11),
    "left": 0,
}
# TWCLOCK: leaves fall from 32 x 16 pixels from here on; smoke rises from the
# chimney up to row "smoke"; "tree": where the Christmas lights go
CLOCK = {"leaves": (10, 50), "chimney": (134, 49), "smoke": 34, "boat": 58, "cat": 88, "tree": ((2, 50), (34, 74)),
         "walker": None, "walk": 88}

LETTERS = {
    'C': (" ####", "##  #", "##   ", "##   ", "##   ", "##  #", " ####"),
    'P': ("#### ", "##  #", "##  #", "#### ", "##   ", "##   ", "##   "),
    '/': ("    #", "    #", "   # ", "  #  ", " #   ", "#    ", "#    "),
    'M': ("#   #", "## ##", "#####", "# # #", "#   #", "#   #", "#   #"),
}



def beach():
    rnd = random.Random(128)
    pic = [[BLACK] * W for _ in range(H)]

    def put(x, y, c):
        if 0 <= x < W and 0 <= y < H:
            pic[y][x] = c

    sky = [BLUE, BLUE, PURPLE, PURPLE, LPURPLE, LRED, YELLOW]
    for y in range(HORIZON):
        f = (y / HORIZON) ** 1.25 * (len(sky) - 1)
        for x in range(W):
            i = int(f + (BAYER[y % 4][x % 4] + .5) / 16)
            put(x, y, sky[min(i, len(sky) - 1)])
    for _ in range(45):
        put(rnd.randrange(W), rnd.randrange(24), rnd.choice((WHITE, SILVER, LCYAN)))
    cx, cy, r = 104, 47, 21                     # the sun, sliced
    gaps = {41, 46, 47, 51, 52, 53}
    for y in range(cy - r, HORIZON):
        for x in range(cx - r, cx + r + 1):
            if (x - cx) ** 2 + (y - cy) ** 2 <= r * r + 8 and y not in gaps:
                f = (y - cy + r) / (2 * r) * 3
                i = int(f + (BAYER[y % 4][x % 4] + .5) / 16)
                put(x, y, (WHITE, YELLOW, YELLOW, LRED, LRED)[min(i, 4)])

    def range_(points, body, lit, snow):        # mountains: corner points
        for (x0, y0), (x1, y1) in zip(points, points[1:]):
            for x in range(x0, x1 if (x1, y1) != points[-1] else x1 + 1):
                top = y0 + (y1 - y0) * (x - x0) / (x1 - x0)
                top = int(top + rnd.random() * 1.6)
                peak = min(p[1] for p in points)
                for y in range(top, HORIZON):
                    c = body if y1 > y0 or (x + y) % 5 else lit
                    if snow and y < peak + 9 - (x * 7 % 4):
                        c = WHITE if y1 < y0 else SILVER
                    put(x, y, c)
    range_([(0, 44), (14, 36), (30, 48), (46, 34), (66, 57)], PURPLE, LPURPLE, False)
    range_([(118, 57), (134, 41), (143, 49), (152, 38), (159, 45)], PURPLE, LPURPLE, False)
    range_([(0, 52), (8, 47), (28, 28), (52, 57)], GREY, SILVER, True)

    for y in range(HORIZON, SAND):             # the sea and the sun on it
        d = y - HORIZON
        for x in range(W):
            put(x, y, BLUE)
        for _ in range(5 + d // 3):
            x, n = rnd.randrange(W), 2 + rnd.randrange(3 + d // 3)
            for i in range(n):
                put(x + i, y, LBLUE if d < 14 else CYAN)
        for _ in range(4):
            half = 17 - d * .45
            x, n = int(cx + rnd.uniform(-half, half)), 3 + rnd.randrange(5)
            for i in range(n):
                put(x - n // 2 + i, y, YELLOW if rnd.random() < .7 else LRED)
    for y in range(SAND - 2, H):               # surf, then sand
        for x in range(W):
            edge = SAND + [0, 0, 1, 1, 2, 2, 1, 1, 0, 0, -1, -1][(x // 3) % 12]
            if y == edge:
                put(x, y, WHITE)
            elif y == edge - 1:
                put(x, y, LCYAN)
            elif y < edge:
                put(x, y, BLUE)
            else:
                f = (y - SAND) / 26
                put(x, y, YELLOW if f + (BAYER[y % 4][x % 4]) / 16 < .72 else BROWN)

    def palm(x, y, tall, lean):
        for i in range(tall):
            px = x + int(lean * (i / tall) ** 2)
            for w in range(3 if i < tall * .6 else 2):
                put(px + w, y - i, BROWN if (i % 4 and w) else RED if i % 4 else BLACK)
        tx, ty = x + lean, y - tall
        for dx, up, n in ((-1, .9, 17), (1, .9, 17), (-1, .25, 19), (1, .25, 19),
                          (-1, 1.7, 9), (1, 1.7, 9)):
            for i in range(n):
                fy = ty - up * i + .068 * i * i * (1 if n > 10 else 1.6)
                fx = tx + dx * i * (.62 if n < 10 else 1)
                put(int(fx), int(fy), LGREEN)
                put(int(fx), int(fy) + 1, GREEN)
                if 2 < i < n - 1:
                    put(int(fx), int(fy) + 2, GREEN if i % 2 else BLACK)
                    if i % 3 == 0:
                        put(int(fx), int(fy) + 3, GREEN)
        for ox, oy in ((-2, 1), (1, 2), (3, 1)):
            put(tx + ox, ty + oy, BROWN)
            put(tx + ox, ty + oy + 1, RED)
    palm(140, 96, 50, -9)
    palm(151, 92, 34, 3)

    bars = (LRED, YELLOW, LGREEN, LCYAN, LPURPLE, WHITE, LRED)
    for i, ch in enumerate("CP/M"):             # the name, 3 x 3 a dot
        for r_, row in enumerate(LETTERS[ch]):
            for c_, dot in enumerate(row):
                if dot != ' ':
                    for y in range(2):
                        for x in range(3):
                            gx, gy = 6 + i * 18 + c_ * 3 + x, 4 + r_ * 2 + y
                            put(gx + 1, gy + 1, BLACK)
        for r_, row in enumerate(LETTERS[ch]):
            for c_, dot in enumerate(row):
                if dot != ' ':
                    for y in range(2):
                        for x in range(3):
                            put(6 + i * 18 + c_ * 3 + x, 4 + r_ * 2 + y, bars[r_])
    return pic


def clock(season):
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
