"""The pictures of v0.10, trump X: the Wheel of Fortune, which turns, with a sphinx, a
snake and a jackal on it (CKTERM), and a fair by a river through the year, with a big wheel
(TWCLOCK), where Fortune rolls a hoop by at night."""
import math

from mkpic import (BLACK, BLUE, BROWN, CYAN, GREEN, GREY, H, LBLUE, LCYAN, LPURPLE, LRED, LGREEN, PURPLE, RED,
                   SILVER, W, WHITE, YELLOW)

from pictures.draw import Canvas, dith
from pictures.v0_8 import LETTERS
from pictures.v0_9 import frame, numeral, small

NUMBER, NAME = "X", "WHEEL OF FORTUNE"
SPRING, SUMMER, AUTUMN, WINTER = range(4)
SHORE, BANK = 58, 72                    # the river: rows 58-71

# the wheel: its middle, its size (a pixel is 5 wide and 6 high), and the riders' way
# round it: STEPS places, each at most 2 columns and 1 row from the last
CX, CY, RX, RY = 88, 50, 26.4, 22
STEPS, WAYX, WAYY = 192, 36, 30.5
SPOKES, PHASES = 8, 6                   # a phase every 4th step: SPOKES * PHASES * 4 = STEPS

SPRITES = {
    "LRSPHX": """
......yyyy......
.....ybRRby.....
.....yRRRRy...w.
....ybyRRyby..w.
....yb.CC.by..w.
.....CCCCCC...w.
....CCCCCCCC.yyy
c..CCCCCCCCCC.C.
cc.CCCcCCCcCCCC.
.cCCCwCCCCwCC...
..ccccccccccc...
""",
    "LRSNAK": """
....yyy.........
...ykyyy........
.rryyyyy........
.....yyy....yy..
....yyn....yyyy.
...yyn....yyn.yy
...yyn...yyn...y
...yyyn.yyyn....
....yyyyyyn.....
.....yyyyn......
......nnn.......
""".replace("k", "r"),
    "LRJACK": """
...........R.R..
...........RrR..
..........RRRRR.
..........RRyRRR
R........RRRRRgg
RR......RRRR....
.RR..RRRRRRR....
..RRRRRRRRRr....
...RRRrrRRRr....
...RR.r..RRr....
..RRR.rr.RRRr...
""",
}


def way(n):
    """where a rider's upper left corner is, clockwise from the top"""
    a = 2 * math.pi * (n % STEPS) / STEPS
    return round((CX + WAYX * math.sin(a) - 8) / 2) * 2, round(CY - WAYY * math.cos(a) - 5.5)


# CKTERM ("orbit": the third number is where on the way it is; v0_9.py has the rest)
BEACH = {
    "sprites": {"LRSPHX": (*way(0), 0), "LRJACK": (*way(64), 64), "LRSNAK": (*way(128), 128)},
    "moves": {n: (("orbit",), 1, None) for n in SPRITES},
    "way": [way(n) for n in range(STEPS)],
    "stars": [(8, 76), (9, 98), (7, 118), (24, 148), (36, 139), (46, 151), (58, 143), (29, 50)],
    "twinkle": (WHITE, YELLOW, LBLUE, LCYAN),
    "left": 4,
}


def wheel(v, phase):
    """the wheel, turned by a part of the way to its next spoke, and its axle's post"""
    turn = 2 * math.pi / SPOKES * phase / PHASES
    for y in range(CY - 22, CY + 23):
        for x in range(CX - 27, CX + 28):
            u, w = (x - CX) / RX, (y - CY) / RY
            r, a = math.hypot(u, w), math.atan2(u, -w) - turn
            if r > 1:
                continue
            near = (a * SPOKES / (2 * math.pi) + .5) % 1 - .5       # the nearest spoke, -.5 to .5
            off = near * 2 * math.pi / SPOKES * r                   # how far from its middle
            light = -(u + w)                                        # from the upper left
            if r > .94:
                c = YELLOW if light > .5 else BROWN
            elif r > .78:                                           # the rim, with a stone at each spoke
                c = dith(x, y, .5 - light * .55, YELLOW, BROWN)
                if abs(off) < .075:
                    c = WHITE if abs(off) < .03 and .84 < r < .89 else RED
                elif abs(abs(near) - .5) * r < .045:
                    c = LCYAN
            elif r > .72:
                c = BROWN
            elif r < .2:
                c = RED if r > .13 else YELLOW
            elif abs(off) < .062 - .02 * r:
                c = WHITE if light > .35 else YELLOW
            elif 0 < off < .13 - .03 * r:
                c = BROWN
            else:
                c = dith(x, y, r * 1.1 - .2, PURPLE, BLUE)
            v.put(x, y, c)


