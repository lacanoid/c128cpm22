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


class D81(unittest.TestCase):
    def setUp(self):
        self.extra = bytes(30 * 256)                     # 30 sectors
        self.img = mkd64.build("t.d81", boot_sector(), self.extra, "CPM22", "22")

    def test_size(self):
        self.assertEqual(len(self.img.data), 819200)

    def test_boot_sector(self):
        s = self.img.read(1, 0)
        self.assertEqual(s[:3], b"CBM")
        self.assertEqual(s[6], 30, "track 1 holds up to 39 extra sectors")

    def test_header(self):
        h = self.img.read(40, 0)
        self.assertEqual(h[0:3], bytes([40, 3, 0x44]))
        self.assertEqual(h[0x04:0x09], b"CPM22")
        self.assertEqual(h[0x09:0x14], b"\xA0" * 11)
        self.assertEqual(h[0x16:0x18], b"22")
        self.assertEqual(h[0x19:0x1B], b"3D")

    def test_bam(self):
        b1, b2 = self.img.read(40, 1), self.img.read(40, 2)
        self.assertEqual(b1[0:6], bytes([40, 2, 0x44, 0xBB]) + b"22")
        self.assertEqual(b2[0:6], bytes([0, 0xFF, 0x44, 0xBB]) + b"22")
        entry = lambda t: (b1 if t <= 40 else b2)[0x10 + 6 * ((t - 1) % 40):][:6]
        # track 1: sectors 0..30 used, 9 free
        self.assertEqual(entry(1)[0], 9)
        bits = int.from_bytes(entry(1)[1:6], "little")
        self.assertEqual(bits, ((1 << 40) - 1) & ~((1 << 31) - 1))
        # track 40: header, two BAM sectors, first dir sector
        self.assertEqual(entry(40)[0], 36)
        self.assertEqual(entry(40)[1], 0xF0)
        self.assertEqual(entry(80), bytes([40, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF]))
        # BLOCKS FREE leaves out track 40: 3160 on a blank disk
        total = sum(entry(t)[0] for t in range(1, 81) if t != 40)
        self.assertEqual(total, 3160 - 31)

    def test_directory(self):
        self.assertEqual(self.img.read(40, 3)[:2], bytes([0, 0xFF]))

    def test_too_many_extra(self):
        with self.assertRaises(SystemExit):
            mkd64.build("t.d81", boot_sector(), bytes(40 * 256), "X", "00")


class Prg(unittest.TestCase):
    """--prg: a PRG file in the directory, its sector chain and BAM."""

    def chain(self, img, t, s):
        out = b""
        while True:
            sec = img.read(t, s)
            if sec[0] == 0:
                return out + sec[2:sec[1] + 1]
            out += sec[2:]
            t, s = sec[0], sec[1]

    def check(self, kind, dirts):
        data = bytes([0x00, 0xCA]) + bytes(i & 0xFF for i in range(600))
        img = mkd64.build("t." + kind, boot_sector(), b"", "X", "00",
                          [("CPM22.SYS", data), ("B", b"\x01\x08")])
        d = img.read(*dirts)
        self.assertEqual(d[2], 0x82, "PRG, closed")
        self.assertEqual(d[5:14], b"CPM22.SYS")
        self.assertEqual(d[14:21], b"\xA0" * 7)
        self.assertEqual(d[30:32], bytes([3, 0]), "602 bytes = 3 blocks")
        self.assertEqual(self.chain(img, d[3], d[4]), data)
        self.assertEqual(d[32 + 2], 0x82, "second file in slot 1")
        self.assertEqual(self.chain(img, d[35], d[36]), b"\x01\x08")
        for t, s in [(d[3], d[4]), (d[35], d[36])]:
            self.assertIn((t, s), img.used)
            self.assertNotEqual(t, img.dirtrack)
        return img

    def test_d64(self):
        img = self.check("d64", (18, 1))
        bam = img.read(18, 0)
        self.assertEqual(bam[4 * 17], 21 - 4, "3 + 1 blocks on track 17")

    def test_d81(self):
        img = self.check("d81", (40, 3))
        bam = img.read(40, 1)
        self.assertEqual(bam[0x10 + 6 * 38], 40 - 4, "3 + 1 blocks on track 39")

    def test_directory_full(self):
        with self.assertRaises(SystemExit):
            mkd64.build("t.d64", boot_sector(), b"", "X", "00",
                        [(f"F{i}", b"\0\0") for i in range(9)])


class Errors(unittest.TestCase):
    def test_bad_signature(self):
        with self.assertRaises(SystemExit):
            mkd64.build("t.d64", b"XYZ", b"", "X", "00")

    def test_too_many_extra(self):
        with self.assertRaises(SystemExit):
            mkd64.build("t.d64", boot_sector(), bytes(21 * 256), "X", "00")


if __name__ == "__main__":
    unittest.main()
