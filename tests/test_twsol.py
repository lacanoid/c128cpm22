"""TWSOL.COM (src/test/cpm/twsol.hz) on the host with a VDC (z80run -v): a model of the game here does the same keys, and all the
cards have to lie the same; the model also finds a game that can be won. With the mouse in cpm128 (unix/)."""
import os
import random
import re
import shutil
import subprocess
import tempfile
import unittest

import test_mode
import test_unix

COM = os.path.join(test_mode.BUILD, "twsol.com")
LST = os.path.join(test_mode.BUILD, "twsol.lst")
UP, DOWN, LEFT, RIGHT, NOW = b"\x05", b"\x18", b"\x13", b"\x04", b"\xff"
STOCK, TURNED, PILE, COLUMN, PLACES = 0, 1, 2, 6, 13
ABOVE, BENEATH = [0, 1, 1, 2, 3, 4, 5], [6, 7, 9, 10, 11, 12]


class Game:
    """the cards, the cursor, and what the keys do"""

    def __init__(self, cards, hidden, three=False):
        self.cards, self.hidden, self.three = [list(p) for p in cards], list(hidden), three
        self.spot, self.card, self.shown, self.held, self.old, self.keys = COLUMN, len(cards[COLUMN]) - 1, False, None, [], b""

    def state(self):
        return [tuple(p) for p in self.cards], tuple(self.hidden)

    def fits(self, c, p):
        t = self.cards[p][-1] if self.cards[p] else 0
        if p >= COLUMN:
            return ((t ^ c) & 16 and t & 15 == (c & 15) + 1) if t else c & 15 == 13
        return p >= PILE and (t + 1 == c if t else c & 15 == 1)

    def home(self, p):
        """the pile for the last card there, or None"""
        if self.cards[p] and (p == TURNED or p >= COLUMN):
            return next((q for q in range(PILE, COLUMN) if self.fits(self.cards[p][-1], q)), None)

    def move(self, a, b, n):
        self.old.append((self.state(), a, b))
        some = self.cards[a][-n:]
        del self.cards[a][-n:]
        self.cards[b] += some[::-1] if a < PILE and b < PILE else some
        if a >= COLUMN and self.cards[a] and self.hidden[a] == len(self.cards[a]):
            self.hidden[a] -= 1
        self.keep()

    def keep(self):
        n = len(self.cards[self.spot])
        self.card = max(min(self.card, n - 1), self.hidden[self.spot]) if self.spot >= COLUMN and n else 0

    def go(self, p, n=255):
        self.spot, self.card = p, n
        self.keep()

    def legal(self):
        """all moves that do something: (from, card, to); (0, 0, 0) turns over"""
        out = [(0, 0, 0)] if self.cards[STOCK] or self.cards[TURNED] else []
        for a in range(TURNED, PLACES):
            last = len(self.cards[a]) - 1
            for i in range(self.hidden[a] if a >= COLUMN else max(last, 0), last + 1):
                out += [(a, i, b) for b in range(PILE, PLACES) if a != b and (b >= COLUMN or i == last) and self.fits(self.cards[a][i], b)]
        return out

    def key(self, k):
        self.keys += k
        p = self.spot
        if k in (UP, DOWN, LEFT, RIGHT):
            if not self.shown:
                self.shown = True
            elif k == LEFT:
                self.go((p - 1) % PLACES)
            elif k == RIGHT:
                self.go((p + 1) % PLACES)
            elif k == UP and p >= COLUMN:
                if self.card > self.hidden[p] and self.cards[p]:
                    self.go(p, self.card - 1)
                else:
                    self.go(ABOVE[p - COLUMN])
            elif k == DOWN:
                if p < COLUMN:
                    self.go(BENEATH[p], 0)
                elif self.card + 1 < len(self.cards[p]):
                    self.go(p, self.card + 1)
        elif k == b" ":
            self.shown = True
            n = self.card if p >= COLUMN else len(self.cards[p]) - 1
            if self.held is None:
                if p == STOCK:
                    self.key(b"")
                    self.turn()
                elif self.cards[p]:
                    self.held = p, self.card if p >= COLUMN else 0
            else:
                a, i = self.held
                self.held = None
                if a < COLUMN:
                    i = len(self.cards[a]) - 1 if a == TURNED or a >= PILE else i
                if a == p:
                    if n == len(self.cards[p]) - 1 and self.home(p) is not None:
                        self.move(p, self.home(p), 1)
                elif p >= PILE and self.fits(self.cards[a][i], p) and (p >= COLUMN or i == len(self.cards[a]) - 1):
                    self.move(a, p, len(self.cards[a]) - i)
        elif k == b"t":
            self.held = None
            self.turn()
        elif k == b"h":
            self.held = None
            if self.home(p) is not None:
                self.move(p, self.home(p), 1)
        elif k == b"a":
            self.held = None
            more = True
            while more:
                more = False
                for q in range(TURNED, PLACES):
                    if self.home(q) is not None:
                        self.move(q, self.home(q), 1)
                        more = True
        elif k == b"u":
            self.held = None
            if self.old:
                (cards, hidden), a, b = self.old.pop()
                self.cards, self.hidden = [list(x) for x in cards], list(hidden)
                self.keep()

    def turn(self):
        self.held = None
        if self.cards[STOCK]:
            self.move(STOCK, TURNED, min(3 if self.three else 1, len(self.cards[STOCK])))
        elif self.cards[TURNED]:
            self.move(TURNED, STOCK, len(self.cards[TURNED]))

    def walk(self, p, i=None):
        """the cursor goes to this card"""
        if not self.shown:
            self.key(RIGHT)
        while self.spot != p:
            self.key(RIGHT if (p - self.spot) % PLACES <= 6 else LEFT)
        while i is not None and p >= COLUMN and self.card > i:
            self.key(UP)
        while i is not None and p >= COLUMN and self.card < i:
            self.key(DOWN)

    def do(self, m):
        if m == (0, 0, 0):
            return self.key(b"t")
        self.walk(m[0], m[1])
        self.key(b" ")
        self.walk(m[2])
        self.key(b" ")

    def won(self):
        return all(len(self.cards[p]) == 13 for p in range(PILE, COLUMN))


