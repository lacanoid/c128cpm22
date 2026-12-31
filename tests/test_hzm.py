"""HZ/M's compiler (tools/hzm.py, tools/hzmgen.py) and the checker of assembler
code (tools/z80flow.py): docs/LANGUAGE.md."""
import concurrent.futures
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

import hzmrandom

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HZM = os.path.join(ROOT, "tools", "hzm.py")
ASL = os.path.join(ROOT, "tools", "bin", "asl")
P2BIN = os.path.join(ROOT, "tools", "bin", "p2bin")
INC = os.path.join(ROOT, "src", "test", "cpm")
PUTC = "asm proc putc(c: byte in E) {\n        LD    C,2\n        JP    5\n}\n"


@unittest.skipUnless(os.path.exists(ASL) and shutil.which("cc"), "needs asl and cc")
class Hzm(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.mkdtemp()
        cls.run80 = os.path.join(cls.dir, "z80run")
        subprocess.run(["cc", "-O2", "-w", "-o", cls.run80, os.path.join(ROOT, "tests", "z80run.c")], check=True)
        open(os.path.join(cls.dir, "none"), "w").close()

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.dir)

    def sh(self, *a, **env):
        return subprocess.run(a, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=100, encoding="latin1",
                              env=dict(os.environ, Z80MAX="60000000", **env))

    def compile(self, text, name="t", *args, **env):
        """-> the compiler's words if it says no, else None; NAME.com is made"""
        b = os.path.join(self.dir, name)
        if text is not None:
            with open(b + ".hz", "w") as f:
                f.write(text)
        src = args[-1] if text is None else b + ".hz"
        r = self.sh(sys.executable, HZM, *(args if text is not None else args[:-1]), src, "-o", b + ".z80", "-I", INC, **env)
        if r.returncode:
            return r.stdout
        r = self.sh(ASL, "-q", "-L", "-OLIST", b + ".lst", "-i", INC, "-i", os.path.join(ROOT, "src", "bios"), "-o", b + ".p", b + ".z80")
        self.assertEqual(r.returncode, 0, r.stdout)
        self.sh(P2BIN, "-q", "-l", "$00", "-r", "$0100-$", b + ".p", b + ".com")

    def check(self, name="t"):
        b = os.path.join(self.dir, name)
        return self.sh(sys.executable, HZM, "--check", b + ".z80", b + ".com", b + ".lst")

    def run_com(self, name="t"):
        out = self.sh(self.run80, os.path.join(self.dir, name + ".com"), self.dir, os.path.join(self.dir, "none")).stdout
        return "".join(l.strip() for l in out.split("\n")[:25])

    def random(self, seed, **env):
        try:
            m = hzmrandom.make(seed)
        except RecursionError:
            m = None
        if not m:
            return
        n = "r%d" % seed
        self.assertIsNone(self.compile(m[0], n, **env), "seed %d" % seed)
        self.assertEqual(self.run_com(n), m[1], "seed %d" % seed)
        c = self.check(n)
        self.assertEqual(c.returncode, 0, "seed %d: %s" % (seed, c.stdout))

    def test_random_programs(self):
        """random programs, locals anywhere, against what Python says"""
        with concurrent.futures.ThreadPoolExecutor(4) as ex:
            list(ex.map(lambda s: self.random(s, HZM_RANDOM=str(s)), range(1000, 1040)))

    def test_same_again(self):
        """the same source gives the same program, however many processes make it"""
        text, out = hzmrandom.make(1001)[0], set()
        for i in "124":
            self.assertIsNone(self.compile(text, "same", PYTHONHASHSEED=i, HZM_JOBS=i))
            with open(os.path.join(self.dir, "same.com"), "rb") as f:
                out.add(f.read())
        self.assertEqual(len(out), 1)

    def says(self, text, *want):
        out = self.compile("program t\n" + text)
        self.assertIsNotNone(out, "no complaint")
        for w in want:
            self.assertIn(w, out)

    def test_mistakes(self):
        """all of them in one run, each with its line"""
        self.says("var bb: byte\nvar w: word\nproc main() {\n    w = bb\n    bb = 300\n    nix()\n    bb = w >> 9\n}\n",
                  "t.hz:5: this is byte, not word: word(...)", "t.hz:6: 300 does not fit in a byte", "t.hz:7: no name nix here",
                  "t.hz:8:")
        self.says("proc ff() -> byte {\n    if true { return 1 }\n    f2()\n}\nproc f2() { ff() }\nproc main() { ff() }\n")
        self.says("proc ff(n: byte) -> byte {\n    if n == 1 { return 1 }\n}\nproc main() { ff(1) }\n", "ff can end without a return")
        self.says("var aa: byte[4]\nproc main() { aa[4] = 1 }\n", "4 is outside: 0 to 3")
        self.says("data aa: byte[] = \"abc\"\nproc main() { aa[1] = 1 }\n", "data cannot be changed")

    def test_circle(self):
        out = self.compile("program t\nproc ff() { gg() }\nproc gg() { ff() }\nproc main() { ff() }\n")
        self.assertIn("a circle of calls", out)

    def broken(self, text, want):
        self.assertIsNone(self.compile("program t\n" + PUTC + text))
        c = self.check()
        self.assertNotEqual(c.returncode, 0)
        self.assertIn(want, c.stdout)

    def test_promises(self):
        """what an assembler proc says it keeps and needs is checked"""
        self.broken("asm proc ff(n: byte in A) -> byte in A keeps D {\n        LD    D,A\n        ADD   A,D\n        RET\n}\n"
                    "proc main() { putc(ff(65)) }\n", "ff: D is not kept")
        self.broken("asm proc ff(n: byte in A) -> byte in A {\n        ADD   A,B\n        RET\n}\nproc main() { putc(ff(65)) }\n",
                    "ff: uses B")
        self.broken("asm proc ff() {\n        PUSH  HL\n        RET\n}\nproc main() { ff() }\n", "ff: ")
        self.assertIsNone(self.compile("program t\nstack 8\n" + PUTC + "proc main() { putc('x') }\n"))
        self.assertIn("the stack:", self.check().stdout)

    def test_own_tests(self):
        """test blocks: the line that fails is named"""
        text = "program t\nvar aa: byte[3]\nproc put(i: byte) { aa[i] = 1 }\nproc main() { put(0) }\ntest \"one\" {\n    put(2)\n    check aa[2] == %d\n    put(%d)\n}\n"
        for n, i, want in ((1, 1, "all 1 passed"), (2, 1, "failed at line 7"), (1, 3, "failed at line 3")):
            self.assertIsNone(self.compile(text % (n, i), "t", "--test"))
            self.assertIn(want, self.run_com())

    def test_address_and_number(self):
        """an array's address with a number that is not known yet (this lost the address once)"""
        text = ("program t\n" + PUTC + "var aa: byte[8]\nproc main() {\n    var i = word(aa[7]) + 2\n    *(&aa[0] + i) = 'x'\n"
                "    *(&aa[1] + i) = 'y'\n    putc(aa[2])\n    putc(aa[3])\n}\n")
        self.assertIsNone(self.compile(text))
        self.assertIn("xy", self.run_com())

    def test_address_and_mask(self):
        """the program's end, rounded up (the address was taken for the number 0 once)"""
        text = ("program t\n" + PUTC + "proc up() -> word { return (free_memory as word + 127) & 0xFF80 }\nproc main() {\n"
                "    var e = free_memory as word\n    var u = up()\n    if u >= e && u - e < 128 && lo(u) & 127 == 0 && u > 0x100 { putc('y') } else { putc('n') }\n}\n")
        self.assertIsNone(self.compile(text))
        self.assertIn("y", self.run_com().split("exit")[0])

    def test_compare_in_hl(self):
        """a <= b with a in HL and b kept in DE: b went over a before it was looked at (found by GEM.FTD, 2026-12-31)"""
        self.assertIsNone(self.compile("program t\nstack 60\n" + PUTC + """asm proc same(v: word in HL, w: word in DE, x: word in BC) -> word in HL {
        LD    BC,0
        LD    DE,0
        RET
}
var kept: word
proc shape(high: word, wide: word) {
    var w = same(wide, 1, 2) + 1
    var h = same(same(high, 3, 4), 8, 5) + 1
    if same(h, 32000, 29800) <= w {
        putc('y')
        kept = same(h, 32000, w)
    } else {
        putc('n')
        kept = same(w, 29800, h)
    }
}
proc main() {
    shape(9, 5)
    shape(5, 9)
    shape(7, 7)
}
"""))
        self.assertEqual(self.run_com(), "nyy")

    def test_address_taken(self):
        """a value given to a local (or parameter) that is only read through its address"""
        self.assertIsNone(self.compile("program t\nstack 60\n" + PUTC + """var some: byte
var kept: byte
proc show(p: *byte) { putc(*p) }
proc bump(p: *byte) { *p = *p + 1 }
proc first() {
    var n: byte = 'a'
    if some != 0 { n = 'b' }
    show(&n)
}
proc second(n: byte) { show(&n) }
proc third() {
    var n: byte = 'd'
    bump(&n)
    putc(n)
    n = 'x'
    bump(&n)
    kept = n
}
proc main() {
    some = 0
    first()
    some = 1
    first()
    second('c')
    third()
    putc(kept)
}
"""))
        self.assertEqual(self.run_com(), "abcey")

    def test_parked(self):
        """locals on the stack while others have their registers; a loop is left, and the proc, from there"""
        text = "program t\nstack 60\n" + PUTC + """var aa: byte[60]
proc find(p: *byte, rows: byte, c: byte) -> word {
    var at = p
    var n: word = 1000
    repeat rows {
        var q = at
        var left: byte = 10
        while left != 0 {
            if *q == c { return n + word(left) }
            if *q == '.' { break }
            q += 1
            left -= 1
        }
        n += 256
        at += 10
    }
    return n
}
proc main() {
    fill(&aa[0], '.', 60)
    aa[20] = 'a'
    aa[21] = 'b'
    aa[22] = 'c'
    if find(&aa[0], 6, 'c') == 1000 + 512 + 8 { putc('1') }
    if find(&aa[0], 6, 'z') == 1000 + 1536 { putc('2') }
}
"""
        for seed in range(12):
            self.assertIsNone(self.compile(text, "parked", **({"HZM_RANDOM": str(seed)} if seed else {})))
            self.assertIn("12", self.run_com("parked").split("exit")[0], seed)
            self.assertEqual(self.check("parked").returncode, 0)
        with open(os.path.join(self.dir, "parked.z80")) as f:
            self.assertIn("PUSH", f.read())

    def test_parked_left(self):
        """a local that got its value while another was parked in its register, and is used where a jump out of there goes (TWSOL's
        draw_card, 2026-12-31: behind a return, where the compiler thought nothing was in use)"""
        text = "program t\nstack 60\n" + PUTC + """var aa: byte
var bb: byte
asm proc all(r: byte in D, c: byte in E, h: byte in B, w: byte in C) keeps BC, DE, HL {
        RET
}
proc card(c: byte, row: byte, col: byte, high: byte, mark: byte) {
    var a: byte = 'x'
    if c & 0x10 != 0 { a = 'y' }
    if c == 0 {
        aa = 0x83
        if mark == 1 { aa = 0x8D }
        bb = 7
        all(row, col, high, 8)
        return
    }
    var line = a
    if mark == 1 { line = 'm' }
    if mark == 2 { line = 'n' }
    putc(line)
    all(row, col, 1, 8)
    all(1 + (c & 15), row, col + 1, 3)
    if high == 1 { return }
    putc(a)
    all(row + 1, col, high - 1, 8)
    if high < 4 { return }
    putc(a)
    all(c >> 4, row, col, high)
}
proc main() {
    card(0, 1, 2, 5, 0)
    card(1, 1, 2, 5, 0)
    card(0x11, 1, 2, 5, 1)
    card(0x12, 1, 2, 3, 2)
}
"""
        for seed in range(24):
            self.assertIsNone(self.compile(text, "left", **({"HZM_RANDOM": str(seed)} if seed else {})))
            self.assertIn("xxxmyyny", self.run_com("left").split("exit")[0], seed)

    def test_twww(self):
        """the tests in twww.hz"""
        self.assertIsNone(self.compile(None, "tw", "--test", os.path.join(INC, "twww.hz")))
        self.assertIn("all 4 passed", self.run_com("tw"))

    def test_bloki(self):
        """the tests in bloki.hz"""
        self.assertIsNone(self.compile(None, "bl", "--test", os.path.join(INC, "bloki.hz")))
        self.assertIn("all 3 passed", self.run_com("bl"))


if __name__ == "__main__":
    unittest.main()
