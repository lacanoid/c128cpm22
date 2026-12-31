"""WMF.FTD, the file translator for Windows metafiles (docs/FTL.md), which GSXDRAW loads, on the host's Z80."""
import os
import struct
import unittest

import gemfile
import test_ftl
import test_gsxdraw
import wmffile
from test_ftl import CORNER, FAR, FTDS
from test_gsxdraw import B, BAR, CIRCLE, DISC, LINES, POLYGON, TEXT
from wmffile import Wmf


@unittest.skipUnless(os.path.exists(os.path.join(FTDS, "wmf.ftd")) and all(os.path.exists(os.path.join(B, n)) for n in test_gsxdraw.NEEDS), "make build/wmf.ftd first")
class Windows(test_ftl.Reader):
    kind = "WMF"

    BLACK, RED, WHITE = (0, 0, 0), (255, 0, 0), (255, 255, 255)

    def test_place(self):
        """the window, y down or up; the placeable head's shape; a window that comes late"""
        def line(w, points):
            w.pen(self.BLACK)
            e = self.read(w.line(points).done())
            self.assertEqual([x[:3] for x in e], [(LINES, 7, 1)])
            return e[0][3]
        down = [(CORNER[0], FAR[1]), (FAR[0], CORNER[1]), (16383, 15000)]
        self.near(line(Wmf(), [(0, 0), (640, 400), (320, 200)]), down)
        self.near(line(Wmf(window=(-320, 200, 640, -400)), [(-320, 200), (320, -200), (0, 0)]), down)
        self.near(line(Wmf(window=None, box=(100, 50, 740, 450)), [(100, 50), (740, 450), (420, 250)]), down)
        self.near(line(Wmf(window=(0, 0, 100, 100), box=(0, 0, 640, 400)), [(0, 0), (100, 100), (50, 50)]), down)
        self.near(line(Wmf(window=None, box=(0, 0, 6400, 4000), mode=0), [(0, 0), (6400, 4000), (3200, 2000)]), down)
        (x0, y0), (x1, y1) = line(Wmf(window=(0, 0, 100, 200)), [(0, 0), (100, 200)])
        self.assertAlmostEqual((x1 - x0) / 51.2 / ((y0 - y1) / 81.92), 0.5, 1)

    def test_pens(self):
        """what there is without any; objects made, chosen, deleted, their places used again; saved and restored"""
        w = Wmf().line([(0, 0), (9, 9)])
        a, b = w.pen(self.RED), w.pen((0, 0, 255), 0, 1)
        w.line([(0, 0), (90, 90)]).call(0x012D, a).line([(0, 0), (90, 90)]).delete(a)
        self.assertEqual(w.pen((0, 255, 0), 0, 2), a)
        w.line([(0, 0), (90, 90)]).call(0x001E)
        w.pen((255, 255, 255))
        w.line([(0, 0), (90, 90)]).call(0x0127, -1).line([(0, 0), (90, 90)])
        w.pen(self.RED, 0, 5)
        w.line([(0, 0), (90, 90)])
        w.pen(self.RED, 20)
        w.line([(0, 0), (90, 90)])
        self.assertEqual([x[:3] for x in self.read(w.done())],
                         [(LINES, 7, 1), (LINES, 3, 2), (LINES, 1, 1), (LINES, 2, 3), (LINES, 0, 1), (LINES, 2, 3), (POLYGON, 1, 1)])

    def test_brushes(self):
        """ink for how dark a colour is"""
        for colour, want in (((255, 255, 255), (0, 1)), (self.BLACK, (7, 1)), ((128, 0, 0), (1, 1)), ((192, 192, 192), (7, 2)), ((128, 128, 128), (7, 4)),
                             ((255, 128, 255), (6, 4)), ((0, 128, 128), (4, 1)), ((255, 255, 0), (5, 1)), ((40, 40, 60), (7, 7))):
            w = Wmf()
            w.pen(self.RED, 0, 5)
            w.brush(colour)
            e = self.read(w.box(0x041B, 10, 10, 200, 100).done())
            self.assertEqual([x[:3] for x in e], [(BAR, *want)], colour)
        w = Wmf()
        for i in range(6):
            w.brush(self.BLACK, 2, i)
            w.box(0x041B, 10, 10, 200, 100)
        w.brush(self.BLACK, 1)
        w.box(0x041B, 10, 10, 200, 100)
        e = self.read(w.done())
        self.assertEqual([x[2] for x in e], [9, 0, 8, 0, 11, 0, 10, 0, 12, 0, 13, 0, 0])

    def test_shapes(self):
        w = Wmf()
        w.brush(self.RED)
        w.box(0x0418, 100, 100, 200, 200).box(0x0418, 100, 100, 300, 200)
        e = self.read(w.done())
        self.assertEqual([x[:3] for x in e], [(DISC, 1, 1), (CIRCLE, 7, 1), (POLYGON, 1, 1), (LINES, 7, 1)])
        at = lambda x, y: (CORNER[0] + x * 46.56, FAR[1] - y * 74.5)
        self.near(e[0][3], [at(150, 150), at(200, 150)])
        xs, ys = zip(*e[2][3])
        self.near([(min(xs), min(ys)), (max(xs), max(ys))], [at(100, 200), at(300, 100)])
        self.assertEqual(e[3][3][0], e[3][3][-1])
        # an arc from the right end over the top to the left one; a pie; a chord
        for function, first, n in ((0x0817, (200, 150), 1), (0x081A, (150, 150), 2), (0x0830, (200, 150), 2)):
            w = Wmf()
            w.brush(self.RED)
            e = self.read(w.box(function, 100, 100, 200, 200, 150, 0, 150, 640).done())
            self.assertEqual(len(e), n)
            self.near(e[0][3][:1], [at(*first)], 150)
            self.near([(max(p[0] for p in e[0][3]), max(p[1] for p in e[0][3]))], [at(200, 100)], 150)
            self.assertGreater(min(p[1] for p in e[0][3]), at(150, 150)[1] - 150)
        # a quarter: from below to the right
        e = self.read(Wmf().box(0x0817, 100, 100, 200, 200, 150, 200, 200, 150).done())
        self.near([e[0][3][0], e[0][3][-1]], [at(150, 200), at(200, 150)], 150)

    def test_polygons(self):
        """one with a hole; one outline each; too many points and outlines"""
        outer, inner = [(0, 0), (100, 0), (100, 100), (0, 100)], [(20, 20), (80, 20), (80, 80)]
        w = Wmf()
        w.brush(self.RED)
        e = self.read(w.polygons([outer, inner]).polygon(inner).done())
        self.assertEqual([(x[0], x[1], len(x[3])) for x in e], [(POLYGON, 1, 10), (LINES, 7, 5), (LINES, 7, 4), (POLYGON, 1, 3), (LINES, 7, 4)])
        self.assertEqual(e[1][3][0], e[1][3][-1])
        ring = gemfile.mkdrw.around(320, 200, 190, 190, n=1200)
        w = Wmf()
        w.brush(self.RED)
        e = self.read(w.polygon(ring).polygons([inner] * 170).polygon(inner).done(), " ")
        self.assertEqual(e[0][0], POLYGON)
        self.assertEqual(len(e[-2][3]), 3)

    def test_text(self):
        w = Wmf().text(100, 100, "Plain")
        w.font(-32)
        w.call(0x0209, 255, 0).text(100, 100, "Red").call(0x012E, 0x18).text(100, 100, "Base")
        w.call(0x012E, 0).text_in(100, 200, "In a box", 2, (90, 190, 300, 240), [14] * 8)
        w.call(0x012E, 1).call(0x0214, 50, 60).text(0, 0, "Pen")
        e = self.read(w.done())
        self.assertEqual([(x[0], x[1], x[4]) for x in e if x[0] == TEXT],
                         [(TEXT, 7, "Plain"), (TEXT, 1, "Red"), (TEXT, 1, "Base"), (TEXT, 1, "In a box"), (TEXT, 1, "Pen")])
        self.assertEqual(e[3][:3], (BAR, 0, 1))
        self.assertGreater(e[2][3][0][1], e[1][3][0][1])            # on its line, not below it
        self.assertEqual(e[1][2], 2)
        self.near(e[5][3], [(CORNER[0] + 60 * 46.56, FAR[1] - 50 * 74.5 - 2 * 1310)])

    def test_files(self):
        """none, broken ones, a new 32-bit one, a bitmap in the middle"""
        self.assertEqual(self.read(b"this is a letter to Dana\r\n\x1a" + bytes(128), "\r"), [])
        self.assertEqual(self.read(struct.pack("<II", 1, 108) + bytes(200), "\r"), [])
        good = Wmf().line([(0, 0), (90, 90)])
        self.assertEqual(self.read(good.done(), "\r", ftd=False), [])
        self.assertEqual(len(self.read(good.data(end=False), "\r")), 1)
        e = self.read(good.call(0x0F43, *range(1000)).call(0x0626, 1, 2, 3).line([(0, 0), (90, 90)]).done(), "\r")
        self.assertEqual(len(e), 2)
        good.records.append(struct.pack("<IH", 70003, 0x0940) + bytes(140000))
        self.assertEqual(len(self.read(good.line([(0, 0), (90, 90)]).done(), "\r")), 3)

    def test_trial(self):
        e = self.read(wmffile.trial())
        self.assertGreater(len(e), 50)
        self.assertEqual({x[0] for x in e}, {BAR, POLYGON, DISC, CIRCLE, LINES, TEXT})



if __name__ == "__main__":
    unittest.main()
