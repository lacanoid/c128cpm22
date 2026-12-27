"""NOTEPAD.ACC and CHARMAP.ACC (src/test/cpm) on the host: typing against a
model of the pad, the file, and what the character map shows."""

import os
import random
import shutil
import subprocess
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASL, P2BIN = (os.path.join(ROOT, "tools/bin", n) for n in ("asl", "p2bin"))
CC = shutil.which("cc")
LEFT, RIGHT, UP, DOWN = "\x13", "\x04", "\x05", "\x18"
ROW, COL = 4 + 2, 18 + 2


def layout(t):
    """Where each row starts, as LAYOUT does it; None: more than 12."""
    rows, p = [], 0
    while True:
        rows.append(p)
        cr = t.find("\r", p)
        if 0 <= cr <= p + 40:
            p = cr + 1
        elif len(t) - p <= 40:
            return rows if len(t) + t.count("\r") <= 508 else None
        elif t[p + 40] == " ":
            p += 41
        else:
            b = t.rfind(" ", p, p + 40)
            p = b + 1 if b >= 0 else p + 40
        if len(rows) == 12:
            return None


class Pad:
    def __init__(self):
        self.t, self.c = "", 0

    def where(self):
        rows = layout(self.t)
        r = max(i for i, p in enumerate(rows) if p <= self.c)
        return rows, r, self.c - rows[r]

    def go(self, r, col):
        rows = layout(self.t)
        end = rows[r + 1] - 1 if r + 1 < len(rows) else len(self.t)
        self.c = min(rows[r] + col, end)

    def key(self, k):
        rows, r, col = self.where()
        if k == "\x7f":
            if self.c:
                self.t = self.t[:self.c - 1] + self.t[self.c:]
                self.c -= 1
        elif k == LEFT:
            self.c = max(0, self.c - 1)
        elif k == RIGHT:
            self.c = min(len(self.t), self.c + 1)
        elif k == UP:
            if r:
                self.go(r - 1, col)
        elif k == DOWN:
            if r + 1 < len(rows):
                self.go(r + 1, col)
        elif k == "\x19":
            self.go(r, 0)
            self.t = self.t[:self.c] + (self.t[rows[r + 1]:] if r + 1 < len(rows) else "")
        else:
            t = self.t[:self.c] + k + self.t[self.c:]
            if layout(t):
                self.t, self.c = t, self.c + 1

    def screen(self):
        rows = layout(self.t) + [None]
        out = [self.t[a:b].rstrip("\r")[:40].ljust(40) for a, b in zip(rows, rows[1:])]
        return out + [" " * 40] * (12 - len(out))


