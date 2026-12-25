"""tools/mkspr.py against the .SPR files DRI's own LINK made."""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import mkspr  # noqa: E402

DRI = [os.path.join(ROOT, *p) for p in (
    ("refs", "c128cpm", "cpm", "bnkbdos3.spr"), ("refs", "c128cpm", "cpm", "resbdos3.spr"),
    ("build", "cpm3ref", "BNKBIOS3.SPR"))]


class MkSpr(unittest.TestCase):
    def test_small(self):
        spr = mkspr.make(b"\xc3\x03\x00\x21\x24\xfe", b"\xc3\x03\x01\x21\x24\xff", 3)
        self.assertEqual(len(spr), 384)
        self.assertEqual((spr[1], spr[2], spr[10]), (6, 0, 3))
        self.assertEqual(spr[262], 0b00100100)

    def test_not_a_page_apart(self):
        with self.assertRaises(ValueError):
            mkspr.make(b"\x00\x10", b"\x00\x12")

    def test_dri(self):
        found = [f for f in DRI if os.path.exists(f)]
        if not found:
            self.skipTest("needs refs/c128cpm")
        for f in found:
            with open(f, "rb") as h:
                want = h.read()
            got = mkspr.make(*mkspr.split(want))
            n = 256 + want[1] + (want[2] << 8) + (want[1] + (want[2] << 8) + 7) // 8
            self.assertEqual(got[:n], want[:n], f)


if __name__ == "__main__":
    unittest.main()