@unittest.skipUnless(shutil.which("cc") and os.path.exists(COM), "needs cc and build/twsol.com")
class Twsol(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.mkdtemp()
        cls.exe = test_mode.emulator(cls.dir)
        cls.at = {}
        with open(LST, encoding="latin1") as f:
            for line in f:
                m = re.match(r"\s*\d+/\s*([0-9A-F]+) : .*?\b(CARDS|COUNT|HIDDEN|UNDOS|MOVES|SECONDS|SPOT|SPOT_CARD|HELD):\s*$", line)
                if m:
                    cls.at[m[2]] = int(m[1], 16)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.dir)

    def go(self, keys):
        """the screen after these keys; the cards"""
        with tempfile.TemporaryDirectory() as d:
            k, dump = os.path.join(d, "KEYS"), os.path.join(d, "DUMP")
            with open(k, "wb") as f:
                f.write(keys + NOW)
            out = subprocess.run([self.exe, COM, d, k, "-v"], stdout=subprocess.PIPE, timeout=100,
                                 env={**os.environ, "Z80DUMP": dump}).stdout
            with open(dump, "rb") as f:
                memory = f.read()[65536:]
        self.rows = [out[i * 81:i * 81 + 80].decode("latin1") for i in range(25)]
        self.colors = [bytes.fromhex(x.decode()) for x in out[25 * 81:].split(b"\n")[:25]]
        count = memory[self.at["COUNT"]:][:PLACES]
        cards = [tuple(memory[self.at["CARDS"] + 32 * p:][:count[p]]) for p in range(PLACES)]
        self.memory = memory
        return cards, tuple(memory[self.at["HIDDEN"]:][:PLACES])

    def seen(self, g):
        """the screen shows these cards: each one's rank and suit, face down where they are"""
        for p in range(COLUMN, PLACES):
            col, n, h = 2 + 11 * (p - COLUMN), len(g.cards[p]), g.hidden[p]
            row = 8
            for i in range(max(h - (14 - (n - h)), 0), n):
                text = self.rows[row][col:col + 8]
                if i < h:
                    self.assertEqual(text, "\xf9" * 8, (p, i))
                else:
                    c = g.cards[p][i]
                    self.assertEqual(text[1:3], chr(0xDF + (c & 15)) + chr(0xED + (c >> 4)), (p, i))
                    ink = self.colors[row][col + 1]
                    plain = ink in (0x80, 0x88)     # round corners, unless it is marked
                    self.assertEqual(text[0] + text[3:], "\xfbLLLL\xfc" if plain else "LLLLLL")
                    marks = [0xC2] if g.shown and (p, i) == (g.spot, g.card) else [0x88 if c & 16 else 0x80]
                    self.assertIn(ink, [0xC1] if g.held and g.held[0] == p and i >= g.held[1] else marks, (p, i))
                row += 1

    def test_deal(self):
        seen = set()
        for keys, three in ((b"", 0), (b"n", 0), (b"xn", 0), (b"3", 1), (b"xx3", 1)):
            cards, hidden = self.go(keys)
            self.assertEqual(sorted(sum(cards, ())), sorted(s << 4 | r for s in range(4) for r in range(1, 14)))
            self.assertEqual([len(p) for p in cards], [24, 0, 0, 0, 0, 0, 1, 2, 3, 4, 5, 6, 7])
            self.assertEqual(hidden, (0,) * 6 + tuple(range(7)))
            self.seen(Game(cards, hidden))
            seen.add(tuple(cards))
        self.assertGreaterEqual(len(seen), 4, "each game is another one")

    def random_keys(self, seed):
        r = random.Random(seed)
        start = b"3" if seed & 1 else b"x" * (seed // 2) + b"n"
        cards, hidden = self.go(start)
        g = Game(cards, hidden, bool(seed & 1))
        for _ in range(150):
            x = r.random()
            if x < .45 and g.legal():
                g.do(r.choice(g.legal()))
            else:
                g.key(r.choice([UP, DOWN, LEFT, RIGHT, b" ", b" ", b"t", b"h", b"u"] + [b"a"] * (x > .97)))
        self.assertEqual(self.go(start + g.keys), g.state(), g.keys)
        self.assertEqual((self.memory[self.at["SPOT"]], self.memory[self.at["UNDOS"]]), (g.spot, len(g.old)))
        self.seen(g)
        # all taken back: the first cards again
        back = b"u" * len(g.old)
        self.assertEqual(self.go(start + g.keys + back), ([tuple(p) for p in cards], hidden))

    def win(self, start, three):
        """tries games at random, the good moves first, until one is won"""
        cards, hidden = self.go(start)
        for seed in range(40):
            r, g, idle = random.Random(seed), Game(cards, hidden, three), 0
            path = []
            while idle < 60 and not g.won():
                best = []
                for m in g.legal():
                    a, i, b = m
                    if PILE <= a < COLUMN:
                        continue                        # off a pile again: round and round
                    if m == (0, 0, 0):
                        w = 3
                    elif PILE <= b < COLUMN:
                        w = 60
                    elif a >= COLUMN and i == g.hidden[a] and (i or g.cards[a][i] & 15 != 13):
                        w = 50
                    elif a == TURNED:
                        w = 20
                    else:
                        w = .2 if a >= COLUMN else .1
                    best.append((w * r.random(), m))
                if not best:
                    break
                m = max(best)[1]
                idle = idle + 1 if m == (0, 0, 0) or m[0] >= COLUMN and m[2] >= COLUMN else 0
                path.append(m)
                a, i, b = m
                g.turn() if m == (0, 0, 0) else g.move(a, b, len(g.cards[a]) - i)
            if g.won():
                return cards, hidden, path
        return None

    def test_won(self):
        for start in (b"x" * n + b"n" for n in range(25)):
            found = self.win(start, False)
            if found:
                break
        else:
            self.fail("no game could be won")
        cards, hidden, path = found
        g = Game(cards, hidden)
        for m in path[:-1]:
            g.do(m)
        self.assertEqual(self.go(start + g.keys), g.state())
        self.seen(g)
        g.do(path[-1])
        self.assertTrue(g.won())
        self.go(start + g.keys)
        text = "\n".join(self.rows)
        self.assertIn("Congratulations!", text)
        self.assertRegex(text, r"All home, in \d\d:\d\d")
        cards, hidden = self.go(start + g.keys + b"\r")              # OK: a new game, without a question
        self.assertEqual([len(p) for p in cards], [24, 0, 0, 0, 0, 0, 1, 2, 3, 4, 5, 6, 7])
        self.assertIn("Moves 0000", self.rows[0])

    def test_menus(self):
        self.go(b"")
        plain = self.rows
        for keys in (b"g\x1b", b"d\r\r", b"\x1b\x1b"):
            self.go(keys)
            self.assertEqual(self.rows, plain, keys)
        cards = self.go(b"t")
        self.assertEqual(self.go(b"tn\x1b"), cards)                  # Give up this game? No
        self.assertNotEqual(self.go(b"tn\r"), cards)

    def test_cpm128(self):
        disk = os.path.join(test_mode.BUILD, "cpm22.d81")
        if not os.path.exists(test_unix.RUN) or not os.path.exists(disk):
            self.skipTest("make unix system first")
        with tempfile.TemporaryDirectory() as d:
            copy = os.path.join(d, "a.d81")
            shutil.copy(disk, copy)
            img = os.path.join(test_mode.BUILD, "cpmimg")
            for n in ("TWMINES", "TWSOL"):
                subprocess.run([img, copy, "era", "3:%s.COM" % n], capture_output=True)
            subprocess.run([img, copy, "put", "-u", "3", COM + "=TWSOL.COM"], check=True, capture_output=True)

            def run(script):
                r = subprocess.run([test_unix.RUN, "-s", "-", copy], input="wait 60\ntype MODE CO80\\r\nwait\ntype USER 3\\r\nwait\n"
                                   "type TWSOL\\r\nuntil Drag a card\nwait\n" + script, capture_output=True, text=True, timeout=100)
                self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
                return r.stdout
            # clicks on the stock; the menu; a card dragged to nowhere comes back; Q asks, as a game was begun
            run("click 5 3\nwait\nexpect Moves 0001\nclick 5 3\nwait\nexpect Moves 0002\ndrag 72 14 40 21\nwait\nexpect Moves 0002\n"
                "click 10 0\nwait\nexpect Take back\nclick 12 3\nwait\nexpect Moves 0003\nsend q\nwait\nexpect Give up\nsend \\r\nwait\n"
                "rom\nexpect A>\nwithout Moves\n")


for n in range(6):
    setattr(Twsol, "test_random_%d" % n, lambda self, n=n: self.random_keys(n))

if __name__ == "__main__":
    unittest.main()
