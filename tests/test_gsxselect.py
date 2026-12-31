"""GSXDRAW with several elements selected, and groups (src/test/cpm/gsxdraw.hz): what the program does is compared with a small
model of it here, for sequences of commands by chance too. GSXSELECT=n: so many of them."""
import os
import random
import struct
import unittest

import test_gsxdraw as g
from test_gsxdraw import BAR, CIRCLE, LINES, TEXT, move

SEEDS = int(os.environ.get("GSXSELECT", "12"))
ALL, GROUP, UNGROUP, TAB, DEL = "\x01", "\x07", "\x15", "\t", "\x7f"


def bar(n, colour=7, group=0):
    x = 1024 + 2048 * (n % 14)
    y = 1638 + 3276 * (n // 14)
    return [BAR, colour, 1, [(x, y), (x + 1024, y + 1638)], "", group]


def drw(elements):
    body = b""
    for kind, colour, style, points, text, group in elements:
        b = struct.pack("<6B", kind, colour, style, len(points), group, 0) + b"".join(struct.pack("<2H", *p) for p in points)
        if kind == TEXT:
            b += text.encode() + b"\0"
        body += struct.pack("<H", len(b) + 2) + b
    body += b"\0\0"
    return b"GSXDRAW1" + struct.pack("<H6x", len(body)) + body


def elements(data):
    out, at = [], 16
    for e in g.elements(data):
        out.append(list(e) + [data[at + 6]])
        at += struct.unpack_from("<H", data, at)[0]
    return out


def groups(e):
    """which belong together, whatever their numbers"""
    names = {}
    return [names.setdefault(x[5], len(names) + 1) if x[5] else 0 for x in e]


class Model:
    def __init__(self, e):
        self.e, self.gone, self.chosen, self.current, self.fresh = [list(x) for x in e], [], [], None, 1000
        self.select(self.e[0])

    def unit(self, a):
        return [x for x in self.e if x is a or a[5] and x[5] == a[5]]

    def isin(self, a):
        return any(x is a for x in self.chosen)

    def picked(self):
        return [x for x in self.e if self.isin(x)]

    def select(self, a):
        self.chosen, self.current = self.unit(a), a

    def anew(self, copies):
        names = {}
        for c in copies:
            if c[5]:
                if c[5] not in names:
                    self.fresh += 1
                    names[c[5]] = self.fresh
                c[5] = names[c[5]]
        self.e += copies
        self.chosen, self.current = copies, copies[-1]

    def do(self, op):
        if op == TAB:
            i = next((i for i, x in enumerate(self.e) if x is self.current), None)
            rest = [] if i is None else [x for x in self.e[i + 1:] if self.unit(x)[0] is x and not any(x is y for y in self.unit(self.current))]
            if self.e:
                self.select((rest or self.e)[0])
        elif op == ALL:
            if self.e:
                self.chosen, self.current = list(self.e), self.e[-1]
        elif not self.chosen and op != "U":
            return
        elif op == GROUP:
            if len(self.chosen) > 1:
                self.fresh += 1
                for x in self.chosen:
                    x[5] = self.fresh
        elif op == UNGROUP:
            for x in self.chosen:
                x[5] = 0
        elif op == DEL:
            self.gone = self.picked()
            self.e = [x for x in self.e if not self.isin(x)]
            self.chosen, self.current = [], None
        elif op == "U":
            if self.gone:
                self.anew(self.gone)
                self.gone = []
        elif op == "EF":
            self.e = [x for x in self.e if not self.isin(x)] + self.picked()
        elif op == "EB":
            self.e = self.picked() + [x for x in self.e if not self.isin(x)]
        elif op[0] == "C":
            for x in self.chosen:
                x[1] = 1 + "RGBCYMW".index(op[1])
        elif op == "copy":
            self.anew([[*x[:3], [(a, b + 1638) for a, b in x[3]], *x[4:]] for x in self.picked()])
        elif op == "move":
            for x in self.chosen:
                x[3] = [(a, b + 1638) for a, b in x[3]]


KEYS = {"copy": "EC " + move(0, 1) + " \r" + move(0, -1), "move": "M " + move(0, 1) + " \r" + move(0, -1)}


class Select(g.GsxDraw):
    def ends(self, scene, keys, **kw):
        return elements(self.draw(keys + "FS\x15OUT.DRW\r", files=[("IN.DRW", drw(scene))], args=["IN"], **kw)["OUT.DRW"])

    def same(self, got, want, what):
        self.assertEqual([x[:5] for x in got], [x[:5] for x in want], what)
        self.assertEqual(groups(got), groups(want), what)

    def follow(self, scene, ops):
        m, keys = Model(scene), ""
        for op in ops:
            if m.chosen or op not in ("EF", "EB", "copy", "move"):      # (else they are off in the menu)
                m.do(op)
                keys += KEYS.get(op, op)
        got = self.ends(scene, keys)
        self.same(got, m.e, repr(ops))

    def test_one_by_one(self):
        scene = [bar(i) for i in range(5)]
        for ops in ([ALL, "CR"], [ALL, DEL], [ALL, DEL, "U", "CG"], [ALL, GROUP, TAB, "CB"], [ALL, "copy", "CR"], [ALL, "move"],
                    [ALL, GROUP, "copy", "CR", TAB, "CG"], [ALL, GROUP, UNGROUP, TAB, "CR"], [TAB, TAB, "EF", "CR"], [TAB, TAB, "EB", "CR"]):
            with self.subTest(repr(ops)):
                self.follow(scene, ops)

    def test_groups_there(self):
        """groups that came with the file: two of them mixed with one that is alone"""
        scene = [bar(0, 7, 3), bar(1, 7, 9), bar(2), bar(3, 7, 3), bar(4, 7, 9)]
        for ops in (["CR"], [TAB, "CR"], [TAB, TAB, "CR"], [TAB, TAB, TAB, "CR"], ["EF", "CG"], [TAB, "EB", "CG"], [DEL, "U", TAB, "CB"],
                    [ALL, "copy", TAB, "CY"], [ALL, DEL, "U", TAB, "CY"]):
            with self.subTest(repr(ops)):
                self.follow(scene, ops)

    def test_by_chance(self):
        ops = [TAB] * 4 + [ALL, GROUP, GROUP, UNGROUP, DEL, "U", "U", "EF", "EB", "CR", "CG", "CB", "copy", "move"]
        for seed in range(SEEDS):
            r = random.Random(seed)
            scene = [bar(i, r.randint(1, 7), r.choice((0, 0, 1, 2))) for i in range(r.randint(1, 9))]
            with self.subTest(seed=seed):
                self.follow(scene, [r.choice(ops) for _ in range(14)] + ["CM"])

    def test_box(self):
        """X, two corners; * at the cursor. The cursor starts in the middle, its keys go 8 points across and 4 up"""
        scene = [[BAR, 7, 1, [(16384 + 2048 * i, 16380), (17408 + 2048 * i, 18018)], "", i // 3] for i in range(5)]     # 0-2 no group, 3 and 4 one
        def red(keys, **kw):
            return [x[1] == 1 for x in self.ends(scene, keys, **kw)]
        L, D = "\x13" * 2, "\x18" * 2
        self.assertEqual(red("X" + L + D + " " + move(4, 3) + " CR"), [True, True, False, False, False])
        self.assertEqual(red("X" + L + D + " " + move(8, 3) + " CR"), [True, True, True, False, False], "only half of the group")
        self.assertEqual(red("X" + L + D + " " + move(11, 3) + " CR"), [True] * 5)
        self.assertEqual(red("X" + L + D + " " + "\r" + "CR"), [True] + [False] * 4, "DONE: all stays")
        self.assertEqual(red("\x05\x04 \t\x05" + "*" + "CR"), [True, True, False, False, False])
        for shift in (0x0F, 0x34):
            self.assertEqual(red("\x05\x04 " + move(2, 0) + " " + move(2, 0) + " CR", held=shift), [False, True, True, False, False], "with SHIFT: the first no longer")
        self.assertEqual(red("\x05\x04" + ALL + "*" + "CR"), [False, True, True, True, True])
        self.assertEqual(red("\x05\x04" + "*" + "CR"), [False] * 5, "none is selected: only what comes next is red")

    def test_scale(self):
        scene = [bar(0), [LINES, 7, 1, [(3072, 4914), (4096, 6552)], "", 0], [TEXT, 7, 1, [(2048, 3276)], "Hi", 0]]
        e = self.ends(scene, ALL + "ES " + move(6, 6) + " ")
        a, b, c = e[0][3], e[1][3], e[2][3]
        self.assertEqual((a[0], b[1]), ((16384, 16380), (22528, 26208)))
        self.assertTrue(a[1][0] < c[0][0] < b[0][0] + 1 or a[1][0] <= c[0][0], (a, b, c))

    def test_style(self):
        """only for those that have such a style"""
        scene = [bar(0), [LINES, 7, 1, [(3072, 4914), (4096, 6552)], "", 0], bar(5)]
        self.assertEqual([x[2] for x in self.ends(scene, ALL + "S3")], [4, 1, 4])

    def test_frames(self):
        """selected and not again: the picture is as it was, whatever the frames crossed"""
        scene = [bar(i, 1 + i % 7, i % 3) for i in range(9)] + [[CIRCLE, 6, 1, [(16384, 13104), (20480, 13104)], "", 0]]
        self.ends(scene, "R")
        was = bytes(self.picture.vdc)
        self.ends(scene, ALL + "\t\t" + ALL + "\x05\x05\x05" + "XB\r" + "R")
        self.ends(scene, ALL + TAB + ALL + TAB * 6)
        self.assertEqual(bytes(self.picture.vdc[:0x4000]), was[:0x4000])

    def test_handles(self):
        """several: marks at the corners of each, 8 x 3 points; one or a group: a frame"""
        scene = [bar(2, 1), bar(6, 1), bar(6, 1)]
        self.ends(scene, "")
        one = self.picture.at
        a = [[one(x, y) for x in range(640)] for y in range(17, 200)]
        self.ends(scene, ALL)
        many = self.picture.at
        changed = {(x // 8, y) for y in range(17, 200) for x in range(640) if many(x, y) != a[y - 17][x]}
        self.assertTrue(12 <= len(changed) < 90, len(changed))

    def test_full(self):
        """no room: nothing is half copied, and what was deleted always comes back"""
        text = "x" * 70
        many = [[TEXT, 7, 1, [(1024, 1638)], text, 1] for _ in range(130)]
        e = self.ends(many, "EC " + move(0, 1) + " \r")
        self.assertIn(len(e), (130, 260))
        self.assertEqual(len(self.ends(many, ALL + DEL + "U")), 130)

    def test_gem(self):
        """groups in a .GEM"""
        scene = [bar(0, 7, 3), bar(1), bar(2, 7, 9), bar(3, 7, 9), bar(4, 7, 3), [TEXT, 7, 1, [(2048, 3276)], "Hi", 3]]
        with open(os.path.join(g.B, "gem.fts"), "rb") as f:
            fts = ("GEM.FTS", f.read())
        a = self.draw("FSOUT\x15OUT.GEM\r", files=[("IN.DRW", drw(scene)), fts], args=["IN"])["OUT.GEM"]
        b = self.draw("FS\x15B.DRW\r", files=[("OUT.GEM", a), fts], args=["OUT"])["B.DRW"]
        self.assertEqual(elements(b), scene)


for name in dir(g.GsxDraw):             # (those are run where they are)
    if name.startswith("test_") and name not in Select.__dict__:
        setattr(Select, name, None)

if __name__ == "__main__":
    unittest.main()
