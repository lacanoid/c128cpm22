"""tools/aplfont.py: the APL map and glyphs."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "..", "tools"))
import aplfont  # noqa: E402


class AplFont(unittest.TestCase):
    def test_map(self):
        m = aplfont.MAP
        self.assertEqual(len(m), 128)
        self.assertEqual(len(set(m)), 128)          # nothing twice
        for code, ch in ((0x90, "⎕"), (0x9E, "←"), (0xA9, "⌈"), (0xD5, "⌊"),
                         (0xE6, "⍴"), (0xEC, "⍳"), (0xFB, "⍋"), (0xFE, "¨")):
            self.assertEqual(m[code - 0x80], ch)    # as IBM 907

    def test_glyphs(self):
        g = aplfont.GLYPHS
        self.assertTrue(all(len(r) == 8 and any(r) for r in g.values()))
        self.assertEqual(len(set(map(tuple, g.values()))), len(g))
        for line in aplfont.ART.split("\n"):
            for row in line.split()[1:]:
                self.assertEqual(len(row), 7, line)
        self.assertTrue(all(chr(u) in aplfont.MAP for u in g))


if __name__ == "__main__":
    unittest.main()
