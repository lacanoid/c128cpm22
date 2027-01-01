#!/usr/bin/env python3
"""mkdrw.py - the example pictures for GSXDRAW (src/test/cpm/gsxdraw.hz; docs/GRAPHICS.md has the file's format).

    mkdrw.py DIR/HOUSE.DRW ...    writes these, by their names
    mkdrw.py -l                   their names

A picture is a function that calls Drawing's shapes, from the back to the front. Here all is measured on 640 x 400 squares from
the bottom left corner, as the screen's rows are twice as high as its points are wide. Two things to mind: a cell of 8 x 2
points (8 x 4 here) has only two colours, so where three meet, edges at multiples of 8 look best; and the menus cover the
top 40.
"""
import math
import os
import struct
import sys

ARC, PIE, BAR, CIRCLE, DISC, LINES, MARKERS, POLYGON, TEXT = range(1, 10)
BLACK, RED, GREEN, BLUE, CYAN, YELLOW, MAGENTA, WHITE = range(8)
HOLLOW, SOLID = 0, 1                    # fillings; 2-7 halftones, 8-13 hatches
MOST = 36                               # points in an element


class Drawing:
    def __init__(self):
        self.elements = []
        self.plain = False                      # True: a picture in black and white

    def add(self, kind, colour, style, points, text=""):
        assert 1 <= len(points) <= MOST and 0 <= colour <= 7 and len(text) <= 70, (kind, len(points), text)
        flat = []
        for x, y in points:
            assert 0 <= x <= 640 and 0 <= y <= 400, (x, y)
            flat += [min(32767, round((x + 0.5) * 51.2)), min(32767, round((y + 1) * 81.92))]    # a point's middle
        body = struct.pack("<4BH", kind, colour, style, len(points), 0) + struct.pack("<%dH" % len(flat), *flat)
        if kind == TEXT:
            body += text.encode("ascii") + b"\0"
        self.elements.append(struct.pack("<H", len(body) + 2) + body)

    def bar(self, colour, x0, y0, x1, y1, fill=SOLID):
        """up to x1, y1, without them: two side by side share no cell"""
        self.add(BAR, colour, fill, [(x0, y0), (x1 - 1, y1 - 2)])

    def polygon(self, colour, *points, fill=SOLID):
        self.add(POLYGON, colour, fill, points)

    def lines(self, colour, *points, style=1):
        """style: 1 solid, 2-5 broken; more points than an element has go into several"""
        for i in range(0, len(points) - 1, MOST - 1):
            self.add(LINES, colour, style, points[i:i + MOST])

    def markers(self, colour, style, *points):
        self.add(MARKERS, colour, style, points)

    def disc(self, colour, x, y, r, fill=SOLID):
        self.add(DISC, colour, fill, [(x, y), (x + r, y)])

    def circle(self, colour, x, y, r, style=1):
        self.add(CIRCLE, colour, style, [(x, y), (x + r, y)])

    def text(self, colour, x, y, text, size=1):
        self.add(TEXT, colour, size, [(x, y)], text)

    def data(self):
        body = b"".join(self.elements) + b"\0\0"
        d = b"GSXDRAW1" + struct.pack("<HB5x", len(body), self.plain) + body
        return d + b"\x1a" * (-len(d) % 128)


def around(x, y, rx, ry, a=0, b=360, n=18):
    """points of an ellipse, or of an arc from a to b degrees"""
    return [(x + rx * math.cos(math.radians(a + (b - a) * k / n)), y + ry * math.sin(math.radians(a + (b - a) * k / n)))
            for k in range(n + 1)]


# ------------------------------------------------------------- the pictures

def house(d):
    """what everybody draws first"""
    d.bar(CYAN, 0, 120, 640, 356, fill=3)
    d.disc(YELLOW, 560, 304, 32)
    for i in range(12):
        a = math.radians(i * 30 + 15)
        d.lines(YELLOW, (560 + 42 * math.cos(a), 304 + 42 * math.sin(a)), (560 + 58 * math.cos(a), 304 + 48 * math.sin(a)))
    for x, y in ((96, 312), (384, 328)):
        for dx, r in ((0, 20), (28, 26), (60, 18)):
            d.disc(WHITE, x + dx, y, r)
    d.polygon(GREEN, (0, 120), (0, 168), (96, 200), (200, 160), (336, 192), (480, 152), (640, 184), (640, 120), fill=5)
    d.bar(GREEN, 0, 0, 640, 120)
    d.polygon(YELLOW, (296, 0), (392, 0), (352, 72), (328, 72))
    d.bar(WHITE, 224, 72, 456, 176)
    d.bar(RED, 392, 216, 424, 284)
    d.polygon(RED, (200, 176), (480, 176), (416, 256), (264, 256))
    for i in range(1, 5):
        d.lines(YELLOW, (200 + 16 * i, 176 + 20 * i - 8), (480 - 16 * i, 176 + 20 * i - 8))
    d.bar(BLUE, 320, 72, 360, 144)
    d.markers(YELLOW, 1, (352, 104))
    for x in (248, 392):
        d.bar(CYAN, x, 104, x + 40, 144)
        d.lines(BLUE, (x, 104), (x, 144), (x + 40, 144), (x + 40, 104), (x, 104))
        d.lines(BLUE, (x + 20, 104), (x + 20, 144))
    d.bar(MAGENTA, 88, 64, 104, 136)
    for x, y, r in ((96, 176, 44), (64, 152, 30), (128, 152, 30)):
        d.disc(GREEN, x, y, r)
    d.markers(RED, 4, (72, 160), (96, 192), (120, 160), (104, 152), (84, 180), (128, 176))
    for x in range(480, 628, 24):
        d.polygon(WHITE, (x, 40), (x, 88), (x + 6, 98), (x + 12, 88), (x + 12, 40))
    for y in (56, 76):
        d.bar(WHITE, 472, y, 640, y + 6)
    d.markers(YELLOW, 3, (40, 24), (120, 40), (184, 20), (440, 24), (520, 16), (600, 28))
    d.markers(RED, 3, (80, 32), (152, 16), (216, 40), (480, 28), (560, 32))


# ---- two computers of Commodore's, measured on photos (docs/REFERENCES.md), as one sits before them. What is black begins and
# ends at multiples of 4: a cell is two rows high, and a black row takes the white one beside it with it

def frame(d, x0, y0, x1, y1, fill, x=2):
    """a black edge, something in it"""
    d.bar(BLACK, x0, y0, x1, y1)
    d.bar(WHITE, x0 + x, y0 + 4, x1 - x, y1 - 4, fill=fill)


