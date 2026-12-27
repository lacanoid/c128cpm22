"""CBM MOUNT's RSX (src/test/cpm/cbmrsx.z80) on the host (tests/rsxrun.c): Commodore disks as a CP/M drive. Skipped without asl or a C compiler."""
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
import mkrsx  # noqa: E402

BIN = os.path.join(ROOT, "tools/bin")
KIND = {"d64": "1541", "d71": "1571", "d81": "1581"}
TEXT = "Hello, World\rthe second line\r\rend\r" + "abc Xyz 123\r" * 400


def pet(s):
    return bytes(ord(c) - 32 if c.islower() else ord(c) + 128 if c.isupper() else ord(c) for c in s)


def readf(name):
    with open(name, "rb") as f:
        return f.read()


def writef(name, data):
    with open(name, "wb") as f:
        f.write(data)


def records(d):
    return [d[i:i + 128].ljust(128, b"\x1a") for i in range(0, len(d), 128)]


@unittest.skipUnless(os.path.exists(os.path.join(BIN, "asl")) and shutil.which("cc"), "needs asl and cc")
class CbmRsx(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        d = cls.d = cls.tmp.name
        b = []
        for o in "0", "100":
            subprocess.run([BIN + "/asl", "-q", "-D", "ORG0=0%sh" % o, "-o", d + "/r.p", ROOT + "/src/test/cpm/cbmrsx.z80"], check=True)
            subprocess.run([BIN + "/p2bin", "-q", "-l", "$00", "-r", "$%s-$" % o, d + "/r.p", d + "/r.bin"], check=True)
            b.append(readf(d + "/r.bin"))
        writef(d + "/CBM.COM", mkrsx.make(b"\xc9", *b, "CBMDISK"))
        subprocess.run(["cc", "-O1", "-w", "-o", d + "/rsxrun", ROOT + "/tests/rsxrun.c"], check=True)
        rnd = random.Random(1)
        cls.files = {"BIG.BIN": rnd.randbytes(60000), "SMALL": b"x" * 100, "E254": rnd.randbytes(254), "E508.X": rnd.randbytes(508),
                     "E128": rnd.randbytes(128), "SPACE INVADERS": b"i" * 300, "MY.OWN.TXT": b"t" * 10, "A B/C": b"q", "TOO.LONGTYPE": b"z"}
        for k in KIND:
            im = mkd64.Image(k)
            dt, ds = (40, 3) if k == "d81" else (18, 1)
            for i, (n, data) in enumerate(cls.files.items()):
                if i == 8:                              # a second directory sector
                    first = bytearray(im.read(dt, ds))
                    im.write(dt, ds, bytes([0, 255]).ljust(256, b"\0"))
                im.add_prg(n, data)
            im.add_prg("LETTER.TXT", pet(TEXT))
            im.write(dt, 7, im.read(dt, ds))
            first[0:2] = dt, 7
            im.write(dt, ds, first)
            im.finish("TEST", "01")
            data = bytearray(im.data)
            i = data.index(b"LETTER.TXT") - 3           # a SEQ file
            data[i] = 0x81
            writef(d + "/t." + k, data)
            im = mkd64.Image(k)
            im.add_prg("OTHER", b"other")
            im.finish("OTHER", "02")
            writef(d + "/o." + k, im.data)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def run_(self, k, *cmd, text=0):
        p = subprocess.run([self.d + "/rsxrun", self.d + "/CBM.COM", self.d + "/t." + k, KIND[k], str(text)] + [str(c) for c in cmd], capture_output=True)
        self.assertEqual(p.returncode, 0, p.stderr + p.stdout[-200:])
        return p.stdout

    def each(self):
        return list(KIND)

    def test_dir(self):
        for k in self.each():
            o = self.run_(k, "dir", "*.*").decode().splitlines()
            self.assertEqual([x[:11] for x in o], ["BIG     BIN", "SMALL      ", "E254       ", "E508    X  ", "E128       ", "SPACE~06   ",
                                                   "MY-OWN  TXT", "A-B-C      ", "TOO-L~09   ", "LETTER  TXT"])
            self.assertEqual(self.run_(k, "dir", "*.TXT").decode().count("\n"), 2)
            self.assertEqual(len(self.run_(k, "dira", "X").decode().splitlines()), 9 + 4)
            o = self.run_(k, "dirx", "BIG.*").decode().split("\n")[:-1]
            n = -(-(60000 // 254 + 1) * 254 // 128)
            self.assertEqual([x[12:] for x in o], ["%d 128 8" % i for i in range(n // 128)] + ["%d %d %d" % (n // 128, n % 128, -(-(n % 128) // 16))])

    def test_read(self):
        for k in self.each():
            for n, c in ("BIG.BIN", "BIG.BIN"), ("SMALL", "SMALL"), ("E254", "E254"), ("E508.X", "E508.X"), ("E128", "E128"), ("SPACE INVADERS", "SPACE~06"):
                want = b"".join(records(self.files[n]))
                self.assertEqual(self.run_(k, "type", c), want)
                self.assertEqual(self.run_(k, "multi", c, 7), want)

    def test_random(self):
        rec = records(self.files["BIG.BIN"])
        rnd = random.Random(2)
        for k in self.each():
            at = [rnd.randrange(len(rec)) for _ in range(60)] + [len(rec) - 1, len(rec), 5, 4000, 6]
            want = b"".join(b"0" + rec[i] if i < len(rec) else b"1" for i in at)
            self.assertEqual(self.run_(k, "rand", "BIG.BIN", *at), want)

    def test_two(self):
        a, b = records(self.files["BIG.BIN"]), records(self.files["E508.X"])
        want = b"".join(x + (b[i] if i < len(b) else b"") for i, x in enumerate(a))
        for k in self.each():
            self.assertEqual(self.run_(k, "two", "BIG.BIN", "E508.X"), want)

    def test_text(self):
        want = records(TEXT.replace("\r", "\r\n").encode())
        for k in self.each():
            self.assertEqual(self.run_(k, "type", "LETTER.TXT", text=1), b"".join(want))
            self.assertEqual(self.run_(k, "type", "LETTER.TXT"), b"".join(records(pet(TEXT))))
            self.assertEqual(self.run_(k, "type", "SMALL", text=1), records(self.files["SMALL"])[0])
            self.assertEqual(self.run_(k, "rand", "LETTER.TXT", 9, 2, 2, 30, text=1), b"".join(b"0" + want[i] for i in (9, 2, 2, 30)))

    def test_shared(self):
        """the drive is A: or B: too: the BIOS logs a new disk in"""
        for var, want in ("AT", ["0", "12"]), ("BT", ["1"]):
            os.environ[var] = "1"
            try:
                for k in "d71", "d81":
                    p = subprocess.run([self.d + "/rsxrun", self.d + "/CBM.COM", self.d + "/t." + k, KIND[k], "0", "dir", "SMALL", "dir", "SMALL"], capture_output=True)
                    self.assertEqual(p.stderr.decode().split("\n")[:-2], ["login " + w for w in want])
            finally:
                del os.environ[var]

    def test_rest(self):
        for k in self.each():
            b = -(-60000 // 254)
            self.assertIn(int(self.run_(k, "size", "BIG.BIN")), range(469, 472))
            free = {"d64": 664, "d71": 1328, "d81": 3160}[k] - b - 1 - 1 - 2 - 1 - 2 - 1 - 1 - 1 - -(-len(TEXT) // 254)
            self.assertEqual(int(self.run_(k, "free")), 2 * free - free // 64)
            self.assertEqual(self.run_(k, "err", "BIG.BIN"), b"02FF\n")
            self.assertEqual(self.run_(k, "cur", "SMALL"), b"BDOS 15\n10 401\n" + records(self.files["SMALL"])[0] + b"BDOS 15\n")
            self.assertEqual(self.run_(k, "type", "SMALL", "swap", self.d + "/o." + k, "dir", "*.*")[128:], b"OTHER       0 2 1\n")


if __name__ == "__main__":
    unittest.main()
