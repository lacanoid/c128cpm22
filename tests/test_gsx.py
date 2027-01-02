"""DDC128.PRL, the GSX driver, on a host Z80 with a VDC (tests/gsxcalls.py)."""
import os
import random
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gsxcalls  # noqa: E402
from gsxcalls import OPEN, Run  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
Z80RUN, PRL = os.path.join(ROOT, "build", "z80run"), os.path.join(ROOT, "build", "ddc128.prl")
RED, GREEN, WHITE = 9, 5, 15


def line(a, b):
    """the points of a line, as the driver takes them, y from the bottom"""
    (x, y), (x1, y1) = a, b
    dx, dy = abs(x1 - x), abs(y1 - y)
    many = max(dx, dy)
    ex = ey = many >> 1
    out = [(x, y)]
    for _ in range(many):
        ex, ey = ex + dx, ey + dy
        if ex >= many:
            ex, x = ex - many, x + (1 if x1 > x else -1)
        if ey >= many:
            ey, y = ey - many, y + (1 if y1 > y else -1)
        out.append((x, y))
    return out


@unittest.skipUnless(os.path.exists(Z80RUN) and os.path.exists(PRL), "make build/z80run build/ddc128.prl first")
class Gsx(unittest.TestCase):
    def run_(self, *calls, **kw):
        return Run(Z80RUN, PRL, [OPEN] + list(calls), **kw)

    def lit(self, r, colour=None):
        return {(x, 199 - i) for i, t in enumerate(r.rows()) for x, c in enumerate(t)
                if (c != "0" if colour is None else int(c, 16) == colour)}

    def test_open_and_close(self):
        r = self.run_((2, [], []))
        points, ints = r.answers[0]
        self.assertEqual((len(ints), len(points)), (45, 12))
        self.assertEqual(ints[:2], [639, 199])
        self.assertTrue(r.text_kept, "the text's memory was written to")

    def test_lines(self):
        """each point, in all directions"""
        rnd = random.Random(7)
        for _ in range(6):
            p = [(rnd.randrange(640), rnd.randrange(200)) for _ in range(4)]
            want = {q for a, b in zip(p, p[1:]) for q in line(a, b)}
            self.assertEqual(self.lit(self.run_((6, p, []))), want, p)

    def test_level_and_upright(self):
        for a, b in (((3, 9), (3, 9)), ((3, 9), (4, 9)), ((600, 0), (7, 0)), ((8, 199), (639, 199)),
                     ((77, 0), (77, 199)), ((0, 5), (15, 5))):
            self.assertEqual(self.lit(self.run_((6, [a, b], []))), set(line(a, b)), (a, b))

    def test_upright_and_on(self):
        """an upright line in a figure, down and up: the next one goes on from its end (2026-12-31)"""
        for p in (((77, 150), (77, 100), (120, 90)), ((77, 100), (77, 150), (20, 160), (20, 159), (9, 3)),
                  ((8, 9), (8, 10), (8, 5), (15, 5), (15, 60), (17, 20))):
            want = {q for a, b in zip(p, p[1:]) for q in line(a, b)}
            self.assertEqual(self.lit(self.run_((6, p, []))), want, p)

    def test_styles(self):
        for n, bits in enumerate((0xFFFF, 0xFE00, 0xE0E0, 0xFE38, 0xFFF0), 1):
            r = self.run_((15, [], [n]), (6, [(5, 50), (105, 90), (105, 20)], []))
            p = line((5, 50), (105, 90)) + line((105, 90), (105, 20))[1:]
            self.assertEqual(self.lit(r), {q for i, q in enumerate(p) if bits << i % 16 & 0x8000}, n)

    def test_level_styles(self):
        """dashed and level, from any point, both ways, after another line; XOR and replace"""
        for a, b, c in (((5, 50), (105, 50), (200, 50)), ((8, 51), (15, 51), (17, 51)), ((3, 9), (4, 9), (4, 9)), ((630, 7), (50, 7), (639, 7))):
            for n, bits in ((2, 0xFE00), (4, 0xFE38)):
                p = line(a, b) + line(b, c)[1:]
                on = [q for i, q in enumerate(p) if bits << i % 16 & 0x8000]
                got = self.lit(self.run_((15, [], [n]), (32, [], [2]), (6, [a, b, c], [])))
                self.assertEqual(got, set(on), (a, b, c, n))
        r = self.run_((32, [], [3]), (6, [(5, 50), (305, 50), (100, 50)], []))
        self.assertEqual(self.lit(r), set(line((5, 50), (99, 50))) | {(305, 50)})

    def test_upright_colours(self):
        """over a box in another colour, over its own, and erased (the box fills whole cells: a third colour in one would win)"""
        box = [(23, [], [1]), (25, [], [2]), (11, [(50, 50), (199, 101)], [], {5: 1})]
        for a, b in (((77, 20), (77, 151)), ((77, 151), (77, 20)), ((64, 51), (64, 52))):
            r = self.run_(*box, (17, [], [1]), (6, [a, b], []))
            self.assertEqual(self.lit(r, RED), set(line(a, b)))
            self.assertEqual(len(self.lit(r, GREEN) | {q for q in line(a, b) if 50 <= q[1] <= 101}), 150 * 52)
        plain = self.run_(*box)
        self.assertEqual(plain.rows(), self.run_(*box, (17, [], [2]), (6, [(77, 60), (77, 90)], [])).rows())
        r = self.run_(*box, (32, [], [4]), (6, [(77, 60), (77, 90)], []))
        self.assertEqual(self.lit(plain) - self.lit(r), set(line((77, 60), (77, 90))))

    def test_xor_twice(self):
        """what is drawn twice in XOR is gone, and what was there is back"""
        box = [(23, [], [1]), (25, [], [2]), (11, [(50, 50), (200, 100)], [], {5: 1})]
        over = [(32, [], [3]), (17, [], [1]), (6, [(10, 10), (300, 150), (120, 60), (10, 60)], [])]
        plain = self.run_(*box).rows()
        self.assertEqual(plain, self.run_(*box, *over, over[2]).rows())
        self.assertNotEqual(plain, self.run_(*box, *over).rows())

    def test_bar(self):
        """all of it, in any order of its corners; one inside another"""
        for a, b in (((10, 20), (90, 41)), ((90, 41), (10, 20)), ((13, 40), (14, 3)), ((0, 0), (639, 199))):
            r = self.run_((23, [], [1]), (25, [], [1]), (11, [a, b], [], {5: 1}))
            xs, ys = sorted((a[0], b[0])), sorted((a[1], b[1]))
            self.assertEqual(self.lit(r, RED), {(x, y) for x in range(xs[0], xs[1] + 1) for y in range(ys[0], ys[1] + 1)})
        r = self.run_((23, [], [1]), (25, [], [1]), (11, [(16, 20), (103, 61)], [], {5: 1}),
                      (25, [], [2]), (11, [(41, 30), (78, 51)], [], {5: 1}))
        self.assertEqual(len(self.lit(r, GREEN)), 38 * 22)
        self.assertEqual(len(self.lit(r, RED)), 88 * 42 - 38 * 22)

    def test_level_over_a_box(self):
        """a level line leaves the rows next to it alone, in any colour; the outline of a level hatch has no gaps"""
        box = [(23, [], [1]), (25, [], [2]), (11, [(50, 50), (199, 101)], [], {5: 1})]
        plain = self.run_(*box)
        for y in (60, 61):
            r = self.run_(*box, (17, [], [2]), (6, [(20, y), (250, y)], []))
            self.assertEqual(self.lit(r), self.lit(plain) | set(line((20, y), (250, y))), y)
            r = self.run_(*box, (17, [], [1]), (6, [(20, y), (250, y)], []))
            self.assertEqual(self.lit(r), self.lit(plain) | set(line((20, y), (250, y))), y)
        r = self.run_((23, [], [3]), (24, [], [2]), (25, [], [2]), (11, [(122, 18), (141, 19)], [], {5: 1}))
        self.assertEqual(self.lit(r), {(x, y) for x in range(122, 142) for y in (18, 19)})

    def test_black_area_over_a_box(self):
        """an area in the background's colour takes away its own points only: not those of the row with the same cells"""
        rnd = random.Random(6)
        for k in range(8):
            box = [(23, [], [1]), (25, [], [rnd.choice((2, 7))]), (11, [(rnd.randrange(0, 120, 2), rnd.randrange(30)), (rnd.randrange(300, 640), rnd.randrange(120, 200))], [], {5: 1})]
            p = [(rnd.randrange(640), rnd.randrange(200)) for _ in range(rnd.choice((3, 4, 6)))]
            own = self.run_((23, [], [1]), (25, [], [1]), (9, p, []))
            plain = self.run_(*box)
            self.assertEqual(self.lit(self.run_(*box, (25, [], [0]), (9, p, []))), self.lit(plain) - self.lit(own), (k, box, p))

    def test_patterned_bar(self):
        """halftones and hatches in boxes: the 8502's against the same area by the Z80's runs"""
        rnd = random.Random(5)
        for k in range(14):
            how = [(23, [], [2 + k % 2]), (24, [], [1 + k % 6]), (25, [], [1 + k % 3])]
            x0, y0 = rnd.randrange(600), rnd.randrange(190)
            x1, y1 = min(639, x0 + rnd.choice((0, 3, 9, 77, 300))), min(199, y0 + rnd.choice((0, 1, 8, 90)))
            bar = self.run_(*how, (11, [(x0, y0), (x1, y1)], [], {5: 1}))
            area = self.run_(*how, (9, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], []))
            self.assertEqual(bar.rows(), area.rows(), (k, x0, y0, x1, y1))

    def test_area(self):
        """even-odd, against a rule of our own; the points next to the outline are left out"""
        rnd = random.Random(3)
        for _ in range(4):
            p = [(rnd.randrange(640), rnd.randrange(200)) for _ in range(7)]
            sides = list(zip(p, p[1:] + p[:1]))
            got = self.lit(self.run_((23, [], [1]), (25, [], [2]), (9, p, [])))
            edge = {(x + i, y + j) for a, b in sides for x, y in line(a, b) for i in range(-4, 5) for j in (-1, 0, 1)}
            for x in range(0, 640, 3):
                for y in range(200):
                    if (x, y) in edge:
                        continue
                    n = sum((a[1] > y) != (b[1] > y) and x < a[0] + (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1])
                            for a, b in sides)
                    self.assertEqual((x, y) in got, n % 2 == 1, (p, x, y))

    def test_circle(self):
        """round: twice as many points across as up"""
        r = self.lit(self.run_((23, [], [1]), (11, [(300, 100), (0, 0), (80, 0), (0, 0)], [], {5: 4})))
        xs, ys = [x for x, _ in r], [y for _, y in r]
        self.assertEqual((min(xs), max(xs), min(ys), max(ys)), (220, 380, 60, 140))
        self.assertAlmostEqual(len(r) / (3.1416 * 80 * 40), 1, delta=0.05)

    def glyphs(self, char, x, y, k=1, turn=0):
        out = set()
        g = [[gsxcalls.glyph(ord(char))[r] >> 7 - c & 1 for c in range(8)] for r in range(8)]
        for r in range(8 * k):
            for c in range(8 * k):
                if g[r // k][c // k]:
                    up, along = 7 * k - 1 - r, c
                    out.add([(x + along, y + up), (x - up, y + along), (x - along, y - up), (x + up, y - along)][turn])
        return out

    def test_text(self):
        """at any point, in sizes and turned"""
        for k in (1, 2, 3):
            for turn in range(4):
                x, y = 203 + k, 101
                step = [(8 * k, 0), (0, 8 * k), (-8 * k, 0), (0, -8 * k)][turn]
                r = self.run_((12, [(0, 7 * k)], []), (13, [], [900 * turn]), (8, [(x, y)], [65, 77]))
                want = self.glyphs("A", x, y, k, turn) | self.glyphs("M", x + step[0], y + step[1], k, turn)
                self.assertEqual(self.lit(r), want, (k, turn))
                self.assertEqual(r.answers[1][0], [7 * k, 7 * k, 8 * k, 8 * k])

    def test_text_on_cells(self):
        """the 8502's letters: many, odd and even rows, over a box, blanks; the same as one at a time (in a size of 1, a point aside)"""
        words = [ord(c) for c in "Quick text, 40 letters or more, in one go."]
        for y in (60, 61):
            r = self.run_((8, [(24, y)], words))
            want = set()
            for i, c in enumerate(words):
                if c != 32:
                    want |= self.glyphs(chr(c), 24 + 8 * i, y)
            self.assertEqual(self.lit(r), want, y)
        box = [(23, [], [1]), (25, [], [2]), (11, [(16, 50), (399, 80)], [], {5: 1})]
        for y in (60, 61):
            r = self.run_(*box, (22, [], [1]), (8, [(24, y)], words))
            red = self.lit(r, RED)
            self.assertEqual(red, set().union(*(self.glyphs(chr(c), 24 + 8 * i, y) for i, c in enumerate(words) if c != 32)))
            around = {(x, v) for x in range(16, 400) for v in range(50, 81)}
            around -= {(x, v) for x in range(24, 24 + 8 * len(words)) for v in range(y - 1, y + 7)}
            if y == 61:                                 # (on an odd row the cells above and below get a third colour)
                self.assertEqual(self.lit(r, GREEN), around)
            self.assertLess(r.cycles - self.run_(*box).cycles, 42 * 4000)

    def test_clip(self):
        """nothing outside the rectangle; inside, what is there without it"""
        rnd = random.Random(11)
        def points(n):
            return [(rnd.randrange(640), rnd.randrange(200)) for _ in range(n)]
        for k in range(8):
            a, b = points(2)
            one = [(22, [], [7]), (23, [], [1 + k % 3]), (25, [], [7]), (17, [], [7]), (20, [], [7]), (15, [], [1 + k % 5]), (32, [], [1 + k % 3])]
            for what in ([(6, points(4), [])], [(9, points(5), [])], [(11, points(2), [], {5: 1})], [(7, points(20), [])],
                         [(8, [(8 * rnd.randrange(20), 190 - k)], [65 + i for i in range(50)])], [(12, [(0, 30)], []), (8, points(1), [65, 66, 67])],
                         [(11, [(a[0], b[1]), (0, 0), (90, 0), (0, 0)], [], {5: 4})], [(6, [(0, 20), (639, 20), (639, 180), (9, 180)], [])],
                         [(10, [(50, 20), (450, 150)], [7, 0, 7, 0, 7, 7], {5: 3, 6: 3, 7: 2, 8: 1})]):
                all_ = self.lit(self.run_(*one, *what))
                r = self.run_(*one, (129, [a, b], [1]), *what)
                xs, ys = sorted((a[0], b[0])), sorted((a[1], b[1]))
                self.assertEqual(r.answers[8][1], [1])
                self.assertEqual(self.lit(r), {(x, y) for x, y in all_ if xs[0] <= x <= xs[1] and ys[0] <= y <= ys[1]}, (k, a, b, what))
        one = (6, [(0, 100), (639, 100)], [])
        self.assertEqual(self.run_((129, [(3, 4), (50, 60)], [1]), (129, [], [0]), one).rows(), self.run_(one).rows())
        r = self.run_((129, [(3, 4), (50, 60)], [1]), (28, [(300, 100)], [1]), keys=b"\xff\x04\x20")
        self.assertEqual(self.lit(r), set())            # the cross is not clipped, and leaves nothing

    def test_on_a_box_of_its_colour(self):
        """text and dashes show their paper, XOR shows, on a box in the same ink; a level line leaves the next row alone"""
        box = [(23, [], [1]), (25, [], [4]), (22, [], [4]), (17, [], [4]), (11, [(80, 40), (399, 159)], [], {5: 1})]
        full = self.lit(self.run_(*box))
        for y in (100, 101):
            for x in (160, 163):
                r = self.run_(*box, (8, [(x, y)], [72]))
                hole = full - self.lit(r)
                self.assertEqual(hole, {(i, j) for i in range(x, x + 8) for j in range(y - 1, y + 7)} - self.glyphs("H", x, y))
            r = self.run_(*box, (15, [], [2]), (6, [(100, y), (299, y)], []))
            hole = full - self.lit(r)
            self.assertTrue(hole and all(j == y for _, j in hole), y)
            r = self.run_(*box, (32, [], [3]), (6, [(100, y), (299, y)], []))
            self.assertEqual(full - self.lit(r), set(line((100, y), (299, y))))

    def test_paper_cells(self):
        """what a cell array paints in colour 0 can be drawn on"""
        r = self.run_((10, [(100, 50), (299, 149)], [0, 0], {5: 2, 6: 2, 7: 1, 8: 1}), (6, [(90, 60), (310, 140)], []))
        self.assertEqual(self.lit(r), set(line((90, 60), (310, 140))))

    def test_text_anywhere(self):
        """many letters at once are what one at a time are, in all writing modes"""
        text = [72, 105, 33, 32, 103] * 9
        for mode in 1, 2, 3, 4:
            for x, y in (3, 80), (10, 81), (16, 90):
                box = [(23, [], [1]), (25, [], [4]), (22, [], [4]), (11, [(60, 70), (199, 99)], [], {5: 1}), (32, [], [mode])]
                one = [(8, [(x + 8 * i, y)], [c]) for i, c in enumerate(text)]
                self.assertEqual(self.run_(*box, (8, [(x, y)], text)).rows(), self.run_(*box, *one).rows(), (mode, x, y))

    def test_copies(self):
        """109: cells and pairs of rows to another place, overlapping or not; to the spare memory and back"""
        rnd = random.Random(7)
        pic = [(23, [], [1])]
        for c in range(1, 7):
            pic += [(25, [], [c]), (17, [], [c]), (11, [(rnd.randrange(640), rnd.randrange(200)) for _ in range(2)], [], {5: 1}),
                    (6, [(rnd.randrange(640), rnd.randrange(200)) for _ in range(4)], [])]
        was = self.run_(*pic).rows()
        for k in range(8):
            w, h = 8 * rnd.randrange(1, 40), 2 * rnd.randrange(1, 50)
            x, y, x2, y2 = (rnd.randrange(0, n, m) for n, m in ((641 - w, 8), (201 - h, 2), (641 - w, 8), (201 - h, 2)))
            corners = [(x + 3, 199 - y), (x + w - 2, 200 - y - h)]
            want = [list(r) for r in was]
            for j in range(h):
                want[y2 + j][x2:x2 + w] = was[y + j][x:x + w]
            r = self.run_(*pic, (109, corners + [(x2, 199 - y2)], [0, 0]))
            self.assertEqual(r.rows(), ["".join(q) for q in want], (x, y, w, h, x2, y2))
            r = self.run_(*pic, (109, corners, [1, 60]), (3, [], []), (109, corners, [2, 60])).rows()
            self.assertEqual([q[x:x + w] for q in r[y:y + h]], [q[x:x + w] for q in was[y:y + h]])

    def test_mixed_cells(self):
        """130: colours, a filling, for one cell or for many each, some pairs of rows; nothing else is touched"""
        rnd = random.Random(4)
        tones = {1: (0x88, 0, 0x22, 0), 4: (0x55, 0xAA) * 2, 6: (0x77, 0xFF, 0xDD, 0xFF), 7: (0xFF,) * 4, 9: (0xFF, 0, 0, 0)}
        for wide, n, down in ((1, 80, 1), (3, 20, 4), (80, 1, 100), (2, 5, 13)):
            col, row = rnd.randrange(81 - wide * n), 2 * rnd.randrange(101 - down)
            cells = [(rnd.choice(sorted(tones)), rnd.randrange(256)) for _ in range(n)]
            r = self.run_((130, [(col * 8, 199 - row)], [down + 256 * (wide - 1)] + [t << 8 | c for t, c in cells]))
            for y in range(200):
                for x in range(80):
                    k = (x - col) // wide
                    inside = row <= y < row + 2 * down and 0 <= k < n
                    t, c = cells[k] if inside else (0, 15)
                    self.assertEqual((r.vdc[0x4000 + y * 80 + x], r.vdc[0x8000 + (y >> 1) * 80 + x]),
                                     (tones[t][y & 3] if inside else 0, c), (wide, n, down, x, y))

    def test_two_colours(self):
        """workstation 2: the same points as in one colour, and faster; the VDC's R25 and R26 say so"""
        def bits(r):
            return r.vdc[0x4000:0x4000 + 16000]
        two = (1, [], [2] + OPEN[2][1:])
        start = self.run_().cycles, Run(Z80RUN, PRL, [two]).cycles      # (loading the driver)
        for seed in range(int(os.environ.get("GSX_RANDOM", 12))):
            rnd, calls = random.Random(seed), []

            def at():
                return rnd.randrange(640), rnd.randrange(200)
            for k in range(14):
                calls.append((32, [], [rnd.choice((1, 1, 1, 2, 3, 4))]))
                calls += [(f, [], [2]) for f in (17, 20, 22, 25)]
                calls += [(15, [], [rnd.randrange(1, 6)]), (23, [], [rnd.randrange(4)]), (24, [], [rnd.randrange(1, 7)]),
                          (12, [(0, rnd.choice((7, 7, 14, 21)))], [])]
                if k == 0:                              # an area only first: over a full box in its own colour it leaves
                    calls.append((9, [at() for _ in range(rnd.randrange(3, 7))], []))   # holes at its edge in colour (as ever)
                    continue
                calls.append(rnd.choice((
                    (6, [at() for _ in range(rnd.randrange(2, 6))], []), (7, [at(), at()], []),
                    (8, [at()], list(b"Two Colours")),
                    (8, [(rnd.randrange(70) * 8, rnd.randrange(24) * 8)], list(b"On cells")),
                    (11, sorted(zip(*[sorted(v) for v in zip(at(), at())])), [], {5: 1}),
                    (6, [(77, 20), (77, 151)], []), (6, [(9, 60), (500, 60)], []))))
            many = self.run_(*calls)
            few = Run(Z80RUN, PRL, [two] + calls)
            lit = bytes(int("".join("01"[c != "0"] for c in t[i:i + 8]), 2) for t in many.rows() for i in range(0, 640, 8))
            self.assertEqual(bits(few), lit, seed)
            self.assertLess(few.cycles - start[1], many.cycles - start[0])
            # and once more in colour 0: nothing is left of it (in colour a cell's other points may go black with it)
            plain = [c for c in calls if c[0] != 32][-36:]   # (four drawings with all they need)
            gone = Run(Z80RUN, PRL, [two] + plain + [(c[0], c[1], [0]) if c[0] in (17, 20, 22, 25) else c for c in plain])
            self.assertEqual(bits(gone), bytes(16000), seed)
        ints = few.answers[0][1]
        self.assertEqual((ints[13], ints[35], ints[39]), (2, 0, 2))
        r = Run(Z80RUN, PRL, [two, (14, [], [2, 1000, 0, 0]), (17, [], [2]), (6, [(0, 9), (639, 9)], [])])
        self.assertEqual(bits(r)[190 * 80:191 * 80], b"\xff" * 80)

    def test_text_at_the_edge(self):
        r = self.lit(self.run_((8, [(620, 196)], [65] * 9)))
        self.assertTrue(r and max(x for x, _ in r) <= 639)

    def test_cells(self):
        r = self.run_((10, [(100, 10), (199, 59)], [1, 2, 3, 2, 1, 7], {5: 3, 6: 3, 7: 2, 8: 1}))
        for x, y, c in ((104, 55, RED), (150, 55, GREEN), (195, 55, 3), (104, 14, GREEN), (150, 14, RED), (195, 14, WHITE)):
            self.assertEqual(r.at(x, y), c, (x, y))
        self.assertEqual(len(self.lit(r)), 100 * 50)

    def test_colours(self):
        """set, asked for, and used"""
        r = self.run_((14, [], [1, 1000, 1000, 1000]), (14, [], [2, 0, 0, 500]), (26, [], [1, 0]), (26, [], [2, 1]),
                      (17, [], [2]), (6, [(0, 50), (99, 50)], []))
        self.assertEqual(r.answers[3][1], [1, 1000, 1000, 1000])
        self.assertEqual(r.answers[4][1], [2, 0, 0, 667])
        self.assertEqual(r.at(50, 50), 2)

    def test_a_number_not_counted(self):
        """DR Graph gives the number of the colour, but says there is none"""
        r = self.run_((17, [], [2], {3: 0}), (6, [(0, 50), (99, 50)], []))
        self.assertEqual(r.at(50, 50), GREEN)

    def test_what_was_chosen(self):
        """too much gives the nearest thing there is"""
        for fn, n, want in ((15, 9, 1), (17, 99, 15), (18, 9, 3), (20, 3, 3), (22, 16, 15), (23, 2, 2), (24, 5, 5), (25, 7, 7), (32, 3, 3)):
            self.assertEqual(self.run_((fn, [], [n])).answers[1][1], [want], fn)

    def test_escapes(self):
        r = self.run_((5, [], [], {5: 1}), (5, [], [], {5: 3}), (5, [], [5, 10], {5: 11}), (5, [], [72, 73], {5: 12}),
                      (5, [], [], {5: 15}))
        self.assertEqual(r.answers[1][1], [25, 80])
        self.assertEqual(r.answers[5][1], [5, 12])

    def test_cursor(self):
        """the graphics cursor comes and goes without a trace; the locator moves it"""
        one = (6, [(0, 100), (639, 100)], [])
        r = self.run_(one, (5, [(300, 100)], [], {5: 18}), (5, [], [], {5: 19}))
        self.assertEqual(r.rows(), self.run_(one).rows())
        r = self.run_((28, [(300, 100)], [1]), keys=b"\xff\x04\x05\x20")
        self.assertEqual(r.answers[1], ([308, 104], [32]))
        self.assertEqual(self.lit(r), set())

    def test_mouse(self):
        """the locator follows the mouse; a button that goes down ends it, or a key"""
        r = self.run_((28, [(300, 100)], [1]), keys=b"\xff", mouse="0,0,0 10,5,0 -3,-10,0 0,0,1")
        self.assertEqual(r.answers[1], ([314, 105], [0x20]))
        self.assertEqual(self.lit(r), set())
        r = self.run_((28, [(300, 100)], [1]), keys=b"\xff", mouse="0,0,1 10,0,1 0,0,0 0,0,2")     # one held from before
        self.assertEqual(r.answers[1], ([320, 100], [0x21]))
        r = self.run_((28, [(300, 100)], [1]), keys=b"\xff\x04\x20", mouse="0,0,0 1,1,0")
        self.assertEqual(r.answers[1], ([310, 99], [32]))
        # asking again and again: moves between two calls are not lost
        one = (28, [(300, 100)], [1])
        r = self.run_((33, [], [1, 2]), one, one, one, keys=b"\xff", mouse="0,0,0 4,0,0 4,0,0 0,0,1")
        self.assertEqual([a[0][:1] for a in r.answers[3:5]], [[308], [316]])
        self.assertEqual(r.answers[4][1], [0x20])


if __name__ == "__main__":
    unittest.main()
