"""NET.COM (src/test/cpm/net.z80) on the host, with a WiC64 made by
tests/z80run.c: files from the web, text, names, errors, the terminal."""

import datetime
import os
import random
import shutil
import subprocess
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASL, P2BIN = (os.path.join(ROOT, "tools/bin", n) for n in ("asl", "p2bin"))
CC = shutil.which("cc")


@unittest.skipUnless(CC and os.path.exists(ASL), "needs cc and tools/bin/asl")
class Net(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.t = tempfile.mkdtemp()
        p = os.path.join(cls.t, "net.p")
        cls.com, cls.run_ = os.path.join(cls.t, "net.com"), os.path.join(cls.t, "z80run")
        src = os.path.join(ROOT, "src/test/cpm")
        subprocess.run([ASL, "-q", "-i", src, "-o", p, os.path.join(src, "net.z80")], check=True)
        subprocess.run([P2BIN, "-q", "-l", "$00", "-r", "$0100-$", p, cls.com], check=True,
                       stdout=subprocess.DEVNULL)
        subprocess.run([CC, "-O2", "-w", "-o", cls.run_, os.path.join(ROOT, "tests/z80run.c")], check=True)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.t)

    def setUp(self):
        self.d, self.web = tempfile.mkdtemp(dir=self.t), tempfile.mkdtemp(dir=self.t)

    def put(self, name, data):
        os.makedirs(os.path.dirname(os.path.join(self.web, name)), exist_ok=True)
        with open(os.path.join(self.web, name), "wb") as f:
            f.write(data)

    def net(self, args="", keys=b"", more=()):
        k = os.path.join(self.t, "keys")
        with open(k, "wb") as f:
            f.write(keys)
        r = subprocess.run([self.run_, self.com, self.d, k, *args.split(), "-n", self.web, *more],
                           capture_output=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout.decode("latin-1")

    def got(self, name):
        with open(os.path.join(self.d, name), "rb") as f:
            return f.read()

    def test_get(self):
        rnd = random.Random(3)
        for n in (0, 1, 127, 128, 129, 8191, 8192, 8193, 16384, 65535, 65536, 65537, 150001):
            data = bytes(rnd.randrange(256) for _ in range(n))
            self.put("a.bin", data)
            s = self.net("get h/a.bin")
            self.assertIn("A.BIN: %d records" % ((n + 127) // 128), s)
            self.assertEqual(self.got("A.BIN"), data + b"\x1a" * (-n % 128), n)

    def test_text(self):
        t = b"one\ntwo\r\nthree\n\nlast" + b"\nabcdefg" * 3000
        self.put("t.txt", t)
        self.net("get h/t.txt [T]")
        want = t.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
        self.assertEqual(self.got("T.TXT").rstrip(b"\x1a"), want)

    def when(self, answer, args="time set", more=()):
        """NET TIME SET -> (hour, minute, second), CP/M 3's (date, hh, mm), text"""
        self.setUp()
        self.put("TIME", answer.encode() + b"\n")
        s = self.net(args, more=more)
        tod = scb = None
        p = os.path.join(self.web, "TOD")
        if os.path.exists(p):
            with open(p, "rb") as f:
                b = f.read()
            x = lambda v: (v >> 4) * 10 + (v & 15)
            h = b[3]                    # the 6526 turns PM over when a 12 is written
            pm = (h >> 7) ^ (h & 31 == 0x12)
            tod = (x(h & 31) % 12 + 12 * pm, x(b[2]), x(b[1]))
        p = os.path.join(self.d, "SCBTIME")
        if os.path.exists(p):
            with open(p, "rb") as f:
                b = f.read()
            scb = (datetime.date(1977, 12, 31) + datetime.timedelta(b[0] | b[1] << 8), "%02x:%02x" % (b[2], b[3]))
        return tod, scb, s

    def test_time(self):
        self.assertIn("12:00:00 27-12-2026", self.net("time"))
        self.assertFalse(os.path.exists(os.path.join(self.web, "TOD")))
        rnd = random.Random(7)
        cases = [("", 0), ("+1", 60), ("-1", -60), ("+5:30", 330), ("-3:30", -210), ("+23:59", 1439), ("-23:59", -1439)]
        for k in range(60):
            t = datetime.datetime(1980, 1, 2) + datetime.timedelta(seconds=rnd.randrange(97 * 365 * 86400))
            if k < 4:
                t = datetime.datetime(2027 + k // 2, 12 if k % 2 else 1, 31 if k % 2 else 1, 23 if k % 2 else 0, 59, 59)
            elif k < 8:
                t = datetime.datetime(2028, 2, 28 + k % 2, 0 if k < 6 else 12, 0, k)
            c, m = cases[k % len(cases)] if k > 3 else cases[2 - k % 2]
            w = t + datetime.timedelta(minutes=m)
            tod, scb, s = self.when(t.strftime("%H:%M:%S %d-%m-%Y"), "time set " + c)
            self.assertEqual((tod, scb), ((w.hour, w.minute, w.second), None), (t, c))
            self.assertIn("The clock is set: " + w.strftime("%H:%M:%S %d-%m-%Y"), s)
            self.assertIn("keeps no date", s)
            if k < 20:
                tod, scb, s = self.when(t.strftime("%H:%M:%S %d-%m-%Y"), "time set " + c, ["-3"])
                self.assertEqual(scb, (w.date(), w.strftime("%H:%M")), (t, c))
                self.assertEqual(tod[2], w.second)
                self.assertNotIn("keeps no date", s)

    def test_time_then(self):
        """CONFIG.INI's [CLOCK]: a command after it, also when there is no time; on CP/M 3 by BDOS 47, on 2.2 in the CCP's buffer"""
        for t, c in (("12:00:00 27-12-2026", ""), ("12:00:00 27-12-2026", "+1 "), ("hello", "")):
            tod, _, s = self.when(t, "time set " + c + "! twdesk m:", ["-3"])
            self.assertEqual(self.got("CHAIN"), b"TWDESK M:", (t, c, s))
            self.assertEqual(tod is None, t == "hello")
        self.when("12:00:00 27-12-2026", more=["-3"])
        self.assertFalse(os.path.exists(os.path.join(self.d, "CHAIN")))

    def test_time_bad(self):
        for a in ("", "hello", "24:00:00 01-01-2026", "12:60:00 01-01-2026", "12:00:00 30-02-2026", "12:00:00 01-01-1970",
                  "12:00:00", "12:00:00 01-01-2026 and more than this buffer holds"[:12], "::  --", "99999:00:00 01-01-2026"):
            tod, scb, s = self.when(a)
            self.assertEqual((tod, scb), (None, None), a)
            self.assertIn("not a time", s)
        for c in ("+", "+24", "+1:60", "1", "x", "+1x", "+99999"):
            tod, scb, s = self.when("12:00:00 27-12-2026", "time set " + c)
            self.assertEqual((tod, scb), (None, None), c)
        tod, _, s = self.when("!\n!\n!\n10:20:30 01-02-2026")     # no network yet: again
        self.assertEqual(tod, (10, 20, 30))
        tod, _, s = self.when("!")
        self.assertIsNone(tod)
        self.assertIn("Could not get local time", s)

    def test_names(self):
        for url, cpm in (("h/dir/longfilename.tar.gz", "LONGFILE.GZ"), ("http://h/dir/x.c?a=b/c.d", "X.C"),
                         ("h", "INDEX.HTM"), ("h/", "INDEX.HTM"), ("h/noext", "NOEXT"),
                         ("h/a_b+c.t~", "A-B-C.T-"), ("h/v1.2/file", "FILE")):
            p = url.replace("http://", "").split("?")[0].partition("/")[2] or "index"
            self.put(p, b"x" * 128)
            self.net("get " + url)
            self.assertEqual(self.got(cpm), b"x" * 128, url)
        self.put("q", b"y" * 128)
        self.net("get h/q new.nam")
        self.assertEqual(self.got("NEW.NAM"), b"y" * 128)
        self.net("get h/q b:")
        self.assertEqual(self.got("Q"), b"y" * 128)
        for bad in ("toolongname.x", "a*b", "a.long", ".x", "9:"):
            self.assertIn("not a CP/M name", self.net("get h/q " + bad))

    def test_case(self):
        self.put("Dir/File.TXT", b"mixed\n")
        self.assertIn("mixed", self.net("type h/^dir/^file.^t^x^t"))
        self.assertIn("mixed", self.net("", b"type h/Dir/File.TXT\r\r"))

    def test_errors(self):
        s = self.net("get h/none")
        self.assertIn("http response: 404", s)
        self.assertEqual(os.listdir(self.d), [])
        self.put("big", b"z" * 30000)
        self.assertIn("disk full", self.net("get h/big", more=("-f", "20")))
        self.assertEqual(os.listdir(self.d), [])
        self.assertIn("NET GET url", self.net("nonsense"))

    def test_status(self):
        s = self.net("", b"time\r\r")
        for w in ("2.1.0", "10.0.0.2", "12:00:00 27-12-2026", "exit"):
            self.assertIn(w, s)

    def term(self, data, keys=b"", args="term h 99"):
        self.put("TCPIN", data)
        s = self.net(args, keys + b"\x01q")
        with open(os.path.join(self.web, "TCPOUT"), "rb") as f:
            return s.split("\n"), f.read()

    def test_term(self):
        s, sent = self.term(b"\x1b[2J\x1b[3;5Hhere\x1b[5;1Hjunk\x1b[1;1H\x1b[5;1H\x1b[K\x1b[31;1mred\x1b[0m"
                            b"\x1b[?25l\x1b(B\x1b[2C!\x1b[7;1Habc\x1b[2D*", b"hi\r")
        self.assertEqual(s[2][:10], "    here  ")
        self.assertEqual(s[4][:8], "red  !  ")
        self.assertEqual(s[6][:4], "a*c ")
        self.assertEqual(sent, b"h:99\nhi\r")

    def test_ports(self):
        self.assertEqual(self.term(b"", args="term h")[1], b"h:23\n")
        self.assertEqual(self.term(b"", args="term h:8000")[1], b"h:8000\n")

    def test_telnet(self):
        s, sent = self.term(b"A\xff\xfb\x01\xff\xfb\x03\xff\xfb\x18\xff\xfd\x18\xff\xfd\x03\xff\xfe\x01"
                            b"\xff\xfa\x18\x01xyz\xff\xf0B\xff\xf1C")
        self.assertTrue(any("ABC" in r for r in s), s)
        self.assertEqual(sent[5:], b"\xff\xfd\x01\xff\xfd\x03\xff\xfe\x18\xff\xfc\x18\xff\xfb\x03")

    def test_dsr(self):
        self.assertEqual(self.term(b"\x1b[255;255H\x1b[6n")[1][5:], b"\x1b[25;80R")
        self.assertEqual(self.term(b"\x1b[7;12H\x1b[6n")[1][5:], b"\x1b[07;12R")

    def test_echo(self):
        s, sent = self.term(b"", b"get x\r", "term h 99 [E]")
        self.assertEqual(sent[5:], b"get x\r\n")
        self.assertTrue(any(r.startswith("get x") for r in s))

    def bbs(self, lst, keys, data=b""):
        with open(os.path.join(self.d, "BBS.LST"), "wb") as f:
            f.write(lst.replace(b"\n", b"\r\n") + b"\x1a")
        self.put("TCPIN", data)
        s = self.net("bbs", keys)
        out = os.path.join(self.web, "TCPOUT")
        if not os.path.exists(out):
            return s, None
        with open(out, "rb") as f:
            return s, f.read()

    def test_bbs(self):
        lst = b"; remark\none.example 23 The first\n\ntwo.example 6400 The second\nraw.example 1 [R] Plain\n"
        s, _ = self.bbs(lst, b"\r")
        for w in ("A  The first", "B  The second", "C  Plain"):
            self.assertIn(w, s)
        self.assertNotIn("remark", s)
        self.assertEqual(self.bbs(lst, b"b\x01q")[1], b"two.example:6400\n")

    def test_bbs_raw(self):
        self.assertEqual(self.bbs(b"raw.example 1 [R] Plain\n", b"A\x05\x01q")[1], b"raw.example:1\n\x05")

    def test_bbs_none(self):
        for keys in (b"\r", b"d", b"@"):
            self.assertIsNone(self.bbs(b"a.b 23 One\n", keys)[1])
        os.remove(os.path.join(self.d, "BBS.LST"))
        self.assertIn("no BBS.LST", self.net("bbs"))

    def test_bbs_list(self):
        with open(os.path.join(ROOT, "src/help/bbs.lst"), "rb") as f:
            lst = f.read()
        rows = [l.split(None, 2) for l in lst.decode().splitlines() if l and l[0] != ";"]
        self.assertLessEqual(len(rows), 22)
        for n, r in enumerate(rows):
            self.assertLess(len(r[2]), 75)
            self.assertEqual(self.bbs(lst, bytes([65 + n]) + b"\x01q")[1], f"{r[0]}:{r[1]}\n".encode())
            os.remove(os.path.join(self.web, "TCPOUT"))

    def test_keys(self):
        self.assertEqual(self.term(b"", b"\x05\x18\x04\x13\x01\x05")[1][5:],
                         b"\x1b[A\x1b[B\x1b[C\x1b[D\x05")

    def test_strings(self):
        s, _ = self.term(b"\x1b[2J\x1b[HA\x1b_SyncTERM:Q;x\x1b\\B\x1b]0;title\x07C\x1b[<0c\x1b[?1000$pD")
        self.assertEqual(s[0][:6], "ABCD  ")

    def test_place(self):
        s, _ = self.term(b"\x1b[2J\x1b[4;10Hx\x1b[s\x1b[9;1Hy\x1b[uz\x1b[2A\x1b[5Gup\x1b[99B\x1b[1Gend\x1b[H")
        self.assertEqual(s[3][9:11], "xz")
        self.assertEqual(s[1][4:6], "up")
        self.assertEqual(s[24][:3], "end")

    def test_wrap(self):
        s, sent = self.term(b"\x1b[2J\x1b[H" + b"w" * 85 + b"\x1b[6n")
        self.assertEqual(sent[5:], b"\x1b[02;06R")
        self.assertEqual(s[1][:6], "wwwww ")

    def test_pc_characters(self):
        s, _ = self.term(b"\x1b[2J\x1b[H\xda\xc4\xbf\x81\xb3")
        self.assertEqual(s[0][:5], "+-+u|")

    def test_control_a(self):
        self.assertEqual(self.term(b"", b"\x01a\x01\x01\x01z")[1][5:], b"\x01\x01")


if __name__ == "__main__":
    unittest.main()