def monitor(d):
    """the wall, a 1084S or 1081; its glass is 236-404, 216-336"""
    d.bar(BLUE, 0, 148, 640, 356, fill=3)
    d.bar(BLACK, 176, 148, 464, 180)
    d.bar(BLACK, 200, 180, 440, 356)
    d.bar(WHITE, 212, 180, 428, 358)
    frame(d, 216, 200, 424, 352, 4)
    d.bar(BLACK, 228, 208, 412, 344)
    d.bar(WHITE, 230, 212, 410, 340, fill=2)
    d.bar(BLACK, 236, 216, 404, 336)
    for x in (282, 389):
        d.bar(BLACK, x, 180, x + 1, 200)
    d.bar(GREEN, 400, 188, 408, 192)


def case(d, grooves):
    """what both computers' cases have"""
    d.polygon(WHITE, (184, 168.5), (455, 168.5), (439, 178.5), (200, 178.5), fill=5)
    d.bar(WHITE, 225, 174, 415, 180, fill=3)
    d.bar(WHITE, 184, 120, 456, 168)
    for box in grooves:
        d.bar(BLACK, *box)


def mouse(d):
    """a 1351, which looks as the Amiga's; its cable"""
    d.lines(WHITE, (457, 132), (472, 130), (492, 120), (500, 104), (516, 92), (526, 80), (526, 64))
    d.polygon(WHITE, (507, 62), (545, 62), (553, 24), (499, 24))
    d.bar(WHITE, 499, 14, 554, 24, fill=4)
    for x in (510, 528):
        frame(d, x, 44, x + 15, 60, 5, x=1)


def key_row(d, across, k, widths, y, fill=SOLID):
    """keys side by side from k on; across(k, y) = where; y = their upper edge. Level; only the gaps lean"""
    ks = [k]
    for w in widths:
        ks.append(ks[-1] + w)
    a, b = round(across(k, y - 4)), round(across(ks[-1], y - 4))
    d.bar(BLACK, a - 1, y - 12, b, y + 4)
    d.bar(WHITE, a, y - 8, b - 1, y, fill=fill)
    points = []
    for i, c in enumerate(ks[1:-1]):                                    # one line, up and down; it turns in the black
        e = [(across(c, y - 10) - 1, y - 10), (across(c, y) - 1, y)]
        points += e[::-1] if i % 2 else e
    if points:
        d.lines(BLACK, *points)


def key_bar(d, across, k0, k1, y):
    """what joins two rows to a tall key"""
    d.bar(WHITE, round(across(k0, y - 4)), y, round(across(k1, y - 4)) - 1, y + 4)


def c128(d):
    """the 128D all this runs on"""
    monitor(d)
    for i, s in enumerate(("CP/M 3 for the C128", "", "A>DIR", "A: TWDESK   COM", "A: GSXDRAW  COM", "A>")):
        if s:
            d.text(CYAN, 240, 316 - 16 * i, s)
    d.bar(CYAN, 256, 236, 264, 252)
    d.bar(BLUE, 296, 186, 302, 194)                                     # Commodore's name
    d.bar(BLUE, 304, 186, 344, 194, fill=6)
    case(d, ((184, 148, 354, 150), (354, 148, 454, 152)))
    d.bar(WHITE, 395, 152, 416, 166, fill=5)                            # the hollow for the fingers
    d.bar(WHITE, 395, 124, 416, 148, fill=6)
    frame(d, 370, 152, 395, 164, SOLID)                                 # the lever
    d.bar(RED, 192, 148, 208, 152)
    d.bar(GREEN, 336, 148, 344, 152)
    d.bar(BLACK, 192, 124, 240, 140)                                    # the badge
    d.bar(WHITE, 195, 132, 237, 138, fill=6)
    d.bar(WHITE, 195, 126, 237, 130, fill=4)
    frame(d, 434, 124, 446, 136, 5)
    d.bar(WHITE, 192, 112, 448, 120, fill=3)

    def across(k, y):                                                   # k = keys from the left edge of the first one
        return 320 + ((k + .9) / 22.35 - .5) * (304 - 32 * (y - 4) / 108)

    d.polygon(WHITE, (168, 4), (471, 4), (455, 110), (184, 110), fill=6)
    d.bar(WHITE, 168, 0, 472, 4)
    for k in (0, 6, 12, 16.6):                                          # ESC to CAPS, HELP to NO SCROLL, the cursor keys, F1 to F7
        key_row(d, across, k, [1] * 4, 92, 5)
    for i, w in enumerate(([1] * 16, [1.5] + [1] * 13 + [1.5], [1] * 14 + [2], [1, 1.5] + [1] * 10 + [1.5, 1, 1])):
        key_row(d, across, 0, w, 76 - 12 * i)                           # CONTROL, RESTORE; RETURN; C=, SHIFT
    for i in range(3):
        key_row(d, across, 16.6, [1] * 4, 76 - 12 * i)
    key_row(d, across, 16.6, [2, 1, 1], 40)
    key_bar(d, across, 19.6, 20.6, 40)                                  # ENTER
    key_row(d, across, 3.6, [9], 28)
    a, b = round(across(16.6, 88)), round(across(20.6, 88))             # its badge, over the function keys
    d.bar(BLACK, a, 100, b, 108)
    d.bar(WHITE, a + 4, 102, b - 4, 106, fill=4)
    mouse(d)


def tick(d, x, y, rows):
    """the Amiga's tick in its white field, 24 points wide, x and y at whole cells: red, red and yellow, yellow, yellow and green, green; green
    and blue, blue. Two colours mix only where a cell has no white, so those pieces fill their cells; GSX's own halftones have black
    between their dots, so the dots are small areas. Of 8 rows the red is one row only"""
    d.bar(WHITE, x - 1, y - 2, x + 25, y + 2 * rows + 2)
    solid = [(GREEN, 0, 6, 12, 4, 14), (YELLOW, 4, 11, 19, 13, 21), (BLUE, 4, 1, 8, 0, 7)] + ([(RED, 8, 17, 24, 18, 24)] if rows == 10 else [])
    for c, row, a0, b0, a1, b1 in solid:                                # two rows each: from, to in the lower one and in the upper one
        d.polygon(c, (x + a0, y + 2 * row), (x + b0 - 1, y + 2 * row), (x + b1 - 1, y + 2 * row + 2), (x + a1, y + 2 * row + 2))
    for ground, c, row, a in ((YELLOW, RED, 6, 16), (YELLOW, GREEN, 2, 8), (BLUE, GREEN, 2, 0)):
        a, b = x + a, y + 2 * row
        d.bar(ground, a, b, a + 8, b + 4)
        whole = rows == 8 and c == RED
        for k in (0, 4):
            d.bar(c, a + k, b, a + k + 2, b + 2)
            if not whole:
                d.bar(c, a + k + 2, b + 2, a + k + 4, b + 4)
        if whole:
            d.bar(c, a, b + 2, a + 8, b + 4)


