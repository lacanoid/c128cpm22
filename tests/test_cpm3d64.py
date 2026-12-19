"""Tests for tools/cpm3d64.py (C128 CP/M 3 1541 format)."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
import cpm3d64  # noqa: E402

DISK = os.path.join(os.path.dirname(__file__), "..", "disks", "28may87-1.d64")


class Layout(unittest.TestCase):
    def test_680_distinct_sectors(self):
        self.assertEqual(len(cpm3d64.OFS), 680)
        self.assertEqual(len(set(cpm3d64.OFS)), 680)

    def test_skips_boot_and_bam(self):
        ofs = set(cpm3d64.OFS)
        t18 = sum(cpm3d64.spt(t) for t in range(1, 18)) * 256
        for o in (0, 5 * 256, t18):         # 1/0, 1/5, 18/0
            self.assertNotIn(o, ofs)

    def test_skew(self):
        self.assertEqual(cpm3d64.OFS[0], 10 * 256)   # track 1, position 2
        self.assertEqual(cpm3d64.OFS[1], 15 * 256)


class RoundTrip(unittest.TestCase):
    def check(self, size, n):
        d = cpm3d64.Disk(bytes(size))
        for i in range(d.dirent_n):
            d.put_dirent(i, b"\xe5" * 32)
        data = bytes((i * 13) & 0xFF for i in range(n))
        d.put("X.DAT", data)
        self.assertEqual(d.get("X.DAT")[:len(data)], data)
        self.assertEqual(len(d.get("X.DAT")), (n + 127) // 128 * 128)
        d.put("X.DAT", b"short")                                 # replaced
        self.assertEqual(d.get("X.DAT")[:5], b"short")
        self.assertEqual(len(d.files()), 1)

    def test_put_get(self):
        self.check(174848, 20000)       # .d64, 2 extents

    def test_put_get_d71(self):
        for n in (100, 16384, 16385, 32768, 40000, 300000):  # EXM 1
            self.check(349696, n)

    def test_d71_sides(self):
        ofs = cpm3d64.offsets(2)
        self.assertEqual(len(set(ofs)), 1360)
        side1 = sum(cpm3d64.spt(t) for t in range(1, 36)) * 256
        self.assertEqual(ofs[680], side1 + 10 * 256)   # track 36, pos. 2


@unittest.skipUnless(os.path.exists(DISK), "disks/28may87-1.d64 not there")
class CommodoreDisk(unittest.TestCase):
    def test_directory(self):
        d = cpm3d64.Disk(open(DISK, "rb").read())
        names = {n for _, n in d.files()}
        self.assertIn(b"CPM+    SYS", names)
        self.assertEqual(d.get("CCP.COM")[:1], b"\xc3")


D71 = os.path.join(os.path.dirname(__file__), "..", "refs", "c128cpm",
                   "releases", "cpm+128.d71")


@unittest.skipUnless(os.path.exists(D71), "refs/c128cpm not fetched")
class CommodoreD71(unittest.TestCase):
    def test_both_sides(self):
        d = cpm3d64.Disk(open(D71, "rb").read())
        h = d.get("HELP.HLP")           # runs onto side 1
        self.assertEqual(len(h), (256 + 256 + 128 + 22) * 128)
        self.assertIn(b"CP/M", h[:2000])


if __name__ == "__main__":
    unittest.main()
