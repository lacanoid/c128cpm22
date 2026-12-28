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

    def paste(self, clip):
        clip = clip.replace("\n", "")[:min(511, 508 - len(self.t))]
        while clip:
            t = self.t[:self.c] + clip + self.t[self.c:]
            if layout(t):
                self.t, self.c = t, self.c + len(clip)
                return
            clip = clip[:len(clip) - len(clip) // 8 - 1]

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
        self.log = r.stderr.decode()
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

    def test_grows(self):
        self.show("notepad", "first")           # one page and the last record
        self.assertEqual(os.path.getsize(self.pad), 5 * 128)
        self.show("notepad", "\t\t\tfourth")    # pages 2, 3 empty, not rubbish
        with open(self.pad, "rb") as f:
            d = f.read()
        self.assertEqual(len(d), 17 * 128)
        self.assertEqual([d[i * 512:i * 512 + 7] for i in range(4)],
                         [b"first\0\0", b"\0" * 7, b"\0" * 7, b"fourth\0"])
        self.assertEqual(d[2048:2051], b"\x1aP\x03")
        self.show("notepad", "\x10\x10")        # only the page looked at
        with open(self.pad, "rb") as f:
            e = f.read()
        self.assertEqual((e[:2048], e[2048:2051]), (d[:2048], b"\x1aP\x01"))

    def clip(self, new=None):
        p = os.path.join(self.files.name, "CLIPBRD")
        if new is not None:
            with open(p, "wb") as f:
                f.write(new.encode("latin1"))
        elif not os.path.exists(p):
            return None
        with open(p, "rb") as f:
            return f.read().decode("latin1")

    def test_clipboard(self):
        self.check("one two\rthree\x0b", self.pad_of("one two\rthree"))
        self.assertEqual(self.clip(), "one two\rthree")        # the page
        self.check(UP + LEFT * 2 + "\x02" + LEFT * 3 + "\x0b",  # a mark, copied:
                   self.pad_of("one two\rthree", 0))            # it is gone then
        self.assertEqual(self.clip(), "one")

    def pad_of(self, t, c=None):
        p = Pad()
        p.t, p.c = t, len(t) if c is None else c
        return p

    def test_clipboard_random(self):
        rnd = random.Random(5)
        for n in range(70):
            if os.path.exists(self.pad):
                os.remove(self.pad)
            clip = "".join(rnd.choice("abc def ghi\r") for _ in range(rnd.choice((3, 30, 200, 700))))
            first = clip
            self.clip(first)
            pad, keys = Pad(), ""
            for _ in range(rnd.randrange(1, 9)):
                for _ in range(rnd.choice((0, 5, 40))):
                    k = rnd.choice(list("xyz wuv\r"))
                    was = pad.t, pad.c
                    pad.key(k)
                    if (pad.t, pad.c) != was:
                        keys += k
                op = rnd.randrange(6)
                if op == 0:
                    keys += "\x16"
                    pad.paste(clip)
                    continue
                keys += "\x02"
                a = pad.c
                for _ in range(rnd.randrange(1, 30)):
                    k = rnd.choice((LEFT, LEFT, LEFT, RIGHT, UP, UP, DOWN))
                    keys += k
                    pad.key(k)
                lo, hi = min(a, pad.c), max(a, pad.c)
                rest = pad.t[:lo] + pad.t[hi:]
                if op == 1:                             # what a mark looks like
                    lines, at = self.show("notepad", keys)
                    rows = layout(pad.t) + [len(pad.t) + 1]
                    want = {(r, q - s) for r, (s, e) in enumerate(zip(rows, rows[1:]))
                            for q in range(s, e) if lo <= q < hi and q - s < 40}
                    _, r, col = pad.where()
                    want.add((r, min(col, 39)))
                    got = {(y, x) for y in range(12) for x in range(40) if at[ROW + y][COL + x] == 0x0F}
                    self.assertEqual(got, want, repr(keys))
                    os.path.exists(self.pad) and os.remove(self.pad)
                    self.clip(first)
                    keys += "\x02"
                elif layout(rest) is None:
                    keys += "\x02"
                elif op == 2:
                    keys += "\x0b"
                    clip = pad.t[lo:hi] or pad.t or clip
                elif op == 3 and lo < hi:
                    keys += "\x19"
                    clip = pad.t[lo:hi]
                    pad.t, pad.c = rest, lo
                elif op == 4:
                    keys += "\x7f"
                    pad.t, pad.c = rest, lo
                elif layout(rest[:lo] + "Q" + rest[lo:]):
                    keys += "Q"
                    pad.t, pad.c = rest[:lo] + "Q" + rest[lo:], lo + 1
                else:
                    keys += "\x02"
            self.check(keys, pad)
            self.assertEqual(self.clip(), clip, repr(keys))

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
            self.show("charmap", keys + "\x0b")
            if not alt:
                self.assertEqual(self.clip(), chr(code))
            text = "\n".join(lines)
            self.assertIn(f"Code {code:02X}h  {code:03d}", text)
            self.assertIn(f"Font {font}", text)
            for y in range(8):                  # the glyph (accrun.c's VDC: address * 7 / 2)
                b = ((0x2000 + (0x1000 if alt else 0) + code * 16 + y) * 7 >> 1) & 255
                want = "".join("\xb0\xdb"[b >> 7 - i & 1] * 2 for i in range(8))
                self.assertEqual(lines[2 + 4 + y][11 + 40:11 + 56], want)


if __name__ == "__main__":
    unittest.main()
