"""NET.COM (src/test/cpm/net.z80) on the host, with a WiC64 made by
tests/z80run.c: files from the web, text, names, errors, the terminal."""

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

    def test_control_a(self):
        self.assertEqual(self.term(b"", b"\x01a\x01\x01\x01z")[1][5:], b"\x01\x01")


if __name__ == "__main__":
    unittest.main()
