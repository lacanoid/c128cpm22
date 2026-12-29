"""TERM.COM and VT52.PRL (src/term): programs for a VT52's, H19's, Amstrad's or MSX's screen on ours. What the
translator does to random codes is compared with a model of those screens, written from their manuals."""
import os
import random
import shutil
import subprocess
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILD = os.path.join(ROOT, "build")
# at 0100h: the bytes at 0202h, as many as 0200h says, to the BIOS's CONOUT; what comes next is at 0121h
CODE = bytes.fromhex("2A0100 110900 19 221901 210202 ED5B0002 7AB3 280C E5D54E CD0000 D1E1 231B 18F0")


def read_keys(n):
    """... and then n keys by CONIN to 0300h"""
    at = 0x100 + len(CODE)
    code = bytes([6, n]) + bytes.fromhex("110003 C5D5 2A0100 110600 19 11")         # LD B,n / LD DE,0300h / again: ...
    code += (at + len(code) + 4).to_bytes(2, "little") + bytes.fromhex("D5E9 D1C1 12 13 10")   # ... call it, keep it, DJNZ
    return code + bytes([(5 - len(code) - 1) & 0xFF, 0xC9])


class Screen:
    """24 rows of 80 of the machine `m`"""
    def __init__(self, m):
        self.m, self.s = m, [[" "] * 80 for _ in range(24)]
        self.r = self.c = self.t = self.l = 0
        self.b, self.e = 23, 79
        self.keep = (0, 0)
        self.wrap, self.ins, self.g = True, False, False

    wide = property(lambda self: self.l == 0 and self.e == 79)

    def wipe(self, r, a, b):
        for i in range(a, b + 1):
            self.s[r][i] = " "

    def up(self, a):
        if self.wide:
            del self.s[a]
            self.s.insert(self.b, [" "] * 80)
        else:                                       # (ours moves whole rows only)
            for r in range(a, self.b + 1):
                self.wipe(r, self.l, self.e)

    def down(self, a):
        if self.wide:
            del self.s[self.b]
            self.s.insert(a, [" "] * 80)
        else:
            self.up(a)

    def put(self, ch):
        if self.ins:
            self.s[self.r].insert(self.c, " ")
            del self.s[self.r][self.e + 1]
        self.s[self.r][self.c] = "-\\]}{["["abcdef".index(ch)] if self.g and ch in "abcdef" else ch
        if self.c < self.e:
            self.c += 1
        elif self.wrap:
            self.c = self.l
            self.lf()

    def lf(self):
        if self.r == self.b:
            self.up(self.t)
        else:
            self.r += 1

    def clear(self):
        for r in range(self.t, self.b + 1):
            self.wipe(r, self.l, self.e)
        if self.m != "CPC":
            self.r, self.c = self.t, self.l

    def do(self, op, *a):
        r, c = self.r, self.c
        if op == "A":
            self.r = max(self.t, r - 1)
        elif op == "B":
            self.r = min(self.b, r + 1)
        elif op == "C":
            self.c = min(self.e, c + 1)
        elif op == "D":
            self.c = max(self.l, c - 1)
        elif op == "H":
            self.r, self.c = self.t, self.l
        elif op == "E" or (op == "j" and self.m == "MSX"):
            self.clear()
        elif op == "I":
            if r == self.t:
                self.down(self.t)
            else:
                self.r -= 1
        elif op == "J":
            self.wipe(r, c, self.e)
            for i in range(r + 1, self.b + 1):
                self.wipe(i, self.l, self.e)
        elif op == "K":
            self.wipe(r, c, self.e)
        elif op == "l":
            self.wipe(r, self.l, self.e)
        elif op == "o":
            self.wipe(r, self.l, c)
        elif op == ("d" if self.m == "CPC" else "b"):
            self.wipe(r, self.l, c)
            for i in range(self.t, r):
                self.wipe(i, self.l, self.e)
        elif op in "LM":
            (self.down if op == "L" else self.up)(r)
            if self.m == "H19":
                self.c = self.l
        elif op == "N":
            self.s[r].insert(self.e + 1, " ")
            del self.s[r][c]
        elif op == "Y":
            if a[0] <= self.b - self.t:
                self.r = self.t + a[0]
            elif self.m != "H19":
                self.r = self.b
            self.c = self.l + min(a[1], self.e - self.l)
        elif op == "X":
            self.t, self.l = min(a[0], 23), min(a[1], 79)
            self.b, self.e = min(23, self.t + a[2]), min(79, self.l + a[3])
            self.r, self.c = min(max(r, self.t), self.b), min(max(c, self.l), self.e)
        elif op == "j":
            self.keep = r, c
        elif op == "k":
            r, c = self.keep
            self.r, self.c = min(max(r, self.t), self.b), min(max(c, self.l), self.e)
        elif op in "vw":
            self.wrap = op == "v"
        elif op in "@O":
            self.ins = op == "@"
        elif op in "FG":
            self.g = op == "F"


