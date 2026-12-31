"""The pictures of v0.11, trump XI: Strength, who closes a lion's mouth with her bare hands,
under a sign of infinity that a light runs along; the lion's tail sways, and its cub is after a
butterfly (CKTERM); and a castle over a lake through the year, with two stone lions on the
shore (TWCLOCK), of which one goes for a walk at night."""
import math

from mkpic import (BLACK, BLUE, BROWN, CYAN, GREEN, GREY, H, LBLUE, LCYAN, LGREEN, LPURPLE, LRED, PURPLE, RED,
                   SILVER, W, WHITE, YELLOW)

from pictures.draw import Canvas, dith
from pictures.v0_8 import LETTERS
from pictures.v0_9 import frame, numeral, small

SHORE, BANK = 58, 72                    # the lake: rows 58-71
NUMBER, NAME = "XI", "STRENGTH"
SPRING, SUMMER, AUTUMN, WINTER = range(4)
PHASES = 12

SPRITES = {
    "LRCUB1": """
...............n..n...
nn............nnnnnnn.
nyn...........nyyyyyyn
.nyn..........nbyybyyn
.nyynnnnnnnnnnnywwwwr.
..nyyyyyyyyyyyyyywwn..
...nyyyyyyyyyyyyyyn...
...nyywwwwwyyyyyyn....
..nyynnnnnnnyynnyyn...
..nn.nn.....nn...nn...
""",
    "LRCUB2": """
...............n..n...
..............nnnnnnn.
nnn...........nyyyyyyn
nyyn..........nbyybyyn
.nnynnnnnnnnnnnywwwwr.
..nyyyyyyyyyyyyyywwn..
...nyyyyyyyyyyyyyyn...
...nyywwwwwyyyyyyn....
....nyynnnnnnyyyn.....
.....nn.n....nn.n.....
""",
    "LRFLY1": """
RR....RR
RyR..RyR
RRRbbRRR
.RybbyR.
..RbbR..
""",
    "LRFLY2": """
..R..R..
..Rb.R..
..RbbR..
..ybby..
...bb...
""",
}

# CKTERM (v0_9.py says what these are)
BEACH = {
    "sprites": {"LRFLY1": (34, 72, 146), "LRCUB1": (4, 80, 130)},
    "moves": {"LRFLY1": (("bob",), 2, "LRFLY2"), "LRCUB1": ((), 2, "LRCUB2")},
    "stars": [(6, 70), (10, 82), (7, 96), (16, 108), (8, 118), (24, 150), (22, 132), (26, 12)],
    "twinkle": (WHITE, YELLOW, BLUE, LCYAN),
    "left": 4,
}
EX, EY = 60, 24                         # the sign's middle
TAIL = (134, 44, 18, 26)                # where the tail is: column, row, width, height


def way(k, n=96):
    """a place on the sign"""
    a = 2 * math.pi * k / n
    d = 1 + math.sin(a) ** 2
    return EX + 17 * math.cos(a) / d, EY + 13 * math.sin(a) * math.cos(a) / d


def infinity(v, phase):
    for k in range(192):
        x, y = way(k, 192)
        for dx, dy, c in ((0, 0, YELLOW), (1, 0, YELLOW), (0, 1, BROWN), (1, 1, BROWN)):
            if c == YELLOW or v.pic[round(y) + dy][round(x) + dx] not in (YELLOW, WHITE):
                v.put(round(x) + dx, round(y) + dy, c)
    for half in (0, 48):                # two lights, each half the way round
        for i in range(8):
            x, y = way(half + 48 * phase / PHASES - i)
            v.box(round(x), round(y), round(x) + 1, round(y), WHITE if i < 5 else LCYAN)


def tail(v, phase):
    a = 2 * math.pi * phase / PHASES
    x, y = 135., 69.
    for i in range(24):
        turn = -.9 + i * .05 + .5 * math.sin(a - i * .13) * i / 24 * 2
        nx, ny = x + math.cos(turn) * .75, y + math.sin(turn) - .25
        v.box(round(nx), round(ny), round(nx) + 2 - (i > 12), round(ny), BROWN)
        v.box(round(nx), round(ny), round(nx) + 1 - (i > 12), round(ny), YELLOW)
        x, y = nx, ny
    for dy in range(-4, 3):
        w = (1, 2, 3, 3, 3, 2, 1)[dy + 4]
        v.box(round(x) - w // 2, round(y) + dy, round(x) - w // 2 + w, round(y) + dy,
              lambda p, q: RED if (p + q) % 3 == 0 else BROWN)