def amiga(d):
    """an Amiga 1000, and what everybody saw on it first"""
    monitor(d)
    d.bar(WHITE, 240, 220, 400, 332)
    for x in range(248, 400, 16):                                       # the grid
        d.lines(MAGENTA, (x, 232), (x, 328))
    for y in range(232, 332, 16):
        d.lines(MAGENTA, (248, y), (392, y))
    for a, b in ((248, 240), (392, 400)):
        d.lines(MAGENTA, (a, 232), (b, 222))
    x0, y0, r, lean = 312, 278, 42, math.radians(17)
    sx, sy = x0 + 20, y0 - 2                                            # its shadow, the grid seen through it
    d.disc(WHITE, sx, sy, r, fill=5)
    for x in (344, 360):
        h = math.sqrt(r * r - (x - sx) ** 2) - 2
        d.lines(BLACK, (x, sy - h), (x, sy + h))
    for y in range(248, 313, 16):
        d.lines(MAGENTA, (sx, y), (sx + math.sqrt(r * r - (y - sy) ** 2) + 2, y))
    d.disc(WHITE, x0, y0, r)

    def ball(lat, lon):
        x, y = math.cos(math.radians(lat)) * math.sin(math.radians(lon)), math.sin(math.radians(lat))
        return x0 + r * (x * math.cos(lean) + y * math.sin(lean)), y0 + r * (y * math.cos(lean) - x * math.sin(lean))

    for i in range(8):
        for j in range(8):
            if (i + j) % 2:
                a, b = -90 + 22.5 * i + 1, -90 + 22.5 * j + 1           # a little smaller: an edge belongs to the area
                q = [ball(a, b), ball(a, b + 20), ball(a + 20, b + 20), ball(a + 20, b)]
                d.polygon(RED, *(q[1:] if i == 0 else q[:3] if i == 7 else q))
    d.bar(BLACK, 220, 184, 252, 196)                                    # AMIGA
    d.bar(WHITE, 222, 188, 250, 192, fill=5)
    d.bar(BLUE, 336, 186, 342, 194)
    d.bar(BLUE, 344, 186, 376, 194, fill=6)
    case(d, ((184, 132, 456, 134), (256, 132, 257, 168), (365, 132, 366, 168)))
    d.bar(WHITE, 394, 140, 424, 162, fill=6)                            # the 3.5 inch drive, its button, its lamp
    d.bar(BLACK, 378, 148, 438, 152)
    d.bar(BLACK, 402, 148, 416, 156)
    d.bar(BLACK, 427, 136, 441, 144)
    d.bar(WHITE, 429, 138, 439, 142)
    d.bar(GREEN, 440, 132, 448, 136)
    d.bar(RED, 192, 132, 200, 136)
    d.bar(BLACK, 189, 136, 219, 164)
    tick(d, 192, 140, 10)
    d.bar(BLACK, 223, 144, 251, 160)                                    # AMIGA
    d.bar(WHITE, 225, 148, 249, 156, fill=5)
    d.bar(BLUE, 192, 122, 198, 130)
    d.bar(BLUE, 200, 122, 232, 130, fill=6)
    for x in (192, 440):                                                # its feet: the keyboard goes under it
        d.bar(WHITE, x, 108, x + 6, 120, fill=4)

    def across(k, y):
        return 320 + ((k + .9) / 21.6 - .5) * (300 - 30 * (y - 4) / 100)

    d.polygon(WHITE, (170, 4), (469, 4), (455, 102), (185, 102), fill=6)
    d.bar(WHITE, 170, 0, 470, 4)
    d.bar(WHITE, 208, 96, 384, 100, fill=3)
    for k, w in ((0, [1]), (1.5, [1.25] * 5), (8.1, [1.25] * 5), (14.85, [1.1])):     # ESC, F1 to F10, DEL
        key_row(d, across, k, w, 88, 5)
    key_row(d, across, 0, [1.3] + [1] * 13 + [1.65], 76)                # BACK SPACE
    key_row(d, across, 0, [1.6] + [1] * 12 + [1.25, 1.1], 64)           # TAB, HELP
    key_row(d, across, 0, [1, 1] + [1] * 11 + [1.85, 1.1], 52)          # CTRL, RETURN
    key_row(d, across, -.15, [2.45] + [1] * 10 + [2.1, 1.05, 1.05], 40) # SHIFT, two of the cursor keys
    key_row(d, across, 1.05, [1.25, 1.25, 7.65, 1.25, 1.25], 28)        # ALT, the Amigas, the space bar
    key_row(d, across, 14.85, [1.1], 28)
    key_bar(d, across, 13.6, 14.85, 52)
    for i, w in enumerate(([1, 1, 1], [1, 1, 1], [1, 1, 1], [2, 1], [1, 2])):
        key_row(d, across, 16.95, w, 76 - 12 * i)
    tick(d, 424, 84, 8)
    mouse(d)


