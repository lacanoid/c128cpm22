"""GSXDRAW saves .WMF and .SVG for other programs by WMF.FTS and SVG.FTS (src/ftl/wmfsave.hz, svgsave.hz; docs/FTL.md)."""
import os
import random
import re
import struct
import unittest
import xml.etree.ElementTree as ET

import test_gemsave
import test_gsxdraw
import test_wmf
from test_gsxdraw import ARC, B, BAR, CIRCLE, DISC, LINES, MARKERS, PIE, POLYGON, TEXT, elements

SVG = "{http://www.w3.org/2000/svg}"


def picture(n):
    with open(os.path.join(B, n + ".DRW"), "rb") as f:
        d = f.read()
    return d + bytes(-len(d) % 128)


def everything(seed):
    r = random.Random(seed)
    parts = []
    for i in range(40):
        kind = 1 + i % 9
        n = {ARC: 3, PIE: 3, LINES: r.randrange(2, 9), MARKERS: r.randrange(1, 6), POLYGON: r.randrange(3, 9), TEXT: 1}.get(kind, 2)
        style = r.randrange(14) if kind in (PIE, BAR, DISC, POLYGON) else r.randrange(1, 9 if kind == TEXT else 6)
        points = [(r.randrange(32768), r.randrange(30000)) for _ in range(n)]
        parts.append((kind, r.randrange(8), style, points, b"A <b> & \"c\" \xe9 d"[:r.randrange(1, 17)] if kind == TEXT else b""))
    return test_gemsave.drw(parts)


