"""File translators (docs/FTL.md): GEM.FTD, which GSXDRAW loads to read .GEM files, on the host's Z80 (test_gsxdraw.py)."""
import os
import struct
import unittest

import gemfile
import test_gsxdraw
from gemfile import FILL, GDP, LINE, Gem
from test_gsxdraw import B, BAR, CIRCLE, DISC, LINES, MARKERS, POLYGON, TEXT, elements

FTDS = os.environ.get("FTDS", B)                    # where the translators are
FTD = os.path.join(FTDS, "gem.ftd")
CORNER, FAR = (1484, 100), (31283, 29900)           # a picture of 16 x 10 on the surface


class Reader(unittest.TestCase):
    kind = "GEM"

    def read(self, data, keys="", ftd=True):
        """a file opened and saved: its elements"""
        d = test_gsxdraw.GsxDraw("draw")
        with open(os.path.join(FTDS, self.kind.lower() + ".ftd"), "rb") as f:
            files = [("P." + self.kind, data)] + ([(self.kind + ".FTD", f.read())] if ftd else [])
        out = d.draw(keys + "FS\x15A.DRW\r", files=files, args=["P." + self.kind])
        self.picture = d.picture
        self.assertEqual([n for n in sorted(out) if n != "P." + self.kind], ["A.DRW"])
        return elements(out["A.DRW"])

    def near(self, points, want, by=80):
        self.assertEqual(len(points), len(want), points)
        for p, q in zip(points, want):
            self.assertTrue(abs(p[0] - q[0]) <= by and abs(p[1] - q[1]) <= by, (points, want))


