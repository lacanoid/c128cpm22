"""TWCLOCK.COM's dates and moon (src/test/cpm/clkdate.inc) on tests/z80run.c, every
day of 1978-2077 against Python's; .SCR files (tools/scr.py) there and back."""
import datetime
import os
import random
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import mkclock  # noqa: E402
import pictures  # noqa: E402
import scr  # noqa: E402

BIN = os.path.join(ROOT, "tools", "bin")
PROG = """        CPU   Z80
        ORG   0100h
        LD    SP,STACK
        LD    HL,1
LOOP:   LD    (DAYN),HL
        CALL  DAYNTO
        CALL  MOONPH
        LD    (OUT+4),A
        LD    A,(DAY)
        LD    (OUT),A
        LD    A,(MONTH)
        LD    (OUT+1),A
        LD    A,(YEAR)
        LD    (OUT+2),A
        LD    A,(WDAY)
        LD    (OUT+3),A
        LD    HL,(DAYN)
        PUSH  HL
        CALL  TODAYN            ; and back
        POP   DE
        LD    HL,(DAYN)
        SBC   HL,DE
        LD    A,'!'
        JR    NZ,L1
        LD    A,'.'
L1:     CALL  PUT
        LD    HL,OUT
        LD    B,5
L2:     LD    A,(HL)
        RRCA
        RRCA
        RRCA
        RRCA
        CALL  HEX
        LD    A,(HL)
        CALL  HEX
        INC   HL
        DJNZ  L2
        LD    HL,(DAYN)
        INC   HL
        LD    A,H
        CP    36526/256
        JR    NZ,LOOP
        LD    A,L
        CP    36526&255
        JR    NZ,LOOP
        JP    0
HEX:    AND   0Fh
        ADD   A,'0'
PUT:    PUSH  HL
        PUSH  BC
        LD    E,A
        LD    C,2
        CALL  5
        POP   BC
        POP   HL
        RET
OUT:    DS    5
        INCLUDE "clkdate.inc"
        DS    64
STACK:
        END
"""


def moon(day):
    """the age of the moon at noon, in eighths of a month"""
    new = datetime.datetime(2000, 1, 6, 18, 14)
    t = datetime.datetime(day.year, day.month, day.day) - new
    return t.total_seconds() / 86400 / 29.530589 * 8 % 8


class Clock(unittest.TestCase):
    @unittest.skipUnless(os.path.exists(os.path.join(BIN, "asl")), "no asl")
    def test_dates(self):
        t = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, t)
        with open(os.path.join(t, "t.z80"), "w") as f:
            f.write(PROG)
        subprocess.run([os.path.join(BIN, "asl"), "-q", "-i", os.path.join(ROOT, "src/test/cpm"),
                        "-o", t + "/t.p", t + "/t.z80"], check=True)
        subprocess.run([os.path.join(BIN, "p2bin"), "-q", "-r", "$100-$", t + "/t.p", t + "/T.COM"], check=True)
        cc = shutil.which("cc") or "cc"
        subprocess.run([cc, "-O2", "-w", "-o", t + "/z80run", os.path.join(ROOT, "tests/z80run.c")], check=True)
        out = subprocess.run([t + "/z80run", "-t", t + "/T.COM", t], capture_output=True).stdout.decode()
        out = out[out.index("."):]
        self.assertNotIn("!", out)
        day = datetime.date(1978, 1, 1)
        for i in range(36525):
            r = out[i * 11 + 1:i * 11 + 11]
            v = [(ord(r[k]) - 48) * 16 + ord(r[k + 1]) - 48 for k in range(0, 10, 2)]
            self.assertEqual(v[:4], [day.day, day.month, day.year & 255, day.isoweekday() % 7], day)
            off = (v[4] - moon(day) + 4) % 8 - 4
            self.assertLess(abs(off), .75, day)
            day += datetime.timedelta(1)

    @unittest.skipUnless(os.path.exists(os.path.join(BIN, "asl")) and
                         os.path.exists(os.path.join(ROOT, "build/twclock.com")), "not built")
    def test_standing(self):
        """a clock that stands is started, and the network asked once"""
        t = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, t)
        cc = shutil.which("cc") or "cc"
        subprocess.run([cc, "-O2", "-w", "-o", t + "/z80run", os.path.join(ROOT, "tests/z80run.c")], check=True)
        for args, stands in (("NET", True), ("NET", False), ("", True), ("", False)):
            d = tempfile.mkdtemp(dir=t)
            out = subprocess.run([t + "/z80run", "-t", os.path.join(ROOT, "build/twclock.com"), d, *args.split(),
                                  "-n", d, *["-s"] * stands], capture_output=True, timeout=60).stdout.decode("latin-1")
            self.assertEqual(out.count("Asking the network"), len(args.split()), (args, stands, out))
            self.assertIn("TWCLOCK.SCR, are not there", out)
            self.assertEqual(os.path.exists(d + "/TOD"), stands or args == "NET")

    def test_scr(self):
        rnd = random.Random(1)
        for w, h in ((2, 1), (24, 10), (160, 100)):
            pics = [[[rnd.choice((0, 0, 0, 5, 15)) for _ in range(w)] for _ in range(h)] for _ in range(3)]
            data = scr.lowres(pics, True, "x")
            self.assertEqual(len(data) % 128, 0)
            self.assertEqual(scr.pictures(data), (1, 1, pics))

    def test_pack(self):
        for d in (b"", b"a", b"aa", b"aaa", b"a" * 500, bytes(range(256)) * 2, b"abbbbcdd" * 40):
            p = scr.pack(d)
            self.assertEqual(scr.unpack(p, 0), (d, len(p)))

    def test_png(self):
        t = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, t)
        pic = [[(x * y) % 16 for x in range(40)] for y in range(20)]
        scr.write_png(t + "/a.png", pic, 1, 1)
        self.assertEqual(scr.read_png(t + "/a.png"), pic)

    def test_seasons(self):
        for release in pictures.releases():
            place = pictures.get(release)
            for s in range(4):
                p = place.clock(s)
                self.assertEqual((len(p), {len(r) for r in p}), (100, {160}))
                self.assertTrue(all(c == 0 for c in p[10][2:100]), "the sky is see-through")
                self.assertTrue(all(c for r in p[78:] for c in r), "only the sky and the water are")


if __name__ == "__main__":
    unittest.main()
