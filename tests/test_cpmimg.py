"""Tests for tools/cpmimg.c, against the Python image code (mkd64.py's
Cpm1581, cpm3d64.py). Skipped when there is no C compiler."""

import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, os.path.join(ROOT, "tools"))
import cpm3d64  # noqa: E402
import mkd64  # noqa: E402

CC = shutil.which(os.environ.get("CC", "cc"))


def data(n, k=13):
    return bytes((i * k + i // 256) & 0xFF for i in range(n))


@unittest.skipUnless(CC, "no C compiler")
class CpmImg(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        cls.exe = os.path.join(cls.tmp, "cpmimg")
        subprocess.run([CC, "-std=c99", "-Wall", "-Werror", "-O2", "-o", cls.exe,
                        os.path.join(ROOT, "tools", "cpmimg.c")], check=True)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp)

    def run_(self, *args, ok=True):
        r = subprocess.run([self.exe, *args], cwd=self.tmp, capture_output=True, text=True)
        if ok:
            self.assertEqual(r.returncode, 0, r.stderr)
        return r

    def host(self, name, content):
        p = os.path.join(self.tmp, name)
        open(p, "wb").write(content)
        return p

    def read(self, name):
        return open(os.path.join(self.tmp, name), "rb").read()

    def roundtrip(self, image, *fmt):
        img = os.path.join(self.tmp, image)
        self.run_(img, "format", *fmt, "TEST")
        sizes = {"A.DAT": 0, "B.DAT": 1, "C.DAT": 128, "D.DAT": 16384,
                 "E.DAT": 16385, "F.DAT": 70000}
        for n, size in sizes.items():
            self.run_(img, "put", self.host(n.lower(), data(size, len(n) + size % 7)))
        self.run_(img, "put", "-u", "3", self.host("u3.txt", b"user three\n"))
        out = self.run_(img, "dir").stdout
        self.assertIn(" 3:U3.TXT", out)
        self.assertIn("7 files", out)
        for n, size in sizes.items():
            os.remove(os.path.join(self.tmp, n.lower()))
        self.run_(img, "get", "*.DAT")
        for n, size in sizes.items():
            got = self.read(n.lower())
            self.assertEqual(len(got), (size + 127) // 128 * 128, n)
            self.assertEqual(got[:size], data(size, len(n) + size % 7), n)
        self.run_(img, "get", "-t", "3:U3.TXT")
        self.assertEqual(self.read("u3.txt"), b"user three\n")
        self.run_(img, "era", "F.DAT")
        self.run_(img, "get", "F.DAT", ok=False)
        self.run_(img, "put", self.host("f.dat", b"again"))      # reuses the blocks
        self.run_(img, "get", "F.DAT")
        self.assertEqual(self.read("f.dat")[:5], b"again")
        return img

    def test_ours_1581_with_mkd64(self):
        img = self.roundtrip("ours.d81")
        i = mkd64.Image("d81")
        i.data = bytearray(open(img, "rb").read())
        c = mkd64.Cpm1581.load(i)
        self.assertEqual(c.read_file("E.DAT")[:16385], data(16385, 5 + 16385 % 7))
        # and a disk mkd64 made reads in cpmimg
        i = mkd64.Image("d81")
        i.format("X", "01")
        c = mkd64.Cpm1581(i)
        c.add_file("HELLO.COM", data(3000))
        c.finish()
        i.finish("X", "01")
        p = os.path.join(self.tmp, "mk.d81")
        open(p, "wb").write(i.data)
        self.assertIn("1581, this CP/M 2.2", self.run_(p, "dir").stdout)
        self.run_(p, "get", "HELLO.COM")
        self.assertEqual(self.read("hello.com")[:3000], data(3000))

    def test_cpm3_1581(self):
        img = self.roundtrip("cpm3.d81", "-3")
        self.assertIn("1581, C128 CP/M 3", self.run_(img, "dir").stdout)
        raw = open(img, "rb").read()
        # the CP/M directory is on DOS track 1, sector 0 on
        self.assertEqual(raw[1:12], b"A       DAT")
        # the CBM header on 40/0 is kept, 40/20 on is CP/M's
        o = 39 * 40 * 256
        self.assertEqual(raw[o + 2], 0x44)

    def check_gcr(self, image):
        img = self.roundtrip(image)
        d = cpm3d64.Disk(open(img, "rb").read())
        self.assertEqual(d.get("F.DAT")[:5], b"again")
        self.assertEqual(d.get("E.DAT")[:16385], data(16385, 5 + 16385 % 7))
        d.put("PY.DAT", data(5000, 3))
        open(img, "wb").write(d.data)
        self.run_(img, "get", "PY.DAT")
        self.assertEqual(self.read("py.dat")[:5000], data(5000, 3))

    def test_cpm3_1541(self):
        self.check_gcr("g.d64")

    def test_cpm3_1571(self):
        self.check_gcr("g.d71")

    def test_full_disk(self):
        img = os.path.join(self.tmp, "full.d64")
        self.run_(img, "format")
        r = self.run_(img, "put", self.host("big.dat", bytes(200 * 1024)), ok=False)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("disk full", r.stderr)

    def test_bad_name(self):
        img = os.path.join(self.tmp, "n.d64")
        self.run_(img, "format")
        r = self.run_(img, "put", self.host("toolongname.dat", b"x"), ok=False)
        self.assertIn("not a CP/M name", r.stderr)


if __name__ == "__main__":
    unittest.main()
