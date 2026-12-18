"""Tests for tools/mkd64.py (standard library only: python3 -m unittest)."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
import mkd64  # noqa: E402


def boot_sector():
    hdr = b"CBM" + bytes([0x00, 0x30, 0x00, 0x00]) + b"TEST\0" + b"\0"
    return hdr + bytes([0x60])  # RTS


class D64(unittest.TestCase):
    def setUp(self):
        self.extra = bytes(range(256)) + b"\x55" * 10   # 2 sectors
        self.img = mkd64.build("t.d64", boot_sector(), self.extra, "CPM22", "22")

    def test_size(self):
        self.assertEqual(len(self.img.data), 174848)

    def test_boot_sector(self):
        s = self.img.read(1, 0)
        self.assertEqual(s[:3], b"CBM")
        self.assertEqual(s[3:6], bytes([0x00, 0x30, 0x00]))
        self.assertEqual(s[6], 2, "extra-sector count patched")

    def test_extra_sectors(self):
        self.assertEqual(self.img.read(1, 1), bytes(range(256)))
        self.assertEqual(self.img.read(1, 2)[:10], b"\x55" * 10)
        self.assertEqual(self.img.read(1, 2)[10:], bytes(246))

    def test_bam(self):
        bam = self.img.read(18, 0)
        self.assertEqual(bam[0:4], bytes([18, 1, 0x41, 0]))
        # track 1: sectors 0..2 used, 18 free
        self.assertEqual(bam[4], 18)
        bits = bam[5] | bam[6] << 8 | bam[7] << 16
        self.assertEqual(bits & 0b111, 0)
        self.assertEqual(bits >> 3, (1 << 18) - 1)
        # track 18: BAM and first dir sector used
        self.assertEqual(bam[4 * 18], 17)
        # free blocks: 683 total, minus 3 on track 1, minus 2 on track 18,
        # and CBM DOS does not count track 18 in BLOCKS FREE
        total = sum(bam[4 * t] for t in range(1, 36) if t != 18)
        self.assertEqual(total, 664 - 3)
        self.assertEqual(bam[0x90:0x95], b"CPM22")
        self.assertEqual(bam[0xA2:0xA4], b"22")
        self.assertEqual(bam[0xA5:0xA7], b"2A")

    def test_directory(self):
        self.assertEqual(self.img.read(18, 1)[:2], bytes([0, 0xFF]))


class D71(unittest.TestCase):
    def setUp(self):
        self.img = mkd64.build("t.d71", boot_sector(), b"", "CPM22", "22")

    def test_size(self):
        self.assertEqual(len(self.img.data), 349696)

    def test_double_sided_bam(self):
        bam = self.img.read(18, 0)
        self.assertEqual(bam[3], 0x80)
        self.assertEqual(bam[0xDD + (53 - 36)], 0, "track 53 reserved")
        self.assertEqual(bam[0xDD + (36 - 36)], 21, "track 36 free")
        side2 = self.img.read(53, 0)
        self.assertEqual(side2[0:3], bytes([0xFF, 0xFF, 0x1F]))


class Errors(unittest.TestCase):
    def test_bad_signature(self):
        with self.assertRaises(SystemExit):
            mkd64.build("t.d64", b"XYZ", b"", "X", "00")

    def test_too_many_extra(self):
        with self.assertRaises(SystemExit):
            mkd64.build("t.d64", boot_sector(), bytes(21 * 256), "X", "00")


if __name__ == "__main__":
    unittest.main()
