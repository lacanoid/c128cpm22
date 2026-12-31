"""GSX.SYS and GSX.COM, our core and loader (src/gsx), on a host Z80: a program draws
through BDOS call 115, once started by GSX.COM and once with the loader in front of it."""
import os
import random
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gsxcalls import OPEN  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILD = os.path.join(ROOT, "build")
FILES = {"GSX.COM": "gsx.com", "GSX.SYS": "gsx.sys", "DDC128.PRL": "ddc128.prl"}


def program(calls, tail=b""):
    """a .COM that makes GSX calls: (function, points, numbers). It keeps 0006h, the command line and
    the answers in memory: -> the bytes, where each call's arrays are"""
    code = b"\x2a\x06\x00\x22\xf0\x02"                               # LD HL,(6); LD (02F0h),HL
    code += b"\x21\x5c\x00\x11\x00\x04\x01\xa4\x00\xed\xb0"             # 005Ch-00FFh to 0400h
    body, blocks, mem = b"", [], 0x500
    for fn, pts, ints in calls:
        flat = [v for p in pts for v in p]
        parts = [[fn, len(pts), 0, len(ints)] + [0] * 8, ints + [0], flat + [0], [0x5555] * 60, [0x5555] * 24]
        at, where = mem + len(body) + 10, []
        for p in parts:
            where.append(at)
            at += 2 * len(p)
        code += b"\x11" + struct.pack("<H", mem + len(body)) + b"\x0e\x73\xcd\x05\x00"
        blocks.append(where)
        body += struct.pack("<5H", *where) + b"".join(struct.pack("<%dH" % len(p), *[v & 0xFFFF for v in p]) for p in parts)
    code += b"\xc9"                                                 # RET: a warm boot
    assert len(code) < 0x1F0
    return code.ljust(mem - 0x100, b"\0") + body + tail, blocks


class Ran:
    def __init__(self, folder, com, args=()):
        dump = os.path.join(folder, "DUMP")
        if os.path.exists(dump):
            os.remove(dump)
        keys = os.path.join(folder, "KEYS")
        open(keys, "wb").close()
        r = subprocess.run([os.path.join(BUILD, "z80run"), os.path.join(folder, com), folder, keys, "-v"] + list(args),
                           capture_output=True, env=dict(os.environ, Z80DUMP=dump), timeout=60)
        self.said = r.stdout.decode("latin1")
        if r.returncode:
            raise RuntimeError(self.said[-400:] + r.stderr.decode("latin1"))
        with open(dump, "rb") as f:
            d = f.read()
        self.vdc, self.m = d[:65536], d[65536:]

    def answers(self, blocks):
        out = []
        for w in blocks:
            c = struct.unpack_from("<5H", self.m, w[0])
            out.append((c[1], list(struct.unpack_from("<%dH" % (2 * c[2]), self.m, w[4])),
                        list(struct.unpack_from("<%dH" % c[4], self.m, w[3]))))
        return out

    @property
    def top(self):
        return struct.unpack_from("<H", self.m, 0x2F0)[0]


def some_calls():
    rnd = random.Random(5)
    p = lambda: (rnd.randrange(32768), rnd.randrange(32768))
    calls = [OPEN]
    for i in range(6):
        calls += [(17, [], [1 + i]), (6, [p(), p(), p()], [])]
    return calls + [(8, [(2000, 30000)], [ord(c) for c in "Hello"]), (12, [(0, 2500)], []), (6, [(0, 0), (32767, 32767)], [])]


