"""CKTERM's low-res picture (tools/mkpic.py), and files that go on on a
1581's directory track (tools/mkd64.py)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
import mkd64  # noqa: E402
import mkpic  # noqa: E402


class Pic(unittest.TestCase):
    def test_packed_picture_is_whole(self):
        rows = mkpic.bytes_of(mkpic.scene())
        self.assertEqual([len(r) for r in rows], [80] * 100)
        packed = b"".join(mkpic.pack(r) for r in rows) + b"\0"
        self.assertEqual(mkpic.unpack(packed), b"".join(rows))

    def test_sprites_fit_ckterm(self):
        for name in mkpic.SPRITES:          # lores.inc: LRSV, LRCMP
            rows = mkpic.sprite(name)
            self.assertLessEqual(len(rows[0]) // 2, 12)
            self.assertLessEqual((len(rows[0]) // 2 + 1) * (len(rows) + 1), 143)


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
