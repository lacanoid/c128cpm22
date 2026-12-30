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
RED, GREEN, BLUE, CYAN, YELLOW, MAGENTA, WHITE = range(1, 8)
HOLLOW, SOLID = 0, 1                    # fillings; 2-7 halftones, 8-13 hatches
MOST = 36                               # points in an element


class Drawing:
    def __init__(self):
        self.elements = []

    def add(self, kind, colour, style, points, text=""):
        assert 1 <= len(points) <= MOST and 1 <= colour <= 7 and len(text) <= 70, (kind, len(points), text)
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
        d = b"GSXDRAW1" + struct.pack("<H6x", len(body)) + body
        return d + b"\x1a" * (-len(d) % 128)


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


def c128(d):
    """the machine all this runs on"""
    d.bar(BLUE, 0, 0, 640, 96, fill=4)
    d.bar(WHITE, 176, 140, 464, 360)                                    # the monitor
    d.bar(BLUE, 192, 168, 408, 344)
    d.lines(CYAN, (192, 168), (192, 344), (408, 344), (408, 168), (192, 168))
    d.text(CYAN, 208, 316, "CP/M 2.2 for the")
    d.text(CYAN, 208, 296, "Commodore 128")
    d.text(WHITE, 208, 256, "A>GSXDRAW C128")
    d.disc(YELLOW, 300, 208, 26)
    d.polygon(RED, (336, 184), (392, 184), (364, 240))
    for y in (320, 296, 272):
        d.circle(BLUE, 436, y, 8)
    d.bar(RED, 424, 176, 448, 192)
    d.text(BLUE, 296, 148, "C128")
    d.bar(WHITE, 256, 120, 384, 140, fill=5)
    d.polygon(WHITE, (72, 24), (104, 116), (536, 116), (568, 24))       # the keyboard
    d.bar(WHITE, 72, 12, 568, 24, fill=5)
    for row, (x, n) in enumerate(((104, 26), (112, 25), (120, 24), (128, 23))):
        y = 36 + row * 16
        for i in range(n):
            if i not in (18, 19):
                x0 = x - 8 + i * 16
                d.bar(BLUE if i > 19 else MAGENTA, x0, y, x0 + 11, y + 11)
    d.bar(BLUE, 128, 100, 376, 108)
    d.bar(WHITE, 512, 140, 632, 200)                                    # the 1581
    d.bar(BLUE, 528, 172, 616, 180)
    d.bar(GREEN, 528, 152, 544, 160)
    d.text(BLUE, 560, 148, "1581")
    d.disc(YELLOW, 76, 264, 44, fill=6)                                 # a lamp
    d.polygon(RED, (32, 256), (120, 256), (96, 312), (56, 312))
    d.bar(YELLOW, 72, 144, 80, 256)
    d.bar(YELLOW, 40, 132, 112, 144)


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


PICTURES = {"HOUSE": house, "C128": c128, "SYSTEM": system, "STAR": star, "HARBOUR": harbour, "STYLES": styles}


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
