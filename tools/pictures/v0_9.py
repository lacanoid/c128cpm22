"""The pictures of v0.9, trump IX: the Hermit with his lantern (CKTERM, with an owl, a
wolf and mist), and a windmill by a canal through the year (TWCLOCK), where he
walks by at night."""
import math

from mkpic import (BLACK, BLUE, BROWN, CYAN, GREEN, GREY, H, KEY, LBLUE, LCYAN, LGREEN, LPURPLE, LRED, PURPLE, RED,
                   SILVER, W, WHITE, YELLOW)

from pictures.draw import Canvas, dith
from pictures.v0_8 import LETTERS

NUMBER, NAME = "IX", "THE HERMIT"
SPRING, SUMMER, AUTUMN, WINTER = range(4)
SHORE, BANK = 58, 72                    # the canal: rows 58-71

LANTERN1 = """
....yy....
...y..y...
..nnnnnn..
.nnnnnnnn.
.n..yy..n.
.nyywwyyn.
.nywwwwyn.
.nywwwwyn.
.nyywwyyn.
.n..yy..n.
.nnnnnnnn.
..nnnnnn..
"""
LANTERN2 = """
....yy....
...y..y...
...nnnnnn.
.nnnnnnnn.
.n.yyyy.n.
.nywwwwyn.
.nywwwwyn.
.nywwwwyn.
.nywwwwyn.
.n.yyyy.n.
.nnnnnnnn.
.nnnnnn...
"""
SPRITES = {
    "LRMIST": """
......s.s.s.s...........
..s.s.wsw.wsws.s.s......
.s.swswswwswswwsws.s.s..
s.wswwswwwswwwswwswsws.s
.s.s.wswswswswswsws.s.s.
...s.s.s.s.s.s.s.s......
""",
    "LROWL1": """
nn..............nn
nsnn..........nnsn
.nssnn.n..n.nnssn.
..nnssnnnnnnssnn..
....nnnynnynnn....
......nnyynn......
......nssssn......
.......nssn.......
........nn........
""",
    "LROWL2": """
.......n..n.......
.......nnnn.......
.....nnynnynn.....
...nnsnnyynnsnn...
..nssnnssssnnssn..
.nssn..nssn..nssn.
.nsn....nn....nsn.
.nn............nn.
..................
""",
    "LRWOLF1": """
..................g.g...
.................ggggg..
gg...............ggygggg
.ggg...........gggggggg.
...gggggggggggggggggs...
....gggggggggggggggss...
....gsgsssssssggggg.....
...ggg..........ggg.....
..gg.gg........gg.gg....
.gg...gg......gg...gg...
""",
    "LRWOLF2": """
..................g.g...
.................ggggg..
.................ggygggg
gg.............gggggggg.
.ggggggggggggggggggss...
....gggggggggggggggss...
....gsgsssssssggggg.....
.....gggg......gggg.....
......ggg.......ggg.....
......gg........gg......
""",
    "LRLAMP1": LANTERN1,
    "LRLAMP2": LANTERN2,
}

# CKTERM. A sprite: (column, row, the column to begin again at), and how it moves:
# "bob" up and down, "alone" in front of nothing else, "stay" in its place, every n-th
# step of 1, 2, 4 or 8, its second shape. stars: (row, column), in these colours by turns
# (the third: the sky's). left: the column where a sprite comes in
BEACH = {
    "sprites": {"LRMIST": (30, 66, 132), "LROWL1": (4, 23, 136), "LRWOLF1": (4, 80, 130), "LRLAMP1": (72, 35, 0)},
    "moves": {"LRMIST": (("alone",), 8, None), "LROWL1": (("bob",), 1, "LROWL2"), "LRWOLF1": ((), 2, "LRWOLF2"),
              "LRLAMP1": (("stay",), 8, "LRLAMP2")},
    "stars": [(5, 78), (10, 88), (6, 99), (13, 106), (5, 115), (11, 122), (7, 128), (15, 94)],
    "twinkle": (WHITE, LCYAN, BLACK, YELLOW),
    "left": 4,
}
CLOCK = {"leaves": (52, 52), "chimney": (30, 57), "smoke": 42, "boat": 59, "cat": 87, "walk": 83, "tree": ((44, 88), (44, 78)),
         "walker": """
......gggg......
.....gssssg.....
.....gswRRg.....
.n...gswwRw.....
.n...gswww......
.n..gsswww......
.n.ggsswwsg..nn.
.nsgssssssssn..n
.nsgsssss.gg.nn.
.n.gsssss...nyyn
.n.gsssss...nyyn
.n.gssssss..nyyn
.nggssssss...nn.
.nggssssss......
.n..nn..nn......
""", "walker2": """
.n...nnnn.......
"""}