def bands():
    return [(EX - 18, EY - 6, 38, 13), TAIL]


def scene(phase):
    v = Canvas(11)
    put, rnd = v.put, v.rnd
    sky = (BLUE, BLUE, PURPLE, LPURPLE, LRED, YELLOW, YELLOW)
    for y in range(68):
        f = y / 68 * (len(sky) - 1)
        i = int(f)
        for x in range(W):
            put(x, y, dith(x, y, f - i, sky[i], sky[min(i + 1, len(sky) - 1)]))
    for _ in range(34):
        x, y = rnd.randrange(5, W - 5), rnd.randrange(5, 24)
        if math.hypot(x - EX, y - EY) > 24:
            put(x, y, rnd.choice((WHITE, LCYAN, YELLOW)))
    for x in range(W):                          # mountains, near ones green
        top = 45 - 13 * max(0, 1 - abs(x - 22) / 20) - 9 * max(0, 1 - abs(x - 140) / 16) + 1.5 * math.sin(x * .8) + math.sin(x * .33)
        for y in range(int(top), 70):
            snow = y < top + 4 + math.sin(x * 1.3) and top < 41
            put(x, y, (WHITE if (x + y) % 4 else LCYAN) if snow else dith(x, y, (y - top) / 26, PURPLE, LBLUE))
        top = 62 + 2.5 * math.sin(x / 15) + math.sin(x / 4)
        for y in range(int(top), H):
            put(x, y, dith(x, y, .3 + (y - 62) / 70 + .25 * math.sin(x / 9 + y / 4), LGREEN, GREEN))
    for _ in range(90):                         # flowers
        x, y = rnd.randrange(5, W - 5), rnd.randrange(72, 96)
        c = rnd.choice((RED, WHITE, YELLOW, LPURPLE))
        v.box(x, y, x + 1, y, c)
        put(x, y + 1, GREEN)

    infinity(v, phase)
    tail(v, phase)
    lion(v)
    lady(v)
    hands(v)
    frame(v)
    bars = (WHITE, YELLOW, YELLOW, YELLOW, BROWN, BROWN, RED)
    for shadow in (1, 0):                       # the name, 2 x 2 a dot
        for i, ch in enumerate("CP/M"):
            for r_, row in enumerate(LETTERS[ch]):
                for c_, dot in enumerate(row):
                    if dot != ' ':
                        gx, gy = 7 + i * 13 + c_ * 2 + shadow, 6 + r_ * 2 + shadow
                        v.box(gx, gy, gx + 1, gy + 1, BLACK if shadow else bars[r_])
    v.box(137, 5, 153, 17, WHITE)               # the number
    v.box(137, 17, 154, 17, BROWN)
    v.box(154, 6, 154, 17, BROWN)
    numeral(v, NUMBER, 139, 7, RED)
    n = len(NAME) * 4 + 5                       # the card's name
    v.box(80 - n // 2, 90, 80 - n // 2 + n, H - 1, WHITE)
    v.box(80 - n // 2, 90, 80 - n // 2 + n, 90, BROWN)
    small(v, NAME, 83 - n // 2, 93, RED)
    return v.pic


LX, LY = 95, 52                         # the lion's face


def lion(v):
    put = v.put

    def blob(cx, cy, rx, ry, light, dark, bias=0):
        for y in range(int(cy - ry), int(cy + ry) + 1):
            for x in range(int(cx - rx), int(cx + rx) + 1):
                a, b = (x - cx) / rx, (y - cy) / ry
                if a * a + b * b <= 1:
                    put(x, y, dith(x, y, min(max((a + b) * .5 + .3 + bias, 0), 1), light, dark))
    blob(124, 70, 16, 17, YELLOW, BROWN)        # it sits: the haunch, the back, the breast
    for i in range(40):
        t = i / 39
        blob(100 + 20 * t, 60 + 8 * t, 13 + 2 * t, 14, YELLOW, BROWN, -.05)
    blob(125, 74, 13, 12, YELLOW, BROWN, -.1)
    for x0, y1 in ((92, 88), (104, 87)):        # forelegs, paws
        for y in range(64, y1 + 1):
            v.box(x0, y, x0 + 7, y, lambda x, q: dith(x, q, (x - x0) / 8, YELLOW, BROWN))
        v.box(x0 - 3, y1 - 2, x0 + 7, y1 + 1, lambda x, q: YELLOW if q < y1 + 1 else BROWN)
        for k in (-1, 2):
            v.box(x0 + k, y1 - 1, x0 + k, y1 + 1, BROWN)
    v.box(110, 84, 129, 88, lambda x, q: YELLOW if q < 87 else BROWN)
    for k in (112, 115):
        v.box(k, 86, k, 88, BROWN)
    for y in range(LY - 26, LY + 29):           # the mane: locks from the middle
        for x in range(LX - 27, LX + 28):
            a, r = math.atan2((y - LY) * 1.1, x - LX), math.hypot(x - LX, (y - LY) * .98)
            lock = abs((a * 9 / math.pi + .06 * r) % 1 - .5) * 2
            edge = 20.5 + 4.5 * lock + 1.5 * math.sin(a * 3 + 1)
            if r <= edge:
                deep = lock * .55 + (r - 9) / 26
                if lock < .16:
                    c = RED if r > 11 else BROWN
                else:
                    c = dith(x, y, deep, BROWN, YELLOW) if r < edge - 2 else BROWN
                put(x, y, c)
    face = """
        ...nnn..................nnn...
        ..nyyyn..nnyyyyyynn....nyyyn..
        ..nyrrynyyyyyyyyyyyyynnyrryn..
        ...nryyyyyyyyyyyyyyyyyyyyrn...
        ....yyyyyyynyyyyynyyyyyyyy....
        ...yyyyyyyyynyyynyyyyyyyyyy...
        ...yynnnnnyyynynyyynnnnnyyy...
        ...ynkkkkknyyyyyyynkkkkknyy...
        ...yywVkkwynyyyyynywVkkwyyn...
        ...yyywwwyynyyyyynyywwwyyyn...
        ...yyyyyyynyyyyyyynyyyyyyyn...
        ....yyyyynyyyyyyyyynyyyyyn....
        ....yyyyyyyyyyyyyyyyyyyyyn....
        .....yyywwrrrrrrrrrwwyyyn.....
        .....yywwwwrrrrrrrwwwwyyn.....
        .....ywwswwwwrrrwwwwswwyn.....
        .....ywwwwswwwkwwwswwwwyn.....
        ......wwswwwwwkwwwwwswwn......
        ......wwwwwkkkkkkkwwwwsn......
        .......swkkkrrrrrkkkwsn.......
        .......sswwwrrrrrwwwssn.......
        ........sswwwwwwwwwssn........
        .........nsswwwwwssnn.........
        ...........nnnnnnn............
        """.split()
    inks = {"n": BROWN, "y": YELLOW, "r": RED, "k": BLACK, "w": WHITE, "s": SILVER, "V": LGREEN}
    for j, row in enumerate(face):
        for i, ch in enumerate(row):
            if ch != ".":
                put(LX - 15 + i, LY - 13 + j, inks[ch])


def lady(v):
    put = v.put

    def back(y):
        t = (y - 48) / 42
        return 49 - 11 * t ** 1.5 + 1.2 * math.sin(t * 6)

    def front(y):
        t = (y - 48) / 42
        return 63 - 4 * math.sin(min(t * 3, 1) * math.pi) + 12 * max(0, t - .25)
    for y in range(48, 91):                     # a white gown
        t, a, b = (y - 48) / 42, back(y), front(y)
        for x in range(int(a), int(b) + 1):
            f = (x - a) / (b - a)
            fold = .4 * math.sin(f * 15 - t * 2.5) * min(1, max(0, t * 2 - .3))
            put(x, y, SILVER if x in (int(a), int(b)) else dith(x, y, min(max(.75 - f + fold, 0), 1), WHITE, LCYAN))
        if y > 87:
            v.box(int(a), y, int(b), y, lambda p, q: LBLUE if (p + q) % 3 else WHITE)
    for i in range(16):                         # roses for a belt, and one end down
        y = 61 + .15 * i
        x = back(61) + i
        if x <= front(61):
            v.box(int(x), int(y), int(x), int(y) + 2, GREEN if i % 3 == 2 else RED)
    for i in range(14):
        v.box(56 + i // 4, 64 + i, 57 + i // 4, 64 + i, RED if i % 3 else GREEN)
    for y in range(34, 68):                     # her hair, long
        t = (y - 34) / 33
        a, b = 47 - 5 * t + 2 * math.sin(t * 7), 54 - 7 * t + 1.5 * math.sin(t * 7)
        for x in range(int(a), int(b) + 1):
            put(x, y, RED if (x * 2 + y) % 5 < 2 or x == int(b) else BROWN)
    v.box(53, 45, 57, 50, LRED)                 # neck, shoulders
    v.box(53, 46, 54, 49, BROWN)
    for j in range(4):
        v.box(51 + j, 49 + j, 61 - j, 49 + j, LRED)
    face = """
        ..nnnnnnnn....
        .nnnrnnnrnn...
        nnnnnnnnnnnn..
        nnrnnnRRRRn...
        nnnnnRRRRRR...
        rnnnRRRRRRR...
        nnnRRRnnRRR...
        nnrRRRRRRRR...
        nnnRRrkkRRRR..
        rnnRRRRRRRRR..
        nnnRRRRRRRR...
        nn.RRRRRrrr...
        nr.RRRRRRRR...
        n...RRRRRR....
        .....RRRR.....
        """.split()
    inks = {"n": BROWN, "R": LRED, "r": RED, "k": BLACK}
    for j, row in enumerate(face):
        for i, ch in enumerate(row):
            if ch != ".":
                put(49 + i, 31 + j, inks[ch])
    for i in range(12):                         # a wreath
        x, y = 49 + i, 33 - round(1.5 * math.sin(i / 11 * math.pi)) + i // 5
        put(x, y, LGREEN)
        put(x, y + 1, (RED, GREEN, YELLOW)[i % 3])
        if i % 3 == 0:
            put(x, y - 1, WHITE if i % 2 else RED)


def hands(v):
    """a sleeve and an arm to its nose, another below its jaw"""
    for x0, y0, x1, y1, sleeve in ((60, 51, 86, 53, 10), (58, 55, 85, 67, 9)):
        n = x1 - x0
        for i in range(n + 1):
            x, y = x0 + i, round(y0 + (y1 - y0) * i / n + 1.5 * math.sin(i / n * math.pi))
            if i < sleeve:
                v.box(x, y - 2, x, y + 5 - i // 5, lambda p, q: LCYAN if q > y + 2 or i == sleeve - 1 else WHITE)
            else:
                v.box(x, y, x, y + 2, LRED)
                v.put(x, y + 3, BROWN)
        v.box(x0 + sleeve + 8, y0 + (y1 - y0) * (sleeve + 8) // n, x0 + sleeve + 9, y0 + (y1 - y0) * (sleeve + 8) // n + 3, YELLOW)
    v.box(86, 53, 93, 55, LRED)                 # over its nose
    v.box(86, 56, 90, 57, LRED)
    v.box(87, 58, 91, 58, BROWN)
    for y in (54, 56):
        v.box(90, y, 93, y, BROWN)
    v.box(84, 67, 93, 69, LRED)                 # under its chin
    v.box(84, 70, 92, 70, BROWN)
    v.box(90, 65, 92, 67, LRED)
    v.box(93, 66, 93, 68, BROWN)


def beach():
    """the card, as CKTERM starts with it"""
    return scene(0)


def turns():
    """what the light and the tail do: each phase, in the bands"""
    for k in range(PHASES):
        pic = scene(k)
        yield [[pic[y][x:x + w] for y in range(y0, y0 + h)] for x, y0, w, h in bands()]


CLOCK = {"leaves": (40, 52), "chimney": (25, 58), "smoke": 43, "boat": 59, "cat": 87, "walk": 84, "tree": ((26, 64), (44, 80)),
         "walker": """
............gsg...
ss.........gggsgs.
.ss.......gsgssss.
..s......ggsgsssss
..s......gsggsyss.
..ssssssssgsgsssss
...ssssssssgsgsgg.
...sssssssssgsgg..
...sssssssssssg...
...sssgggggssss...
...sss......sss...
..ss.s......s.ss..
..s..ss.....s..s..
.gg..gg....gg..gg.
""", "walker2": """
...gg.gg..gggg....
"""}

LION = """
...........gg...gg..
..........gsgggggsg.
.........gsgswwwwgg.
.........ggsgwwwwwg.
........gsgsgwwgwwwg
........ggsgswwwwwwg
.ggggg..gsgsgswwwgg.
gwwwwwgggggsgsswwwg.
gwwwwwwwwwwgsgsgggg.
gwswwwwwwwwwgsgswg..
gwwsswwwwwswwgsgwg..
gwwwwsssssgwwwwwwwgg
gswwwwwgsgswwwwwwwwg
.gggggggggggggggggg.
"""


def clock(season):
    v = Canvas(11)
    put, rnd = v.put, v.rnd
    snow = season == WINTER

    # mountains far away, a wood below them
    for x in range(W):
        top = 50 - 9 * max(0, 1 - abs(x - 66) / 24) - 7 * max(0, 1 - abs(x - 22) / 22) - 5 * max(0, 1 - abs(x - 95) / 14) \
            + math.sin(x * .8) + .7 * math.sin(x * 1.9)
        for y in range(int(top), SHORE):
            white = snow or y < top + 3 + math.sin(x * 1.7)
            put(x, y, (WHITE if (x + y) % 5 else LCYAN) if white and y < top + 7 else dith(x, y, (y - top) / 14, LBLUE, CYAN))
        wood = [(GREEN, LGREEN), (GREEN, GREEN), (BROWN, YELLOW), (WHITE, GREEN)][season]
        for y in range(int(54 + 1.2 * math.sin(x * .9) + math.sin(x * .31)), SHORE):
            put(x, y, wood[(x * 5 + y * 3) % 7 < 2])
    crag(v, snow, season)
    for y in range(SHORE, BANK):                # glints; the rest is the sky's
        for _ in range(2 + (y - SHORE) // 4):
            x = rnd.randrange(W)
            v.line(x, y, x + 2 + rnd.randrange(6), y, WHITE if snow else LBLUE if y % 2 else CYAN)
    if snow:                                    # ice
        for y in range(SHORE + 1, BANK):
            for x in range(W):
                if dith(x, y, .3 + (y - SHORE) / 18, 0, 1):
                    put(x, y, LCYAN if (x + y) % 5 else WHITE)

    # the near side
    grass = [(LGREEN, GREEN), (GREEN, GREEN), (GREEN, BROWN), (WHITE, SILVER)][season]
    for x in range(W):
        y0 = BANK + 1 + .8 * math.sin(x / 13)
        for y in range(int(y0), H):
            f = .3 + (y - BANK) / 70 + .25 * math.sin(x / 11 + y / 3)
            put(x, y, LGREEN if season == SUMMER and rnd.random() < .12 else dith(x, y, min(max(f, 0), 1), *grass))
        put(x, y0, [LGREEN, LGREEN, BROWN, WHITE][season])
    if season in (SPRING, SUMMER):              # beds of flowers
        inks = (RED, YELLOW, LPURPLE, WHITE) if season == SPRING else (WHITE, RED, YELLOW, PURPLE)
        for cx, cy, rx, ry in ((143, 84, 13, 5), (16, 93, 11, 3), (47, 94, 14, 3)):
            for y in range(cy - ry, cy + ry + 1):
                for x in range(cx - rx, cx + rx + 1):
                    r = math.hypot((x - cx) / rx, (y - cy) / ry)
                    if r <= 1:
                        put(x, y, GREEN if (x + y) % 3 == 0 else inks[int(r * 3.99)])
    if season == AUTUMN:
        for _ in range(150):
            put(rnd.randrange(W), rnd.randrange(76, H), rnd.choice((RED, YELLOW, BROWN)))
    for y in range(80, H):                      # gravel, from the steps to the front
        half = 7 + (y - 80) * .9
        for x in range(int(90 - half), int(90 + half) + 1):
            put(x, y, (WHITE if (x * 3 + y * 7) % 11 else SILVER) if snow else
                YELLOW if (x * 5 + y * 3) % 7 == 0 else BROWN if (x * 3 + y * 5) % 11 == 0 else SILVER)
    for x in range(56, 126):                    # a balustrade along the lake, steps in its middle
        if 81 <= x <= 99:
            continue
        v.box(x, 73, x, 74, WHITE if snow else SILVER)
        if x % 3 != 1:
            v.box(x, 75, x, 79, SILVER if x % 3 else GREY)
        v.box(x, 80, x, 81, WHITE if snow else GREY if x % 5 == 0 else SILVER)
    for i in range(5):
        v.box(82 - i // 2, 72 + i * 2, 98 + i // 2, 72 + i * 2, WHITE)
        v.box(82 - i // 2, 73 + i * 2, 98 + i // 2, 73 + i * 2, SILVER if snow else GREY)
    house(v, snow)
    tree(v, season)
    for x, right in ((61, True), (101, False)):
        statue(v, x, right, snow)
    for x, y in ((130, 88), (153, 90)):         # clipped trees
        for i in range(17):
            half = (i % 9) * .5 + (i // 9) * 1.6 + .6
            for k in range(int(x - half), int(x + half) + 1):
                put(k, y - 17 + i, WHITE if snow and (i % 9 < 3 or k < x - half + 1) else dith(k, i, (k - x + half) / (2 * half + 1) * .8 + .1, LGREEN if not snow else GREEN, GREEN))
        v.box(x, y, x + 1, y + 1, BROWN)
    frame(v, 2, BROWN)                          # (black is see-through here)
    return v.pic


def crag(v, snow, season):
    """the rock, and what is on it"""
    put = v.put
    for y in range(36, SHORE):
        t = (y - 36) / 22
        left, right = 109 - 9 * t ** 1.4 + 1.3 * math.sin(y * 1.1), 151 + 7 * t + 1.2 * math.sin(y * 1.7)
        for x in range(int(left), int(right) + 1):
            f = (x - left) / (right - left)
            crack = math.sin(x * .9 + y * .35) + math.sin(x * .37 - y * .8)
            c = dith(x, y, f * .9 + .22 * crack, SILVER, GREY)
            if snow and crack > .7 or y < 39 and snow:
                c = WHITE
            elif not snow and crack < -1.1 or y > 53 and (x * 3 + y) % 4:
                c = [(GREEN), (GREEN), (BROWN), (WHITE)][season]
            put(x, y, c)

    def tower(x0, x1, top, base, roof, tip):
        for y in range(top, base + 1):
            for x in range(x0, x1 + 1):
                f = (x - x0) / (x1 - x0)
                put(x, y, SILVER if f > .6 or (x * 2 + y * 3) % 13 == 0 else WHITE)
            put(x1, y, GREY)
        mid = (x0 + x1) / 2
        for i in range(tip):
            half = ((x1 - x0) / 2 + 1.5) * i / (tip - 1)
            for x in range(round(mid - half), round(mid + half) + 1):
                put(x, top - tip + i, (WHITE if i < tip - 2 else SILVER) if snow and x <= mid + half * .5 else roof[1] if x > mid + .3 * half else roof[0])
    red, blue = (RED, BROWN), (LBLUE, BLUE)
    tower(110, 116, 27, 38, blue, 9)
    tower(143, 150, 25, 39, blue, 10)
    for x in range(112, 148):                   # the wall
        for y in range(30 + (x % 4 > 1), 39):
            put(x, y, SILVER if (x + y * 2) % 7 else GREY)
        if snow and x % 4 < 2:
            put(x, 30, WHITE)
    v.box(121, 23, 139, 34, lambda x, y: WHITE if x < 134 else SILVER)      # the hall
    for i in range(5):
        v.box(120 + i, 22 - i, 140 - i, 22 - i, WHITE if snow else RED if (i + 1) % 3 else BROWN)
    tower(125, 131, 15, 34, red, 9)
    tower(117, 121, 22, 34, red, 7)
    for x, y in ((112, 30), (114, 34), (127, 18), (127, 24), (123, 26), (134, 26), (137, 26), (134, 30), (137, 30), (119, 25), (145, 28), (147, 33)):
        v.box(x, y, x + (x in (127, 145)), y + 1, LRED)
    v.box(127, 30, 130, 38, BROWN)              # the gate
    v.box(128, 29, 129, 29, BROWN)
    v.line(128, 2 + 1, 128, 6, GREY)            # a banner
    v.box(129, 3, 133, 5, lambda x, y: RED if x < 133 or y != 4 else 0)
    for i in range(20):                         # the way up
        x = 128 - 9 * math.sin(i / 20 * 5)
        v.box(int(x), 38 + i, int(x) + 2, 38 + i, WHITE if snow else YELLOW if i % 3 else BROWN)


def house(v, snow):
    """a gardener's cottage"""
    hx, hy = 6, 86
    v.box(hx, hy - 12, hx + 24, hy, lambda x, y: SILVER if y == hy else WHITE if x % 6 == 0 or y == hy - 6 else LCYAN if (x * 3 + y * 5) % 11 == 0 else WHITE)
    for x in (hx, hx + 8, hx + 16, hx + 24):    # its beams
        v.box(x, hy - 12, x, hy, BROWN)
    v.box(hx, hy - 12, hx + 24, hy - 12, BROWN)
    v.box(23, 59, 26, 69, lambda x, y: BROWN if (x + y) % 3 else RED)
    for i in range(12):
        v.box(hx - 3 + i, hy - 12 - i, hx + 27 - i, hy - 12 - i,
              lambda x, y, i=i: (BROWN if i == 0 else SILVER if (x + y * 2) % 9 == 0 else WHITE) if snow else
              BROWN if i == 0 or (x + (y % 2) * 2) % 4 == 0 else RED)
    if snow:
        v.box(22, 58, 27, 58, WHITE)
    for wx in (hx + 2, hx + 18):
        v.box(wx, hy - 9, wx + 4, hy - 4, GREEN)
        v.box(wx + 1, hy - 8, wx + 3, hy - 5, LRED)
        v.box(wx, hy - 3, wx + 4, hy - 3, WHITE if snow else RED)
    v.box(hx + 10, hy - 9, hx + 14, hy, lambda x, y: YELLOW if (x, y) == (hx + 13, hy - 4) else GREEN)
    v.box(hx + 11, hy - 8, hx + 13, hy - 7, LRED)


def statue(v, x0, right, snow):
    """a stone lion; in winter somebody gave it a scarf"""
    rows = [r if right else r[::-1] for r in LION.split()]
    x0 -= 1
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch != ".":
                c = {"g": GREY, "s": SILVER, "w": WHITE}[ch]
                if snow and (j == 0 or rows[j - 1][i] == "."):
                    c = WHITE
                v.put(x0 + i, 68 + j, c)
    if snow:
        at = (lambda i: x0 + i) if right else (lambda i: x0 + 19 - i)
        for i in range(11, 18):
            v.box(at(i), 75 + i % 2, at(i), 77, WHITE if i % 3 == 2 else RED)
        for y in range(77, 81):
            v.box(min(at(13), at(14)), y, max(at(13), at(14)), y, WHITE if y == 80 else RED)
    v.box(x0 - 1, 82, x0 + 20, 83, lambda x, y: WHITE if y == 82 else SILVER)
    v.box(x0, 84, x0 + 19, 90, lambda x, y: GREY if x > x0 + 16 or (x + y) % 9 == 0 else SILVER)
    v.box(x0 - 1, 91, x0 + 20, 92, lambda x, y: SILVER if y == 91 else GREY)
    v.box(x0 + 4, 86, x0 + 14, 88, lambda x, y: YELLOW if y == 87 and (x - x0) % 2 else BROWN)


def tree(v, season):
    """a lime tree"""
    rnd, put = v.rnd, v.put
    snow = season == WINTER
    tx, ty = 45, 88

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
                limb(x, y, a + s * rnd.uniform(.35, .65), n * rnd.uniform(.62, .8), w * .55, depth + 1)
    limb(tx, ty, -math.pi / 2, 13, 5, 0)
    for k in range(-4, 5):
        put(tx + k, ty + abs(k) // 3, BROWN)
    if snow:
        return
    light, some, dark = [(LGREEN, YELLOW, GREEN), (LGREEN, GREEN, GREEN), (YELLOW, RED, BROWN)][season]
    for bx, by, rx, ry in ((tx, 56, 13, 10), (tx - 8, 65, 9, 7), (tx + 8, 64, 10, 7), (tx, 67, 12, 6)):
        for y in range(by - ry, by + ry + 1):
            for x in range(bx - rx, bx + rx + 1):
                d = ((x - bx) / rx) ** 2 + ((y - by) / ry) ** 2
                if d + rnd.random() * .3 > 1.1 or season == AUTUMN and rnd.random() < .14:
                    continue
                c = dith(x, y, ((x - bx) / rx + (y - by) / ry) / 2 + .5, light, dark)
                put(x, y, some if rnd.random() < .1 else c)
