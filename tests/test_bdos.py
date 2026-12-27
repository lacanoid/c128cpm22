"""DRI's PIP on ZSDOS as tools/zsys2asl.py makes it (tests/bdosrun.c). Skipped without refs/ or a C compiler."""

import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASL, P2BIN = (os.path.join(ROOT, "tools/bin", n) for n in ("asl", "p2bin"))
PIP = os.path.join(ROOT, "refs/cpm22bin/PIP.COM")
ZSDOS = os.path.join(ROOT, "refs/zsystem/zsdos/zsdos.z80")
CC = shutil.which("cc")


@unittest.skipUnless(CC and all(map(os.path.exists, (ASL, P2BIN, PIP, ZSDOS))),
                     "needs cc, asl, refs/")
class Bdos(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.TemporaryDirectory()
        d = cls.dir.name
        cls.run_ = os.path.join(d, "bdosrun")
        subprocess.run([CC, "-O1", "-w", "-o", cls.run_,
                        os.path.join(ROOT, "tests/bdosrun.c")], check=True)
        z = os.path.join(d, "zsdos.asm")
        subprocess.run([sys.executable, os.path.join(ROOT, "tools/zsys2asl.py"), "zsdos",
                        ZSDOS, ZSDOS.replace(".z80", ".lib"), z, "0DA00h"], check=True)
        subprocess.run([ASL, "-q", "-o", os.path.join(d, "z.p"), z], check=True)
        cls.zsdos = os.path.join(d, "z.bin")
        subprocess.run([P2BIN, "-q", "-l", "$00", "-r", "$DA00-$E7FF", os.path.join(d, "z.p"),
                        cls.zsdos], check=True)

    @classmethod
    def tearDownClass(cls):
        cls.dir.cleanup()

    def pip(self, tail):
        r = subprocess.run([self.run_, self.zsdos, PIP, tail], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertNotIn("CANNOT", r.stdout)
        files = {}
        for l in r.stdout.splitlines():
            w = l.rsplit(None, 2)
            if len(w) == 3 and l[:1].isdigit() and "." in l:
                files[w[0].replace(" ", "")] = (int(w[1]), w[2])
        self.assertFalse([n for n in files if "$$$" in n], r.stdout)
        return files

    def test_from_another_user_area(self):
        f = self.pip("X=X[G1]")
        self.assertEqual(f["0X."], f["1X."])
        self.assertEqual(f["1X."][0], 5)

    def test_two_extents(self):
        f = self.pip("NEW.TXT=BIG[G1V]")
        self.assertEqual(f["0NEW.TXT"], f["1BIG."])
        self.assertEqual(f["1BIG."][0], 200)

    def test_over_a_file(self):
        f = self.pip("Y.TXT=BIG[G1]")
        self.assertEqual(f["0Y.TXT"], f["1BIG."])

    def test_plain_and_joined(self):
        f = self.pip("Q=Y.TXT")
        self.assertEqual(f["0Q."], f["0Y.TXT"])
        self.assertEqual(self.pip("W=Y.TXT,X[G1]")["0W."][0], 8)


if __name__ == "__main__":
    unittest.main()