def numeral(v, text, x, y, c):
    """a Roman number, 9 rows high; the column after it"""
    for ch in text:
        if ch == "I":
            v.box(x + 1, y, x + 2, y + 8, c)
            v.box(x, y, x + 3, y, c)
            v.box(x, y + 8, x + 3, y + 8, c)
            x += 5
        else:                                   # X
            for i in range(9):
                v.box(x + 1 + i * 5 // 8, y + i, x + 2 + i * 5 // 8, y + i, c)
                v.box(x + 6 - i * 5 // 8, y + i, x + 6 - i * 5 // 8, y + i, c)
            for yy in (y, y + 8):
                v.box(x, yy, x + 2, yy, c)
                v.box(x + 5, yy, x + 7, yy, c)
            x += 9
    return x


def small(v, text, x, y, c):
    """3 x 5 letters"""
    from mkclock import font
    glyphs = font()
    for ch in text:
        if ch != " ":
            n = 10 + ord(ch) - 65
            for j, row in enumerate(glyphs[n * 5:n * 5 + 5]):
                for i in range(3):
                    if row >> (2 - i) & 1:
                        v.put(x + i, y + j, c)
        x += 4


def beach():
    """The Hermit, trump IX: an old man with a lantern on a mountain, at night"""
    v = Canvas(9)
    put, rnd = v.put, v.rnd
    sky = (BLACK, BLACK, BLUE, BLUE, PURPLE)
    for y in range(H):
        f = min(max(0, (y - 16) / 52), .999) * (len(sky) - 1)
        for x in range(W):
            put(x, y, dith(x, y, f - int(f), sky[int(f)], sky[int(f) + 1]))
    lx, ly = 77, 41                             # the lantern's middle
    for y in range(ly - 22, ly + 23):           # its light in the air
        for x in range(lx - 27, lx + 28):
            d = math.hypot((x - lx) * .85, y - ly)
            ray = .16 * math.cos(math.atan2(y - ly, (x - lx) * .85) * 6)
            f = 1.05 - d / 21 + ray
            if f > 0 and dith(x, y, min(f, .8), 0, 1):
                put(x, y, YELLOW if f > .5 else BROWN if f > .28 else PURPLE)
    for _ in range(55):
        x, y = rnd.randrange(5, W - 5), rnd.randrange(5, 44)
        if math.hypot((x - lx) * .85, y - ly) > 19 and (x > 70 or y > 23) and (y, x) not in BEACH["stars"]:
            put(x, y, rnd.choice((WHITE, SILVER, LCYAN, GREY)))

    def ridge(points, light, dark, snow, foot):
        for (x0, y0), (x1, y1) in zip(points, points[1:]):
            for x in range(x0, x1):
                top = y0 + (y1 - y0) * (x - x0) / (x1 - x0) + math.sin(x * 1.3) + rnd.random()
                peak = min(y0, y1)
                for y in range(int(top), foot):
                    lit = y1 > y0               # the light comes from the left of each
                    c = dith(x, y, (y - top) / 24, *(light if lit else dark))
                    if y < peak + snow + (x * 7 % 6) + 3 * math.sin(x * .8):
                        c = (LCYAN if (x + y) % 4 else WHITE) if lit else (LBLUE if (x + y) % 3 else CYAN)
                    put(x, y, c)
    ridge([(0, 60), (12, 50), (24, 62), (40, 44), (58, 66), (66, 60), (84, 72)], (BLACK, BLUE), (GREY, BLUE), 6, H)
    ridge([(100, 70), (120, 50), (130, 60), (146, 40), (160, 56)], (BLACK, BLUE), (GREY, BLUE), 7, H)
    ridge([(0, 74), (16, 64), (34, 78), (50, 70), (70, 84)], (GREY, BLACK), (GREY, BLUE), 5, H)

    def top(x):                                 # the peak he stands on
        return 78 + abs(x - 92) ** 1.15 * .2 + 1.2 * math.sin(x / 5)
    for x in range(W):
        for y in range(int(top(x)), H):
            lamp = 1 - math.hypot((x - lx) * .6, (y - 80) * 1.6) / 27
            c = dith(x, y, (y - top(x)) / 18 + .2 * math.sin(x / 9 + y / 3), WHITE, LCYAN)
            if y > top(x) + 9 + 3 * math.sin(x / 7):
                c = dith(x, y, .45 + .4 * math.sin(x / 11 + y / 4), LCYAN, LBLUE)
            if lamp > 0 and dith(x, y, lamp * .8, 0, 1):
                c = YELLOW
            put(x, y, c)
    for x, y in ((20, 92), (40, 90), (132, 90), (150, 93), (118, 94)):      # rocks
        for j in range(5):
            v.box(x - j, y + j - 2, x + 2 + j, y + j - 2, lambda i, k, x=x: GREY if i < x + 1 else BLACK)
        v.box(x - 1, y - 3, x + 2, y - 3, WHITE)

    # the old man, looking at his lantern: cloak, hood, beard, arm, staff
    foot, head = 82, 34
    for y in range(head + 8, foot + 1):
        t = (y - head - 8) / (foot - head - 8)
        left, right = 91 - 5 * t ** 1.4 - 1.5 * math.sin(t * 3), 102 + 7 * t ** .8
        for x in range(int(left), int(right) + 1):
            f = (x - left) / (right - left)
            fold = .22 * math.sin(x * 1.25 - t * 3)
            c = dith(x, y, min(max(f * 1.2 - .3 + fold, 0), 1), SILVER, GREY)
            put(x, y, BLACK if f > .97 or f > .72 and dith(x, y, f - .55, 0, 1) else c)
    for y in range(head - 3, head + 12):        # the hood
        for x in range(87, 105):
            d = ((x - 96.5) / 7.4) ** 2 + ((y - head - 3.5) / 7.8) ** 2
            if d <= 1:
                put(x, y, dith(x, y, (x - 89) / 17, SILVER, GREY))
    v.box(95, head - 5, 99, head - 4, GREY)
    v.box(90, head + 1, 94, head + 6, LRED)     # the face
    v.box(89, head + 3, 89, head + 4, LRED)     # the nose
    v.box(90, head, 94, head, WHITE)            # his brows
    put(91, head + 2, BLACK)
    v.box(94, head + 1, 94, head + 5, BROWN)
    for j in range(17):                         # the beard
        w = 4.6 * math.sin(min(1, (j + 4) / 9) * 1.6) * (1 - j / 24)
        for x in range(int(91.5 - w * .7), int(92 + w) + 1):
            put(x, head + 6 + j, SILVER if (x * 2 + j) % 5 == 0 else WHITE)
    put(91, head + 6, RED)
    for i in range(16):                         # the arm to the lantern
        x, y = 94 - i, head + 13 - i * .55
        w = 3 if i < 11 else 1
        v.box(int(x), int(y), int(x), int(y) + w, lambda a, b: LRED if a < 82 else SILVER if b < y + 2 else GREY)
    v.line(110, 30, 107, 84, YELLOW, 1)         # the staff
    v.line(111, 30, 108, 84, BROWN, 1)
    v.box(108, 28, 112, 30, BROWN)
    v.line(100, head + 14, 108, head + 19, GREY, 2)
    v.box(107, head + 18, 111, head + 21, LRED)
    v.box(88, 82, 94, 83, BROWN)                # shoes
    v.box(98, 82, 104, 83, BROWN)
    lantern = LANTERN1.split()                  # (the sprite is over it, and swings)
    for j, row in enumerate(lantern):
        for i, ch in enumerate(row):
            if ch != ".":
                put(BEACH["sprites"]["LRLAMP1"][0] + i, BEACH["sprites"]["LRLAMP1"][1] + j, KEY[ch])

    frame(v)
    bars = (WHITE, YELLOW, YELLOW, YELLOW, BROWN, BROWN, RED)
    for shadow in (1, 0):                       # the name, 3 x 2 a dot
        for i, ch in enumerate("CP/M"):
            for r_, row in enumerate(LETTERS[ch]):
                for c_, dot in enumerate(row):
                    if dot != ' ':
                        gx, gy = 8 + i * 15 + c_ * 2 + shadow, 7 + r_ * 2 + shadow
                        v.box(gx, gy, gx + 1, gy + 1, BLACK if shadow else bars[r_])
    v.box(134, 5, 153, 17, WHITE)               # the number
    v.box(134, 17, 154, 17, BROWN)
    v.box(154, 6, 154, 17, BROWN)
    numeral(v, NUMBER, 137, 7, RED)
    n = len(NAME) * 4 + 5                       # the card's name
    v.box(80 - n // 2, 90, 80 - n // 2 + n, H - 1, WHITE)
    v.box(80 - n // 2, 90, 80 - n // 2 + n, 90, BROWN)
    small(v, NAME, 83 - n // 2, 93, RED)
    return v.pic


def frame(v, wide=3, corner=BLACK):
    """a card's edge: paper, and a thin line inside"""
    for y in range(H):
        for x in range(W):
            d = min(x, y, W - 1 - x, H - 1 - y)
            if d < wide - 1:
                v.put(x, y, WHITE)
            elif d == wide - 1:
                v.put(x, y, BROWN)
    for x in (0, W - 1):
        for y in (0, H - 1):
            v.put(x, y, corner)


def clock(season):
    v = Canvas(9)
    put, rnd = v.put, v.rnd
    snow = season == WINTER

    # far away: flat land, poplars, a church, a second mill
    field = [(GREEN, LGREEN), (YELLOW, GREEN), (BROWN, YELLOW), (WHITE, SILVER)][season]
    for x in range(W):
        top = 52 + .8 * math.sin(x / 13) + .6 * math.sin(x / 5)
        for y in range(int(top), SHORE):
            put(x, y, dith(x, y, .3 + .4 * math.sin(x / 9 + y), *field))
    for x0 in (93, 98, 103, 108, 148, 153, 158):
        for y in range(39, 54):
            half = 1.6 * math.sin((y - 38) / 16 * math.pi) + .4
            for x in range(int(x0 - half), int(x0 + half) + 1):
                if snow and (x + y) % 2:
                    continue
                put(x, y, [(LGREEN, GREEN), (GREEN, GREEN), (YELLOW, BROWN), (GREY, BROWN)][season][(x + y) % 2])
        v.box(x0, 52, x0, 54, BROWN)
    v.box(4, 45, 8, 54, lambda x, y: SILVER if x < 6 else GREY)     # the church
    for i in range(9):
        v.box(4 + i // 4, 44 - i, 8 - i // 4, 44 - i, WHITE if snow and i < 5 else CYAN if i % 2 else BLUE)
    v.box(9, 49, 19, 54, lambda x, y: SILVER if (x + y) % 5 else GREY)
    v.box(8, 46, 19, 48, WHITE if snow else RED)
    for wx in (11, 14, 17):
        v.box(wx, 50, wx, 52, LRED)
    hedge = [(GREEN, LGREEN), (GREEN, GREEN), (BROWN, RED), (WHITE, GREY)][season]
    for x in range(W):
        for y in range(int(55 - abs(math.sin(x * .35)) * 1.7), SHORE):
            put(x, y, hedge[(x * 5 + y * 3) % 7 < 2])
    for y in range(SHORE, BANK):                # glints; the rest is the sky's
        for _ in range(2 + (y - SHORE) // 4):
            x = rnd.randrange(W)
            v.line(x, y, x + 2 + rnd.randrange(5), y, WHITE if snow else LBLUE if y % 2 else CYAN)
    if snow:                                    # ice, with skates' tracks
        for y in range(SHORE + 1, BANK):
            for x in range(W):
                if dith(x, y, .3 + (y - SHORE) / 18, 0, 1):
                    put(x, y, LCYAN if (x + y) % 5 else WHITE)
        for k in range(3):
            for x in range(20 + k * 40, 70 + k * 40):
                put(x, 64 + k + 2 * math.sin(x / 8 + k), WHITE)

    # the near side
    grass = [(LGREEN, GREEN), (GREEN, GREEN), (GREEN, BROWN), (WHITE, SILVER)][season]

    def bank(x):
        return BANK - 1 + 1.4 * math.sin(x / 23) - 3 / (1 + math.exp((104 - x) / 5))
    for x in range(W):
        for y in range(int(bank(x)), H):
            f = .35 + (y - BANK) / 60 + .3 * math.sin(x / 13 + y / 4)
            c = dith(x, y, min(max(f, 0), 1), *grass)
            put(x, y, LGREEN if season == SUMMER and rnd.random() < .13 else c)
        put(x, bank(x), [LGREEN, LGREEN, BROWN, WHITE][season])
        if x % 3 and season != WINTER and rnd.random() < .5:        # reeds
            v.line(x, bank(x) - rnd.randrange(1, 4), x, bank(x), BROWN if season == AUTUMN else GREEN)
    if season == SPRING:                        # tulips, in rows to a point far away
        tulip = (RED, YELLOW, LPURPLE, WHITE, LRED, PURPLE)
        for y in range(82, H):
            for x in range(W):
                row = (x - 80) / (1 + (y - 82) / 9) / 4.5 + 90
                if row % 1 < .62:
                    c = tulip[int(row) % 6]
                    c = RED if c == LRED else c             # (LRED is a window)
                    put(x, y, GREEN if (x + y * 2) % 4 == 0 else c)
                else:
                    put(x, y, GREEN)
    if season == SUMMER:                        # poppies and corn
        for y in range(84, H):
            for x in range(W):
                if y > 86 + 2 * math.sin(x / 7):
                    put(x, y, dith(x, y, .3 + .3 * math.sin(x * 2.1), YELLOW, BROWN))
        for _ in range(60):
            x, y = rnd.randrange(W), rnd.randrange(87, H - 1)
            v.box(x, y, x + 1, y, RED)
        for _ in range(40):
            put(rnd.randrange(W), rnd.randrange(75, 84), rnd.choice((WHITE, YELLOW)))
    if season == AUTUMN:                        # sheaves
        for y in range(84, H):
            for x in range(W):
                if (x + (y - 84) * (x - 80) // 40) % 6 == 0:
                    put(x, y, YELLOW)
        for sx, sy in ((18, 95), (92, 93), (150, 96)):
            for j in range(12):
                half = 1.5 + abs(j - 7) * .75
                for x in range(int(sx - half), int(sx + half) + 1):
                    put(x, sy - 11 + j, RED if j == 7 else YELLOW if (x + j // 3) % 3 else BROWN)

    # the cottage, thatched
    hx, hy = 8, 84
    v.box(hx, hy - 10, hx + 25, hy, lambda x, y: SILVER if y == hy or (x * 3 + y * 5) % 23 == 0 else WHITE)
    for i in range(13):
        roof = (WHITE, SILVER) if snow else (YELLOW, BROWN)
        v.box(hx - 2 + i, hy - 10 - i, hx + 27 - i, hy - 10 - i,
              lambda x, y, i=i: BROWN if snow and i == 0 else roof[(x * 3 + y) % 5 == 0 or i == 0])
    v.box(28, 58, 31, 68, lambda x, y: BROWN if (x + y) % 3 else RED)
    if snow:
        v.box(27, 58, 32, 58, WHITE)
    for wx in (hx + 2, hx + 18):
        v.box(wx, hy - 8, wx + 5, hy - 3, GREEN)
        v.box(wx + 1, hy - 7, wx + 4, hy - 4, LRED)
    v.box(hx + 11, hy - 8, hx + 15, hy, lambda x, y: YELLOW if (x, y) == (hx + 14, hy - 4) else BLUE)

    # the mill
    cx, base, top = 128, 88, 47
    for y in range(top, base + 1):
        half = 8 + (y - top) * .19
        for x in range(int(cx - half), int(cx + half) + 1):
            f = (x - cx + half) / (2 * half)
            if y > base - 9:
                c = dith(x, y, f * 1.2 - .3, RED, BROWN) if (y % 3 or 0) and (x + y // 3 * 3) % 6 else SILVER
            else:
                c = dith(x, y, f * 1.3 - .35, BROWN if (y - top) % 4 else GREY, GREY)
            put(x, y, c)
    v.box(cx - 14, base - 10, cx + 15, base - 10, WHITE)            # the gallery
    for x in range(cx - 14, cx + 16, 3):
        v.box(x, base - 13, x, base - 11, WHITE)
    v.box(cx - 14, base - 13, cx + 15, base - 13, WHITE)
    v.box(cx - 2, base - 7, cx + 3, base, GREEN)
    v.box(cx - 2, base - 7, cx + 3, base - 7, WHITE)
    for wx, wy in ((cx - 6, 69), (cx + 4, 69), (cx - 1, 60)):
        v.box(wx - 1, wy - 1, wx + 3, wy + 4, WHITE)
        v.box(wx, wy, wx + 2, wy + 3, LRED)
    for i in range(9):                                              # the cap
        half = 9.5 - i * i * .1
        v.box(int(cx - half), top - i, int(cx + half), top - i,
              lambda x, y, i=i: WHITE if snow and i > 3 else dith(x, y, (x - cx + 9) / 26, CYAN, BLUE))
    hubx, huby = cx - 1, 44
    for k in range(4):                                              # the sails
        a = math.radians(24 + 90 * k)
        ux, uy = math.cos(a), math.sin(a)
        for i in range(5, 28):
            for j in range(1, 6):
                x, y = hubx + ux * i - uy * j, huby + uy * i + ux * j
                if i % 4 == 0 or j == 5:
                    put(x, y, BROWN)
                elif not snow or i % 4 == 1 and j < 4:
                    put(x, y, WHITE if not snow else SILVER)
        v.line(hubx, huby, hubx + ux * 28, huby + uy * 28, BROWN, 2)
    v.box(hubx - 1, huby - 1, hubx + 2, huby + 1, RED)
    for i in range(180):                                            # a path to it
        t = i / 180
        x0, y = 74 + 52 * t ** .8, 99 - 10 * t
        v.line(x0 - 6 + 4 * t, y, x0 + 6 - 4 * t, y, SILVER if snow else BROWN if i % 5 else SILVER)

    # an apple tree
    tx, ty = 66, 88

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
                limb(x, y, a + s * rnd.uniform(.4, .7), n * rnd.uniform(.62, .8), w * .55, depth + 1)
    limb(tx, ty, -math.pi / 2, 13, 5, 0)
    for k in range(-4, 5):
        put(tx + k, ty + abs(k) // 3, BROWN)
    if not snow:
        tone = [(WHITE, WHITE, LPURPLE), (LGREEN, LGREEN, GREEN), (YELLOW, RED, BROWN)][season]
        for bx, by, rx, ry in ((tx, 57, 14, 9), (tx - 11, 64, 10, 7), (tx + 11, 63, 10, 7), (tx, 66, 12, 6)):
            for y in range(by - ry, by + ry + 1):
                for x in range(bx - rx, bx + rx + 1):
                    d = ((x - bx) / rx) ** 2 + ((y - by) / ry) ** 2
                    if d + rnd.random() * .35 > 1.1 or season == AUTUMN and rnd.random() < .16:
                        continue
                    c = dith(x, y, ((x - bx) / rx + (y - by) / ry) / 2 + .5, tone[0], tone[2])
                    put(x, y, tone[1] if rnd.random() < .12 else c)
        if season in (SUMMER, AUTUMN):
            for _ in range(18):
                x, y = rnd.gauss(tx, 9), rnd.gauss(61, 5)
                if v.pic[int(y)][int(x)] in (*tone, 0):
                    v.box(int(x), int(y), int(x) + 1, int(y), RED)
        if season == AUTUMN:
            for _ in range(40):
                put(rnd.gauss(tx, 12), rnd.uniform(86, 92), rnd.choice((RED, YELLOW)))
    if snow:                                                        # a snowman
        sx, sy = 98, 94
        for cy, r in ((sy, 6), (sy - 8, 4), (sy - 14, 3)):
            for y in range(-r, r + 1):
                for x in range(-r - 1, r + 2):
                    if (x / 1.15) ** 2 + y * y <= r * r + .5:
                        put(sx + x, cy + y, WHITE if x < r / 2 else LCYAN if (x + y) % 2 else SILVER)
        v.box(sx - 4, sy - 17, sx + 4, sy - 17, BLUE)
        v.box(sx - 2, sy - 21, sx + 2, sy - 18, lambda x, y: RED if y == sy - 18 else BLUE)
        put(sx - 1, sy - 15, GREY)
        put(sx + 2, sy - 15, GREY)
        v.box(sx + 1, sy - 13, sx + 4, sy - 13, BROWN)
        v.box(sx - 4, sy - 11, sx + 4, sy - 11, GREEN)
        v.box(sx + 4, sy - 10, sx + 4, sy - 8, GREEN)
        v.line(sx - 5, sy - 7, sx - 11, sy - 10, BROWN)
        v.line(sx + 5, sy - 7, sx + 11, sy - 11, BROWN)
        for y in (9, 6, 2):
            put(sx, sy - y, GREY)
    frame(v, 2, BROWN)                          # (black is see-through here)
    return v.pic