def records(data):
    """a .WMF taken apart, its sums checked: function, parameters"""
    w = struct.unpack("<%dH" % (len(data) // 2), data)
    assert w[:2] == (0xCDD7, 0x9AC6) and len(data) % 128 == 0
    total = 0
    for v in w[:10]:
        total ^= v
    assert total == w[10]
    assert w[11:14] == (1, 9, 0x300)
    at, out, longest, live = 20, [], 0, set()
    while True:
        n, high, function = w[at:at + 3]
        assert high == 0 and n >= 3
        longest = max(longest, n)
        p = w[at + 3:at + n]
        at += n
        if function in (0x02FA, 0x02FB, 0x02FC):
            live.add(min(set(range(9)) - live))
        elif function == 0x012D:
            assert p[0] in live
        elif function == 0x01F0:
            live.remove(p[0])
        assert len(live) <= w[16]
        if function == 0:
            break
        out.append((function, p))
    assert at - 11 == w[14] | w[15] << 16 and longest == w[17] and w[18] == 0, (at - 11, w[14:19], longest)
    assert set(data[2 * at:]) <= {0x1A} and len(data) - 2 * at < 128
    return out


@unittest.skipUnless(all(os.path.exists(os.path.join(B, n)) for n in test_gsxdraw.NEEDS + ["wmf.fts", "svg.fts", "wmf.ftd"]), "make build/wmf.fts build/svg.fts first")
class SaveOthers(unittest.TestCase):
    def both(self, data, keys="FS\x15P.WMF\rFS\x15P.SVG\r"):
        self.helper = test_gemsave.GemSave("test_everything")
        out = self.helper.run_it(keys, [("P.DRW", data)], "P", ("WMF.FTS", "SVG.FTS", "GEM.FTS"))
        self.assertEqual(out["P.DRW"], data)
        return out

    def reopened(self, wmf):
        w = test_wmf.Windows("test_place")
        return w.read(wmf)

    def check(self, data):
        out = self.both(data)
        e = elements(data)
        w = records(out["P.WMF"])
        n = {f: sum(1 for g, _ in w if g == f) for f in (0x0325, 0x0324, 0x041B, 0x0418, 0x0817, 0x081A, 0x0A32)}
        count = lambda *kinds: sum(1 for x in e if x[0] in kinds)
        self.assertEqual([n[f] for f in (0x0324, 0x041B, 0x0418, 0x0817, 0x081A, 0x0A32)],
                         [count(POLYGON), count(BAR), count(CIRCLE, DISC), count(ARC), count(PIE), count(TEXT)])
        root = ET.fromstring(out["P.SVG"])
        items = [x for x in root.iter() if x.tag != SVG + "g" and x.tag != SVG + "svg"]
        inside = {y for p in root.iter(SVG + "pattern") for y in p.iter()}
        items = [x for x in items if x not in inside][1:]               # (without the background)
        self.assertEqual(len(items), len(e))
        for x, want in zip(items, e):
            self.svg_like(x, want)
        ids = {p.get("id") for p in root.iter(SVG + "pattern")}
        self.assertEqual(ids, set(re.findall(r"url\(#(\w+)\)", out["P.SVG"].decode("latin1"))))
        return out, e

    def svg_like(self, x, e):
        kind, colour, style, points, text = e
        near = lambda a, b: self.assertLessEqual(abs(float(a) - b), 2, (x.attrib, e))
        at = [(p[0] / 4, 5120 - p[1] * 5 / 32) for p in points]
        tags = {LINES: "polyline", POLYGON: "polygon", BAR: "rect", CIRCLE: "circle", DISC: "circle", TEXT: "text"}
        self.assertEqual(x.tag, SVG + tags.get(kind, "path"))
        edge = kind in (ARC, CIRCLE, LINES, MARKERS) or style == 0 and kind != TEXT
        self.assertEqual((x.get("stroke") is not None, x.get("fill") is not None), (edge, not edge))
        full = "#" + "".join("ff" if colour in c else "00" for c in ((1, 5, 6, 7), (2, 4, 5, 7), (3, 4, 6, 7)))
        if edge or style == 1 or kind == TEXT:
            self.assertEqual(x.get("stroke") or x.get("fill"), full)
        if kind in (LINES, POLYGON):
            for p, q in zip(x.get("points").split(), at, strict=True):
                near(p.split(",")[0], q[0])
                near(p.split(",")[1], q[1])
        elif kind == BAR:
            near(x.get("x"), min(p[0] for p in at))
            near(x.get("y"), min(p[1] for p in at))
            near(x.get("width"), abs(at[0][0] - at[1][0]))
            near(x.get("height"), abs(at[0][1] - at[1][1]))
        elif kind in (CIRCLE, DISC):
            near(x.get("cx"), at[0][0])
            near(x.get("cy"), at[0][1])
            r = ((at[0][0] - at[1][0]) ** 2 + (at[0][1] - at[1][1]) ** 2) ** .5
            self.assertLess(abs(float(x.get("r")) - r), r / 50 + 3)
        elif kind in (ARC, PIE):
            v = [float(n) for n in re.findall(r"-?\d+", x.get("d"))]
            if kind == PIE:
                near(v.pop(0), at[0][0])
                near(v.pop(0), at[0][1])
            r = v[2]
            self.assertLess(abs(((v[0] - at[0][0]) ** 2 + (v[1] - at[0][1]) ** 2) ** .5 - r), r / 60 + 3)
            self.assertLess(abs(v[0] - at[1][0]) + abs(v[1] - at[1][1]), r / 12 + 6)
            far = ((at[0][0] - at[2][0]) ** 2 + (at[0][1] - at[2][1]) ** 2) ** .5
            for got, i in ((v[-2], 0), (v[-1], 1)):                     # in the direction of the third point
                self.assertLess(abs(got - at[0][i] - (at[2][i] - at[0][i]) * r / far), r / 20 + 6)
        elif kind == TEXT:
            near(x.get("x"), at[0][0])
            self.assertEqual(int(x.get("textLength")), 102 * style * len(x.text))

    def test_everything(self):
        for seed in 1, 2:
            self.check(everything(seed))

    def test_text(self):
        out = self.both(test_gemsave.drw([(TEXT, 7, 1, [(1000, 1000)], b"  <a> & \xe9")]))
        self.assertEqual(ET.fromstring(out["P.SVG"]).find(SVG + "text").text, "  <a> & \xe9")
        f, p = [r for r in records(out["P.WMF"]) if r[0] == 0x0A32][0]
        self.assertEqual(struct.pack("<5H", *p[4:9])[:9], b"  <a> & \xe9")
        self.assertEqual(p[9:], (102,) * 9)

    def test_reopened(self):
        """our own reader makes nearly the same of the .WMF: kinds, colours, fillings"""
        out, e = self.check(picture("STYLES"))
        back = self.reopened(out["P.WMF"])
        fillings = lambda x: [(k, c, s) for k, c, s, *_ in x if k in (BAR, DISC, POLYGON)]
        self.assertEqual(fillings(back), fillings(e))
        words = lambda x: [(c, t) for k, c, s, p, t in x if k == TEXT]
        self.assertEqual(words(back), words(e))
        sizes = lambda x: [s for k, c, s, p, t in x if k == TEXT]
        for got, was in zip(sizes(back), sizes(e)):                     # (the picture is a tenth smaller, and text never wider)
            self.assertIn(got, (was, was - 1))
        styles = {2: 2, 5: 2}
        dashed = lambda x: [(c, styles.get(s, s)) for k, c, s, *_ in x if k == LINES and s != 1]
        self.assertEqual(dashed(back), dashed(e))
        (x0, y0), (x1, y1) = back[1][3]                                 # the first box, its place
        (a0, b0), (a1, b1) = e[1][3]
        self.assertAlmostEqual((x1 - x0) / (y1 - y0), (a1 - a0) / (b1 - b0), delta=.05)

    def test_house(self):
        self.check(picture("HOUSE"))

    def test_still_changed(self):
        """for others only: the picture keeps its name and is still not saved"""
        p = test_gemsave.drw([(BAR, 1, 1, [(1000, 1000), (9000, 9000)], b"")])
        h = test_gemsave.GemSave("test_everything")
        out = h.run_it("\x01CR" + "FS\x15Q.SVG\r" + "FS\r" + "R", [("P.DRW", p)], "P", ("SVG.FTS",))
        self.assertIn("Q.SVG", out)
        self.assertEqual([n for n in out if n.endswith(".DRW")].count("Q.DRW"), 1, sorted(out))

    def test_no_translator(self):
        p = test_gemsave.drw([(BAR, 1, 1, [(1000, 1000), (9000, 9000)], b"")])
        h = test_gemsave.GemSave("test_everything")
        self.assertEqual(sorted(h.run_it("FS\x15Q.SVG\r\r", [("P.DRW", p)], "P", ("GEM.FTS",))), ["P.DRW"])

    def test_not_read(self):
        """a .WMF is opened by WMF.FTD, though WMF.FTS is asked first"""
        w = test_wmf.Wmf()
        w.line([(0, 0), (640, 400)])
        with open(os.path.join(B, "wmf.ftd"), "rb") as f:
            ftd = f.read()
        h = test_gemsave.GemSave("test_everything")
        d = h.run_it("FS\x15A.DRW\r", [("P.WMF", w.done()), ("WMF.FTD", ftd)], "P.WMF", ("WMF.FTS",))
        self.assertEqual([x[0] for x in elements(d["A.DRW"])], [LINES])


if __name__ == "__main__":
    unittest.main()
