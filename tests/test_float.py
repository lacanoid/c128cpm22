"""float.hz and float.inc, numbers with a point for programs in HZ/M: each operation with random numbers against Python."""
import math
import os
import random
import shutil
import struct
import subprocess
import unittest

import test_hzm
from test_hzm import ASL, INC, ROOT


def pack(x):
    if x == 0:
        return bytes(4)
    m, e = math.frexp(abs(x))
    k = round(m * 2 ** 24)
    if k == 2 ** 24:
        k, e = k >> 1, e + 1
    return bytes([k & 255, k >> 8 & 255, k >> 16 & 127 | (128 if x < 0 else 0), e + 128])


def value(b):
    if b[3] == 0:
        return 0.0
    return math.ldexp((b[0] | b[1] << 8 | (b[2] | 128) << 16) / 2 ** 24, b[3] - 128) * (-1 if b[2] & 128 else 1)


@unittest.skipUnless(os.path.exists(ASL) and shutil.which("cc"), "needs asl and cc")
class Float(unittest.TestCase):
    setUpClass = classmethod(test_hzm.Hzm.setUpClass.__func__)
    tearDownClass = classmethod(test_hzm.Hzm.tearDownClass.__func__)
    sh = test_hzm.Hzm.sh
    compile = test_hzm.Hzm.compile

    def jobs(self, jobs):
        """(operation, a, b, n) -> (a, n, fault), what is in FLOAT.OUT"""
        jobs = jobs + [(0, 0, 0, 0)] * (-len(jobs) % 8)
        d = self.dir
        with open(os.path.join(d, "FLOAT.IN"), "wb") as f:
            for op, a, b, n in jobs:
                f.write(struct.pack("<BBH4s4s4x", op, 0, n & 0xFFFF, pack(a), pack(b)))
        r = subprocess.run([self.run80, self.com, d, os.path.join(d, "none")], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=100,
                           encoding="latin1", env=dict(os.environ, Z80MAX="4000000000"))
        with open(os.path.join(d, "FLOAT.OUT"), "rb") as f:
            out = f.read()
        self.assertEqual(len(out), len(jobs) * 16, r.stdout[-300:])
        return [(value(out[i + 4:i + 8]), struct.unpack_from("<H", out, i + 2)[0], out[i + 1]) for i in range(0, len(out), 16)], out

    def build(self):
        """ckfloat.com; CKFLOAT=FILE: one that is made already"""
        self.com = os.environ.get("CKFLOAT")
        if not self.com:
            self.assertIsNone(self.compile(None, "ckfloat", os.path.join(INC, "ckfloat.hz")))
            self.com = os.path.join(self.dir, "ckfloat.com")

    def test_all(self):
        self.build()
        rnd = random.Random(11)

        def num(e=30):
            return value(pack(math.ldexp(rnd.uniform(.5, 1), rnd.randint(-e, e)) * rnd.choice((1, -1))))
        jobs, want = [], []

        def job(op, a, b=0.0, n=0, w=None, eps=1.05 * 2 ** -24, off=0.0):
            jobs.append((op, a, b, n))
            want.append((w, eps, off))
        special = [0.0, 1.0, -1.0, .5, 2.0, 3.0, 10.0, value(b"\xff\xff\x7f\x81"), -value(b"\xff\xff\x7f\x80")]
        pairs = [(a, b) for a in special for b in special] + [(num(), num()) for _ in range(300)]
        pairs += [(a, value(pack(-a * (1 + rnd.randint(-9, 9) * 2 ** -23)))) for a in (num(3) for _ in range(100))]
        pairs += [(num(3), num(3)) for _ in range(300)]
        for a, b in pairs:
            job(1, a, b, w=a + b)
            job(2, a, b, w=a - b)
            job(3, a, b, w=a * b)
            if b:
                job(4, a, b, w=a / b)
            job(5, a, b, w=("n", (a > b) + 0xFF * (a < b)))
        for a in special + [num(14) for _ in range(300)] + [float(rnd.randint(-32767, 32767)) for _ in range(100)]:
            job(6, a, w=("n", math.floor(a) & 0xFFFF))
        for n in [0, 1, -1, -32768, 32767] + [rnd.randint(-32768, 32767) for _ in range(100)]:
            job(7, 1.0, n=n, w=float(n))
        few = 6 * 2 ** -24
        for _ in range(150):
            a = abs(num())
            job(8, a, w=math.sqrt(a), eps=few)
            job(10, a, w=math.log(a), eps=few, off=few)
            a = rnd.uniform(-85, 85)
            job(9, value(pack(a)), w=math.exp(value(pack(a))), eps=80 * 2 ** -24)
            a = value(pack(rnd.choice((rnd.uniform(-10, 10), num(4)))))
            job(11, a, w=math.sin(a), eps=few, off=few * max(1, abs(a)))
            job(12, a, w=math.cos(a), eps=few, off=few * max(1, abs(a)))
            a = value(pack(rnd.uniform(-1.4, 1.4)))
            job(13, a, w=math.tan(a), eps=8 * few)
            a = num(12)
            job(14, a, w=math.atan(a), eps=few)
            a = value(pack(rnd.uniform(-1, 1)))
            job(15, a, w=math.asin(a), eps=400 * few)
            job(16, a, w=math.acos(a), eps=400 * few, off=few)
            a, b = value(pack(rnd.uniform(.1, 20))), value(pack(rnd.uniform(-8, 8)))
            job(17, a, b, w=a ** b, eps=60 * few)
            a, b = value(pack(rnd.uniform(-20, 20))), float(rnd.randint(-9, 9))
            job(17, a, b, w=a ** b, eps=60 * few)
        for a in (1.0, -1.0):
            job(15, a, w=math.asin(a), eps=few)
        got, _ = self.jobs(jobs)
        bad, worst = [], {}
        for j, (w, eps, off), (a, n, fault) in zip(jobs, want, got):
            if isinstance(w, tuple):
                ok = n == w[1]
            else:
                ok = abs(a - w) <= abs(w) * eps + off
                if w:
                    worst[j[0]] = max(worst.get(j[0], 0), min(abs(a - w), abs(a - w) / abs(w)) * 2 ** 24)
            if not ok or fault:
                bad.append((j, w, a, n, fault))
        if os.environ.get("SHOW"):
            print({k: round(v, 1) for k, v in worst.items()})
        self.assertEqual(bad[:12], [], len(bad))

        # what cannot be
        got, _ = self.jobs([(4, 1.0, 0.0, 0), (8, -1.0, 0, 0), (10, 0.0, 0, 0), (9, 100.0, 0, 0), (3, 1e30, 1e30, 0), (6, 1e6, 0, 0), (15, 2.0, 0, 0), (17, -2.0, .5, 0)])
        self.assertEqual([g[2] for g in got], [1] * 8)
        self.assertEqual(self.jobs([(9, -100.0, 0, 0), (3, 1e-30, 1e-30, 0)])[0][:2], [(0, 0, 0), (0, 0, 0)])

        # as text
        nums = [0.0, 1.0, -1.0, .5, .1, 12.0, 100.0, 12345.0, 99999.6, 1e5, 1e6, 1.5e-3, 1e-4, 1.25e-5, -2.5e20, 1e-30, 9.99999, 3.14159265, 1e10] + [num(60) for _ in range(300)]
        got, out = self.jobs([j for x in nums for j in ((18, x, 0, 6), (0, 0, 0, 0))])
        texts = [out[i + 16:i + 32].split(b"\0")[0].decode() for i in range(0, len(out), 32)]
        for x, (a, _, fault), t in zip(nums, got[::2], texts):
            self.assertEqual(fault, 0)
            self.assertLessEqual(abs(float(t) - x), abs(x) * 6e-6, (x, t))
            self.assertLessEqual(abs(a - float(t)), abs(x) * 4e-6, (t, a))
        self.assertEqual(texts[:12], "0 1 -1 0.5 0.1 12 100 12345 99999.6 100000 1e6 0.0015".split())


if __name__ == "__main__":
    unittest.main()
