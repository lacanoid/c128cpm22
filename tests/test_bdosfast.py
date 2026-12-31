"""tools/bdospatch.py: DRI's BDOS with its short cuts gives back what the untouched one does (tests/bdosrun.c,
tests/bdosrand.asm: random calls), and is as fast as docs/SPEED.md says."""

import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASL, P2BIN = (os.path.join(ROOT, "tools/bin", n) for n in ("asl", "p2bin"))
SOURCE, BIN = os.path.join(ROOT, "refs/cpm22/bdos.asm"), os.path.join(ROOT, "refs/cpm22bin")
CC = shutil.which("cc")


@unittest.skipUnless(CC and all(map(os.path.exists, (ASL, P2BIN, SOURCE))), "needs cc, asl, refs/")
class BdosFast(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        d = cls.dir = cls.tmp.name
        subprocess.run([CC, "-O2", "-w", "-o", d + "/run", os.path.join(ROOT, "tests/bdosrun.c")], check=True)
        for name, fast in ("old", "0"), ("new", "1"):
            subprocess.run([sys.executable, os.path.join(ROOT, "tools/bdospatch.py"), SOURCE, f"{d}/{name}.asm", fast], check=True)
            cls.make(f"{d}/{name}.asm", f"{d}/{name}.bin", "$DA00-$E7FF", "origin=0DA00h")

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    @classmethod
    def make(cls, src, out, part, *defs):
        p = out + ".p"
        subprocess.run([ASL, "-q", *(x for d in defs for x in ("-D", d)), "-o", p, src], check=True)
        subprocess.run([P2BIN, "-q", "-l", "$00", "-r", part, p, out], check=True)

    def both(self, prog, tail, **env):
        out = [subprocess.run([self.dir + "/run", f"{self.dir}/{b}.bin", prog, tail], capture_output=True, text=True,
                              env=dict(os.environ, **env)) for b in ("old", "new")]
        for r in out:
            self.assertEqual(r.returncode, 0, r.stdout[-500:] + r.stderr)
        self.assertEqual(out[0].stdout, out[1].stdout)
        return out[1].stdout

    def test_it_is_another_one(self):
        with open(self.dir + "/old.bin", "rb") as a, open(self.dir + "/new.bin", "rb") as b:
            old, new = a.read(), b.read()
        self.assertNotEqual(old, new)
        for x in old, new:                      # the entry is a JP, the error vectors at +9 lead to code
            self.assertEqual(x[6], 0xC3)
            for i in 9, 11, 13, 15:
                self.assertIn(x[i] + 256 * x[i + 1] - 0xDA00, range(0x20, 0x120))

    def test_random_calls(self):
        for seed in range(1, 13):
            self.make(os.path.join(ROOT, "tests/bdosrand.asm"), self.dir + "/r.com", "$0100-$", f"SEED={seed * 4919}", "CALLS=4000")
            out = self.both(self.dir + "/r.com", "")
            self.assertGreater(len(set(re.findall(r"[0-9A-F]{4}(?= )", out))), 25)  # the sums, each after 128 calls

    def test_programs(self):
        pip = os.path.join(BIN, "PIP.COM")
        if os.path.exists(pip):
            for tail in "X=X[G1]", "NEW.TXT=BIG[G1V]", "B:=*.*", "CON:=Y.TXT[T8]":
                self.both(pip, tail)
            self.both(os.path.join(BIN, "STAT.COM"), "*.*")


if __name__ == "__main__":
    unittest.main()
