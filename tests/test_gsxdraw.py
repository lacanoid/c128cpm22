"""GSXDRAW.COM (src/test/cpm/gsxdraw.hz) on the host's Z80 with our GSX, its driver and a VDC: keys typed into it, then
the file it saved and the picture. The cursor begins in the middle, at 320, 100: 16384, 16380."""
import os
import struct
import subprocess
import sys
import tempfile
import unittest

from gsxcalls import Run, glyph

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B = os.path.join(HERE, "build")
sys.path.insert(0, os.path.join(HERE, "tools"))
import mkdrw    # noqa: E402
NEEDS = ["z80run", "gsxdraw.com", "gsx.sys", "ddc128.prl"]
RIGHT, LEFT, UP, DOWN = "\x04", "\x13", "\x05", "\x18"
ARC, PIE, BAR, CIRCLE, DISC, LINES, MARKERS, POLYGON, TEXT = range(1, 10)


def move(across, up):
    """so many places of the grid from one: 20 points across are 2.5 keys, 10 up as well; half of one snaps"""
    keys = ""
    for n, more, less in ((across, RIGHT, LEFT), (up, UP, DOWN)):
        keys += (more if n > 0 else less) * round(abs(n) * 2.5)
    return keys


def elements(data):
    assert data[:8] == b"GSXDRAW1"
    end = 16 + struct.unpack_from("<H", data, 8)[0]
    at, out = 16, []
    while True:
        n = struct.unpack_from("<H", data, at)[0]
        if n == 0:
            assert at + 2 == end, "the length in the file"
            return out
        kind, colour, style, points = data[at + 2:at + 6]
        p = list(struct.unpack_from("<%dH" % (2 * points), data, at + 8))
        text = data[at + 8 + 4 * points:at + n].rstrip(b"\0").decode() if kind == TEXT else ""
        out.append((kind, colour, style, list(zip(p[::2], p[1::2])), text))
        at += n


