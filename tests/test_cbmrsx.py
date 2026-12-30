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
            im.format("TEST", "01")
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
            im.format("OTHER", "02")
            im.add_prg("OTHER", b"other")
            im.finish("OTHER", "02")
            writef(d + "/o." + k, im.data)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def run_(self, k, *cmd, text=0, img=None):
        p = subprocess.run([self.d + "/rsxrun", self.d + "/CBM.COM", self.d + "/" + (img or "t." + k), KIND[k], str(text)] + [str(c) for c in cmd], capture_output=True)
        self.assertEqual(p.returncode, 0, p.stderr + p.stdout[-200:])
        return p.stdout

    def each(self):
        return list(KIND)

    def test_dir(self):
        for k in self.each():
            o = self.run_(k, "dir", "*.*").decode().splitlines()
            self.assertEqual([x[:11] for x in o], ["BIG     BIN", "SMALL   PRG", "E254    PRG", "E508    X  ", "E128    PRG", "SPACE~06PRG",
                                                   "MY-OWN  TXT", "A-B-C   PRG", "TOO-L~09PRG", "LETTER  TXT"])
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

    # --- writing: each image is checked whole (check) -------------------
    def check(self, k, name, base=None):
        """the disk's files, {name: (type, data)}; each block in one chain, and the map right"""
        d = readf(self.d + "/" + name)

        def spt(t):
            t -= 35 * (t > 35)
            return 40 if k == "d81" else 21 if t < 18 else 19 if t < 25 else 18 if t < 31 else 17
        off, o = {}, 0
        tracks = {"d64": 35, "d71": 70, "d81": 80}[k]
        for t in range(1, tracks + 1):
            for s in range(spt(t)):
                off[t, s] = o
                o += 256
        sec = lambda ts: d[off[ts]:off[ts] + 256]
        used = {}

        def chain(ts, who):
            out = b""
            while True:
                self.assertNotIn(ts, used, "%s and %s share a block" % (who, used.get(ts)))
                used[ts] = who
                b = sec(ts)
                if not b[0]:
                    return out + b[2:b[1] + 1]
                out += b[2:]
                ts = b[0], b[1]
        files = {}
        dt = 40 if k == "d81" else 18
        used[dt, 0] = "header"
        if k == "d81":
            used.update({(40, 1): "map", (40, 2): "map"})
        if k == "d71":
            used.update({(53, s): "track 53" for s in range(19)})
        ts, ents = (dt, 3 if k == "d81" else 1), []
        while ts[0]:
            self.assertNotIn(ts, used)
            used[ts] = "directory"
            b = sec(ts)
            ents += [b[i:i + 30] for i in range(2, 256, 32)]
            ts = b[0], b[1]
        for e in ents:
            if e[0]:
                n = e[3:19].rstrip(b"\xa0").decode("latin-1")
                self.assertNotIn(n, files)
                before = len(used)
                files[n] = e[0], chain((e[1], e[2]), n)
                self.assertEqual(e[28] + 256 * e[29], len(used) - before, n)
        for t in range(1, tracks + 1):
            if k == "d81":
                b = sec((40, 1 + (t > 40)))[16 + 6 * ((t - 1) % 40):][:6]
                n, bits = b[0], b[1:]
            elif t < 36:
                b = sec((18, 0))[4 * t:][:4]
                n, bits = b[0], b[1:]
            else:
                n, bits = sec((18, 0))[0xDD + t - 36], sec((53, 0))[3 * (t - 36):][:3]
            free = [s for s in range(spt(t)) if bits[s // 8] >> (s % 8) & 1]
            self.assertEqual(n, len(free))
            self.assertEqual(free, [s for s in range(spt(t)) if (t, s) not in used], "track %d" % t)
        return files

    def test_write(self):
        rnd = random.Random(3)
        for k in self.each():
            old = self.check(k, "t." + k)
            for i, (n, size) in enumerate((("A.COM", 0), ("B", 100), ("C.TXT", 128), ("D.X", 254 * 64), ("E.BIN", 50000), ("F_G.1", 1270))):
                data = rnd.randbytes(size)
                writef(self.d + "/in", data)
                o = self.run_(k, "put", n, self.d + "/in", (1, 5, 16)[i % 3], "type", n, "save", self.d + "/out")
                want = b"".join(records(data)) or b"\x1a"
                self.assertEqual(o, want if data else want.ljust(128, b"\x1a"))
                f = self.check(k, "out")
                self.assertEqual(f.pop(n.replace("_", "-")), (0x82, want))
                self.assertEqual(f, old)

    def test_change(self):
        a, b, c = random.Random(4).randbytes(7000), random.Random(5).randbytes(30000), random.Random(6).randbytes(3000)
        for n, x in ("a", a), ("b", b), ("c", c):
            writef(self.d + "/" + n, x)
        a, b, c = (b"".join(records(x)) for x in (a, b, c))
        for k in self.each():
            old = self.check(k, "t." + k)
            # two at once, one goes and leaves its blocks to the third, a new name
            o = self.run_(k, "puts", "A", self.d + "/a", "B.B", self.d + "/b", "del", "A", "put", "C", self.d + "/c", 3, "ren", "B.B", "B2.NEW",
                          "ren", "C", "B2.NEW", "ren", "NONE", "X", "del", "NONE", "put", "C", self.d + "/a", 1, "save", self.d + "/out")
            self.assertEqual(o.decode().split(), "0000 0000 08FF 00FF 00FF MAKE 08FF".split())
            f = self.check(k, "out")
            self.assertEqual((f.pop("B2.NEW"), f.pop("C")), ((0x82, b), (0x82, c)))
            self.assertEqual(f, old)
            # records in the middle, over the end, and behind a gap; more at the end
            self.run_(k, "poke", "BIG.BIN", 7, 3, 1, 400, 468, 469, 700, "app", "SMALL", self.d + "/c", "save", self.d + "/out")
            f = self.check(k, "out")
            w = bytearray(old["BIG.BIN"][1].ljust(701 * 128, b"\0"))
            for r in 3, 1, 400, 468, 469, 700:
                w[128 * r:128 * r + 128] = bytes([(7 + r) & 255]) * 128
            self.assertEqual(f["BIG.BIN"], (0x82, bytes(w)))
            self.assertEqual(f["SMALL"][1][:100] + f["SMALL"][1][128:], old["SMALL"][1] + c)
            # a warm boot before the close: nothing was there
            o = self.run_(k, "lost", "A", self.d + "/b", "dir", "A", "put", "C", self.d + "/c", 1, "save", self.d + "/out")
            self.assertEqual(o, b"CLOSE 00FF\n")
            f = self.check(k, "out")
            self.assertEqual(f.pop("C"), (0x82, c))
            self.assertEqual(f, old)
            # all of them
            self.assertEqual(self.run_(k, "del", "*.*", "dir", "*.*", "save", self.d + "/out"), b"0000\n")
            self.assertEqual(self.check(k, "out"), {})

    def test_full(self):
        """the disk, then the directory"""
        writef(self.d + "/huge", bytes(900000))
        writef(self.d + "/one", b"1")
        for k in self.each():
            o = self.run_(k, "del", "*.*", "put", "HUGE", self.d + "/huge", 4, "put", "X", self.d + "/one", 1, "free", "save", self.d + "/out").decode().split()
            self.assertEqual([o[0], o[1], o[2][2:]] + o[3:], ["0000", "WRITE", "02", "MAKE", "00FF", "0"])
            f = self.check(k, "out")
            self.assertEqual(len(f["HUGE"][1]) // 254, {"d64": 664, "d71": 1328, "d81": 3160}[k] - 1 + (len(f["HUGE"][1]) % 254 == 0))
            top = {"d64": 144, "d71": 144, "d81": 296}[k]
            cmd = [x for i in range(top - 12 + 4) for x in ("put", "N%d" % i, self.d + "/one", 1)]
            o = self.run_(k, "del", "*.*", *cmd, "save", self.d + "/out").decode().split()
            n = len(self.check(k, "out"))
            self.assertIn(n, (top, top - 8))
            self.assertEqual(o, ["0000"] + ["MAKE", "00FF"] * (top - 8 - n))

    def test_write_text(self):
        text = "Hello, World\r\nthe 2nd line\n\r\nend\r\n" + "abc Xyz 123\r\n" * 300 + "\x1ano more"
        writef(self.d + "/in", text.encode())
        lines = text.split("\x1a")[0].replace("\r\n", "\n")
        for k in self.each():
            o = self.run_(k, "put", "NEW.TXT", self.d + "/in", 4, "type", "NEW.TXT", "save", self.d + "/out", text=1)
            self.assertEqual(self.check(k, "out")["NEW.TXT"], (0x81, pet(lines.replace("\n", "\r"))))
            self.assertEqual(o, b"".join(records(lines.replace("\n", "\r\n").encode())))

    def test_trash(self):
        """user area 13: DEL files, with their blocks"""
        writef(self.d + "/one", b"new one")
        for k in self.each():
            t, out = "t." + k, self.d + "/out"
            old = self.check(k, t)
            names = lambda o: [l[:11].strip() for l in o.decode().splitlines() if l[11:12] == " "]
            o = self.run_(k, "trash", "LETTER.TXT", "trash", "SMALL", "dir", "????????.???", "save", out)
            self.assertTrue(o.startswith(b"0000\n0000\n"))
            self.assertNotIn("LETTER  TXT", names(o))
            new = self.check(k, "out")
            self.assertEqual(new["\xccETTER.TXT"], (0x80, old["LETTER.TXT"][1]))
            self.assertEqual(new["\xd3MALL"], (0x80, old["SMALL"][1]))
            self.assertEqual(len(new), len(old))
            # seen there only; all by a search for every user area
            self.assertEqual(sorted(names(self.run_(k, "user", 13, "dir", "????????.???", img="out"))), ["LETTER  TXT", "SMALL   PRG"])
            o = self.run_(k, "dirall", "X", img="out").decode()
            self.assertEqual(sorted(l[:11].strip() for l in o.splitlines() if l.endswith("T")), ["LETTER  TXT", "SMALL   PRG"])
            self.assertEqual(self.run_(k, "user", 13, "type", "SMALL", img="out"), records(old["SMALL"][1])[0])
            # back: as it was, to the byte
            self.assertEqual(self.run_(k, "user", 13, "trash", "LETTER.TXT", "trash", "SMALL", "trash", "SMALL", "save", self.d + "/back", img="out"), b"0000\n0000\n00FF\n")
            self.assertEqual(readf(self.d + "/back"), readf(self.d + "/" + t))
            # a new one of the name, the old one deleted, nothing made there
            self.assertEqual(self.run_(k, "put", "SMALL", self.d + "/one", 1, "user", 13, "put", "X", self.d + "/one", 1, "del", "SMALL", "ren", "LETTER.TXT", "MEMO.TXT", "save", self.d + "/b2", img="out"), b"MAKE 00FF\n0000\n0000\n")
            b2 = self.check(k, "b2")
            self.assertEqual(b2["SMALL"][0], 0x82)
            self.assertNotIn("\xd3MALL", b2)
            self.assertEqual(b2["\xcdEMO.TXT"], new["\xccETTER.TXT"])
            # somebody's DEL line is no trash
            d = bytearray(readf(self.d + "/" + t))
            i = d.index(b"SMALL") - 3
            d[i] = 0x80
            writef(self.d + "/line", d)
            self.assertEqual(self.run_(k, "user", 13, "dir", "????????.???", "del", "????????.???", "save", out, img="line"), b"00FF\n")
            self.assertEqual(readf(out), bytes(d))

    def retype(self, k, to, **types):
        """t's files with other names and types: SMALL=("GAME", 0x81)"""
        d = bytearray(readf(self.d + "/t." + k))
        for n, (new, t) in types.items():
            i = d.index(n.encode() + b"\xa0") - 3
            d[i] = t
            d[i + 3:i + 19] = new.encode().ljust(16, b"\xa0")
        writef(self.d + "/" + to, d)

    def test_types(self):
        """no type in the name: the CBM one, SEQ PRG USR; DEL files and splats are not there"""
        for k in self.each():
            self.retype(k, "ty", SMALL=("LETTER", 0x81), E254=("CODE", 0x83), E128=("LINE", 0x80))
            old = self.check(k, "ty")
            o = [x[:11] for x in self.run_(k, "dir", "*.*", img="ty").decode().splitlines()]
            self.assertEqual(o[1:4], ["LETTER  SEQ", "CODE    USR", "E508    X  "])
            self.assertFalse([x for x in o if x.startswith("LINE")])
            self.assertEqual(self.run_(k, "dir", "*.SEQ", img="ty").decode().count("\n"), 1)
            want = records(self.files["SMALL"])[0]
            self.assertEqual(self.run_(k, "type", "LETTER.SEQ", "type", "LETTER", img="ty"), want * 2)      # without it, too
            self.assertEqual(self.run_(k, "ren", "LETTER.PRG", "X", "ren", "LETTER.TXT", "LETTER.SEQ", "ren", "CODE", "LETTER", img="ty"), b"00FF\n08FF\n08FF\n")
            writef(self.d + "/one", b"1")
            one = b"1".ljust(128, b"\x1a")
            # as PIP saves: a new X.$$$, the old one deleted, renamed. It is what it was
            o = self.run_(k, "put", "LETTER.$$$", self.d + "/one", 1, "del", "LETTER.SEQ", "ren", "LETTER.$$$", "LETTER.SEQ", "type", "LETTER.SEQ",
                          "put", "NEW.USR", self.d + "/one", 1, "put", "GAME.PRG", self.d + "/one", 1, "put", "PLAIN", self.d + "/one", 1, "save", self.d + "/out", img="ty")
            self.assertEqual(o, b"0000\n0000\n" + one)
            f = self.check(k, "out")
            self.assertEqual([f.pop(n) for n in ("LETTER", "NEW", "GAME", "PLAIN")], [(0x81, one), (0x83, one), (0x82, one), (0x82, one)])
            del old["LETTER"]
            self.assertEqual(f, old)
            # renamed: another type, a name with its own (the type stays), one without
            self.run_(k, "ren", "LETTER.SEQ", "LETTER.PRG", "ren", "CODE.USR", "CODE.ASM", "ren", "E508.X", "E508", "save", self.d + "/out", img="ty")
            f = self.check(k, "out")
            self.assertEqual((f["LETTER"][0], f["CODE.ASM"][0], f["E508"][0]), (0x82, 0x83, 0x82))

    def test_two_alike(self):
        """GAME and GAME.PRG on one disk: no file is lost, no name is there twice"""
        for k in self.each():
            self.retype(k, "tw", SMALL=("GAME", 0x82), E254=("GAME.PRG", 0x82), E128=("DATA", 0x81))
            writef(self.d + "/one", b"1")
            old = self.check(k, "tw")
            self.assertEqual(self.run_(k, "del", "GAME.PRG", "save", self.d + "/out", img="tw"), b"0000\n")
            f = self.check(k, "out")
            self.assertEqual(set(old) - set(f), {"GAME"})
            # DATA is taken by a SEQ file: a DATA.PRG keeps its whole name
            self.run_(k, "put", "DATA.PRG", self.d + "/one", 1, "put", "X.$$$", self.d + "/one", 1, "ren", "X.$$$", "DATA.USR", "save", self.d + "/out", img="tw")
            f = self.check(k, "out")
            self.assertEqual((f["DATA"], f["DATA.PRG"][0], f["DATA.USR"][0]), (old["DATA"], 0x82, 0x83))
            # in the trash and back
            o = self.run_(k, "trash", "DATA.SEQ", "user", 13, "dir", "????????.???", "ren", "DATA.SEQ", "OLD.SEQ", "trash", "OLD.SEQ", "user", 0, "dir", "OLD.*", "save", self.d + "/out", img="tw").decode().splitlines()
            self.assertEqual([x[:11].strip() for x in o], ["0000", "DATA    SEQ", "0000", "0000", "OLD     SEQ"])
            self.assertEqual(self.check(k, "out")["OLD"], old["DATA"])

    def test_text_types(self):
        """[T]: a new X.SEQ is PETSCII, an X.PRG byte for byte"""
        writef(self.d + "/in", b"Hello\r\n")
        for k in self.each():
            o = self.run_(k, "put", "A.SEQ", self.d + "/in", 1, "put", "B.PRG", self.d + "/in", 1, "put", "C", self.d + "/in", 1, "type", "A.SEQ", "type", "B.PRG",
                          "put", "D.$$$", self.d + "/in", 1, "ren", "D.$$$", "D.PRG", "type", "D.PRG", "save", self.d + "/out", text=1)
            rec = b"Hello\r\n".ljust(128, b"\x1a")
            self.assertEqual(o, rec * 2 + b"0000\n" + rec)
            f = self.check(k, "out")
            self.assertEqual([f["A"], f["B"], f["C"]], [(0x81, pet("Hello\r")), (0x82, rec), (0x81, pet("Hello\r"))])
            self.assertEqual(f["D.PRG"], (0x81, pet("Hello\r")))

    def test_no_write(self):
        writef(self.d + "/one", b"1")
        for k in self.each():
            o = self.run_(k, "attr", "SMALL", 1, "err", "SMALL", "attr", "SMALL", 0, "save", self.d + "/out")
            self.assertEqual(o, b"0000\n02FF\n0000\n")
            self.assertEqual(readf(self.d + "/out"), readf(self.d + "/t." + k))
            for how, says in ("ro", b"Read/Only"), ("wp", b"Disk I/O"):
                o = self.run_(k, how, "put", "NEW", self.d + "/one", 1)
                self.assertIn(says, o)
                self.assertIn(b"WARM BOOT", o)
            # another disk in the drive before the close: it stays as it is
            o = self.run_(k, "wrote", "NEW", self.d + "/one", self.d + "/o." + k, "save", self.d + "/out")
            self.assertEqual(o, b"CLOSE 00FF\n")
            self.assertEqual(readf(self.d + "/out"), readf(self.d + "/o." + k))

    def test_many(self):
        """anything, against the same done here"""
        for k in self.each():
            for seed in range(3):
                rnd = random.Random(seed)
                want = {n: v[1] for n, v in self.check(k, "t." + k).items()}
                cmd, mine = [], []
                for i in range(40):
                    op = rnd.choice(["put", "put", "del", "ren", "poke", "app"])
                    if op == "put":
                        n = "R%d.%s" % (i, rnd.choice(["A", "BC", "DEF"]))
                        x = rnd.randbytes(rnd.choice([1, 254, 3000, rnd.randrange(20000)]))
                        writef(self.d + "/%s%d" % (n, seed), x)
                        cmd += [op, n, self.d + "/%s%d" % (n, seed), rnd.choice([1, 2, 7, 16])]
                        want[n] = b"".join(records(x))
                        mine.append(n)
                    elif not mine:
                        continue
                    elif op == "del":
                        n = mine.pop(rnd.randrange(len(mine)))
                        cmd += [op, n]
                        del want[n]
                    elif op == "ren":
                        j = rnd.randrange(len(mine))
                        cmd += [op, mine[j], "M%d" % i]
                        want["M%d" % i] = want.pop(mine[j])
                        mine[j] = "M%d" % i
                    elif op == "app":
                        n = rnd.choice(mine)
                        x = rnd.randbytes(rnd.randrange(1, 2000))
                        writef(self.d + "/x%d" % i, x)
                        cmd += [op, n, self.d + "/x%d" % i]
                        want[n] += b"".join(records(x))
                    else:
                        n = rnd.choice(mine)
                        r = [rnd.randrange(len(want[n]) // 128 + 9) for _ in range(5)]
                        cmd += [op, n, i] + r
                        w = bytearray(want[n].ljust(128 * max(r) + 128, b"\0"))
                        for q in r:
                            w[128 * q:128 * q + 128] = bytes([(i + q) & 255]) * 128
                        want[n] = bytes(w)
                o = self.run_(k, *cmd, "save", self.d + "/out%d" % seed)
                self.assertEqual(set(o.split()), {b"0000"})
                self.assertEqual({n: v[1] for n, v in self.check(k, "out%d" % seed).items()}, want)

    def test_rest(self):
        for k in self.each():
            b = -(-60000 // 254)
            self.assertIn(int(self.run_(k, "size", "BIG.BIN")), range(469, 472))
            free = {"d64": 664, "d71": 1328, "d81": 3160}[k] - b - 1 - 1 - 2 - 1 - 2 - 1 - 1 - 1 - -(-len(TEXT) // 254)
            self.assertEqual(int(self.run_(k, "free")), 2 * free - free // 64)
            self.assertEqual(self.run_(k, "ro", "err", "BIG.BIN"), b"02FF\n")
            self.assertEqual(self.run_(k, "cur", "SMALL"), b"BDOS 15\n10 401\n" + records(self.files["SMALL"])[0] + b"BDOS 15\n")
            self.assertEqual(self.run_(k, "type", "SMALL", "swap", self.d + "/o." + k, "dir", "*.*")[128:], b"OTHER   PRG 0 2 1\n")


if __name__ == "__main__":
    unittest.main()