def system(d):
    """a diagram: who talks to whom"""
    def box(colour, x, y, w, h, *texts):
        d.lines(colour, (x, y), (x, y + h), (x + w, y + h), (x + w, y), (x, y))
        for i, s in enumerate(texts):
            d.text(WHITE if i == 0 else colour, x + (w - 8 * len(s)) / 2, y + h - 22 - 20 * i, s)

    def arrow(colour, x, y0, y1):
        d.lines(colour, (x, y0), (x, y1))
        for y, s in ((y0, 12), (y1, -12)):
            d.polygon(colour, (x, y), (x - 8, y + s), (x + 8, y + s))

    d.text(YELLOW, 192, 324, "CP/M on the C128", size=2)
    box(GREEN, 24, 256, 592, 56, "Programs", "the TPA, from 0100h")
    box(CYAN, 24, 168, 184, 56, "CCP", "reads the commands")
    box(CYAN, 256, 168, 360, 56, "BDOS", "files, the console, the printer")
    box(YELLOW, 256, 88, 360, 52, "BIOS", "the Z80, 4 MHz")
    box(MAGENTA, 24, 88, 184, 52, "BIOS8502", "the 8502, 2 MHz")
    for x in (112, 432):
        arrow(WHITE, x, 226, 254)
    arrow(WHITE, 432, 142, 166)
    d.lines(WHITE, (212, 114), (252, 114))
    d.polygon(WHITE, (212, 114), (224, 122), (224, 106))
    d.polygon(WHITE, (252, 114), (240, 122), (240, 106))
    for colour, x, w, s in ((RED, 24, 80, "drives"), (RED, 128, 80, "REU"), (BLUE, 256, 104, "VDC"),
                            (BLUE, 384, 104, "keyboard"), (BLUE, 512, 104, "SID, mouse")):
        d.bar(colour, x, 16, x + w, 56, fill=7)
        d.text(WHITE, (x + (w - 8 * len(s)) / 2) // 8 * 8, 28, s)
        arrow(WHITE, x + w / 2, 58, 86)


def star(d):
    """only straight lines, and yet"""
    for i in range(16):                                                 # curves in the corners
        a, b = i * 12, 184 - i * 12
        d.lines(BLUE, (8, 12 + a), (8 + b, 12))
        d.lines(BLUE, (632, 12 + a), (632 - b, 12))
    for sx, sy, colour in ((1, 1, YELLOW), (1, -1, GREEN), (-1, -1, CYAN), (-1, 1, MAGENTA)):
        for i in range(0, 13):
            d.lines(colour, (320 + sx * i * 16, 184), (320, 184 + sy * (12 - i) * 13))
    ring = [(320 + 296 * math.cos(math.radians(90 + i * 360 * 7 / 17)), 184 + 168 * math.sin(math.radians(90 + i * 360 * 7 / 17)))
            for i in range(18)]
    d.lines(RED, *ring)
    d.markers(WHITE, 3, *ring[:17])
    d.disc(WHITE, 320, 184, 14)


def harbour(d):
    """at night, with a lighthouse"""
    for style, first in ((1, 1), (2, 2), (5, 3)):
        d.markers(WHITE, style, *[(x * 37 % 624 + 8, 204 + x * 53 % 140) for x in range(first, 43, 3)])
    d.disc(YELLOW, 104, 300, 36)
    d.polygon(YELLOW, (488, 292), (152, 344), (152, 236), fill=3)       # the beam
    d.bar(BLUE, 0, 0, 640, 128)
    for i, x in enumerate((104, 84, 112, 92, 108, 100, 88)):
        d.lines(YELLOW, (x - 36 + i * 3, 120 - i * 12), (x + 32 - i * 3, 120 - i * 12))
    for i in range(18):
        x, y = i * 211 % 560 + 16, 8 + i * 29 % 104
        d.lines(CYAN, (x, y), (x + 12, y + 5), (x + 24, y), (x + 36, y + 5), (x + 48, y))
    d.polygon(GREEN, (400, 96), (424, 136), (464, 160), (552, 160), (592, 136), (616, 112), (624, 80), (424, 80))
    d.polygon(WHITE, (472, 160), (544, 160), (528, 272), (488, 272))    # the lighthouse
    for y in (176, 216, 256):
        i = (y - 160) / 7
        d.polygon(RED, (472 + i, y), (544 - i, y), (541 - i, y + 16), (475 + i, y + 16))
    d.bar(YELLOW, 488, 276, 528, 304)
    d.bar(WHITE, 480, 268, 536, 276)
    d.polygon(RED, (480, 304), (536, 304), (508, 328))
    d.polygon(RED, (160, 64), (376, 64), (408, 104), (136, 104))        # the ship
    d.lines(WHITE, (138, 98), (404, 98))
    d.bar(WHITE, 200, 104, 344, 136)
    d.bar(WHITE, 232, 136, 304, 160)
    d.bar(RED, 256, 160, 288, 200)
    d.bar(BLUE, 256, 184, 288, 192)
    for x in range(212, 340, 24):
        d.bar(YELLOW, x, 116, x + 12, 126)
    for x in range(240, 300, 20):
        d.bar(YELLOW, x, 144, x + 10, 154)
    for x, y, r in ((284, 212, 10), (300, 224, 14), (324, 236, 18)):
        d.disc(WHITE, x, y, r, fill=4)
    d.lines(WHITE, (168, 104), (168, 200), (232, 160))
    d.polygon(MAGENTA, (168, 200), (168, 184), (144, 192))


def styles(d):
    """all there is to choose from: fillings, lines, markers, colours, letters"""
    d.text(YELLOW, 16, 336, "Fillings")
    for i in range(14):
        x, y = 16 + i % 7 * 88, 276 - i // 7 * 72
        d.bar(1 + i % 7, x, y, x + 72, y + 48, fill=i)
        d.text(WHITE, x + 24, y - 18, str(i))
    d.text(YELLOW, 16, 160, "Lines")
    for i in range(1, 6):
        d.text(WHITE, 16, 152 - i * 20, str(i))
        d.lines(CYAN, (40, 158 - i * 20), (200, 158 - i * 20), style=i)
    d.text(YELLOW, 232, 160, "Markers")
    for i in range(1, 6):
        d.text(WHITE, 232, 152 - i * 20, str(i))
        d.markers(GREEN, i, *[(264 + k * 24, 158 - i * 20) for k in range(4)])
    d.text(YELLOW, 384, 160, "Colors")
    for i in range(1, 8):
        d.bar(i, 352 + i * 32, 120, 376 + i * 32, 148)
        d.text(WHITE, 360 + i * 32, 100, str(i))
    d.text(YELLOW, 16, 8, "Letters")
    for x, size in ((96, 1), (128, 2), (176, 3), (384, 4), (472, 5)):
        d.text(MAGENTA, x, 8, "Aa", size=size)


def space(d):
    """a rocket over the moon"""
    for style, first in ((1, 1), (2, 2), (5, 4)):
        d.markers(WHITE, style, *[(x * 61 % 616 + 12, 150 + x * 83 % 200) for x in range(first, 46, 3)])
    d.disc(BLUE, 528, 288, 56)
    d.polygon(GREEN, (496, 320), (520, 328), (536, 312), (528, 288), (512, 280), (504, 296))
    d.polygon(GREEN, (536, 276), (560, 284), (568, 264), (552, 248), (540, 256))
    d.bar(WHITE, 0, 0, 640, 72, fill=5)
    d.polygon(WHITE, (0, 72), (0, 96), (80, 112), (176, 84), (272, 104), (384, 80), (496, 108), (640, 84), (640, 72), fill=5)
    for x, y, r in ((96, 40, 36), (448, 48, 44), (560, 40, 22), (232, 24, 20)):
        d.disc(BLUE, x, y, r, fill=4)
        d.circle(WHITE, x, y, r)
    d.polygon(RED, (248, 152), (224, 112), (224, 176), (248, 208))
    d.polygon(RED, (312, 152), (336, 112), (336, 176), (312, 208))
    d.polygon(WHITE, (248, 144), (248, 264), (264, 312), (280, 336), (296, 312), (312, 264), (312, 144))
    d.polygon(RED, (262, 308), (280, 340), (298, 308))
    d.disc(CYAN, 280, 248, 18)
    d.circle(BLUE, 280, 248, 18)
    d.bar(RED, 272, 160, 288, 208)
    d.bar(BLUE, 256, 136, 304, 144)
    d.polygon(YELLOW, (256, 136), (304, 136), (292, 96), (280, 68), (268, 96))
    d.polygon(RED, (268, 136), (292, 136), (280, 100))


def city(d):
    """a skyline in the evening"""
    d.bar(MAGENTA, 0, 72, 640, 356, fill=5)
    d.disc(YELLOW, 340, 200, 80)
    for y in (140, 160, 184):
        d.bar(MAGENTA, 240, y, 440, y + 4)
    for x, w, h in ((0, 72, 150), (80, 56, 220), (144, 80, 120), (232, 48, 170), (376, 64, 110), (448, 48, 130), (504, 72, 250),
                    (584, 56, 160)):
        d.bar(BLUE, x, 72, x + w, 72 + h)
        lit = [(x + 12 + k * 16, 92 + j * 24) for k in range((w - 8) // 16) for j in range((h - 24) // 24) if (k * 5 + j * 7 + x // 8) % 3]
        d.markers(YELLOW, 1, *lit[:36])
    d.lines(BLUE, (108, 292), (108, 336))
    d.lines(BLUE, (540, 322), (540, 352))
    d.polygon(BLUE, (232, 242), (280, 242), (256, 284))
    d.bar(BLUE, 0, 0, 640, 72, fill=4)
    for i in range(12):
        x = 270 + i * 37 % 90
        d.lines(YELLOW, (x, 64 - i * 5), (x + 48, 64 - i * 5))
    d.polygon(WHITE, (96, 20), (184, 20), (200, 40), (80, 40))
    d.polygon(RED, (144, 44), (144, 108), (192, 48))
    d.polygon(YELLOW, (136, 44), (136, 96), (96, 48))


def business(d):
    """what such programs were bought for; the numbers are from docs/SPEED.md"""
    d.text(YELLOW, 24, 312, "Reading 200K from a 1581", size=2)
    d.lines(WHITE, (56, 296), (56, 64), (360, 64))
    for i in range(1, 6):
        d.lines(BLUE, (64, 64 + i * 40), (360, 64 + i * 40), style=3)
        d.text(WHITE, 16, 56 + i * 40, str(i * 10).rjust(3))
    for i, (n, v, c) in enumerate((("CP/M 3", 58, RED), ("v0.4", 42.2, YELLOW), ("v0.5", 28.8, GREEN))):
        x = 80 + i * 96
        d.bar(c, x, 68, x + 64, 64 + round(v * 4 / 4) * 4)
        d.text(WHITE, x + 32 - 4 * len(n), 40, n)
    d.text(CYAN, 88, 12, "seconds: less is better")
    x, y, r = 496, 184, 88
    for c, a, b, dx, dy in ((CYAN, 90, 250, 0, 0), (MAGENTA, 250, 340, 0, 0), (YELLOW, 340, 410, 0, 0), (RED, 50, 90, 8, 16)):
        d.polygon(c, (x + dx, y + dy), *around(x + dx, y + dy, r, r, a, b, 12))
    d.text(WHITE, 424, 288, "A pie, of course")
    for i, (c, s) in enumerate(((CYAN, "pastry"), (MAGENTA, "plums"), (YELLOW, "butter"), (RED, "eaten"))):
        X, Y = 416 + i % 2 * 104, 52 - i // 2 * 28
        d.bar(c, X, Y, X + 16, Y + 16)
        d.text(WHITE, X + 24, Y, s)


def hat(d):
    """a surface in lines, as every plotter once drew it"""
    def at(x, y):
        r = math.hypot(x, y) + 1e-6
        return 300 + x * 24 + y * 9, 132 + y * 9 + 165 * math.sin(r) / r
    shades = (BLUE, CYAN, GREEN, YELLOW, WHITE, YELLOW, GREEN, CYAN, BLUE)
    for i in range(9):
        y = 8 - 2 * i
        d.lines(shades[i], *[at(-9.5 + k * 19 / 35, y) for k in range(36)])
    for i in range(6):
        x = -9.5 + i * 19 / 5
        d.lines(BLUE if i in (0, 5) else CYAN if i in (1, 4) else GREEN, *[at(x, -8 + k * 16 / 17) for k in range(18)])
    d.text(YELLOW, 16, 324, "z = sin(r) / r")


def balloons(d):
    """a morning in the hills"""
    d.bar(CYAN, 0, 72, 640, 360, fill=2)
    d.disc(YELLOW, 72, 300, 30)
    for x, y in ((160, 328), (560, 328)):
        for dx, r in ((0, 14), (22, 18), (46, 13)):
            d.disc(WHITE, x + dx, y, r)
    d.polygon(BLUE, (0, 72), (0, 144), (88, 184), (184, 128), (296, 192), (424, 136), (528, 176), (640, 128), (640, 72))
    d.polygon(GREEN, (0, 0), (0, 96), (160, 120), (336, 80), (496, 112), (640, 80), (640, 0))
    d.polygon(YELLOW, (256, 0), (384, 0), (344, 56), (352, 96), (336, 80), (328, 56))

    def balloon(x, y, r, a, b):
        d.disc(a, x, y, r)
        d.polygon(a, (x - r * .82, y - r * .55), (x + r * .82, y - r * .55), (x + r * .24, y - r * 1.4), (x - r * .24, y - r * 1.4))
        d.polygon(b, *around(x, y, r * .45, r * .98))
        w = max(8, round(r * .5 / 8) * 8)
        X, Y = round((x - w / 2) / 8) * 8, round((y - r * 2) / 4) * 4
        for s in (-1, 1):
            d.lines(WHITE, (x + s * r * .24, y - r * 1.4), (X + w / 2 + s * w / 2 - (s > 0), Y + 12))
        d.bar(RED, X, Y, X + w, Y + 12)

    balloon(248, 264, 56, RED, YELLOW)
    balloon(480, 264, 40, MAGENTA, WHITE)
    balloon(376, 192, 24, BLUE, CYAN)
    for x, h in ((40, 40), (64, 52), (96, 36), (560, 44), (592, 56), (616, 40)):
        d.polygon(GREEN, (x - 14, 92), (x + 14, 92), (x, 100 + h * 1.5))


def train(d):
    """the express over the viaduct"""
    d.bar(CYAN, 0, 160, 640, 356, fill=3)
    d.polygon(MAGENTA, (0, 160), (0, 232), (96, 288), (192, 216), (304, 272), (440, 200), (552, 256), (640, 208), (640, 160), fill=6)
    for x, y in ((96, 288), (304, 272), (552, 256)):
        d.polygon(WHITE, (x, y), (x - 28, y - 20), (x - 8, y - 16), (x, y - 26), (x + 12, y - 14), (x + 28, y - 20))
    d.polygon(GREEN, (0, 0), (0, 148), (120, 128), (200, 60), (440, 60), (520, 132), (640, 152), (640, 0))
    d.bar(CYAN, 192, 60, 448, 160, fill=3)
    d.polygon(BLUE, (216, 0), (296, 60), (344, 60), (424, 0))
    for y, a, b in ((12, 264, 344), (28, 304, 368), (44, 296, 336)):
        d.lines(CYAN, (a, y), (b, y))
    d.bar(WHITE, 0, 104, 640, 144, fill=6)                              # the viaduct
    for i in range(6):
        x = 56 + i * 96
        d.bar(WHITE, x, 24, x + 24, 104, fill=6)
        d.polygon(WHITE, (x + 24, 104), (x + 24, 60), *around(x + 60, 60, 36, 32, 180, 0, 8), (x + 96, 104), fill=6)
    d.bar(YELLOW, 0, 144, 640, 152)
    for x, y, r in ((520, 300, 12), (488, 312, 18), (440, 320, 24), (376, 328, 26), (300, 330, 22)):
        d.disc(WHITE, x, y, r)
    for x in (24, 160):                                                 # two carriages
        d.bar(RED, x, 176, x + 128, 216)
        d.bar(YELLOW, x, 216, x + 128, 236)
        d.bar(BLUE, x - 4 + 4, 236, x + 128, 248)
        for k in range(5):
            d.bar(BLUE, x + 8 + k * 24, 208, x + 24 + k * 24, 228)
        for k in (24, 104):
            d.disc(WHITE, x + k, 168, 14)
            d.disc(RED, x + k, 168, 7)
        d.bar(WHITE, x + 128, 180, x + 136, 188)
    d.bar(BLUE, 296, 176, 352, 216)                                     # the tender
    d.polygon(YELLOW, (300, 216), (312, 232), (340, 232), (348, 216), fill=5)
    d.bar(GREEN, 368, 176, 416, 256)                                    # the engine
    d.bar(CYAN, 376, 216, 400, 244)
    d.bar(RED, 360, 256, 424, 268)
    d.bar(GREEN, 416, 188, 536, 236)
    for x in (440, 472, 504):
        d.bar(YELLOW, x, 188, x + 8, 236)
    d.disc(YELLOW, 452, 240, 14)
    d.polygon(RED, (508, 236), (512, 276), (504, 284), (536, 284), (528, 276), (532, 236))
    d.bar(RED, 368, 168, 560, 184)
    d.polygon(RED, (552, 148), (552, 180), (592, 148))
    d.disc(YELLOW, 548, 224, 10)
    for x in (400, 448, 496):
        d.disc(WHITE, x, 172, 22)
        d.disc(RED, x, 172, 15)
    for x in (312, 340, 536):
        d.disc(WHITE, x, 164, 13)
        d.disc(RED, x, 164, 6)
    d.lines(WHITE, (400, 172), (448, 164), (496, 172), (532, 188))


def desert(d):
    """a caravan at sunset"""
    d.bar(RED, 0, 128, 640, 240, fill=6)
    d.bar(MAGENTA, 0, 240, 640, 304, fill=5)
    d.bar(BLUE, 0, 304, 640, 356)
    d.markers(WHITE, 1, *[(x * 67 % 624 + 8, 312 + x * 29 % 40) for x in range(1, 20)])
    d.disc(YELLOW, 424, 208, 48)
    for x, y, w in ((136, 296, 120), (152, 176, 84)):
        d.polygon(YELLOW, (x, y), (x - w, 136), (x + w * .35, 136))
        d.polygon(RED, (x, y), (x + w * .35, 136), (x + w * .8, 140))
    d.polygon(YELLOW, (272, 232), (192, 136), (300, 136))
    d.polygon(RED, (272, 232), (300, 136), (336, 140))
    d.polygon(YELLOW, (0, 0), (0, 144), (160, 132), (336, 148), (488, 136), (640, 160), (640, 0))
    d.polygon(RED, (0, 0), (0, 80), (120, 104), (264, 64), (400, 48), (520, 0), fill=5)
    d.polygon(MAGENTA, (240, 0), (376, 40), (520, 72), (640, 56), (640, 0), fill=6)
    d.polygon(CYAN, (472, 92), (512, 104), (584, 104), (616, 92), (576, 80), (512, 80))
    d.lines(WHITE, (504, 92), (552, 92))
    for x, top, lean in ((592, 248, -24), (552, 208, 20)):              # palms
        d.polygon(MAGENTA, (x - 5, 96), (x + 5, 96), (x + lean + 3, top), (x + lean - 3, top))
        for a, l in ((200, 60), (165, 58), (125, 44), (55, 44), (15, 58), (-20, 60)):
            X, Y = math.cos(math.radians(a)), math.sin(math.radians(a))
            cx, cy = x + lean, top
            tip = (cx + l * X, cy + l * Y * .8 - 14)
            mid = (cx + l * .5 * X, cy + l * .5 * Y + 10)
            d.polygon(GREEN, (cx, cy), mid, tip, (mid[0] - 3 * Y, mid[1] - 13))
        d.markers(RED, 1, (x + lean - 6, top - 8), (x + lean + 6, top - 8))
    for i, x in enumerate((56, 176, 296)):                              # camels
        y = 96 + (i == 1) * 8
        c = BLUE
        d.polygon(c, (x, y + 28), (x + 8, y + 44), (x + 24, y + 48), (x + 34, y + 68), (x + 46, y + 48), (x + 64, y + 42),
                  (x + 72, y + 32), (x + 80, y + 40), (x + 82, y + 62), (x + 90, y + 72), (x + 106, y + 64), (x + 104, y + 58),
                  (x + 92, y + 58), (x + 90, y + 34), (x + 76, y + 20), (x + 60, y + 24), (x + 20, y + 24))
        for lx, dx in ((6, -4), (16, 4), (60, -5), (70, 4)):
            d.polygon(c, (x + lx, y + 30), (x + lx + 7, y + 30), (x + lx + dx + 4, y - 16), (x + lx + dx, y - 16))
        d.polygon(RED if i % 2 else GREEN, (x + 24, y + 48), (x + 34, y + 68), (x + 46, y + 48), (x + 48, y + 28), (x + 24, y + 28))
        d.lines(WHITE, (x + 106, y + 60), (x + 124, y + 48))


def toucan(d):
    """in the forest"""
    for i, (x, y) in enumerate(((40, 330), (130, 300), (590, 330), (520, 300), (30, 230), (600, 220), (580, 110))):
        for a in range(0, 360, 72):
            u, v = math.cos(math.radians(a + i * 17)), math.sin(math.radians(a + i * 17))
            l = 62
            pts = [(x, y), (x + l * .5 * u - 13 * v, y + l * .5 * v + 13 * u), (x + l * u, y + l * v), (x + l * .5 * u + 13 * v, y + l * .5 * v - 13 * u)]
            pts = [(min(max(p, 0), 640), min(max(q, 0), 354)) for p, q in pts]
            d.polygon(GREEN, *pts, fill=1 if (a // 72 + i) % 2 else 5)
    for x, y, c in ((560, 224, RED), (104, 60, MAGENTA), (88, 256, YELLOW)):
        for a in range(18, 378, 72):
            d.disc(c, x + 18 * math.cos(math.radians(a)), y + 18 * math.sin(math.radians(a)), 11)
        d.disc(WHITE if c != YELLOW else RED, x, y, 8)
    d.polygon(MAGENTA, (0, 60), (0, 84), (240, 100), (640, 72), (640, 48), (240, 76), fill=7)
    d.polygon(BLUE, (232, 112), (184, 8), (216, 0), (248, 8), (280, 104))
    d.polygon(RED, (232, 112), (236, 68), (276, 68), (288, 104))
    d.polygon(BLUE, *around(280, 172, 72, 88, 100, 280, 12), *around(312, 180, 52, 88, -90, 90, 10))
    d.polygon(BLUE, *around(324, 264, 52, 56, n=16))
    d.polygon(WHITE, *around(344, 216, 34, 56, n=16))
    d.polygon(YELLOW, *around(346, 212, 26, 44, n=14))
    d.polygon(RED, *around(332, 160, 26, 10, n=10))
    d.polygon(CYAN, *around(256, 164, 40, 64, 80, 280, 10), fill=5)     # its wing
    d.polygon(YELLOW, (368, 292), (416, 308), (472, 304), (512, 276), (528, 240), (520, 224), (504, 248), (472, 260), (368, 252))
    d.polygon(RED, (368, 268), (472, 268), (508, 248), (524, 224), (504, 232), (472, 248), (368, 244))
    d.polygon(GREEN, (416, 306), (472, 303), (496, 288), (472, 288), (416, 292))
    d.bar(BLUE, 504, 216, 528, 236)
    d.disc(CYAN, 344, 280, 18)
    d.disc(BLUE, 346, 280, 9)
    d.markers(WHITE, 1, (350, 284))
    for x in (280, 320):
        for k in (0, 10, 20):
            d.polygon(YELLOW, (x + k, 96), (x + k + 7, 96), (x + k + 5, 72), (x + k + 1, 72))


# ------------------------------------------------------------- in black and white: patterns and lines

def wave(d):
    """after Hokusai, as well as 60 polygons can"""
    d.plain = True
    d.bar(WHITE, 0, 200, 640, 356, fill=2)
    d.bar(WHITE, 0, 120, 640, 200, fill=3)
    d.disc(WHITE, 456, 292, 36)
    d.polygon(BLACK, (272, 100), (400, 212), (424, 212), (560, 100))    # Fuji
    d.polygon(WHITE, (272, 100), (400, 212), (424, 212), (560, 100), fill=9)
    d.polygon(WHITE, (356, 174), (400, 212), (424, 212), (470, 174), (446, 182), (432, 168), (412, 184), (396, 164), (380, 182))

    def swell(points, fill, edge=True):
        d.polygon(BLACK, *points)
        d.polygon(WHITE, *points, fill=fill)
        if edge:
            d.lines(WHITE, *points[1:-1])
    swell([(288, 0), (288, 72), (344, 92), (400, 124), (448, 128), (504, 104), (568, 96), (640, 120), (640, 0)], 5)
    # the great one
    outer = [(0, 0), (0, 200), (40, 256), (96, 304), (160, 328), (224, 324), (272, 300), (296, 264), (300, 232), (284, 244), (264, 256),
             (240, 256), (216, 240), (200, 208), (196, 168), (212, 120), (248, 80), (304, 52), (360, 40), (440, 40), (440, 0)]
    d.polygon(BLACK, *outer)
    d.polygon(WHITE, *outer, fill=6)
    for k in range(5):                                                  # its stripes
        f = k / 5
        d.lines(BLACK, *[(x * (1 - f) + a * f, y * (1 - f) + b * f) for (x, y), (a, b) in
                         zip(((0, 160), (60, 232), (120, 280), (184, 296), (232, 280)), ((150, 0), (156, 90), (168, 170), (188, 224), (212, 248)))])
        d.lines(WHITE, *[(x * (1 - f) + a * f + 4, y * (1 - f) + b * f) for (x, y), (a, b) in
                         zip(((0, 150), (60, 222), (120, 270), (184, 288), (232, 274)), ((158, 0), (164, 90), (176, 168), (194, 220), (216, 244)))])
    foam = [(0, 200), (40, 256), (96, 304), (160, 328), (224, 324), (272, 300), (296, 264), (300, 232)]
    for i in range(len(foam) - 1):                                      # foam: claws along the edge
        (x, y), (a, b) = foam[i], foam[i + 1]
        for t in (.0, .5):
            X, Y = x + (a - x) * t, y + (b - y) * t
            r = 10 + i * 1.6
            d.disc(WHITE, X, min(Y + 2, 340), r)
    for x, y in ((236, 284), (256, 268), (276, 250), (292, 226), (264, 292), (284, 276), (304, 246)):
        d.polygon(WHITE, (x - 10, y + 12), (x + 12, y + 8), (x + 4, y - 10), (x + 12, y - 26), (x - 2, y - 18))
    d.markers(WHITE, 1, *[(300 + i * 41 % 100, 200 + i * 59 % 120) for i in range(24)])
    d.markers(WHITE, 5, *[(250 + i * 31 % 110, 180 + i * 47 % 60) for i in range(8)])
    swell([(96, 0), (128, 28), (184, 48), (248, 44), (312, 20), (376, 16), (448, 44), (512, 68), (576, 60), (640, 32), (640, 0)], 3)
    d.polygon(BLACK, (440, 104), (468, 76), (560, 88), (608, 124), (596, 124), (556, 104), (476, 92))   # a boat
    d.lines(WHITE, (440, 104), (468, 76), (560, 88), (608, 124), (596, 124), (556, 104), (476, 92), (440, 104))
    for x in range(484, 556, 16):
        d.disc(WHITE, x, 98 + (x - 484) / 9, 6)


def cubes(d):
    """a heap of blocks: three patterns are enough for depth"""
    d.plain = True
    w, h = 56, 28
    high = ((0, 0, 1, 2), (0, 1, 1, 3), (0, 1, 2, 3), (1, 2, 3, 4))

    def at(i, j):
        return high[i][j] if i >= 0 and j >= 0 else -1
    for i, j in sorted(((i, j) for i in range(4) for j in range(4)), key=lambda p: -sum(p)):
        n = at(i, j)
        x, y = 320 + (i - j) * w, 44 + (i + j) * h * .75 + n * h * 1.2
        up, step = h * .75, h * 1.2
        for side, below, fill in ((-1, at(i - 1, j), 5), (1, at(i, j - 1), 9)):
            deep = (n - below) * step
            if deep:
                wall = ((x, y), (x + side * w, y + up), (x + side * w, y + up - deep), (x, y - deep))
                d.polygon(WHITE, *wall, fill=fill)
        d.polygon(WHITE, (x, y), (x + w, y + up), (x, y + 2 * up), (x - w, y + up))
        d.lines(BLACK, (x, y - (n - min(at(i - 1, j), at(i, j - 1))) * step), (x, y), (x + w, y + up), (x, y + 2 * up), (x - w, y + up), (x, y))


def plan(d):
    """a house to build: walls are hatched where they are cut"""
    d.plain = True
    d.text(WHITE, 24, 324, "A summer house", size=2)
    d.text(WHITE, 304, 324, "1 : 100")

    def wall(x0, y0, x1, y1):
        d.bar(BLACK, x0, y0, x1, y1)
        d.bar(WHITE, x0, y0, x1, y1, fill=9)
        d.lines(WHITE, (x0, y0), (x1 - 1, y0), (x1 - 1, y1 - 2), (x0, y1 - 2), (x0, y0))
    for box in ((48, 72, 64, 144), (48, 192, 64, 300), (64, 284, 160, 300), (224, 284, 352, 300), (400, 284, 464, 300), (448, 200, 464, 284),
                (448, 72, 464, 136), (64, 72, 128, 88), (184, 72, 288, 88), (344, 72, 448, 88), (240, 88, 252, 136), (240, 184, 252, 284),
                (252, 184, 336, 196), (384, 184, 448, 196)):
        wall(*box)
    for x0, y0, x1, y1 in ((160, 284, 224, 300), (352, 284, 400, 300), (48, 144, 64, 192), (288, 72, 344, 88)):    # windows
        d.lines(WHITE, (x0, y0), (x1, y0), (x1, y1 - 2), (x0, y1 - 2), (x0, y0))
        if x1 - x0 > y1 - y0:
            d.lines(WHITE, (x0, (y0 + y1) / 2), (x1, (y0 + y1) / 2))
        else:
            d.lines(WHITE, ((x0 + x1) / 2, y0), ((x0 + x1) / 2, y1))
    for x, y, a, r in ((128, 88, 0, 56), (240, 136, 90, 48), (336, 196, 0, 48), (448, 136, 90, 64)):   # doors, and where they swing
        if a:
            d.lines(WHITE, (x, y), (x - r, y))
            d.lines(WHITE, *around(x, y, r, r, 180, 90, 5), style=3)
        else:
            d.lines(WHITE, (x, y), (x, y + r))
            d.lines(WHITE, *around(x, y, r, r, 90, 0, 5), style=3)
    d.bar(WHITE, 72, 216, 136, 276, fill=4)                             # a bed, and what else one needs
    d.lines(WHITE, (72, 216), (136, 216), (136, 276), (72, 276), (72, 216))
    d.bar(BLACK, 80, 256, 104, 272)
    d.bar(BLACK, 108, 256, 132, 272)
    d.disc(WHITE, 344, 136, 24, fill=5)
    d.circle(WHITE, 344, 136, 24)
    for x, y in ((344, 172), (344, 100), (304, 136), (384, 136)):
        d.circle(WHITE, x, y, 9)
    d.bar(WHITE, 260, 268, 344, 284, fill=3)
    d.circle(WHITE, 276, 276, 6)
    d.circle(WHITE, 296, 276, 6)
    d.lines(WHITE, (400, 208), (440, 208), (440, 276), (400, 276), (400, 208))
    d.circle(WHITE, 420, 236, 14)
    d.text(WHITE, 152, 240, "Bedroom")
    d.text(WHITE, 72, 112, "Study")
    d.text(WHITE, 280, 232, "Kitchen")
    d.text(WHITE, 392, 104, "Hall")
    d.bar(WHITE, 464, 88, 528, 232, fill=8)                             # a terrace
    d.lines(WHITE, (464, 88), (528, 88), (528, 232), (464, 232))
    for y, x0, x1, s in ((44, 48, 464, "8.60"),):                       # how long, how wide
        d.lines(WHITE, (x0, y), (x1, y))
        d.markers(WHITE, 2, (x0, y), (x1, y))
        d.lines(WHITE, (x0, y - 8), (x0, y + 20), style=3)
        d.lines(WHITE, (x1, y - 8), (x1, y + 20), style=3)
        d.text(WHITE, 240, 16, s)
    d.lines(WHITE, (24, 72), (24, 300))
    d.markers(WHITE, 2, (24, 72), (24, 300))
    d.text(WHITE, 0, 176, "4.8")
    for x, y, r in ((592, 240, 36), (584, 112, 28)):                    # trees, and north
        d.disc(WHITE, x, y, r, fill=2)
        d.circle(WHITE, x, y, r)
        for a in range(0, 180, 45):
            d.lines(WHITE, (x - r * .8 * math.cos(math.radians(a)), y - r * .8 * math.sin(math.radians(a))), (x + r * .8 * math.cos(math.radians(a)), y + r * .8 * math.sin(math.radians(a))))
    d.polygon(WHITE, (560, 304), (568, 348), (576, 304), (568, 312))
    d.text(WHITE, 584, 328, "N")


# the user chose the first eleven, 2026-12-30
PICTURES = {"HOUSE": house, "C128": c128, "SYSTEM": system, "STAR": star, "HARBOUR": harbour, "STYLES": styles, "SPACE": space,
            "CITY": city, "BUSINESS": business, "HAT": hat, "BALLOONS": balloons,
            "TRAIN": train, "DESERT": desert, "TOUCAN": toucan, "WAVE": wave, "CUBES": cubes, "PLAN": plan, "AMIGA": amiga}


def make(name):
    d = Drawing()
    PICTURES[name](d)
    return d.data()


if __name__ == "__main__":
    if sys.argv[1:] == ["-l"]:
        print(" ".join(PICTURES))
    else:
        for path in sys.argv[1:]:
            d = make(os.path.basename(path).split(".")[0])
            with open(path, "wb") as f:
                f.write(d)
