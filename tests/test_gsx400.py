"""DDC400.PRL, the GSX driver for 640 x 400 points in two colours, on a host Z80 with a VDC: against pictures made here."""
import os
import random
import unittest

import gsxcalls
from gsxcalls import OPEN, Run
from test_gsx import ROOT, Z80RUN, line

PRL = os.environ.get("DDC400", os.path.join(ROOT, "build", "ddc400.prl"))
HIGH = 400
SOLID, WHITE = (23, [], [1]), (25, [], [7])


def bar(a, b):
    return 11, [a, b], [], {5: 1}


@unittest.skipUnless(os.path.exists(Z80RUN) and os.path.exists(PRL), "make build/z80run build/ddc400.prl first")
class Tall(unittest.TestCase):
    def run_(self, *calls, **kw):
        return Run(Z80RUN, PRL, [OPEN] + list(calls), **kw)

    def lit(self, r):
        return {(x, HIGH - 1 - i) for i, t in enumerate(r.tall()) for x, c in enumerate(t) if c != "0"}

    def at(self, rnd, by=1):
        return rnd.randrange(0, 640, by), rnd.randrange(0, HIGH, by)

    def test_open(self):
        points, ints = self.run_().answers[0]
        self.assertEqual(ints[:2], [639, 399])
        self.assertEqual((ints[13], ints[35], ints[39]), (2, 0, 2))

    def test_lines(self):
        """in all directions, joined, level and upright, over the middle, where a row's ninth bit changes"""
        rnd = random.Random(1)
        for k in range(12):
            p = [self.at(rnd) for _ in range(5)]
            if k < 4:
                p = [(100, 130 + k), (100, 270 - k), (90 + k, 270 - k), (90 + k, 0), (639, 0), (639, 399), (0, 399)]
            r = self.run_((6, p, []))
            want = set().union(*(line(a, b) for a, b in zip(p, p[1:])))
            self.assertEqual(self.lit(r), want, p)
            self.assertTrue(r.text_kept)

    def test_modes(self):
        """XOR twice: as before; erased: gone"""
        rnd = random.Random(2)
        for _ in range(4):
            box = [SOLID, WHITE, bar((50, 100), (300, 330))]
            over = (6, [self.at(rnd) for _ in range(4)], [])
            plain = self.lit(self.run_(*box))
            one, two = (self.lit(self.run_(*box, (32, [], [3]), *[over] * n)) for n in (1, 2))
            self.assertEqual(two, plain)
            self.assertNotEqual(one, plain)
            points = set().union(*(line(a, b) for a, b in zip(over[1], over[1][1:])))
            self.assertEqual(self.lit(self.run_(*box, (32, [], [4]), over)), plain - points)

    def test_bars(self):
        """solid ones in any order of corners; patterned ones as an area of the same shape"""
        rnd = random.Random(3)
        for a, b in (((10, 20), (90, 41)), ((13, 145), (14, 143)), ((0, 0), (639, 399)), ((631, 399), (3, 100)), (self.at(rnd), self.at(rnd))):
            xs, ys = sorted((a[0], b[0])), sorted((a[1], b[1]))
            self.assertEqual(self.lit(self.run_(SOLID, WHITE, bar(a, b))),
                             {(x, y) for x in range(xs[0], xs[1] + 1) for y in range(ys[0], ys[1] + 1)}, (a, b))
        for k in range(10):
            how = [(23, [], [2 + k % 2]), (24, [], [1 + k % 6]), WHITE]
            (x0, x1), (y0, y1) = (sorted(v) for v in zip(self.at(rnd), self.at(rnd)))
            a, b = self.run_(*how, bar((x0, y0), (x1, y1))), self.run_(*how, (9, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], []))
            self.assertEqual(a.tall(), b.tall(), (k, x0, y0, x1, y1))

    def test_area(self):
        rnd = random.Random(4)
        for _ in range(3):
            p = [self.at(rnd) for _ in range(7)]
            sides = list(zip(p, p[1:] + p[:1]))
            got = self.lit(self.run_(SOLID, WHITE, (9, p, [])))
            edge = {(x + i, y + j) for a, b in sides for x, y in line(a, b) for i in range(-4, 5) for j in (-1, 0, 1)}
            for x in range(0, 640, 7):
                for y in range(HIGH):
                    if (x, y) not in edge:
                        n = sum((a[1] > y) != (b[1] > y) and x < a[0] + (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1]) for a, b in sides)
                        self.assertEqual((x, y) in got, n % 2 == 1, (p, x, y))

    def test_circle(self):
        """as many points across as up"""
        r = self.lit(self.run_(SOLID, (11, [(300, 150), (0, 0), (90, 0), (0, 0)], [], {5: 4})))
        xs, ys = [x for x, _ in r], [y for _, y in r]
        self.assertEqual((min(xs), max(xs), min(ys), max(ys)), (210, 390, 60, 240))
        self.assertAlmostEqual(len(r) / (3.1416 * 90 * 90), 1, delta=0.05)

    def test_text(self):
        """sizes, turned; on whole cells and beside them; over the middle. From 14 rows on a letter is twice as high as its points
        are wide, as 80 in a line are then 16 rows high; on its side it is as large both ways"""
        import test_gsx
        glyphs = test_gsx.Gsx.glyphs
        for k, high in (1, 7), (1, 14), (2, 28), (3, 42), (1, 27):
            for turn in range(4):
                tall = high >= 14 and turn % 2 == 0
                if high >= 14 and not tall:
                    k *= 2
                x, y = 203 + k, 141 + k
                step = [(8 * k, 0), (0, 8 * k), (-8 * k, 0), (0, -8 * k)][turn]
                r = self.run_((12, [(0, high)], []), (13, [], [900 * turn]), (8, [(x, y)], [65, 77]))
                want = glyphs(self, "A", x, y, k, turn) | glyphs(self, "M", x + step[0], y + step[1], k, turn)
                if tall:                                        # each of its rows is two, the line stays
                    want = {(a, y + (b - y) * 2 + c) for a, b in want for c in ((0, 1) if turn == 0 else (0, -1))}
                self.assertEqual(self.lit(r), want, (k, high, turn))
                if high >= 14 and not tall:
                    k //= 2
        words = list(b"Quick text, 40 letters or more, in one go.")
        for mode in 1, 2, 3:
            for x, y in (24, 139), (24, 140), (27, 141), (31, 390), (0, 1):
                r = self.run_((32, [], [mode]), (8, [(x, y)], words))
                self.assertEqual(self.lit(r), set().union(*(glyphs(self, chr(c), x + 8 * i, y) for i, c in enumerate(words) if c != 32)), (mode, x, y))

    def test_clip(self):
        rnd = random.Random(5)
        for k in range(5):
            a, b = self.at(rnd), self.at(rnd)
            one = [(23, [], [1 + k % 3]), WHITE, (15, [], [1 + k % 5]), (32, [], [1 + k % 3])]
            for what in ([(6, [self.at(rnd) for _ in range(4)], [])], [(9, [self.at(rnd) for _ in range(5)], [])], [bar(self.at(rnd), self.at(rnd))],
                         [(7, [self.at(rnd) for _ in range(20)], [])], [(8, [(8 * rnd.randrange(20), 260 - k)], [65 + i for i in range(50)])],
                         [(10, [(50, 20), (450, 350)], [7, 0, 7, 0, 7, 7], {5: 3, 6: 3, 7: 2, 8: 1})]):
                xs, ys = sorted((a[0], b[0])), sorted((a[1], b[1]))
                self.assertEqual(self.lit(self.run_(*one, (129, [a, b], [1]), *what)),
                                 {(x, y) for x, y in self.lit(self.run_(*one, *what)) if xs[0] <= x <= xs[1] and ys[0] <= y <= ys[1]}, (k, a, b, what))

    def test_copies(self):
        rnd = random.Random(6)
        pic = [SOLID, WHITE] + [(6, [self.at(rnd) for _ in range(9)], []) for _ in range(3)] + [bar(self.at(rnd), self.at(rnd))]
        was = self.run_(*pic).tall()
        for _ in range(8):
            w, h = 8 * rnd.randrange(1, 40), 2 * rnd.randrange(1, 100)
            x, y, x2, y2 = (rnd.randrange(0, n, m) for n, m in ((641 - w, 8), (401 - h, 2), (641 - w, 8), (401 - h, 2)))
            corners = [(x + 3, 399 - y), (x + w - 2, 400 - y - h)]
            want = [list(r) for r in was]
            for j in range(h):
                want[y2 + j][x2:x2 + w] = was[y + j][x:x + w]
            self.assertEqual(self.run_(*pic, (109, corners + [(x2, 399 - y2)], [0, 0])).tall(), ["".join(q) for q in want], (x, y, w, h, x2, y2))
            r = self.run_(*pic, (109, corners, [1, 60]), (3, [], []), (109, corners, [2, 60])).tall()
            self.assertEqual([q[x:x + w] for q in r[y:y + h]], [q[x:x + w] for q in was[y:y + h]])

    def test_cursor(self):
        """the cross: keys move it by 8 points both ways, and it leaves nothing"""
        r = self.run_((6, [(0, 0), (639, 399)], []), (28, [(300, 200)], [1]), keys=b"\xff\x05\x05\x04\x20")
        self.assertEqual(r.answers[2], ([308, 216], [0x20]))
        self.assertEqual(self.lit(r), set(line((0, 0), (639, 399))))


if __name__ == "__main__":
    unittest.main()
