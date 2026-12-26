"""tools/mktris.py: without our changes the source assembles to the
author's own CPMTRIS.COM, so the changes are all there is between them."""
import os
import subprocess
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASL = os.path.join(ROOT, "tools/bin/asl")
REF = os.path.join(ROOT, "refs/cpmtris/cpmtris.com")


@unittest.skipUnless(os.path.exists(ASL) and os.path.exists(REF), "no asl or refs/")
class Tris(unittest.TestCase):
    def build(self, *args):
        with tempfile.TemporaryDirectory() as d:
            s, p, c = (os.path.join(d, "t." + x) for x in ("z80", "p", "com"))
            for cmd in (["python3", "tools/mktris.py", *args, s],
                        [ASL, "-q", "-o", p, s],
                        [ASL[:-3] + "p2bin", "-q", "-r", "$0100-$", p, c]):
                subprocess.run(cmd, cwd=ROOT, check=True, capture_output=True)
            return open(c, "rb").read()

    def test_plain(self):
        self.assertEqual(self.build("--plain"), open(REF, "rb").read())

    def test_patch_area(self):
        d = self.build()        # its entries at 0180h and 0183h stay put
        self.assertEqual((d[0x80], d[0x83], d[0x86]), (0xC3, 0xC3, 0xC3))


if __name__ == "__main__":
    unittest.main()
