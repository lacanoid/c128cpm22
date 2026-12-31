"""Writes .GEM files (GEM's metafiles, docs/GEM.md) for the tests of GEM.FTD: from calls, or from tools/mkdrw.py's pictures."""
import os
import struct
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
import mkdrw    # noqa: E402

LINE, MARKER, TEXT, FILL, GDP = 6, 7, 8, 9, 11


def words(values):
    return struct.pack("<%dH" % len(values), *(round(v) & 0xFFFF for v in values))


class Gem:
    """raster coordinates by default: 6400 x 4000 units on a page of 160 x 100 mm, y downwards"""
    def __init__(self, extent=(0, 0, 6400, 4000), page=(1600, 1000), window=(0, 4000, 6400, 0), raster=True, version=101, length=24):
        head = [0xFFFF, length, version, 2 if raster else 0, *extent, *page, *window, 0]
        self.data = words(head + [0] * (length - len(head)))

    def call(self, opcode, points=(), ints=(), sub=0):
        flat = [v for p in points for v in p]
        self.data += words([opcode, len(points), len(ints), sub]) + words(flat) + words(ints)
        return self

    def curve(self, opcode, points, flags):
        b = bytes(flags) + b"\0" * (len(flags) & 1)
        return self.call(opcode, points, struct.unpack("<%dH" % (len(b) // 2), b), 13)

    def text(self, x, y, s):
        return self.call(TEXT, [(x, y)], [ord(c) for c in s])

    def done(self):
        d = self.data + b"\xff\xff"
        return d + b"\x1a" * (-len(d) % 128)


COLOURS = {0: 0, 1: 2, 2: 3, 3: 4, 4: 5, 5: 6, 6: 7, 7: 1}      # ours to GEM's: white on black is black on white there


class FromPicture(mkdrw.Drawing):
    """a picture of mkdrw.py as GEM's calls"""
    def __init__(self):
        super().__init__()
        self.gem = Gem()

    def at(self, points):
        return [(x * 10, 4000 - y * 10) for x, y in points]

    def add(self, kind, colour, style, points, text=""):
        g, p, c = self.gem, self.at(points), COLOURS[colour]
        if kind in (mkdrw.BAR, mkdrw.POLYGON, mkdrw.DISC):
            inside = 1 if style == 1 else 2 if style < 8 else 3
            g.call(104, (), [0]).call(23, (), [inside]).call(24, (), [{2: 1, 1: 1}.get(style, style) if style < 8 else style - 7]).call(25, (), [c])
            if kind == mkdrw.BAR:
                g.call(GDP, p, (), 1)
            elif kind == mkdrw.POLYGON:
                g.call(FILL, p)
            else:
                g.call(GDP, [p[0], (0, 0), (p[1][0] - p[0][0], 0)], (), 4)
        elif kind == mkdrw.LINES:
            g.call(15, (), [style]).call(17, (), [c]).call(LINE, p)
        elif kind == mkdrw.CIRCLE:
            g.call(15, (), [style]).call(17, (), [c]).call(GDP, [p[0], (0, 0), (0, 0), (p[1][0] - p[0][0], 0)], [0, 3600], 2)
        elif kind == mkdrw.MARKERS:
            g.call(18, (), [style]).call(20, (), [c]).call(MARKER, p)
        elif kind == mkdrw.TEXT:
            g.call(22, (), [c]).call(12, [(0, 160 * style)]).text(*p[0], text)


def picture(name):
    d = FromPicture()
    getattr(mkdrw, name.lower())(d)
    return d.gem.done()


def trial():
    """something of everything"""
    g = Gem()
    g.call(25, (), [4]).call(GDP, [(200, 200), (1400, 1000)], (), 1)                      # solid
    for i in range(8):
        x = 1600 + i * 560
        g.call(23, (), [2]).call(24, (), [i + 1]).call(25, (), [1 + i % 7]).call(GDP, [(x, 200), (x + 480, 560)], (), 1)
        g.call(23, (), [3]).call(GDP, [(x, 640), (x + 480, 1000)], (), 1)
    g.call(23, (), [1]).call(25, (), [2]).call(GDP, [(800, 1700), (500, 300)], (), 5)           # ellipse
    g.call(25, (), [6]).call(GDP, [(2000, 1700), (0, 0), (0, 0), (500, 0)], [300, 3300], 3)       # wedge
    g.call(25, (), [3]).call(GDP, [(2700, 1300), (3700, 2000)], (), 9)                        # round box
    g.call(17, (), [1]).call(16, [(60, 0)]).call(LINE, [(4000, 1300), (4800, 1300), (5400, 2000), (4000, 2000), (4000, 1300)])
    g.call(16, [(0, 0)]).call(108, (), [0, 1]).call(LINE, [(5600, 2000), (6200, 1300)]).call(LINE, [(5600, 1300), (6200, 1400)])
    g.call(108, (), [0, 0])
    g.call(17, (), [5]).curve(LINE, [(200, 2900), (700, 2100), (1200, 3500), (1700, 2900), (1700, 2400), (1200, 2400)], [1, 0, 0, 0, 0, 0])
    g.call(25, (), [7]).curve(FILL, [(2000, 2200), (3000, 2200), (3000, 3100), (2000, 3100), (2300, 2450), (2700, 2450), (2700, 2850), (2300, 2850)],
                              [0, 0, 0, 0, 2, 0, 0, 0])                         # a square with a hole
    g.call(12, [(0, 160)]).text(3300, 2400, "Hello from GEM")
    g.call(12, [(0, 320)]).call(22, (), [2]).call(39, (), [1, 0]).text(4800, 2900, "Centered")
    g.call(12, [(0, 160)]).call(22, (), [4]).call(39, (), [0, 0]).call(13, (), [900]).text(6200, 3600, "UPWARDS").call(13, (), [0])
    for i in range(6):
        g.call(18, (), [i + 1]).call(20, (), [1 + i]).call(MARKER, [(300 + i * 300, 3500), (450 + i * 300, 3700)])
        g.call(15, (), [i + 1]).call(17, (), [1 + i]).call(LINE, [(2400, 3300 + 100 * i), (5800, 3300 + 100 * i)])
    return g.done()


if __name__ == "__main__":
    for name in sys.argv[2:]:
        with open(os.path.join(sys.argv[1], name + ".GEM"), "wb") as f:
            f.write(trial() if name == "TRIAL" else picture(name))