def bands():
    """what of the picture changes when it turns: (column, row, width, height), inside the riders' way"""
    out = []
    for y in range(CY - 21, CY + 22, 4):
        rows = range(y, min(y + 4, CY + 22))
        half = max(RX * math.sqrt(max(0, 1 - ((r - CY) / RY) ** 2)) for r in rows)
        x0 = int(CX - half) & ~1
        x1 = int(CX + half) | 1
        out.append((x0, y, x1 - x0 + 1, len(rows)))
    return out


def scene(phase):
    v = Canvas(10)
    put, rnd = v.put, v.rnd
    for y in range(H):                          # rays from the wheel
        for x in range(W):
            a = math.atan2(y - CY, (x - CX) * .83)
            d = math.hypot((x - CX) * .83, y - CY)
            ray = (a * 16 / (2 * math.pi) + .25) % 1 < .5
            f = min(max((d - 24) / 62, 0), 1)
            put(x, y, dith(x, y, f, *((LBLUE, PURPLE) if ray else (BLUE, BLACK))))
    for _ in range(46):
        x, y = rnd.randrange(5, W - 5), rnd.randrange(5, 72)
        if math.hypot((x - CX) * .83, y - CY) > 40:
            put(x, y, rnd.choice((WHITE, YELLOW, LCYAN)))

    # clouds below
    for x0, y0, r in ((10, 92, 9), (24, 95, 10), (40, 92, 8), (54, 96, 9), (70, 97, 8), (106, 97, 9),
                      (120, 94, 9), (134, 90, 10), (150, 88, 11), (142, 97, 10), (3, 86, 6)):
        for y in range(y0 - r, H):
            for x in range(int(x0 - r * 1.5), int(x0 + r * 1.5) + 1):
                e = math.hypot((x - x0) / 1.4, min(y - y0, 0)) / r
                if e <= 1:
                    put(x, y, WHITE if e > .86 and y < y0 else dith(x, y, (y - y0 + r) / (2.1 * r), WHITE, LCYAN))
    for x0, y0 in ((144, 70), (52, 33)):        # and two small ones
        for i, w in enumerate((3, 6, 9, 10)):
            v.box(x0 - w, y0 + i, x0 + w + (i > 1) * 2, y0 + i, SILVER if i == 3 else WHITE)

    # the stand
    for s in (-1, 1):
        v.line(CX + s * 2, CY, CX + s * 17, 89, BROWN, 4)
        v.line(CX + s * 2, CY, CX + s * 17, 89, YELLOW, 1)
    v.box(CX - 24, 87, CX + 26, 89, lambda x, y: YELLOW if y == 87 else BROWN)
    wheel(v, phase)

    lady(v)
    frame(v)
    bars = (WHITE, YELLOW, YELLOW, YELLOW, BROWN, BROWN, RED)
    for shadow in (1, 0):                       # the name, 2 x 2 a dot
        for i, ch in enumerate("CP/M"):
            for r_, row in enumerate(LETTERS[ch]):
                for c_, dot in enumerate(row):
                    if dot != ' ':
                        gx, gy = 7 + i * 13 + c_ * 2 + shadow, 6 + r_ * 2 + shadow
                        v.box(gx, gy, gx + 1, gy + 1, BLACK if shadow else bars[r_])
    v.box(140, 5, 153, 17, WHITE)               # the number
    v.box(140, 17, 154, 17, BROWN)
    v.box(154, 6, 154, 17, BROWN)
    numeral(v, NUMBER, 143, 7, RED)
    n = len(NAME) * 4 + 5                       # the card's name
    v.box(80 - n // 2, 90, 80 - n // 2 + n, H - 1, WHITE)
    v.box(80 - n // 2, 90, 80 - n // 2 + n, 90, BROWN)
    small(v, NAME, 83 - n // 2, 93, RED)
    return v.pic


def lady(v):
    """Fortune: blindfolded and crowned, a hand at the wheel"""
    put = v.put

    def back(y):
        t = (y - 46) / 44
        return 20 - 10 * t ** 1.6 + 1.5 * math.sin(t * 6)

    def front(y):
        t = (y - 46) / 44
        return 32 - 4 * math.sin(min(t * 3.2, 1) * math.pi) + 9 * max(0, t - .2) ** 1.1
    for y in range(47, 91):                     # a cloak behind her
        w = 3 + 6 * (y - 47) / 43
        for x in range(int(back(y) - w), int(back(y)) + 2):
            put(x, y, dith(x, y, (back(y) - x) / w, RED, PURPLE))
    for y in range(46, 91):                     # the gown
        t, left, right = (y - 46) / 44, back(y), front(y)
        for x in range(int(left), int(right) + 1):
            f = (x - left) / (right - left)
            fold = .45 * math.sin(f * 14 - t * 2) * min(1, max(0, t * 2 - .4))
            c = dith(x, y, min(max(f * .8 - .1 + fold, 0), 1), GREEN, CYAN)
            put(x, y, BLUE if x == int(right) else c)
        if y > 86:
            v.box(int(left), y, int(right), y, lambda a, b: BROWN if (a + b) % 3 == 0 else YELLOW)
        if 60 <= y <= 62:                       # a belt
            v.box(int(left), y, int(right), y, YELLOW if y < 62 else BROWN)
    for y in range(29, 63):                     # her hair, long, in the wind
        t = (y - 29) / 33
        a, b = 17 - 7 * t + 2 * math.sin(t * 7), 24 - 8 * t + 1.5 * math.sin(t * 7)
        for x in range(int(a), int(b) + 1):
            put(x, y, BROWN if (x * 2 + y) % 6 < 2 or x == int(b) else YELLOW)
    v.box(23, 40, 27, 46, LRED)                 # neck, shoulders
    v.box(23, 41, 24, 44, BROWN)
    for j in range(5):
        v.box(21 + j, 46 + j, 31 - j, 46 + j, LRED)
        put(20 + j, 46 + j, YELLOW)
        put(32 - j, 46 + j, YELLOW)
    face = """
        .nyyyyyyyy....
        nyyyyyyyyyy...
        yyyyyRRRRRR...
        yyyyRRRRRRR...
        wwwwwwwwwwww..
        wwwwwwwwwwww..
        ssssssssssss..
        yyyRRRRRRRRR..
        yynRRRRRRRRRR.
        yynRRRRRRRR...
        yynRRRRRrrr...
        yynRRRRRRRR...
        yyn.RRRRRR....
        yyn..RRRR.....
        """.split()
    inks = {"n": BROWN, "y": YELLOW, "R": LRED, "w": WHITE, "s": SILVER, "r": RED}
    for j, row in enumerate(face):
        for i, ch in enumerate(row):
            if ch != ".":
                put(19 + i, 27 + j, inks[ch])
    v.line(18, 31, 9, 34, WHITE, 2)             # the blindfold's ends
    v.line(18, 33, 11, 39, SILVER, 2)
    v.box(19, 25, 30, 26, YELLOW)               # the crown
    v.box(19, 27, 30, 27, BROWN)
    for x in (19, 22, 25, 28, 30):
        v.box(x, 23, x, 25, YELLOW)
    for x in (20, 25, 29):
        put(x, 26, RED)
    for i in range(18):                         # an arm out to the wheel
        x, y = 29 + i, 48 - i * .3
        w = 4 if i < 8 else 3
        v.box(x, int(y), x, int(y) + w, lambda a, b: (CYAN if b > y + w - 2 else GREEN) if i < 8 else BROWN if b >= int(y) + w else LRED)
    v.box(36, 45, 37, 51, YELLOW)
    v.box(46, 41, 47, 45, LRED)                 # its hand
    v.box(48, 41, 50, 42, LRED)
    v.box(48, 44, 49, 44, LRED)
    for i in range(16):                         # the other at her side
        x, y = 20 - (i * .25 if i < 9 else 2.2 - (i - 9) * .6), 49 + i
        v.box(int(x), y, int(x) + 3, y, lambda a, b: BLUE if a == int(x) + 3 else GREEN if i < 11 else LRED)


def beach():
    """the card, as CKTERM starts with it"""
    return scene(0)


def turns():
    """each place of the turning wheel: what is in the bands"""
    for k in range(PHASES):
        pic = scene(k)
        yield [[pic[y][x:x + w] for y in range(y0, y0 + h)] for x, y0, w, h in bands()]



CLOCK = {"leaves": (50, 52), "chimney": (91, 68), "smoke": 46, "boat": 59, "cat": 87, "walk": 83, "tree": ((44, 80), (44, 80)),
         "walker": """
....y.y.y.........
....yyyyy.........
...yyRRRR.........
..wwwwwww.........
..yyyRRRR...yyyy..
.yyy.RRR...y.nn.y.
.yy.VVVV..y..nn..y
.y.VVVVVRRRR.nn..y
...VVVVV..ynnnnnny
...VVVVV..ynnnnnny
..VVVVVVV.y..nn..y
..VVVVVVV.y..nn..y
..VVVVVVV..y.nn.y.
.VVVVVVVVV..yyyy..
...nn..nn.........
""", "walker2": """
....nn.nn.........
"""}


def clock(season):
    v = Canvas(10)
    put, rnd = v.put, v.rnd
    snow = season == WINTER

    # the town over the river: a hill with a castle, houses, a church with a dome
    wood = [(GREEN, LGREEN), (GREEN, GREEN), (BROWN, YELLOW), (WHITE, SILVER)][season]
    for x in range(W):
        top = 56 - 8 * math.exp(-((x - 24) / 17) ** 2) - 3 * math.exp(-((x - 150) / 20) ** 2) + .7 * math.sin(x * .9)
        for y in range(int(top), SHORE):
            put(x, y, dith(x, y, .35 + .3 * math.sin(x * .7 + y), *wood))
    v.box(16, 43, 32, 49, lambda x, y: SILVER if (x + y * 2) % 7 else GREY)
    v.box(20, 41, 24, 49, lambda x, y: SILVER if x < 23 else GREY)
    for x in range(16, 33, 2):
        put(x, 42, SILVER)
    for i in range(3):
        v.box(20 + i, 40 - i, 24 - i, 40 - i, WHITE if snow else RED)
    for x, y in ((22, 44), (27, 45), (30, 45), (18, 45)):
        put(x, y, LRED)
    walls = (YELLOW, WHITE, LCYAN, SILVER, LPURPLE, YELLOW, WHITE)
    x, k = 38, 0
    while x < W:
        w, h = rnd.choice((6, 7, 8)), rnd.choice((6, 8, 9))
        c = walls[k % 7]
        v.box(x, SHORE - h, x + w - 1, SHORE - 1, c)
        v.box(x + w - 1, SHORE - h, x + w - 1, SHORE - 1, GREY)
        for i in range(3):
            v.box(x + i - (i == 0), SHORE - h - 1 - i, x + w - 1 - i + (i == 0), SHORE - h - 1 - i,
                  WHITE if snow else RED if k % 3 else BROWN)
        for wy in range(SHORE - h + 1, SHORE - 2, 3):
            for wx in range(x + 1, x + w - 2, 2):
                put(wx, wy, LRED if rnd.random() < .7 else GREY)
        x += w + (rnd.random() < .3)
        k += 1
    v.box(81, 48, 92, SHORE - 1, lambda x, y: WHITE if x < 90 else SILVER)      # the church
    for i in range(7):
        half = 6 * math.cos(i / 7 * 1.45)
        v.box(int(86.5 - half), 47 - i, int(86.5 + half), 47 - i, WHITE if snow and i > 2 else CYAN if i % 3 else BLUE)
    v.box(86, 38, 87, 40, YELLOW)
    for tx in (78, 93):
        v.box(tx, 46, tx + 2, SHORE - 1, lambda x, y: SILVER if x > tx + 1 else WHITE)
        v.box(tx, 44, tx + 2, 45, CYAN)
        put(tx + 1, 43, CYAN)
        put(tx + 1, 50, LRED)
    for wx in (83, 86, 89):
        v.box(wx, 50, wx, 54, LRED)
    v.box(0, SHORE - 1, W - 1, SHORE - 1, WHITE if snow else GREY)              # the quay

    for y in range(SHORE, BANK):                # glints; the rest is the sky's
        for _ in range(2 + (y - SHORE) // 4):
            x = rnd.randrange(W)
            v.line(x, y, x + 2 + rnd.randrange(6), y, WHITE if snow else LBLUE if y % 2 else CYAN)
    if snow:                                    # ice, and people on it
        for y in range(SHORE + 1, BANK):
            for x in range(W):
                if dith(x, y, .3 + (y - SHORE) / 18, 0, 1):
                    put(x, y, LCYAN if (x + y) % 5 else WHITE)
        for k, (x, y) in enumerate(((78, 60), (87, 63), (149, 62), (49, 60))):
            c = (RED, GREEN, PURPLE, BLUE)[k]
            v.box(x, y, x + 1, y, BROWN)
            v.box(x - 1, y + 1, x + 2, y + 3, c)
            v.line(x - 1, y + 2, x - 3, y + 1 + k % 2, c)
            v.line(x + 2, y + 2, x + 4, y + 1 + (k + 1) % 2, c)
            v.line(x, y + 4, x - 1, y + 6, GREY)
            v.line(x + 1, y + 4, x + 3, y + 5, GREY)

    # the near side
    grass = [(LGREEN, GREEN), (GREEN, GREEN), (GREEN, BROWN), (WHITE, SILVER)][season]

    def bank(x):
        return BANK - .5 + 1.2 * math.sin(x / 19)
    for x in range(W):
        for y in range(int(bank(x)), H):
            f = .3 + (y - BANK) / 70 + .28 * math.sin(x / 11 + y / 3)
            put(x, y, LGREEN if season == SUMMER and rnd.random() < .12 else dith(x, y, min(max(f, 0), 1), *grass))
        put(x, bank(x), [LGREEN, LGREEN, BROWN, WHITE][season])
    for y in range(89, H):                      # a gravel path along the front
        for x in range(W):
            if y > 90 + 1.5 * math.sin(x / 12):
                put(x, y, (WHITE if (x * 3 + y * 7) % 11 else SILVER) if snow else
                    YELLOW if (x * 5 + y * 3) % 7 == 0 else BROWN if (x * 3 + y * 5) % 11 == 0 else SILVER)
    if season in (SPRING, SUMMER):              # flowers along it
        inks = (RED, YELLOW, LPURPLE, WHITE) if season == SPRING else (YELLOW, RED, WHITE, PURPLE)
        for x in range(3, W - 3):
            for y in (87, 88, 89):
                if (x + y) % 3 == 0:
                    put(x, y, inks[x // 9 % 4])
                elif (x + y) % 3 == 1:
                    put(x, y, GREEN)
    if season == AUTUMN:
        for _ in range(150):
            put(rnd.randrange(W), rnd.randrange(76, H), rnd.choice((RED, YELLOW, BROWN)))

    big_wheel(v, snow)
    carousel(v, snow)
    tree(v, season)
    stall(v, snow)
    frame(v, 2, BROWN)                          # (black is see-through here)
    return v.pic


def big_wheel(v, snow):
    """12 cabins, their windows lit at night"""
    cx, cy, rx, ry = 126, 45, 27, 23
    for s in (-1, 1):                           # its legs
        v.line(cx + s, cy, cx + s * 15, 87, GREY, 3)
        v.line(cx + s, cy, cx + s * 15, 87, SILVER, 1)
    v.line(cx - 9, 70, cx + 10, 70, GREY)
    v.line(cx - 9, 70, cx + 13, 86, GREY)
    v.line(cx + 10, 70, cx - 12, 86, GREY)
    for k in range(18):                         # spokes
        a = 2 * math.pi * (k + .5) / 18
        v.line(cx, cy, cx + rx * math.sin(a), cy - ry * math.cos(a), SILVER if k % 2 else GREY)
    for f, c in ((1, GREY), (.97, SILVER), (.84, SILVER)):    # two rims
        for i in range(720):
            a = math.pi * i / 360
            v.put(round(cx + rx * f * math.sin(a)), round(cy - ry * f * math.cos(a)), c)
    for i in range(48):                         # lamps on the outer one
        a = math.pi * (i + .5) / 24
        v.put(round(cx + rx * math.sin(a)), round(cy - ry * math.cos(a)), YELLOW if i % 2 else RED)
    v.box(cx - 2, cy - 2, cx + 2, cy + 2, RED)
    v.box(cx - 1, cy - 1, cx + 1, cy + 1, YELLOW)
    for k in range(12):                         # the cabins hang down
        a = 2 * math.pi * k / 12
        x, y = round(cx + rx * math.sin(a)), round(cy - ry * math.cos(a))
        c = (RED, WHITE, GREEN, BLUE, PURPLE, CYAN)[k % 6]
        v.box(x - 2, y, x + 3, y, WHITE if snow else c)
        v.box(x - 3, y + 1, x + 4, y + 1, c)
        v.box(x - 2, y + 2, x + 3, y + 3, LRED)
        v.box(x, y + 2, x + 1, y + 3, c)
        v.box(x - 3, y + 4, x + 4, y + 5, c)
    v.box(cx - 17, 86, cx + 19, 88, lambda x, y: WHITE if snow and y == 86 else BROWN if y == 88 else RED if (x // 3) % 2 else WHITE)
    v.box(cx - 3, 78, cx + 4, 86, YELLOW)       # where one pays
    v.box(cx - 4, 76, cx + 5, 77, WHITE if snow else BLUE)
    v.box(cx - 1, 80, cx + 2, 82, LRED)


def carousel(v, snow):
    x0, x1, top, base = 7, 45, 66, 87
    mid = (x0 + x1) // 2
    v.box(mid - 5, top + 3, mid + 5, base - 2, lambda x, y: YELLOW if x % 5 == 2 or y == top + 9 else PURPLE)   # its middle
    v.box(mid - 3, top + 5, mid + 3, top + 7, LRED)
    for i in range(13):                         # a striped roof
        half = 3 + 16.5 * (i / 12) ** .8
        for x in range(int(mid - half), int(mid + half) + 1):
            stripe = int((x - mid) / half * 5.5 + 20) % 2
            c = RED if stripe else WHITE
            v.put(x, top - 11 + i, (WHITE if (x + i) % 4 else SILVER) if snow and i < 9 else c)
    for x in range(x0, x1 + 1):                 # its edge, with lamps
        v.box(x, top + 2, x, top + 3, YELLOW if x % 4 else LRED)
        if x % 4 < 2:
            v.put(x, top + 4, RED)
    v.line(mid, top - 17, mid, top - 11, BROWN)
    v.box(mid + 1, top - 17, mid + 6, top - 15, lambda x, y: BLUE if x < mid + 6 or y == top - 16 else 0)
    for k, x in enumerate((11, 20, 33, 41)):    # horses on poles
        y = base - 9 + (k % 2) * 3
        c, saddle = ((WHITE, RED), (BROWN, YELLOW), (SILVER, GREEN), (WHITE, BLUE))[k]
        v.line(x, top + 5, x, base - 2, YELLOW)
        v.box(x - 3, y, x + 2, y + 2, c)
        v.box(x + 2, y - 3, x + 3, y, c)
        v.box(x + 3, y - 3, x + 4, y - 2, c)
        v.box(x - 1, y, x, y + 1, saddle)
        v.put(x - 4, y + 1, saddle)
        for lx, d in ((x - 3, -1), (x + 2, 1)):
            v.line(lx, y + 3, lx + d, y + 4, c)
    v.box(x0, base - 2, x1, base, lambda x, y: (WHITE if snow else YELLOW) if y == base - 2 else BLUE if (x // 4) % 2 else CYAN)


def tree(v, season):
    """a chestnut"""
    rnd, put = v.rnd, v.put
    snow = season == WINTER
    tx, ty = 63, 88

    def limb(x, y, a, n, w, depth):
        for i in range(int(n)):
            for k in range(max(1, round(w))):
                put(x + k - w / 2, y, BROWN if k or depth else GREY)
            if snow and depth and abs(math.cos(a)) > .45:
                put(x, y - 1, WHITE)
            x += math.cos(a)
            y += math.sin(a)
            a += rnd.uniform(-.05, .05)
        if depth < 4:
            for s in (-1, 1):
                limb(x, y, a + s * rnd.uniform(.35, .6), n * rnd.uniform(.62, .8), w * .55, depth + 1)
    limb(tx, ty, -math.pi / 2, 11, 5, 0)
    for k in range(-4, 5):
        put(tx + k, ty + abs(k) // 3, BROWN)
    if snow:
        return
    light, some, dark = [(LGREEN, LGREEN, GREEN), (LGREEN, GREEN, GREEN), (YELLOW, RED, BROWN)][season]
    for bx, by, rx, ry in ((tx, 58, 13, 10), (tx - 8, 67, 9, 7), (tx + 8, 66, 9, 7), (tx, 68, 12, 6)):
        for y in range(by - ry, by + ry + 1):
            for x in range(bx - rx, bx + rx + 1):
                d = ((x - bx) / rx) ** 2 + ((y - by) / ry) ** 2
                if d + rnd.random() * .3 > 1.1 or season == AUTUMN and rnd.random() < .14:
                    continue
                c = dith(x, y, ((x - bx) / rx + (y - by) / ry) / 2 + .5, light, dark)
                put(x, y, some if rnd.random() < .12 else c)
    if season == SPRING:                        # its candles
        for _ in range(26):
            x, y = int(rnd.gauss(tx, 8)), int(rnd.gauss(63, 5))
            if v.pic[y][x] in (light, dark):
                v.box(x, y - 1, x, y + 1, WHITE)
                put(x, y + 1, LPURPLE)


def stall(v, snow):
    """roast chestnuts, and what else there is"""
    x0, x1, base = 80, 97, 91
    v.box(90, 69, 92, 78, lambda x, y: GREY if x > 91 else SILVER)
    v.box(x0 + 1, 79, x1 - 1, base, lambda x, y: BLUE if y > 86 else GREY)
    v.box(x0 + 1, 80, x1 - 1, 85, LRED)
    v.box(x0 + 8, 80, x0 + 9, 85, BROWN)
    v.box(x0, 86, x1, 86, YELLOW)
    for x in range(x0 + 3, x1 - 1, 4):
        v.box(x, 88, x + 1, 89, YELLOW)
    for i in range(5):                          # an awning
        for x in range(x0 + 1 - i // 2 - 1, x1 + i // 2 + 1):
            c = WHITE if (x // 3) % 2 else GREEN
            if i < 4 or x % 3 != 2:
                v.put(x, 75 + i, WHITE if snow and i < 2 else c)