@unittest.skipUnless(os.path.exists(FTD) and all(os.path.exists(os.path.join(B, n)) for n in test_gsxdraw.NEEDS), "make build/gem.ftd first")
class Translators(Reader):
    def test_where(self):
        """corners and middle: y down or up, a page's size or none, an extent or none"""
        def corners(g, up=False, size=(6400, 4000)):
            w, h = size
            g.call(LINE, [(0, 0), (w, h), (w // 2, h // 2)])
            e = self.read(g.done())
            self.assertEqual([x[:3] for x in e], [(LINES, 7, 1)])
            y = (FAR[1], CORNER[1]) if not up else (CORNER[1], FAR[1])
            self.near(e[0][3], [(CORNER[0], y[0]), (FAR[0], y[1]), (16383, 15000)])
        corners(Gem())
        corners(Gem(raster=False, window=(0, 0, 6400, 4000)), up=True)
        corners(Gem(extent=(0, 0, 0, 0)))
        corners(Gem(extent=(0, 0, 32767, 32767), page=(0, 0), window=(0, 0, 0, 0), raster=False), True, (32767, 32767))
        corners(Gem(extent=(0, 4000, 6400, 0), length=71))                  # upside down; a longer head

    def test_shape(self):
        """a tall page stays tall, a flat one flat; negative places"""
        g = Gem(extent=(-100, -100, 100, 300), page=(1000, 2000), window=(-100, 300, 100, -100)).call(GDP, [(-100, -100), (100, 300)], (), 1)
        (x0, y0), (x1, y1) = self.read(g.done())[0][3]
        self.assertAlmostEqual((x1 - x0) / 51.2 / ((y1 - y0) / 81.92), 0.5, 1)
        self.assertAlmostEqual(x0 + x1, 32767, delta=100)
        g = Gem(extent=(0, 0, 1000, 10)).call(LINE, [(0, 0), (1000, 10)])
        (x0, y0), (x1, y1) = self.read(g.done())[0][3]
        self.assertGreater(x1 - x0, 31900)
        self.assertLess(y0 - y1, 700)

    def test_kinds(self):
        g = Gem().call(25, (), [2]).call(GDP, [(1000, 1000), (0, 0), (500, 0)], (), 4)
        g.call(23, (), [2]).call(24, (), [4]).call(104, (), [0]).call(GDP, [(1000, 1000), (3000, 2000)], (), 1)
        g.call(23, (), [0]).call(FILL, [(0, 0), (100, 0), (100, 100)])           # filled with paper
        g.call(32, (), [2]).call(FILL, [(0, 0), (100, 0), (100, 100)])           # see-through: nothing
        g.call(18, (), [3]).call(20, (), [3]).call(7, [(10, 10)] * 100)
        g.call(12, [(0, 320)]).call(22, (), [1]).text(1000, 1000, "Twice  ")
        g.call(5, (), [10], 99).call(77, [(1, 1)], [5, 6, 7], 3)                 # what we do not know
        e = self.read(g.done())
        self.assertEqual([(x[0], x[1], x[2], len(x[3])) for x in e],
                         [(DISC, 1, 1, 2), (BAR, 1, 4, 2), (POLYGON, 0, 1, 3), (MARKERS, 2, 3, 75), (MARKERS, 2, 3, 25), (TEXT, 7, 2, 1)])
        self.assertEqual(e[-1][4], "Twice")

    def test_colours(self):
        """a file with colours of its own"""
        g = Gem()
        for n, rgb in ((1, (1000, 0, 0)), (2, (1000, 1000, 1000)), (3, (0, 0, 0)), (4, (0, 300, 300))):
            g.call(14, (), [n, *rgb])
        for n in (1, 2, 3, 4, 5):
            g.call(17, (), [n]).call(LINE, [(0, 0), (6400, 4000)])
        self.assertEqual([x[1] for x in self.read(g.done())], [1, 0, 7, 4, 4])

    def test_many_points(self):
        """more points than an element has: a line in pieces, an area with fewer"""
        zig = [(i * 20, 1000 + 2000 * (i & 1)) for i in range(300)]
        e = self.read(Gem().call(LINE, zig).done())
        self.assertEqual([len(x[3]) for x in e], [75, 75, 75, 75, 4])
        self.assertEqual(e[0][3][-1], e[1][3][0])
        ring = gemfile.mkdrw.around(3200, 2000, 1900, 1900, n=200)
        e = self.read(Gem().call(23, (), [1]).call(FILL, ring).done())
        self.assertEqual(len(e), 1)
        self.assertTrue(40 < len(e[0][3]) <= 75)
        e = self.read(Gem().call(LINE, zig + zig + zig).call(LINE, zig[:2]).done(), " ")        # more than we take: says so
        self.assertEqual(len(e[-1][3]), 2)

    def test_not_one(self):
        """no such file, a broken one, no translator, no end"""
        self.assertEqual(self.read(b"this is a letter to Dana\r\n\x1a" + bytes(128), "\r"), [])
        self.assertEqual(self.read(b"", "\r"), [])
        good = Gem().call(LINE, [(0, 0), (6400, 4000)])
        self.assertEqual(self.read(good.done(), "\r", ftd=False), [])
        self.assertEqual(len(self.read(good.data + b"\x06\x00\x02", "\r")), 1)
        self.assertEqual(len(self.read(good.data + struct.pack("<4H", 6, 60000, 0, 0) + bytes(500), "\r")), 1)

    def test_memory_full(self):
        g = Gem()
        for i in range(1200):
            g.call(LINE, [(0, 0), (6400, i), (0, i), (3200, 3 * i)])
        n = len(self.read(g.done(), "\r"))
        self.assertTrue(200 < n < 1200, n)

    def test_large(self):
        """a plot of 10K, as GSXPLOT saves it: all of it is there, though the translator takes 12K meanwhile"""
        g = Gem()
        for i in range(36):
            g.call(LINE, [(j * 90, (i * 100 + j * 31) % 4000) for j in range(70)])
        g.call(22, (), [1]).call(12, [(0, 160)]).text(100, 100, "THE LAST")
        e = self.read(g.done())
        self.assertEqual(len(e), 37)
        self.assertEqual([len(x[3]) for x in e], [70] * 36 + [len(e[-1][3])])

    def test_pictures(self):
        """a picture as .GEM looks as it does as .DRW: the same elements, about where they were"""
        for name in "HOUSE", "HARBOUR":
            d = gemfile.mkdrw.Drawing()
            getattr(gemfile.mkdrw, name.lower())(d)
            want = elements(d.data())
            e = self.read(gemfile.picture(name))
            kinds = [CIRCLE if x[0] == LINES and x[3][0] == x[3][-1] and len(x[3]) > 20 else x[0] for x in e]
            self.assertEqual(kinds, [CIRCLE if x[0] == CIRCLE else x[0] for x in want])
            self.assertEqual([x[1] for x in e], [x[1] for x in want])
            for x, w in zip(e, want):
                self.near(x[3][:1] if x[0] not in (LINES, POLYGON) else x[3][:0],
                          [(1484 + p * 29800 / 32768, 100 + q * 29800 / 32768) for p, q in w[3][:1]] if x[0] not in (LINES, POLYGON) else [], 400)


if __name__ == "__main__":
    unittest.main()