@unittest.skipUnless(CC and os.path.exists(ASL), "needs cc and asl")
class Accessories(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.d = cls.tmp.name
        cls.run_ = os.path.join(cls.d, "accrun")
        subprocess.run([CC, "-O1", "-w", "-o", cls.run_, os.path.join(ROOT, "tests/accrun.c")], check=True)
        for n in ("notepad", "charmap"):
            p = os.path.join(cls.d, n)
            subprocess.run([ASL, "-q", "-i", os.path.join(ROOT, "src/test/cpm"), "-o", p + ".p",
                            os.path.join(ROOT, "src/test/cpm", n + ".z80")], check=True)
            subprocess.run([P2BIN, "-q", "-l", "$00", "-r", "$C000-$", p + ".p", p + ".acc"], check=True)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def setUp(self):
        self.files = tempfile.TemporaryDirectory()
        self.addCleanup(self.files.cleanup)
        self.pad = os.path.join(self.files.name, "NOTEPAD.TXT")

    def show(self, name, keys):
        r = subprocess.run([self.run_, os.path.join(self.d, name + ".acc"), self.files.name],
                           input=keys.encode("latin1"), capture_output=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        out = r.stdout
        lines = [out[i * 81:i * 81 + 80].decode("latin1") for i in range(25)]
        at = [bytes.fromhex(x.decode()) for x in out[25 * 81:].split(b"\n")[:25]]
        return lines, at

    def check(self, keys, pad):
        lines, at = self.show("notepad", keys)
        want = pad.screen()
        self.assertEqual([x[COL:COL + 40] for x in lines[ROW:ROW + 12]], want, repr(keys))
        _, r, col = pad.where()
        cur = [(y, x) for y in range(12) for x in range(40) if at[ROW + y][COL + x] == 0x0F]
        self.assertEqual(cur, [(r, min(col, 39))], repr(keys))
        return lines

    def test_random(self):
        rnd = random.Random(2)
        for n in range(150):
            pad, keys = Pad(), ""
            for _ in range(rnd.choice((30, 300, 900))):
                k = rnd.choice(["\r", "\x7f", "\x7f", LEFT, RIGHT, UP, DOWN, " ", " "] + list("abcdefghij") * 2
                               + (["\x19"] if rnd.random() < .2 else []))
                was = pad.t, pad.c
                pad.key(k)
                if layout(pad.t) is None:       # (a word joined up can need a row more)
                    pad.t, pad.c = was
                    continue
                keys += k
            if os.path.exists(self.pad):
                os.remove(self.pad)
            self.check(keys, pad)
            again = Pad()               # and it is all there the next time
            again.t, again.c = pad.t, len(pad.t)
            self.check("", again)

    def test_pages(self):
        words = ["one", "two\rlines", "three  ", "", "five", "", "", "eight"]
        self.show("notepad", "\t".join(words))
        self.assertEqual(os.path.getsize(self.pad), 33 * 128)
        with open(self.pad, "rb") as f:
            d = f.read()
        self.assertEqual(d[512:524], b"two\r\nlines\0\0")
        self.assertEqual(d[4096:4099], b"\x1aP\x07")
        lines, _ = self.show("notepad", "")     # the page it was left on
        self.assertIn("Page 8 of 8", lines[4 + 15])
        self.assertIn("eight", lines[ROW])
        for i, w in enumerate(words):           # TAB goes round to 1
            lines, _ = self.show("notepad", "\t" * 1)
            self.assertIn(f"Page {i + 1} of 8", lines[19])
            self.assertEqual(lines[ROW][COL:COL + 40].rstrip(), w.split("\r")[0].rstrip())
        lines, _ = self.show("notepad", "\x10")
        self.assertIn("Page 7 of 8", lines[19])

    def test_nothing_written(self):
        self.show("notepad", "\t\t")            # looked at only: no file
        self.assertFalse(os.path.exists(self.pad))

    def test_charmap(self):
        for keys, code, font, alt in (("", 0x41, 0, 0), ("z", 0x7A, 0, 0), ("z" + RIGHT * 6 + DOWN, 0x90, 1, 0),
                                      ("\t", 0x41, 2, 0x80), ("0\t" + UP * 4, 0xF0, 3, 0x80),
                                      ("\t\t" + LEFT, 0x40, 0, 0)):
            lines, at = self.show("charmap", keys)
            for c in range(256):
                y, x = 2 + 3 + (c >> 4), 11 + 5 + 2 * (c & 15)
                self.assertEqual(ord(lines[y][x]), c)
                self.assertEqual(at[y][x], 0x0F | alt | (0x40 if c == code else 0), (keys, c))
            text = "\n".join(lines)
            self.assertIn(f"Code {code:02X}h  {code:03d}", text)
            self.assertIn(f"Font {font}", text)
            for y in range(8):                  # the glyph (accrun.c's VDC: address * 7 / 2)
                b = ((0x2000 + (0x1000 if alt else 0) + code * 16 + y) * 7 >> 1) & 255
                want = "".join("\xb0\xdb"[b >> 7 - i & 1] * 2 for i in range(8))
                self.assertEqual(lines[2 + 4 + y][11 + 40:11 + 56], want)


if __name__ == "__main__":
    unittest.main()
