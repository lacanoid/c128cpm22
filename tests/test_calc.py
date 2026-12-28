"""CALC.ACC's arithmetic (src/test/cpm/calc.z80) against Python's."""

import os
import random
import shutil
import subprocess
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASL, P2BIN = (os.path.join(ROOT, "tools/bin", n) for n in ("asl", "p2bin"))
CC = shutil.which("cc")
LO, HI = -2**31, 2**31 - 1


@unittest.skipUnless(CC and os.path.exists(ASL), "needs cc and asl")
class Calc(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        d = cls.tmp.name
        cls.run_, cls.acc = os.path.join(d, "accrun"), os.path.join(d, "calc.acc")
        subprocess.run([CC, "-O1", "-w", "-o", cls.run_,
                        os.path.join(ROOT, "tests/accrun.c")], check=True)
        p = os.path.join(d, "calc.p")
        subprocess.run([ASL, "-q", "-i", os.path.join(ROOT, "src/test/cpm"), "-o", p,
                        os.path.join(ROOT, "src/test/cpm/calc.z80")], check=True)
        subprocess.run([P2BIN, "-q", "-l", "$00", "-r", "$C000-$", p, cls.acc], check=True)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def keys(self, text):
        """The rows the window shows after each key: the op's row last."""
        r = subprocess.run([self.run_, self.acc], input=text.encode(), capture_output=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout.decode().splitlines()

    def last(self, text):
        return self.keys(text)[-1]

    @staticmethod
    def num(n):
        return "".join(str(abs(n))) + ("N" if n < 0 else "")

    def test_clipboard(self):
        with tempfile.TemporaryDirectory() as d:
            clip = os.path.join(d, "CLIPBRD")

            def run(keys, text=None):
                if text is not None:
                    with open(clip, "w") as f:
                        f.write(text)
                subprocess.run([self.run_, self.acc, d], input=keys.encode(), capture_output=True, check=True)
                with open(clip) as f:
                    return f.read()
            self.assertEqual(run("12*12=\x0b", ""), "144")
            self.assertEqual(run("255NH\x0b"), "FFFFFF01")
            self.assertEqual(run("\x16\x0b", "about -1,234 of them"), "-1234")
            self.assertEqual(run("5+\x16=\x0b", "37 0"), "42")
            self.assertEqual(run("H\x16H\x0b", "ffh"), "255")
            self.assertEqual(run("7\x16\x0b", "none"), "7")
            self.assertEqual(run("\x16\x0b", "99999999999"), "99999999999")    # too big: not copied

    def test_numbers(self):
        # (the row's last text is the operation's: look at the hex row)
        rnd = random.Random(1)
        cases = [(LO + 1, 1, "-"), (HI, 1, "+"), (HI, HI, "*"), (-7, 2, "/"), (-7, 2, "%"),
                 (7, -2, "/"), (7, -2, "%"), (46341, 46341, "*"), (46340, 46340, "*"),
                 (-65536, 32768, "*"), (65536, 32768, "*"), (5, 0, "/"), (0, 5, "/")]
        for _ in range(300):
            b = rnd.choice((4, 9, 17, 31))
            cases.append((rnd.randint(-2**b + 1, 2**b - 1),
                          rnd.randint(-2**rnd.choice((4, 9, 17, 31)) + 1, 2**15),
                          rnd.choice("+-*/%")))
        text, want = "", []
        for a, b, op in cases:
            k = "Z" + self.num(a) + op + self.num(b) + "="
            text += k
            if op == "+":
                v = a + b
            elif op == "-":
                v = a - b
            elif op == "*":
                v = a * b
            elif b == 0:
                v = None
            else:
                q = abs(a) // abs(b)
                q = -q if (a < 0) != (b < 0) else q
                v = q if op == "/" else a - q * b
            ok = v is not None and LO <= v <= HI
            want.append((len(text) - 1, f"{v & 0xFFFFFFFF:08X}" if ok else "00000000", k))
        got = self.keys(text)
        for i, w, k in want:
            self.assertEqual(got[i].split("|")[1].strip(), w, k)

    def hexrow(self, text):
        return self.last(text).split("|")[1].strip()

    def test_typing(self):
        self.assertEqual(self.hexrow("2147483647"), "7FFFFFFF")
        self.assertEqual(self.hexrow("2147483648"), f"{214748364:08X}")
        self.assertEqual(self.hexrow("123\x7f"), "0000000C")
        self.assertEqual(self.hexrow("123N\x7f"), "FFFFFFF4")
        self.assertEqual(self.hexrow("HFFFFFFFFF"), "FFFFFFFF")
        self.assertEqual(self.hexrow("Hff+1="), "00000100")
        self.assertEqual(self.hexrow("12A"), "0000000C")
        self.assertEqual(self.hexrow("2+3*4="), "00000014")
        self.assertEqual(self.hexrow("5+="), "0000000A")


if __name__ == "__main__":
    unittest.main()