def some(rnd, m, n):
    """-> the bytes, and what the screen should be after them"""
    s, out = Screen(m), b""
    ops = "ABCDHEIJKLMNY" + {"H19": "lobjkvw@OFG", "VT52": "FG", "CPC": "lodjkvwX", "MSX": "lj"}[m]
    for _ in range(n):
        k = rnd.random()
        if k < .55:
            t = "".join(rnd.choice("abcdefXYZ 0123") for _ in range(rnd.choice((1, 3, 9, 30, 90))))
            for ch in t:
                s.put(ch)
            out += t.encode()
        elif k < .62:
            s.lf()
            out += b"\n"
        elif k < .66:
            s.c = s.l
            out += b"\r"
        elif k < .68:
            s.c = max(s.l, s.c - 1) if s.c > s.l or m != "CPC" or not s.wrap or s.r == s.t else s.c
            if not (m == "CPC" and s.c == s.l):
                out += b"\x08"
        else:
            op = rnd.choice(ops)
            if op == "E" and rnd.random() < .7:
                continue
            a = ()
            if op == "Y":
                a = rnd.randrange(26), rnd.randrange(82)
            if op == "X":
                a = (0, 0, 23, 79) if rnd.random() < .5 else (rnd.randrange(20), rnd.choice((0, 0, 5, 40)), rnd.randrange(24), rnd.choice((79, 79, 20)))
            s.do(op, *a)
            out += b"\x1b" + op.encode() + bytes(32 + x for x in a)
    return out, s


@unittest.skipUnless(all(os.path.exists(os.path.join(BUILD, f)) for f in ("term.com", "vt52.prl", "z80run")), "make build/term.com first")
class Term(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.d)
        shutil.copy(os.path.join(BUILD, "term.com"), self.d + "/TERM.COM")
        shutil.copy(os.path.join(BUILD, "vt52.prl"), self.d + "/VT52.PRL")

    def run_(self, machine, data, keys=b"", end=b"\xc9"):
        """a program that prints `data` -> (rows, how it ended, row, column, what our console got)"""
        com = CODE + end
        with open(self.d + "/P.COM", "wb") as f:
            f.write(com.ljust(0x100, b"\0") + len(data).to_bytes(2, "little") + data)
        with open(self.d + "/KEYS", "wb") as f:
            f.write(keys)
        r = subprocess.run([BUILD + "/z80run", self.d + "/TERM.COM", self.d, self.d + "/KEYS", machine, "P", "one", "two.x"],
                           capture_output=True, env=dict(os.environ, RAW=self.d + "/RAW", Z80DUMP=self.d + "/DUMP"), timeout=60)
        self.assertEqual(r.returncode, 0, r.stdout[-300:] + r.stderr)
        t = r.stdout.decode("latin1").split("\n")
        w = t[25].split()
        with open(self.d + "/RAW", "rb") as f:
            raw = f.read()
        with open(self.d + "/DUMP", "rb") as f:
            self.m = f.read()[65536:]
        return t[:25], w[0], int(w[1]), int(w[2]), raw

    def test_against_the_model(self):
        for m in "H19", "VT52", "CPC", "MSX":
            for seed in range(int(os.environ.get("TERM_RANDOM", 12))):
                with self.subTest(machine=m, seed=seed):
                    data, s = some(random.Random("%s%d" % (m, seed)), m, 150)
                    rows, how, r, c, _ = self.run_(m, data)
                    self.assertEqual(how, "exit")
                    self.assertEqual(rows[:24], ["".join(x) for x in s.s])
                    self.assertEqual(rows[24], " " * 80)
                    self.assertEqual((r, c), (s.r, s.c))

    def test_the_program_gets_its_command_line_and_less_memory(self):
        self.run_("vt52", b"x")
        self.assertEqual(self.m[0x80:0x8B], b"\x0a ONE TWO.X")
        self.assertEqual(self.m[0x5C:0x68], b"\0ONE        ")
        self.assertEqual(self.m[0x6C:0x78], b"\0TWO     X  ")
        self.assertLess(self.m[6] | self.m[7] << 8, 0xDA06)

    def test_the_console_is_given_back(self):
        self.run_("vt52", b"\x1bpx")
        self.assertEqual(self.m[0xE803:0xE80F], bytes([0xC3, 0x81, 0xF3, 0xC3, 0x82, 0xF3, 0xC3, 0x83, 0xF3, 0xC3, 0x84, 0xF3]))

    def test_attributes_and_colours(self):
        for m, codes, ours in (("H19", b"\x1bpA\x1bqB", b"\x1bG4A\x1bG0B"), ("CPC", b"\x1brA\x1bpB\x1buC\x1bqD", b"\x1bG1A\x1bG5B\x1bG4C\x1bG0D"),
                               ("CPC", b"\x1bb\x2cA\x1bb\x22B\x1bc\x50C", b"\x1b\x1b\x1b\x29A\x1b\x1b\x1b\x22B\x1b\x1b\x1b\x35C"),
                               ("H19", b"\x1bFfaac\x1bGa", b"\x1bG8[--]\x1bG0a")):
            raw = self.run_(m, codes)[4]
            self.assertIn(ours, raw)

    def test_keys(self):
        for m, data, keys, want in (("H19", b"", b"\x05a\x04", b"\x1bAa\x1bC"), ("VT52", b"\x1bZ", b"z", b"\x1b/Kz"),
                                    ("MSX", b"", b"\x05\x18\x04\x13", b"\x1e\x1f\x1c\x1d"), ("CPC", b"", b"\x05\x13", b"\x05\x13"),
                                    ("H19", b"\x1bY\x25\x30\x1bn", b"q", b"\x1bY\x25\x30q")):
            with self.subTest(machine=m, keys=keys):
                self.run_(m, data, keys, read_keys(len(want)))
                self.assertEqual(self.m[0x300:0x300 + len(want)], want)


if __name__ == "__main__":
    unittest.main()
