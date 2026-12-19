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
    def test_put_get(self):
        d = cpm3d64.Disk(bytes(174848))
        for i in range(cpm3d64.DIRENT):
            d.put_dirent(i, b"\xe5" * 32)
        data = bytes((i * 13) & 0xFF for i in range(20000))     # 2 extents
        d.put("X.DAT", data)
        self.assertEqual(d.get("X.DAT")[:len(data)], data)
        d.put("X.DAT", b"short")                                 # replaced
        self.assertEqual(d.get("X.DAT")[:5], b"short")
        self.assertEqual(len(d.files()), 1)


@unittest.skipUnless(os.path.exists(DISK), "disks/28may87-1.d64 not there")
class CommodoreDisk(unittest.TestCase):
    def test_directory(self):
        d = cpm3d64.Disk(open(DISK, "rb").read())
        names = {n for _, n in d.files()}
        self.assertIn(b"CPM+    SYS", names)
        self.assertEqual(d.get("CCP.COM")[:1], b"\xc3")


if __name__ == "__main__":
    unittest.main()