@unittest.skipUnless(all(os.path.exists(os.path.join(BUILD, f)) for f in list(FILES.values()) + ["z80run"]), "make build/gsx.com first")
class Core(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.d)
        for n, f in FILES.items():
            shutil.copy(os.path.join(BUILD, f), os.path.join(self.d, n))

    def put(self, name, data):
        with open(os.path.join(self.d, name), "wb") as f:
            f.write(data)

    def test_a_program(self):
        com, blocks = program(some_calls())
        self.put("T.COM", com)
        r = Ran(self.d, "GSX.COM", ["T", "B:ONE.TXT", "TWO"])
        first = r.answers(blocks)
        self.assertEqual(first[0][2][:2], [639, 199])
        self.assertEqual(r.top & 0xFF, 0)
        self.assertGreater(0xDA00 - r.top, 0xE00)
        self.assertLessEqual(0xDA00 - r.top, 0x1200)                    # (the drawing is in bank 0)
        fcbs = r.m[0x400:0x4A4]
        self.assertEqual(fcbs[:12], b"\x02ONE     TXT")
        self.assertEqual(fcbs[16:28], b"\0TWO        ")
        self.assertEqual(fcbs[0x24:0x24 + 15], b"\x0e B:ONE.TXT TWO")
        self.assertTrue(any(r.vdc[0x4000:0x4000 + 16000]))
        # the same with the loader in front of it for good
        a = Ran(self.d, "GSX.COM", ["/A", "T"])
        self.assertIn("T.COM starts with GSX now", a.said)
        with open(os.path.join(self.d, "T.BAK"), "rb") as f:
            self.assertEqual(f.read()[:len(com)], com)
        s = Ran(self.d, "T.COM")
        self.assertEqual(s.vdc, r.vdc)
        self.assertEqual(s.answers(blocks), first)
        self.assertEqual(s.top, r.top)

    def test_points(self):
        """a point goes to the device's and comes back as the first number that means it"""
        calls = [OPEN, (12, [(0, 2500)], [])]
        com, blocks = program(calls)
        self.put("T.COM", com)
        got = Ran(self.d, "GSX.COM", ["T"]).answers(blocks)[1]
        self.assertEqual(got[0], 1)
        for v, n in zip(got[1], (640, 200) * 2):
            p = v * n >> 15
            self.assertEqual(v, -(-p * 32768 // n))

    def test_window(self):
        """function 131: a part of the picture fills the screen. Points outside of it are not drawn, sizes stay"""
        rnd = random.Random(9)
        for n in range(4):
            corner = (rnd.randrange(32769 - (32768 >> n)), rnd.randrange(32769 - (32768 >> n)))
            seen = [(corner[0] + rnd.randrange(32768 >> n), corner[1] + rnd.randrange(32768 >> n)) for _ in range(30)]
            spots = seen + [(rnd.randrange(32768), rnd.randrange(32768)) for _ in range(30)]
            com, blocks = program([OPEN, (131, [corner], [n]), (18, [], [1]), (20, [], [7]), (12, [(0, 2500)], []), (7, spots, [])])
            self.put("T.COM", com)
            r = Ran(self.d, "GSX.COM", ["T"])
            got = r.answers(blocks)
            self.assertEqual((got[1][2], got[4][1][:2]), ([1], [717, 2294]))
            dev = lambda p: ((p[0] * (640 << n) >> 15) - (corner[0] * (640 << n) >> 15), 199 - (p[1] * (200 << n) >> 15) + (corner[1] * (200 << n) >> 15))
            want = {(x, y) for x, y in map(dev, spots) if 0 <= x < 640 and 0 <= y < 200}
            self.assertGreaterEqual(len(want), 28)
            lit = {(x, y) for y in range(200) for x in range(640) if r.vdc[0x4000 + y * 80 + (x >> 3)] << (x & 7) & 0x80}
            self.assertEqual(lit, want, (n, corner))

    def test_other_driver(self):
        """opening device 21 loads its driver over the first one, or says that it cannot"""
        shutil.copy(os.path.join(self.d, "DDC128.PRL"), os.path.join(self.d, "OTHER.PRL"))
        self.put("ASSIGN.SYS", b"01 DDC128 ; screen\r\n21 OTHER.PRL\r\n\x1a")
        com, blocks = program([OPEN, (1, [], [21, 1, 3, 1, 1, 1, 1, 0, 1, 1]), (6, [(0, 0), (32767, 32767)], [])])
        self.put("T.COM", com)
        r = Ran(self.d, "GSX.COM", ["T"])
        self.assertEqual(r.answers(blocks)[1][2][:2], [639, 199])
        self.assertTrue(any(r.vdc[0x4000:0x4000 + 16000]))
        os.remove(os.path.join(self.d, "OTHER.PRL"))
        r = Ran(self.d, "GSX.COM", ["T"])
        self.assertIn("GSX: no driver", r.said)

    def test_what_is_missing(self):
        com, _ = program([OPEN])
        self.put("T.COM", com)
        self.assertIn("GSX PROGRAM", Ran(self.d, "GSX.COM").said)
        self.assertIn("NO.COM not found", Ran(self.d, "GSX.COM", ["NO"]).said)
        self.put("BIG.COM", bytes(51500))
        self.assertIn("Not enough memory", Ran(self.d, "GSX.COM", ["BIG"]).said)
        os.remove(os.path.join(self.d, "GSX.SYS"))
        self.assertIn("GSX.SYS not found", Ran(self.d, "GSX.COM", ["T"]).said)

    def test_a_long_program(self):
        """as large as can be: read to its last byte, over the loader"""
        tail = random.Random(1).randbytes(35000)
        com, blocks = program([OPEN], tail)
        self.put("T.COM", com)
        r = Ran(self.d, "GSX.COM", ["T"])
        self.assertEqual(r.m[0x100 + len(com) - len(tail):0x100 + len(com)], tail)


if __name__ == "__main__":
    unittest.main()
