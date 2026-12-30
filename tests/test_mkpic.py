"""CKTERM's low-res picture (tools/mkpic.py), and files that go on on a
1581's directory track (tools/mkd64.py)."""
import os
import random
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
import mkd64  # noqa: E402
import mkpic  # noqa: E402
import pictures  # noqa: E402


class Pic(unittest.TestCase):
    """each release's (tools/pictures/): the old ones must still build"""
    def test_packed_picture_is_whole(self):
        for r in pictures.releases():
            with self.subTest(r):
                rows = mkpic.bytes_of(pictures.get(r).beach())
                self.assertEqual([len(b) for b in rows], [80] * 100)
                raw = b"".join(rows) + mkpic.turning(pictures.get(r))[1]
                self.assertEqual(mkpic.unpack(mkpic.pack(raw)), raw)

    def test_packing(self):
        rnd = random.Random(1)
        for data in (b"", b"a", b"ab", bytes(300), b"abc" * 100, bytes(range(256)) * 3,
                     bytes(rnd.randrange(3) for _ in range(900)), rnd.randbytes(400)):
            self.assertEqual(mkpic.unpack(mkpic.pack(data)), data)

    def test_the_wheel(self):
        """v0.10's: its places differ, begin with the picture's, and stay out of the riders' way"""
        p = pictures.get("v0.10")
        turns = list(p.turns())
        self.assertEqual(p.SPOKES * p.PHASES * 4, p.STEPS)      # as fast as the riders
        self.assertEqual(len({str(t) for t in turns}), p.PHASES)
        pic = p.beach()
        for (x, y, w, h), rows in zip(p.bands(), turns[0]):
            self.assertEqual([r[x:x + w] for r in pic[y:y + h]], rows)
        for x, y in p.BEACH["way"]:
            self.assertTrue(4 < x <= 160 - 18 and 3 <= y <= 90 - 12, (x, y))

    def test_sprites_fit_ckterm(self):
        for r in pictures.releases():
            p = pictures.get(r)
            for name in p.SPRITES:              # lores.inc: LRSV, LRCMP
                with self.subTest(r + " " + name):
                    rows = mkpic.sprite(p.SPRITES, name)
                    self.assertLessEqual(len(rows[0]) // 2, 12)
                    self.assertLessEqual((len(rows[0]) // 2 + 1) * (len(rows) + 1), 143)
            for name, (x, y, end) in p.BEACH["sprites"].items():
                with self.subTest(r + " " + name + "'s way"):
                    rows = mkpic.sprite(p.SPRITES, name)
                    self.assertLessEqual(max(x, end) + len(rows[0]), 160)
                    self.assertLessEqual(y + len(rows) + 3 * ("bob" in p.BEACH["moves"][name][0]), 100)
                    if end:                     # it comes to LRLEFT by twos
                        self.assertEqual((x - p.BEACH["left"]) % 2, 0)

    def test_each_release_differs(self):
        seen = [pictures.get(r).beach() for r in pictures.releases()]
        self.assertTrue(all(a != b for i, a in enumerate(seen) for b in seen[:i]))
        self.assertRaises(SystemExit, pictures.get, "v0.1")


class Track40(unittest.TestCase):
    def test_long_boot_file(self):
        data = bytes(i * 7 & 0xFF for i in range(20000))
        img = mkd64.build(os.devnull + ".d81", None, b"", "T", "TT",
                          prgs=[("LONG", data)], cpm1581=True)
        t, s = img.read(40, 3)[3:5]
        out, seen = b"", []
        while t:
            seen.append((t, s))
            sec = img.read(t, s)
            t, s, body = sec[0], sec[1], sec[2:]
            out += body if t else body[:s - 1]
        self.assertEqual(out, data)
        self.assertTrue({t for t, _ in seen} <= {1, 2, 40})
        self.assertTrue(all(s >= 20 for t, s in seen if t == 40))


if __name__ == "__main__":
    unittest.main()
