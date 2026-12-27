#!/usr/bin/env python3
"""mkpic.py OUT.inc [PREVIEW.ppm] - CKTERM's low-res pixel art (asl
source): a 160 x 100 picture, packed, and sprites for CONMODE 13.

A byte is two pixels, the left one its low half (docs/CONSOLE.md
"Low-res"). The packed picture (LRPICT): n < 80h: the next byte n times;
80h + n: n bytes as they are; 0: the end. No run crosses a row's end."""
import random
import sys

W, H = 160, 100
BLACK, GREY, BLUE, LBLUE, GREEN, LGREEN, CYAN, LCYAN, RED, LRED, PURPLE, \
    LPURPLE, BROWN, YELLOW, SILVER, WHITE = range(16)
RGB = [(0, 0, 0), (85, 85, 85), (0, 0, 170), (85, 85, 255), (0, 170, 0),
       (85, 255, 85), (0, 170, 170), (85, 255, 255), (170, 0, 0),
       (255, 85, 85), (170, 0, 170), (255, 85, 255), (170, 85, 0),
       (255, 255, 85), (170, 170, 170), (255, 255, 255)]
BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]
HORIZON, BEACH = 58, 80

LETTERS = {
    'C': (" ####", "##  #", "##   ", "##   ", "##   ", "##  #", " ####"),
    'P': ("#### ", "##  #", "##  #", "#### ", "##   ", "##   ", "##   "),
    '/': ("    #", "    #", "   # ", "  #  ", " #   ", "#    ", "#    "),
    'M': ("#   #", "## ##", "#####", "# # #", "#   #", "#   #", "#   #"),
}

# . see-through; one character a pixel, rows all as wide
KEY = {'.': 0, 'g': GREY, 's': SILVER, 'w': WHITE, 'c': CYAN, 'C': LCYAN,
       'r': RED, 'R': LRED, 'y': YELLOW, 'b': BLUE, 'B': LBLUE, 'n': BROWN,
       'v': GREEN, 'V': LGREEN, 'p': PURPLE, 'P': LPURPLE}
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


def scene():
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

    for y in range(HORIZON, BEACH):             # the sea and the sun on it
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
    for y in range(BEACH - 2, H):               # surf, then sand
        for x in range(W):
            edge = BEACH + [0, 0, 1, 1, 2, 2, 1, 1, 0, 0, -1, -1][(x // 3) % 12]
            if y == edge:
                put(x, y, WHITE)
            elif y == edge - 1:
                put(x, y, LCYAN)
            elif y < edge:
                put(x, y, BLUE)
            else:
                f = (y - BEACH) / 26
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


def bytes_of(rows):
    return [bytes(r[i] | r[i + 1] << 4 for i in range(0, len(r), 2)) for r in rows]


def pack(row):
    out, lit, i = bytearray(), bytearray(), 0
    while i < len(row):
        n = 1
        while i + n < len(row) and row[i + n] == row[i]:
            n += 1
        if n >= 3:
            if lit:
                out += bytes([0x80 + len(lit)]) + lit
                lit = bytearray()
            out += bytes([n, row[i]])
        else:
            lit += row[i:i + n]
        i += n
    if lit:
        out += bytes([0x80 + len(lit)]) + lit
    return bytes(out)


def unpack(data):
    out, i = bytearray(), 0
    while data[i]:
        n = data[i]
        if n < 0x80:
            out += bytes([data[i + 1]]) * n
            i += 2
        else:
            out += data[i + 1:i + 1 + n - 0x80]
            i += 1 + n - 0x80
    return bytes(out)


def sprite(name):
    rows = SPRITES[name].split()
    if len({len(r) for r in rows}) != 1 or len(rows[0]) % 2:
        raise SystemExit(f"{name}: rows not as wide, or odd")
    return [[KEY[c] for c in r] for r in rows]


def db(data):
    return "".join("        DB   " + ",".join(f"0{b:02X}h" for b in data[i:i + 16])
                   + "\n" for i in range(0, len(data), 16))


def main():
    pic = scene()
    raw = bytes_of(pic)
    packed = b"".join(pack(r) for r in raw) + b"\0"
    assert unpack(packed) == b"".join(raw)
    out = "; made by tools/mkpic.py\nLRPICT:\n" + db(packed)
    for name in SPRITES:
        s = bytes_of(sprite(name))
        out += f"{name}:\n" + db(bytes([len(s[0]), len(s)]) + b"".join(s))
    open(sys.argv[1], "w", encoding="ascii").write(out)
    if len(sys.argv) > 2:                       # pixels 4 x 4
        for (x, y, n) in ((62, 22, 'LRUFO'), (66, 60, 'LRBOAT'), (30, 86, 'LRCAT1'), (60, 86, 'LRCAT2')):
            for j, r in enumerate(sprite(n)):
                for i, c in enumerate(r):
                    if c:
                        pic[y + j][x + i] = c
        with open(sys.argv[2], "wb") as f:
            f.write(b"P6 %d %d 255\n" % (W * 6, H * 6))
            for r in pic:
                f.write(b"".join(bytes(RGB[c]) * 6 for c in r) * 6)
    print(f"{sys.argv[1]}: picture {len(packed)} bytes")


if __name__ == "__main__":
    main()
