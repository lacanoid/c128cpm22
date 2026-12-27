"""C.COM (src/test/cpm/cide.inc: the menu around vi) on tests/z80run.c, with
the real compiler when refs/bdsc is there: what it writes to $$$.SUB, the
files, the screens. The commands of $$$.SUB are run here as our CCP would."""

import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUN = os.path.join(ROOT, "build", "z80run")
COM = os.path.join(ROOT, "build", "c.com")
sys.path.insert(0, os.path.join(ROOT, "tools"))
import mkbdsc  # noqa: E402

BDS = os.path.join(ROOT, "refs", "bdsc", "bdsc160")
GOOD = '#include <stdio.h>\n\nmain(c, v)\nchar **v;\n{\n\tprintf("hi %d %s\\n", c, v[1]);\n}\n'
BAD = '#include <stdio.h>\n\nmain()\n{\n\tint i;\n\n\ti = 3;\n\tn = i;\n\tprintf("x")\n}\n'


@unittest.skipUnless(os.path.exists(RUN) and os.path.exists(COM), "needs build/c.com")
class Cide(unittest.TestCase):
    opts = []

    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.d = t.name
        shutil.copy(COM, os.path.join(self.d, "C.COM"))
        with open(os.path.join(ROOT, "src/help/c.hlp")) as f:
            self.put("C.HLP", f.read())
        for f in ("CC.COM", "CC2.COM", "CLINK.COM", "C.CCC", "DEFF.CRL", "DEFF2.CRL", "work/STDIO.H"):
            if os.path.exists(os.path.join(BDS, f)):
                shutil.copy(os.path.join(BDS, f), self.d)
        for f, at in (("CC.COM", 0x55), ("CLINK.COM", 3)):      # as on the disk
            p = os.path.join(self.d, f)
            if os.path.exists(p):
                with open(p, "rb") as h:
                    b = mkbdsc.configure(h.read(), at)
                with open(p, "wb") as h:
                    h.write(b)
        self.log = []

    def put(self, name, text):
        b = text.replace("\n", "\r\n").encode() + b"\x1a"
        with open(os.path.join(self.d, name), "wb") as f:
            f.write(b + b"\x1a" * (-len(b) % 128))

    def get(self, name):
        with open(os.path.join(self.d, name), "rb") as f:
            return f.read().split(b"\x1a")[0].decode("latin1").replace("\r\n", "\n")

    def there(self, name):
        return os.path.exists(os.path.join(self.d, name))

    def c(self, tail, keys):
        """C.COM once: its screen (the last line: exit or keys)."""
        k = os.path.join(self.d, "keys")
        with open(k, "wb") as f:
            f.write(keys.encode("latin1"))
        r = subprocess.run([RUN, os.path.join(self.d, "C.COM"), self.d, k, *self.opts, *tail.split()],
                           capture_output=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout.decode("latin1")

    def pop(self):
        p = os.path.join(self.d, "$$$.SUB")
        if not os.path.exists(p):
            return None
        with open(p, "rb") as f:
            b = f.read()
        rec, b = b[-128:], b[:-128]
        if b:
            with open(p, "wb") as f:
                f.write(b)
        else:
            os.remove(p)
        self.assertEqual(rec[rec[0] + 1], 0)
        return rec[1:rec[0] + 1].decode()

    def go(self, tail, keys):
        """C, then what it leaves in $$$.SUB; keys: one text for each time C
        starts. Returns C's last screen and the other programs' output."""
        keys = list(keys)
        scr, out = self.c(tail, keys.pop(0)), ""
        while (cmd := self.pop()) is not None:
            self.log.append(cmd)
            name, _, tail = cmd.partition(" ")
            if name == "C":
                scr = self.c(tail, keys.pop(0))
                continue
            r = subprocess.run([RUN, "-t", os.path.join(self.d, name + ".COM"), self.d, *tail.split()],
                               capture_output=True)
            out += r.stdout.decode("latin1")
        self.assertEqual(keys, [])
        return scr, out

    def test_menu(self):
        s = self.c("", "")
        self.assertIn("Work file:", s)
        self.assertIn("ompile", s)
        self.put("A.C", GOOD)
        s = self.c("a", "")
        self.assertIn("A.C", s)
        self.assertIn("7 lines", s)
        s = self.c("a", "e")
        self.assertIn("ESC then ZZ", s)
        self.assertIn("main(c, v)", s)
        self.assertIn("LEAVING THE EDITOR", self.c("a", "e:h\r"))
        self.assertIn("OOPS.C has two", self.c("a", "h   "))
        self.assertIn("Work file:", self.c("a", "h    "))
        self.assertIn("main(c, v)", self.c("a", "e:h\r\x1b"))

    def test_edit(self):
        s = self.c("new", "eiint x;\x1bZZ")
        self.assertIn("written", s)
        self.assertIn("NEW.C", s)
        self.assertEqual(self.get("NEW.C"), "int x;\n")
        s = self.c("new", "eddiqq\x1b:q!\rs")      # dropped; S writes the old text
        self.assertEqual(self.get("NEW.C"), "int x;\n")
        s = self.c("", "eother\riint y;\x1b:w\r:q\rq")
        self.assertEqual(self.get("OTHER.C"), "int y;\n")
        self.assertIn("exit", s)
        s = self.c("new", "eix\x1b:q\r")
        self.assertIn("Not written", s)

    def test_params(self):
        self.put("A.C", GOOD)
        self.assertIn("Parameters: one two", self.c("a", "pone two\r"))
        self.assertNotIn("one two", self.c("a", "pone two\rwb\r"))

    def test_nocc(self):
        self.put("A.C", GOOD)
        if self.there("CC.COM"):
            os.remove(os.path.join(self.d, "CC.COM"))
        self.assertIn("CC.COM is not", self.c("a", "r"))
        self.assertFalse(self.there("$$$.SUB"))

    @unittest.skipUnless(os.path.exists(BDS), "needs refs/bdsc")
    def test_run(self):
        self.put("A.C", GOOD)
        s, out = self.go("a", ["pone\rr", "", " "])
        self.assertIn("hi 2 ONE", out)
        self.assertEqual([x.split()[0] for x in self.log], ["CC", "C", "CLINK", "A", "C"])
        self.assertIn("Work file:  A.C", s)
        self.log = []                               # again: not compiled anew
        s, out = self.go("A.C *3 5 TWO", [" r", " "])
        self.assertIn("hi 2 TWO", out)
        self.assertEqual([x.split()[0] for x in self.log], ["A", "C"])
        self.assertEqual(self.log[1], "C A.C *3 5 TWO")
        self.log = []                               # changed: compiled
        s, out = self.go("A.C *3 6 TWO", [" eohi\x1bdd:w\rZZr", "", " "])
        self.assertEqual([x.split()[0] for x in self.log], ["CC", "C", "CLINK", "A", "C"])

    @unittest.skipUnless(os.path.exists(BDS), "needs refs/bdsc")
    def test_compile(self):
        self.put("A.C", GOOD)
        s, _ = self.go("a", ["c", "", ""])
        self.assertIn("Compiled", s)
        self.assertEqual([x.split()[0] for x in self.log], ["CC", "C", "CLINK", "C"])

    @unittest.skipUnless(os.path.exists(BDS), "needs refs/bdsc")
    def test_errors(self):
        self.put("A.C", BAD)
        s, _ = self.go("a", ["r", ""])
        self.assertIn("Missing semicolon", _)
        self.assertIn("Undeclared identifier: n", s)
        self.assertRegex(s, r"8,\d+")
        self.assertFalse(self.there("A.COM"))
        p = self.get("PROGERRS.$$$")                # :cn; a line put in above
        self.assertEqual(p.count("\n"), 2)
        s = self.c("A.C *1 1", "Ox\x1b:cn\r")
        self.assertIn("Missing semicolon", s)
        self.assertRegex(s, r"10,\d+")
        s = self.c("A.C *1 1", "rm:cn\r:cn\rA;\x1bkcwi\x1bZZ")
        self.assertIn("Work file:", s)


@unittest.skipUnless(os.path.exists(RUN) and os.path.exists(COM), "needs build/c.com")
class Cide3(Cide):
    """The same on CP/M 3: one command line, handed to the CCP."""
    opts = ["-3"]

    def setUp(self):
        super().setUp()
        self.line = []

    def pop(self):
        self.assertFalse(self.there("$$$.SUB"))
        p = os.path.join(self.d, "CHAIN")
        if os.path.exists(p):
            with open(p) as f:
                t = f.read()
            os.remove(p)
            self.assertLess(len(t), 128)
            self.assertEqual(self.line, [])
            self.line = t.split("!")
        return self.line.pop(0) if self.line else None

    @unittest.skipUnless(os.path.exists(BDS), "needs refs/bdsc")
    def test_long(self):
        """The longest names and parameters still fit in the line."""
        self.put("LONGNAME.CPP", GOOD)
        self.go("longname.cpp", ["p" + "x" * 60 + "\rr", "", " "])
        self.assertIn("LONGNAME " + "X" * 34, self.log)


@unittest.skipUnless(os.path.exists(RUN) and os.path.exists(BDS), "needs refs/bdsc")
class Samples(unittest.TestCase):
    setUp, put, get, there = Cide.setUp, Cide.put, Cide.get, Cide.there

    """src/c: they compile and link; WC counts."""

    def test_samples(self):
        for f in sorted(os.listdir(os.path.join(ROOT, "src/c"))):
            n = f[:-2].upper()
            if not f.endswith(".c") or n == "OOPS":
                continue
            with open(os.path.join(ROOT, "src/c", f)) as h:
                self.put(n + ".C", h.read())
            out = ""
            for p in ("CC", "CLINK"):
                r = subprocess.run([RUN, "-t", os.path.join(self.d, p + ".COM"), self.d, n], capture_output=True)
                out += r.stdout.decode("latin1")
            self.assertTrue(self.there(n + ".COM"), out)
            self.assertEqual(self.get("PROGERRS.$$$") if self.there("PROGERRS.$$$") else "", "", out)
        self.put("T.TXT", "one two\nthree\n")
        r = subprocess.run([RUN, "-t", os.path.join(self.d, "WC.COM"), self.d, "T.TXT", "NO.TXT"], capture_output=True)
        self.assertRegex(r.stdout.decode(), r"2 +3 +14  T.TXT")
        self.assertIn("NO.TXT: not there", r.stdout.decode())


if __name__ == "__main__":
    unittest.main()
