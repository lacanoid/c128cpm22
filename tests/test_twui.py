"""twui.hz, the menus, alerts and dialogs of TWIN's programs in HZ/M: CKUI.COM on the host with a VDC (z80run -v)."""
import glob
import os
import re
import shutil
import subprocess
import tempfile
import unittest

import test_mode

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CKUI = os.path.join(test_mode.BUILD, "ckui.com")
UP, DOWN, LEFT, RIGHT, NOW = b"\x05", b"\x18", b"\x13", b"\x04", b"\xff"


@unittest.skipUnless(shutil.which("cc") and os.path.exists(CKUI), "needs cc and build/ckui.com")
class Twui(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.mkdtemp()
        cls.exe = test_mode.emulator(cls.dir)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.dir)

    def go(self, keys):
        """-> the screen's rows, their attributes"""
        k = os.path.join(self.dir, "KEYS")
        with open(k, "wb") as f:
            f.write(keys + NOW)
        out = subprocess.run([self.exe, CKUI, self.dir, k, "-v"], stdout=subprocess.PIPE, timeout=30).stdout
        rows = [out[i * 81:i * 81 + 80].decode("latin1") for i in range(25)]        # (0Ah is a frame's glyph too)
        return rows, [bytes.fromhex(x.decode()) for x in out[25 * 81:].split(b"\n")[:25]]

    def said(self, keys):
        return self.go(keys)[0][24].strip()

    def lit(self, a, row):
        return [i for i, x in enumerate(a[row]) if x & 0x7F == 0x0F]

    def test_menu(self):
        s, a = self.go(b" ")
        self.assertEqual(s[0][1:12], " CKUI  Try ")
        self.assertEqual(s[2][2:24].split()[:3], ["About", "CKUI...", "A"])
        self.assertEqual(self.lit(a, 0), list(range(1, 7)))
        self.assertTrue(self.lit(a, 2) and not self.lit(a, 4))
        before, _ = self.go(b"")
        self.assertEqual(self.go(b" \x1b")[0], before)            # all as it was
        self.assertEqual(self.go(b" \t\x1b")[0], before)

    def test_menu_keys(self):
        _, a = self.go(b" " + DOWN)                               # over the line, and round
        self.assertTrue(self.lit(a, 4))
        _, a = self.go(b" " + DOWN * 2)
        self.assertTrue(self.lit(a, 2))
        _, a = self.go(b" " + UP)
        self.assertTrue(self.lit(a, 4))
        _, a = self.go(b" " + LEFT + UP)                          # not on one that is off: the mark is the last
        self.assertTrue(self.lit(a, 6))
        s, _ = self.go(b"m \t")
        self.assertEqual(s[6][8:10], "\x44 ")
        s, _ = self.go(b" \tm \t")                                # its key chooses it
        self.assertEqual(s[6][8:10], "\x44 ")
        _, a = self.go(b" \tm \t")                                # opened again: where it was
        self.assertTrue(self.lit(a, 6))
        s, _ = self.go(b"m \t" + UP + b"\r \t")
        self.assertEqual(s[6][8:10], "  ")

    def test_alert(self):
        self.assertEqual(self.said(b"?\r"), "1")
        self.assertEqual(self.said(b"?\t\r"), "2")
        self.assertEqual(self.said(b"?" + LEFT + b" "), "3")
        self.assertEqual(self.said(b"?c"), "2")
        self.assertEqual(self.said(b"?\x1b"), "0")
        s, a = self.go(b"?")
        self.assertIn("Tea or coffee?", s[11])
        self.assertIn("[  Tea   ]  [ Coffee ]  [Neither ]", s[13])

    def test_dialog(self):
        s, a = self.go(b"d")
        self.assertIn(" A dialog ", s[7])
        self.assertIn("(*) Red", s[12])
        self.assertIn("A name, please.", "".join(self.go(b"d\r")[0]))
        self.assertEqual(self.said(b"d\r\rGrace\r"), "Grace")     # the alert goes, the field is where it was
        self.assertEqual(self.said(b"dGrace\x1b"), "Cancel")
        self.assertEqual(self.said(b"dAxc" + LEFT + b"b" + LEFT * 2 + b"\x7f" + b"\r"), "xbc")
        self.assertEqual(self.said(b"dabc\x15z\r"), "z")
        self.assertEqual(self.said(b"d" + b"0123456789" * 4 + b"\r"), "0123456789" * 3)
        s, _ = self.go(b"d" + b"0123456789" * 2)
        self.assertIn("567890123456789 ", s[9])
        self.assertIn("4567890123456789", self.go(b"d" + b"0123456789" * 2 + LEFT)[0][9])
        s, _ = self.go(b"da\t " + DOWN * 2 + b" ")
        self.assertIn("[x] Loud", s[11])
        self.assertIn("( ) Red", s[12])
        self.assertIn("(*) Green", s[13])
        self.assertEqual(self.said(b"da\tc"), "Cancel")

    def test_list(self):
        s, a = self.go(b"l")
        self.assertIn("ANT", s[8])
        self.assertIn("DOG", s[12])
        self.assertEqual(self.said(b"l" + DOWN * 7 + b"\r"), "GNU")
        s, _ = self.go(b"l" + DOWN * 7)
        self.assertIn("COW", s[8])
        self.assertIn("GNU", s[12])
        self.assertEqual(self.said(b"lh\t\r"), "HEN")
        self.assertEqual(self.said(b"l" + DOWN * 30 + UP + b"\r"), "HEN")
        self.assertEqual(self.said(b"l\x1b"), "None")

    def test_alert_buttons(self):
        """A button has room for 8 letters; more once wrote over memory (GSXDRAW, v0.10)"""
        n = 0
        for f in glob.glob(os.path.join(ROOT, "src/test/cpm/*.hz")):
            with open(f) as h:
                for b in re.findall(r'alert\((?:"[^"]*"|[^",()]*), "([^"]*)"', h.read()):
                    for label in b.split("\\0"):
                        n += 1
                        self.assertLessEqual(len(label), 8, (os.path.basename(f), label))
        self.assertGreater(n, 10)


if __name__ == "__main__":
    unittest.main()