@unittest.skipUnless(all(os.path.exists(os.path.join(B, n)) for n in NEEDS), "make build/gsxdraw.com build/z80run first")
class GsxDraw(unittest.TestCase):
    def draw(self, keys, files=(), args=(), mouse=None):
        text = bytearray(0x4000)
        for i in range(32, 127):
            text[0x2000 + i * 16:0x2008 + i * 16] = glyph(i)
        with tempfile.TemporaryDirectory() as d:
            put = [("KEYS", keys.encode("latin1")), ("VDC", bytes(text))] + list(files)
            for n in ("ddc128.prl", "gsx.sys"):
                with open(os.path.join(B, n), "rb") as f:
                    put.append((n.upper(), f.read()))
            for n, b in put:
                with open(os.path.join(d, n), "wb") as f:
                    f.write(b)
            dump = os.path.join(d, "DUMP")
            env = dict(os.environ, Z80DUMP=dump, Z80MAX="40000000000", **({"MOUSE": mouse} if mouse else {}))
            r = subprocess.run([os.path.join(B, "z80run"), os.path.join(B, "gsxdraw.com"), d, os.path.join(d, "KEYS"), "-v"]
                               + list(args), capture_output=True, env=env, timeout=100)
            self.assertEqual(r.returncode, 0, r.stdout[-300:])
            self.how = r.stdout.decode("latin1")
            p = Run.__new__(Run)
            with open(dump, "rb") as f:
                p.vdc = f.read(65536)
            self.picture = p
            self.files = {}
            for n in os.listdir(d):
                if n.endswith(".DRW"):
                    with open(os.path.join(d, n), "rb") as f:
                        self.files[n] = f.read()
        return self.files

    def saved(self, keys, **kw):
        """what it saves after these keys in the Edit Menu of a new picture"""
        return elements(self.draw("C" + keys + "\rSA\r", **kw)["A.DRW"])

    M = (16384, 16380)

    def test_shapes(self):
        e = self.saved("AB " + move(2, 1) + " " +                               # a bar
                       "AC " + move(2, 0) + " F" +                              # a disc
                       "AP " + move(0, -2) + " " + move(-2, 0) + " \r" +         # a triangle
                       "AM " + move(1, 0) + " \r" +
                       "AT " + "Hi, C128\r\r")
        self.assertEqual([x[0] for x in e], [BAR, DISC, POLYGON, MARKERS, TEXT])
        self.assertEqual(e[0], (BAR, 7, 1, [self.M, (18432, 18018)], ""))
        self.assertEqual(e[1][3][1][0] - e[1][3][0][0], 2048)
        self.assertEqual(len(e[2][3]), 3)
        self.assertEqual(len(e[3][3]), 2)
        self.assertEqual(e[4][4], "Hi, C128")

    def test_picture(self):
        """a bar is where it should be, solid, then green with a frame round it"""
        self.draw("CAB " + move(4, 3) + " CCG")
        at = self.picture.at
        self.assertEqual({at(x, y) for y in range(100, 129) for x in range(320, 401)}, {5})
        self.assertNotIn(5, {at(x, y) for y in range(96, 134) for x in list(range(300, 314)) + list(range(410, 430))})
        self.assertIn(15, {at(x, y) for x in range(320, 400) for y in (95, 96, 97)})

    def test_change(self):
        two = "AB " + move(2, 1) + " AB " + move(-1, 2) + " "
        e = self.saved(two + "CCRCS4" + "CB")
        self.assertEqual([x[:3] for x in e], [(BAR, 1, 5, )[:3], (BAR, 7, 1)])     # red, halftone 4, now the first
        e = self.saved(two + "CS1D")
        self.assertEqual(len(e), 1)
        e = self.saved(two + "DU")
        self.assertEqual(len(e), 2)
        e = self.saved(two + "D" + "5" + "\r")                                      # nothing is current: a message
        self.assertEqual(len(e), 1)

    def test_move_copy_scale(self):
        bar = "AB " + move(2, 1) + " "
        e = self.saved(bar + "M " + move(3, -2) + " \r")
        self.assertEqual(e[0][3], [(19456, 13104), (21504, 14742)])
        e = self.saved(bar + "5 " + move(3, 0) + " " + move(3, 0) + " \r")
        self.assertEqual([x[3][0][0] for x in e], [x[3][0][0] for x in e][:1] + [e[0][3][0][0] + 3072, e[0][3][0][0] + 6144])
        e = self.saved(bar + "C3 " + move(-4, -4) + " ")
        a, b = e[0][3]
        self.assertEqual((b[0] - a[0], b[1] - a[1]), (4096, 6552))

    def test_select(self):
        """the one in front, then the one behind it"""
        both = "AB " + move(4, 4) + " " + move(-3, -3) + "AB " + move(1, 1) + " "
        e = self.saved(both + "S " + "\rCCR")
        self.assertEqual(sorted(x[1] for x in e), [1, 7])

    def test_recall(self):
        a = self.draw("CAC " + move(3, 0) + " O\rSCIRC\r")["CIRC.DRW"]
        b = self.draw("\rS\x15B\r", files=[("CIRC.DRW", a)], args=["CIRC"])
        self.assertEqual(b["B.DRW"], a)
        first = [self.picture.at(x, 100) for x in range(640)]
        self.draw("RCIRC\r\rS\x15C\r", files=[("CIRC.DRW", a)])
        self.assertEqual(self.files["C.DRW"], a)
        self.assertEqual([self.picture.at(x, 100) for x in range(640)], first)
        self.assertIn("A.DRW", self.draw("CAC " + move(3, 0) + " O\r" + "RF\x15NONE\r\rS\x15A\r"))   # none: ours stays
        for bad in (b"x" * 256, a[:8] + b"\xff\xff" + a[10:], a[:16] + b"\x05" + a[17:], b""):      # not ours, or damaged
            self.draw("RBAD\r\rE\r", files=[("BAD.DRW", bad)])

    def test_examples(self):
        """the pictures on the disk (tools/mkdrw.py): read, drawn and saved again, all is the same"""
        for name in mkdrw.PICTURES:
            with self.subTest(name):
                data = mkdrw.make(name)
                self.assertLessEqual(len(data), 2048)               # one block of the disk
                files = self.draw("RP\r\rS\x15A\r", files=[("P.DRW", data)])
                self.assertEqual(elements(files["A.DRW"]), elements(data))

    def test_leaves(self):
        """an unsaved picture is asked about; it ends"""
        self.draw("CAB " + move(1, 1) + " \r5F" + "\xff" * 9)
        self.assertIn("exit ", self.how)

    def test_dialogs(self):
        """what they cover comes back; an unsaved picture can be saved on the way out"""
        bar = "CAB " + move(2, 1) + " \r"
        self.draw(bar + "S\x1b")
        before = self.picture.vdc[0x4000:0xBF40]
        self.draw(bar + "S")
        self.assertNotEqual(self.picture.vdc[0x4000:0xBF40], before)
        self.draw(bar + "SS\x1bS\x1b")
        self.assertEqual(self.picture.vdc[0x4000:0xBF40], before)
        self.draw(bar + "SA?\r\r\x1b")                          # an alert over the dialog
        self.assertEqual(self.picture.vdc[0x4000:0xBF40], before)
        self.assertIn("ONE.DRW", self.draw(bar + "5SONE\r" + "\xff" * 9))
        self.assertIn("exit ", self.how)
        two = self.draw(bar + "SA\rS\x15A.DRW\r\t\rSB\r")          # Replace? Cancel
        self.assertEqual(sorted(two), ["A.DRW"])

    def test_choose(self):
        """a name from the list: down into it, down, RETURN"""
        a, b = (self.draw("CAB " + move(n, 1) + " \rSX\r")["X.DRW"] for n in (1, 3))
        files = [("AA.DRW", a), ("BB.DRW", b), ("CC.TXT", b)]
        d = self.draw("R" + "\x18\x18\r" + "\rS\x15NEW\r", files=files)
        self.assertEqual(d["NEW.DRW"], b)
        d = self.draw("R" + "\tA\r" + "\rS\x15NEW\r", files=files)
        self.assertEqual(d["NEW.DRW"], a)

    def test_mouse(self):
        """clicks in the menus and on the drawing surface"""
        self.draw("CA2" + "\xff" * 12, mouse="0,0,0 " * 12 + "0,0,1 0,0,0 40,-20,0 0,0,0 0,0,1 0,0,0 ")
        self.assertTrue(any(self.picture.at(x, y) == 15 for x in range(330, 380) for y in range(104, 116)))


if __name__ == "__main__":
    unittest.main()
