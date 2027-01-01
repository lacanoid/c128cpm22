"""GSXDRAW saves .GEM files by GEM.FTS (src/ftl/gemsave.hz, docs/GEM.md): nothing of a drawing is lost, and other programs can read them."""
import os
import random
import struct
import unittest

import gemfile
import test_ftl
import test_gsxdraw
from gemfile import LINE, Gem, mkdrw
from test_gsxdraw import B, BAR, CIRCLE, DISC, LINES, MARKERS, POLYGON, TEXT, elements

PICTURES = "HOUSE HARBOUR C128 STAR SYSTEM STYLES SPACE CITY BALLOONS BUSINESS HAT TRAIN WAVE DESERT TOUCAN CUBES PLAN".split()


def ftl(*names):
    out = []
    for n in names:
        with open(os.path.join(B, n.lower()), "rb") as f:
            out.append((n, f.read()))
    return out


def calls(data):
    """a .GEM file taken apart: its head, and opcode, sub-opcode, points, integers of each call"""
    w = struct.unpack("<%dH" % (len(data) // 2), data)
    assert w[0] == 0xFFFF and len(data) % 128 == 0
    at, out = w[1], []
    while w[at] != 0xFFFF:
        op, n, m, sub = w[at:at + 4]
        at += 4
        p = w[at:at + 2 * n]
        at += 2 * n
        out.append((op, sub, list(zip(p[::2], p[1::2])), list(w[at:at + m])))
        at += m
    assert set(data[2 * at + 2:]) <= {0x1A} and len(data) - 2 * at - 2 < 128
    return w[:w[1]], out


def drw(parts, plain=0):
    body = b""
    for kind, colour, style, points, text in parts:
        e = struct.pack("<4BH", kind, colour, style, len(points), 0) + b"".join(struct.pack("<2H", *p) for p in points)
        if kind == TEXT:
            e += text + b"\0"
        body += struct.pack("<H", len(e) + 2) + e
    body += b"\0\0"
    d = b"GSXDRAW1" + struct.pack("<HB", len(body), plain) + bytes(5) + body
    return d + b"\x1a" * (-len(d) % 128)


def content(data):
    """without what is behind its end"""
    return data[:11] + data[16:16 + struct.unpack_from("<H", data, 8)[0]]


@unittest.skipUnless(all(os.path.exists(os.path.join(B, n)) for n in test_gsxdraw.NEEDS + ["gem.fts", "gem.ftd"]), "make build/gem.fts first")
class GemSave(unittest.TestCase):
    def run_it(self, keys, files, arg, with_=("GEM.FTS",)):
        d = test_gsxdraw.GsxDraw("draw")
        out = d.draw(keys, files=files + ftl(*with_), args=[arg] if arg else [])
        self.vdc = d.picture.vdc
        return out

    def there_and_back(self, data):
        gem = self.run_it("FS\x15P.GEM\r", [("P.DRW", data)], "P")["P.GEM"]
        first = self.vdc
        back = self.run_it("FS\x15P.DRW\r", [("P.GEM", gem)], "P")
        self.assertEqual(content(back["P.DRW"]), content(data))
        self.assertEqual(self.vdc, first)
        return gem

    def test_everything(self):
        """elements of all kinds, colours and styles at any place come back as they were, to the last bit"""
        r = random.Random(3)

        def spot():
            return r.randrange(1000, 31000), r.randrange(1000, 29000)
        parts = [(BAR, 1 + i % 7, i, [spot(), spot()], b"") for i in range(14)]
        parts += [(LINES, i, 1 + i % 5, [spot() for _ in range(n)], b"") for i, n in enumerate((2, 3, 16, 17, 33, 75))]
        parts += [(POLYGON, i, 8 + i, [spot() for _ in range(n)], b"") for i, n in enumerate((3, 15, 16, 32, 48, 75))]
        parts += [(MARKERS, 7, i, [spot() for _ in range(4)], b"") for i in range(1, 6)]
        for kind in range(1, 6):
            for i in range(4):
                if kind != BAR:
                    x, y = r.randrange(8000, 24000), r.randrange(12000, 18000)
                    near = [(x + r.randrange(-5000, 5000), y + r.randrange(-7000, 7000)) for _ in range(1 if kind >= CIRCLE else 2)]
                    parts.append((kind, 1 + i, 1 + i, [(x, y)] + near, b""))
        parts += [(TEXT, i % 8, i, [spot()], t) for i, t in ((1, b"Hi "), (2, b"  two"), (3, b"\x80\xff~"), (8, b"X"), (1, b"seventy letters " * 4))]
        gem = self.there_and_back(drw(parts))
        head, c = calls(gem)
        self.assertEqual(head[:14], (0xFFFF, 24, 101, 2, 0, 0, 32767, 20480, 2560, 1600, 0, 20480, 32767, 0))
        self.assertEqual(c[0], (5, 99, [], [0x5847, *struct.unpack("<4H", b"GSXDRAW1"), 0]))
        self.assertLessEqual({x[0] for x in c}, {5, 6, 7, 8, 9, 11, 12, 15, 17, 18, 20, 22, 23, 24, 25, 32, 104})
        self.assertEqual(len([x for x in c if x[0] in (6, 7, 8, 9, 11)]), len(parts))

    def test_edges(self):
        """the surface's corners, and each y near the bottom"""
        parts = [(LINES, 7, 1, [(0, y) for y in range(a, a + 70)], b"") for a in (0, 70, 16350, 32698)]
        self.there_and_back(drw(parts + [(BAR, 7, 2, [(0, 0), (32767, 32767)], b"")]))

    def test_plain(self):
        self.there_and_back(drw([(BAR, 7, 3, [(5000, 5000), (20000, 20000)], b"")], 1))

    def test_empty(self):
        gem = self.run_it("FSA\r", [], "")["A.GEM"]
        self.assertEqual(len(gem), 128)
        self.assertEqual(elements(self.run_it("FS\x15B.DRW\r", [("A.GEM", gem)], "A")["B.DRW"]), [])

    def test_names(self):
        """a new picture is a .GEM, one that was a .DRW stays one; NAME is NAME.GEM, else NAME.DRW"""
        bar = "AB \x04\x04\x05\x05 "
        self.assertEqual(list(self.run_it(bar + "FSA\r", [], "")), ["A.GEM"])
        self.assertEqual(list(self.run_it(bar + "FS\r", [], "")), ["PICTURE.GEM"])         # the name offered
        self.assertIn("PICTURE2.GEM", self.run_it(bar + "FS\r", [("PICTURE.GEM", b"old")], ""))
        one = drw([(BAR, 1, 1, [(5000, 5000), (20000, 20000)], b"")])
        self.assertEqual(sorted(self.run_it("FS\x15B\r", [("P.DRW", one)], "P")), ["B.DRW", "P.DRW"])
        gem = self.run_it("FS\x15A.GEM\r", [("P.DRW", one)], "P")["A.GEM"]
        two = drw([(BAR, 2, 1, [(5000, 5000), (20000, 20000)], b"")])
        out = self.run_it("FS\x15B\r", [("P.DRW", two), ("P.GEM", gem)], "P")
        self.assertEqual(out["B.GEM"], gem)
        out = self.run_it(bar + "FS\x15P\r\r", [("P.GEM", gem)], "P")              # over the old one
        self.assertGreater(len(calls(out["P.GEM"])[1]), len(calls(gem)[1]))
        out = self.run_it("FS\x15B.WMF\r\r", [("P.GEM", gem)], "P")                # not that
        self.assertEqual(sorted(out), ["P.GEM"])

    def test_no_translator(self):
        """GEM.FTS is not there: nothing is lost, .DRW works"""
        one = drw([(BAR, 1, 1, [(5000, 5000), (20000, 20000)], b"")])
        gem = Gem().call(LINE, [(0, 0), (6400, 4000)]).done()
        out = self.run_it("FS\x15G.GEM\r\rFS\x15B.DRW\r", [("P.DRW", one), ("G.GEM", gem)], "P", ())
        self.assertEqual(out["G.GEM"], gem)
        self.assertEqual(content(out["B.DRW"]), content(one))

    def test_others(self):
        """what other programs see of our file: GEM.FTD alone reads it; and one that was changed, or is of another program, goes to it"""
        d = mkdrw.Drawing()
        mkdrw.house(d)
        data = d.data()
        gem = self.run_it("FS\x15A.GEM\r", [("P.DRW", data)], "P")["A.GEM"]
        want = elements(data)

        def alike(got):
            kinds = {CIRCLE: LINES}
            self.assertEqual([kinds.get(e[0], e[0]) for e in got], [kinds.get(e[0], e[0]) for e in want])
            self.assertEqual([e[1] for e in got], [e[1] for e in want])
            for e, w in zip(got, want):
                if e[0] in (BAR, DISC, TEXT):
                    x, y = w[3][0]
                    self.assertLess(abs(e[3][0][0] - (1484 + x * 29800 / 32768)), 400)
                    self.assertLess(abs(e[3][0][1] - (100 + y * 29800 / 32768)), 400)
        alike(elements(self.run_it("FS\x15B.DRW\r", [("A.GEM", gem)], "A", ("GEM.FTD",))["B.DRW"]))
        end = len(gem.rstrip(b"\x1a")) - 2
        more = gem[:end] + gemfile.words([113, 1, 0, 0, 5, 5]) + b"\xff\xff"        # a call that we never write
        more += b"\x1a" * (-len(more) % 128)
        alike(elements(self.run_it("FS\x15B.DRW\r", [("A.GEM", more)], "A", ("GEM.FTS", "GEM.FTD"))["B.DRW"]))
        other = Gem().call(LINE, [(0, 0), (6400, 4000)]).done()
        out = self.run_it("FS\x15B.DRW\r", [("A.GEM", other)], "A", ("GEM.FTS", "GEM.FTD"))["B.DRW"]
        self.assertEqual([e[0] for e in elements(out)], [LINES])


def add(name):
    def test(self):
        d = mkdrw.Drawing()
        getattr(mkdrw, name.lower())(d)
        data = d.data()
        gem = self.there_and_back(data)
        self.assertLess(len(gem), 2.2 * len(data) + 256)
    setattr(GemSave, "test_picture_" + name.lower(), test)


for _name in PICTURES:
    add(_name)

if __name__ == "__main__":
    unittest.main()
