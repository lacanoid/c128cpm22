"""DUP.COM (src/test/cpm/dup.hz) on the host (tests/z80run.c with D8, D9: drives that take only what BIOS8502 takes):
copying with two drives and with one, with a RAM disk and without, new disks against tools/mkd64.py's and cpmimg's."""

import os
import random
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import mkd64  # noqa: E402

DUP, CPMIMG = (os.path.join(ROOT, "build", n) for n in ("dup.com", "cpmimg"))
SIZE = {"d64": 174848, "d71": 349696, "d81": 819200}


def readf(name):
    with open(name, "rb") as f:
        return f.read()


def writef(name, data):
    with open(name, "wb") as f:
        f.write(data)


def disk(kind, seed):
    """A disk full of noise, with a header the DOS would know."""
    im = mkd64.Image(kind)
    im.data[:] = random.Random(seed).randbytes(len(im.data))
    im.format("NOISE%d" % seed, "%02d" % seed)
    im.finish("NOISE%d" % seed, "%02d" % seed)
    return bytes(im.data)


def ours():
    im = mkd64.Image("d81")
    im.format("OURS", "00")
    mkd64.Cpm1581(im)
    im.finish("OURS", "00")
    return bytes(im.data)


@unittest.skipUnless(os.path.exists(DUP) and shutil.which("cc"), "needs build/dup.com and cc")
class Dup(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.run_ = os.path.join(cls.tmp.name, "z80run")
        subprocess.run(["cc", "-O2", "-w", "-o", cls.run_, os.path.join(ROOT, "tests/z80run.c")], check=True)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def dup(self, args, keys=b"", env=None, **disks):
        """-> what is on the screen, and the disks afterwards"""
        with tempfile.TemporaryDirectory() as d:
            e = dict(os.environ, Z80MAX="60000000000", **(env or {}))
            for n, data in disks.items():
                e[n] = os.path.join(d, n)
                writef(e[n], data)
            writef(d + "/keys", keys)
            p = subprocess.run([self.run_, DUP, d, d + "/keys"] + args.split(), env=e, capture_output=True)
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertFalse(os.path.exists(d + "/DUP.$$$"))
            return p.stdout.decode("latin-1"), {n: readf(e[n]) for n in disks}

    def test_copy_two_drives(self):
        for kind in SIZE:
            a, b = disk(kind, 1), disk(kind, 2)
            out, d = self.dup("COPY A: B:", b"Y", D8=a, D9=b)
            self.assertIn("Copied.", out)
            self.assertEqual(d["D9"], a, kind)
            self.assertEqual(d["D8"], a)
        out, d = self.dup("COPY 9 8", b"Y", D8=b, D9=a)
        self.assertEqual(d["D8"], a)

    def test_no_means_no(self):
        a, b = disk("d81", 1), disk("d81", 2)
        for keys, cmd in ((b"N", "COPY A: B:"), (b"N", "FORMAT B:"), (b"\x03", "COPY A: B:")):
            out, d = self.dup(cmd, keys, D8=a, D9=b)
            self.assertEqual(d["D9"], b)

    def test_other_kind(self):
        a, b = disk("d81", 1), disk("d71", 2)
        out, d = self.dup("COPY A: B:", b"Y", D8=a, D9=b)
        self.assertIn("not of the same kind", out)
        self.assertEqual(d["D9"], b)

    def test_copy_to_unformatted(self):
        a = disk("d81", 1)
        out, d = self.dup("COPY A: B:", b"Y", {"FMT": str(SIZE["d81"])}, D8=a, D9=b"x")
        self.assertIn("Copied.", out)
        self.assertEqual(d["D9"], a)

    def test_stop(self):
        a, b = disk("d81", 1), disk("d81", 2)
        out, d = self.dup("COPY A: B:", b"Y\x03", D8=a, D9=b)
        self.assertIn("Stopped.", out)

    def one_drive(self, kind, rounds, env):
        a, b = disk(kind, 1), disk(kind, 2)
        out, d = self.dup("COPY A: A:", b"\r\xfe\r" + b"\xfe\r\xfe\r" * (rounds - 1), env, D8=a, D8B=b)
        self.assertIn("Copied.", out)
        self.assertIn("exit", out)
        self.assertEqual(sorted(d.values()), sorted([a, a]), kind)

    def test_one_drive_big_ram_disk(self):
        for kind in SIZE:
            self.one_drive(kind, 1, {"DRAM": "8000"})

    def test_one_drive_small_ram_disk(self):
        # 3000 records: 375K. The buffers are whole ones, so a little less a round; from the third
        # on the copy has the source's header, and DUP asks
        a, b = disk("d81", 1), disk("d81", 2)
        out, d = self.dup("COPY A: A:", b"\r\xfe\r" + b"\xfe\r\xfe\r" + b"\xfe\r\xfe\rY", {"DRAM": "3000"}, D8=a, D8B=b)
        self.assertIn("Copied.", out)
        self.assertEqual(sorted(d.values()), [a, a])

    def test_one_drive_no_ram_disk(self):
        a, b = disk("d64", 1), disk("d64", 2)
        keys = b"\r\xfe\r" + b"\xfe\r\xfe\r" * 2 + b"\xfe\r\xfe\rY" * 20
        out, d = self.dup("COPY A: A:", keys, D8=a, D8B=b)
        self.assertIn("Copied.", out)
        self.assertEqual(sorted(d.values()), [a, a])

    def test_wrong_disk(self):
        a, b = disk("d81", 1), disk("d81", 2)
        # the target is not taken for the source, nor the source for the target
        out, d = self.dup("COPY A: A:", b"\r\rN\xfe\r\r\xfe\r\xfe\r" + b"\xfe\r\xfe\rY", {"DRAM": "3000"}, D8=a, D8B=b)
        self.assertIn("Copied.", out)
        self.assertEqual(sorted(d.values()), [a, a])

    def test_verify(self):
        a = disk("d71", 1)
        self.assertIn("All of it can be read", self.dup("VERIFY A:", D8=a)[0])
        out = self.dup("VERIFY 8", env={"BAD": "40"}, D8=a)[0]
        self.assertIn("Can't read track 40, sector 0", out)
        self.assertIn("1 sectors are bad", out)

    def test_compare(self):
        a = disk("d81", 1)
        self.assertIn("The two are the same", self.dup("COMPARE A: B:", D8=a, D9=a)[0])
        b = bytearray(a)
        b[(50 * 40 + 7) * 256 + 255] ^= 1
        self.assertIn("Different: track 51, sector 7", self.dup("COMPARE A: B:", D8=a, D9=bytes(b))[0])

    def files(self, data, kind):
        """What cpmimg can do with the disk"""
        with tempfile.TemporaryDirectory() as d:
            f = d + "/x." + kind
            writef(f, data)
            writef(d + "/HELLO.TXT", b"hello" * 5000)
            subprocess.run([CPMIMG, f, "put", d + "/HELLO.TXT"], check=True, capture_output=True, cwd=d)
            out = subprocess.run([CPMIMG, f, "dir"], check=True, capture_output=True, cwd=d).stdout.decode()
            return out

    @unittest.skipUnless(os.path.exists(CPMIMG), "needs build/cpmimg")
    def test_format(self):
        def new(kind, *how):
            with tempfile.TemporaryDirectory() as d:
                f = d + "/n." + kind
                subprocess.run([CPMIMG, f, "format"] + list(how), check=True, capture_output=True)
                return readf(f)
        for kind, cmd, how in (("d81", "FORMAT B: WORK", ()), ("d81", "FORMAT B: [3] WORK", ("-3",)), ("d71", "FORMAT B: WORK", ())):
            for before in (b"x", disk(kind, 3)):
                out, d = self.dup(cmd, b"Y", {"FMT": str(SIZE[kind])}, D8=disk("d81", 1), D9=before)
                self.assertIn("Formatted.", out)
                got, want = d["D9"], new(kind, *how)
                self.assertIn(b"WORK\xa0\xa0", got)
                self.assertIn("HELLO", self.files(got, kind))
                self.assertEqual(self.files(got, kind).splitlines()[1:], self.files(want, kind).splitlines()[1:])
                if kind == "d81":                       # the block map and the partitions
                    o = 39 * 10240 + 256
                    self.assertEqual(got[o + 16:o + 256], want[o + 16:o + 256])
                    self.assertEqual(got[o + 272:o + 512], want[o + 272:o + 512])
                    if not how:
                        self.assertEqual(got[o + 512:o + 576], want[o + 512:o + 576])

    def test_system(self):
        a, b = bytearray(ours()), bytearray(ours())
        rnd = random.Random(5)
        for lo, hi in ((0, 80), (39 * 40 + 20, 39 * 40 + 40)):
            a[lo * 256:hi * 256] = rnd.randbytes((hi - lo) * 256)
        a[:3] = b"CBM"
        # a system disk's directory: its CBM files come before the CP/M areas
        at = (39 * 40 + 3) * 256
        a[at + 98:at + 128] = a[at + 2:at + 32]
        a[at + 2:at + 32] = b"\x82\x01\x01CPM".ljust(30, b"\xa0")
        b[90000:90100] = b"f" * 100
        out, d = self.dup("SYSTEM A: B:", D8=bytes(a), D9=bytes(b))
        self.assertIn("starts CP/M now", out)
        got = d["D9"]
        self.assertEqual(got[:20480], a[:20480])
        self.assertEqual(got[39 * 10240:40 * 10240], a[39 * 10240:40 * 10240])
        self.assertEqual(got[20480:39 * 10240], b[20480:39 * 10240])
        self.assertEqual(got[40 * 10240:], b[40 * 10240:])
        out, d = self.dup("SYSTEM A: B:", D8=bytes(a), D9=disk("d81", 2))
        self.assertIn("Only for 1581", out)
        a[at + 3] = 77                                  # CP/M 3: CPM3.SYS lies in the CP/M area
        self.assertIn("DUP COPY for", self.dup("SYSTEM A: B:", D8=bytes(a), D9=bytes(b))[0])
        self.assertIn("no system", self.dup("SYSTEM A: B:", D8=ours(), D9=bytes(b))[0])

    def test_words(self):
        for args in "", "COPY", "COPY A:", "COPY A: 31", "WHAT A:", "VERIFY 7":
            self.assertIn("DUP COPY A: B:", self.dup(args, D8=b"x")[0], args)
        self.assertIn("Only drives A:", self.dup("VERIFY C:", D8=b"x")[0])


if __name__ == "__main__":
    unittest.main()
