"""GSXDRAW.COM (src/test/cpm/gsxdraw.hz) on the host's Z80 with our GSX, its driver and a VDC: keys typed into it, then
the file it saved and the picture. The cursor begins in the middle, at 320, 100: 16384, 16380."""
import os
import random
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
        text = data[at + 8 + 4 * points:at + n].rstrip(b"\0").decode("latin1") if kind == TEXT else ""
        out.append((kind, colour, style, list(zip(p[::2], p[1::2])), text))
        at += n


@unittest.skipUnless(all(os.path.exists(os.path.join(B, n)) for n in NEEDS), "make build/gsxdraw.com build/z80run first")
class GsxDraw(unittest.TestCase):
    def draw(self, keys, files=(), args=(), mouse=None, held=None):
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
            env = dict(os.environ, Z80DUMP=dump, Z80MAX="40000000000", **({"MOUSE": mouse} if mouse else {}), **({"HELD": str(held)} if held else {}))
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
                if n.endswith((".DRW", ".GEM", ".WMF", ".SVG")):
                    with open(os.path.join(d, n), "rb") as f:
                        self.files[n] = f.read()
        return self.files

    def saved(self, keys, **kw):
        """what it saves after these keys in a new picture (File, Save)"""
        return elements(self.draw(keys + "FSA.DRW\r", **kw)["A.DRW"])

    M = (16384, 16380)

    def test_shapes(self):
        e = self.saved("AB " + move(2, 1) + " " +                               # a bar
                       "AD " + move(2, 0) + " " +                              # a disc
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
        self.draw("AB " + move(4, 3) + " CG")
        at = self.picture.at
        self.assertEqual({at(x, y) for y in range(100, 124) for x in range(320, 390)}, {5})
        self.assertNotIn(5, {at(x, y) for y in range(96, 134) for x in list(range(300, 314)) + list(range(410, 430))})
        self.assertIn(15, {at(x, y) for x in range(320, 400) for y in (95, 96, 97)})

    def test_change(self):
        two = "AB " + move(2, 1) + " AB " + move(-1, 2) + " "
        e = self.saved(two + "CRS4" + "EB")
        self.assertEqual([x[:3] for x in e], [(BAR, 1, 5, )[:3], (BAR, 7, 1)])     # red, halftone 4, now the first
        e = self.saved(two + "S1\x7f")
        self.assertEqual(len(e), 1)
        e = self.saved(two + "\x7fU")
        self.assertEqual(len(e), 2)
        e = self.saved(two + "ED" + "M" + "EM\x1b")                               # nothing is current: no Move
        self.assertEqual(len(e), 1)

    def test_move_copy_scale(self):
        bar = "AB " + move(2, 1) + " "
        e = self.saved(bar + "M " + move(3, -2) + " \r")
        self.assertEqual(e[0][3], [(19456, 13104), (21504, 14742)])
        e = self.saved(bar + "EC " + move(3, 0) + " " + move(3, 0) + " \r")
        self.assertEqual([x[3][0][0] for x in e], [x[3][0][0] for x in e][:1] + [e[0][3][0][0] + 3072, e[0][3][0][0] + 6144])
        e = self.saved(bar + "ES " + move(-4, -4) + " ")
        a, b = e[0][3]
        self.assertEqual((b[0] - a[0], b[1] - a[1]), (4096, 6552))

    def test_select(self):
        """the one in front, then the one behind it"""
        both = "AB " + move(4, 4) + " " + move(-3, -3) + "AB " + move(1, 1) + " "
        e = self.saved(both + " " + "CR")
        self.assertEqual(sorted(x[1] for x in e), [1, 7])

    def test_recall(self):
        a = self.draw("AC " + move(3, 0) + " FSCIRC.DRW\r")["CIRC.DRW"]
        b = self.draw("FS\x15B\r", files=[("CIRC.DRW", a)], args=["CIRC"])
        self.assertEqual(b["B.DRW"], a)
        first = [self.picture.at(x, 100) for x in range(640)]
        self.draw("FOCIRC\r" + "FS\x15C\r", files=[("CIRC.DRW", a)])
        self.assertEqual(self.files["C.DRW"], a)
        self.assertEqual([self.picture.at(x, 100) for x in range(640)], first)
        self.assertIn("A.DRW", self.draw("AC " + move(3, 0) + " " + "FOF\x15NONE\r\rFS\x15A.DRW\r"))   # none: ours stays
        for bad in (b"x" * 256, a[:8] + b"\xff\xff" + a[10:], a[:16] + b"\x05" + a[17:], b""):      # not ours, or damaged
            self.draw("FOBAD\r\r", files=[("BAD.DRW", bad)])

    def test_examples(self):
        """the pictures on the disk (tools/mkdrw.py): read, drawn and saved again, all is the same"""
        for name in mkdrw.PICTURES:
            with self.subTest(name):
                data = mkdrw.make(name)
                self.assertLessEqual(len(data), 4096 if name == "AMIGA" else 2048)     # one block of the disk (AMIGA: the desktop disk only)
                files = self.draw("FOP\r" + "FS\x15A.DRW\r", files=[("P.DRW", data)])
                self.assertEqual(elements(files["A.DRW"]), elements(data))

    def test_plain(self):
        """a black and white picture opens so and says so when it is saved; after it the colours come back"""
        wave, house = mkdrw.make("WAVE"), mkdrw.make("HOUSE")
        files = self.draw("FOW\r" + "FS\x15A.DRW\r" + "FO\x15H\r" + "FS\x15B\r", files=[("W.DRW", wave), ("H.DRW", house)])
        self.assertEqual((wave[10], files["A.DRW"][10], files["B.DRW"][10]), (1, 1, 0))
        self.assertEqual(elements(files["A.DRW"]), elements(wave))

    def test_shades(self):
        """in two colours a solid filling is a halftone as light as its colour; patterns, white and black stay"""
        def bar(i, colour, style):
            x, y = 1024 + i % 5 * 6144, 4914 + i // 5 * 8190
            return struct.pack("<H6B4H", 16, BAR, colour, style, 2, 0, 0, x, y, x + 4096, y + 4914)
        kinds = [(c, 1) for c in range(8)] + [(3, 5), (3, 8)]
        body = b"".join(bar(i, *k) for i, k in enumerate(kinds)) + b"\0\0"
        for plain in 0, 1:
            data = b"GSXDRAW1" + struct.pack("<HB5x", len(body), plain) + body
            data += bytes(-len(data) % 128)                                 # whole records
            self.draw("V\x1bG", files=[("A.DRW", data)], args=["A"])
            light = []
            for i in range(len(kinds)):
                x, y = 20 + i % 5 * 120 + 12, 30 + i // 5 * 50 + 8
                spots = [(a, b) for a in range(x, x + 40) for b in range(y, y + 16)]
                if plain:                                                       # (there are no colours: the points themselves)
                    lit = [self.picture.vdc[0x4000 + (199 - b) * 80 + (a >> 3)] << (a & 7) & 0x80 for a, b in spots]
                else:
                    lit = [self.picture.at(a, b) for a, b in spots]
                light.append(sum(v != 0 for v in lit) / len(lit))
            if plain:
                order = [light[c] for c in (0, 3, 1, 6, 2, 4, 5, 7)]            # black blue red magenta green cyan yellow white
                self.assertEqual(order, sorted(set(order)))
                self.assertEqual((order[0], order[1], order[-1]), (0, .125, 1))
                self.assertEqual(light[8:], pattern)                            # as in colour
            else:
                self.assertEqual(light[:8], [0] + [1] * 7)
                pattern = light[8:]

    def bitmap(self):
        v = self.picture.vdc
        return {(x, y) for y in range(200) for x in range(640) if v[0x4000 + y * 80 + (x >> 3)] << (x & 7) & 0x80}

    def test_zoom(self):
        """twice and four times as large: what is drawn has finer places, and all is as before when it is small again"""
        e = self.saved("2AB " + move(2, 1) + " ")
        self.assertEqual(e[0][3], [self.M, (17408, 17199)])
        e = self.saved("4AB " + move(2, 2) + " " + "M " + move(4, 0) + " \r")          # four times; moved there
        self.assertEqual(e[0][3], [(17408, 16380), (17920, 17199)])
        two = "AB " + move(2, 1) + " AC " + move(-3, 0) + " "
        self.draw(two + "R")
        small = self.picture.vdc[0x4000:0xBF40]
        for keys in "+-", "++1", "2H1", "4H--", "42-", "V+ 1":
            self.draw(two + keys)
            self.assertEqual(self.picture.vdc[0x4000:0xBF40], small, keys)
        # frames come and go, partly outside: the picture under them comes back
        self.draw(two + "++G")
        there = self.bitmap()
        for keys in "\t\t", "\x01\t\t", "M " + move(-4, 2) + "\r" + move(4, -2):
            self.draw(two + "++G" + keys)
            self.assertEqual(self.bitmap(), there, keys)

    def test_zoom_shapes(self):
        """boxes and large letters are where they should be, whole or not"""
        for up, size, keys in (100, 1, "++"), (100, 2, "+"), (100, 3, "++"), (104, 6, "++"), (100, 5, "+"):
            k = 1 << len(keys)
            for x in 320, 290, 230:
                p, q = (x * 32768 // 640 + 9, up * 32768 // 200 + 9), (x * 32768 // 640 + 9, 12000)
                text = b"Ag\0"
                body = struct.pack("<H6B4H", 16, BAR, 7, 1, 2, 0, 0, 100, 1000, 300, 1200)       # (this one has the frame, out of sight)
                body += struct.pack("<H6B2H", 12 + len(text), TEXT, 7, size, 1, 0, 0, *p) + text
                body += struct.pack("<H6B4H", 16, BAR, 7, 1, 2, 0, 0, *q, q[0] + 700, q[1] + 1500) + b"\0\0"
                data = b"GSXDRAW1" + struct.pack("<HB5x", len(body), 1) + body
                self.draw("GX\r" + keys + "X\r", files=[("A.DRW", data + bytes(-len(data) % 128))], args=["A"])
                view = 16384 - (32767 // k >> 1), 16221 - (30130 // k >> 1)
                left, low = view[0] * 640 * k >> 15, view[1] * 200 * k >> 15
                want = set()
                for i, c in enumerate("Ag"):
                    for r in range(8):
                        for b in range(8):
                            if glyph(ord(c))[r] << b & 0x80:
                                at = (p[0] * 640 * k >> 15) + (i * 8 + b) * size * k, (p[1] * 200 * k >> 15) + (6 - r) * size * k
                                want |= {(at[0] + a - left, 199 - (at[1] + b_ - low)) for a in range(size * k) for b_ in range(size * k)}
                x0, x1 = q[0] * 640 * k >> 15, (q[0] + 700) * 640 * k >> 15
                y0, y1 = q[1] * 200 * k >> 15, (q[1] + 1500) * 200 * k >> 15
                want |= {(a - left, 199 - (b - low)) for a in range(x0, x1 + 1) for b in range(y0, y1 + 1)}
                # beside the bar at the top and the cross in the middle
                there = {(a, b) for a in range(640) for b in range(18, 200)} - {(a, b) for a in range(308, 334) for b in range(98, 118)}
                self.assertGreater(len(want & there), 500)
                got = (self.bitmap() ^ want) & there
                self.assertEqual(sorted(got)[:12], [], (size, keys, x, len(got)))

    def test_zoom_cut(self):
        """areas and lines by chance, cut at the view's edges: at four times they are what they are at twice, but for some points on their edges"""
        for seed in range(100, 108):
            r = random.Random(seed)
            body = struct.pack("<H6B4H", 16, BAR, 7, 1, 2, 0, 0, 100, 1000, 300, 1200)
            for _ in range(3):
                kind = r.choice((BAR, POLYGON, POLYGON, LINES))
                n = 2 if kind == BAR else r.randrange(3, 9)
                p = [v for _ in range(n) for v in (r.randrange(32768), r.randrange(30000))]
                body += struct.pack("<H6B%dH" % (2 * n), 8 + 4 * n, kind, 7, r.choice((1, 1, 4, 5)) if kind != LINES else 1, n, 0, 0, *p)
            data = b"GSXDRAW1" + struct.pack("<HB5x", len(body) + 2, 1) + body + b"\0\0"
            seen = []
            for keys in "G2", "G4":
                self.draw(keys, files=[("A.DRW", data + bytes(-len(data) % 128))], args=["A"])
                seen.append(self.bitmap())
            bad = 0
            for x in range(8, 630, 3):
                for y in range(24, 190, 3):
                    near = {(320 + (x - 320) // 2 + i, 108 + (y - 108) // 2 + k) in seen[0] for i in range(-2, 3) for k in range(-2, 3)}
                    bad += len(near) == 1 and ((x, y) in seen[1]) != near.pop()
            self.assertLess(bad, 12, seed)

    def test_leaves(self):
        """an unsaved picture is asked about; it ends"""
        self.draw("AB " + move(1, 1) + " FEF" + "\xff" * 9)
        self.assertIn("exit ", self.how)

    def test_dialogs(self):
        """what they cover comes back; an unsaved picture can be saved on the way out"""
        bar = "AB " + move(2, 1) + " "
        self.draw(bar + "FS\x1b")
        before = self.picture.vdc[0x4000:0xBF40]
        self.draw(bar + "FS")
        self.assertNotEqual(self.picture.vdc[0x4000:0xBF40], before)
        self.draw(bar + "FSS\x1bFS\x1b")
        self.assertEqual(self.picture.vdc[0x4000:0xBF40], before)
        self.draw(bar + "FSA?\r\r\x1b")                          # an alert over the dialog
        self.assertEqual(self.picture.vdc[0x4000:0xBF40], before)
        self.assertIn("ONE.DRW", self.draw(bar + "FESONE.DRW\r" + "\xff" * 9))
        self.assertIn("exit ", self.how)
        two = self.draw(bar + "FSA.DRW\rFS\x15A.DRW\r\t\rFSB\r")          # Replace? Cancel
        self.assertEqual(sorted(two), ["A.DRW", "B.DRW"])

    def test_choose(self):
        """a name from the list: down into it, down, RETURN"""
        a, b = (self.draw("AB " + move(n, 1) + " FSX.DRW\r")["X.DRW"] for n in (1, 3))
        files = [("AA.DRW", a), ("BB.DRW", b), ("CC.TXT", b)]
        d = self.draw("FO" + "\x18\x18\r" + "FS\x15NEW\r", files=files)
        self.assertEqual(d["NEW.DRW"], b)
        d = self.draw("FO" + "\tA\r" + "FS\x15NEW\r", files=files)
        self.assertEqual(d["NEW.DRW"], a)

    def test_mouse(self):
        """clicks on the drawing surface"""
        self.draw("AB" + "\xff" * 12, mouse="0,0,0 " * 12 + "0,0,1 0,0,0 40,-20,0 0,0,0 0,0,1 0,0,0 ")
        self.assertTrue(any(self.picture.at(x, y) == 15 for x in range(330, 380) for y in range(104, 116)))

    def test_menus(self):
        """each menu, opened and left: the picture is as it was, to the point; the bar stays"""
        bar = "AB " + move(4, 4) + " "
        self.draw(bar)
        before = self.picture.vdc[0x4000:0xBF40]
        for keys in ("F\x1b", "E\x1b", "A\x1b", "C\x1b", "S\x1b", "V\x1b", "\r\x04\x04\x04\x04\x04\x04\x13\x1b", "\x1b\x18\x18\x05\x1b"):
            with self.subTest(keys):
                self.draw(bar + keys)
                self.assertEqual(self.picture.vdc[0x4000:0xBF40], before)
        self.assertEqual(self.picture.vdc[0x8000 + 79], 0xF0)                 # the bar's right end: black on white

    def test_menu_keys(self):
        """the shortcuts beside the items, TAB for the next element, what the menus say no to"""
        two = "AB " + move(2, 1) + " AB " + move(-1, 2) + " "
        self.assertEqual(elements(self.draw(two + "\x17A.DRW\r")["A.DRW"]), self.saved(two))         # ^W saves
        self.assertEqual([x[1] for x in self.saved(two + "\tCR")], [1, 7])                        # behind the last: the first
        self.assertEqual(len(self.saved("U" + "\x7f" + "M" + two)), 2)                            # nothing to do: nothing done
        self.assertEqual(self.saved("CRSF" + "\x1b" + "AB " + move(1, 1) + " ")[0][1], 1)         # for the next one
        self.assertEqual(self.saved("AW " + move(3, 0) + " " + move(-3, 3) + " ")[0][0], PIE)
        self.assertEqual(elements(self.draw(two + "\x0eF" + "FSA.DRW\r")["A.DRW"]), [])               # New


if __name__ == "__main__":
    unittest.main()
