"""SETUP.COM on the host with a VDC (z80run -v): what it shows of a CONFIG.INI and what it writes. When it went from
assembler to HZ/M, 3000 random files with random keys gave the same screens and files as before."""
import os
import shutil
import subprocess
import tempfile
import unittest

import test_mode

SETUP = os.path.join(test_mode.BUILD, "setup.com")
UP, DOWN, LEFT, NOW = b"\x05", b"\x18", b"\x13", b"\xff"


@unittest.skipUnless(shutil.which("cc") and os.path.exists(SETUP), "needs cc and build/setup.com")
class Setup(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.mkdtemp()
        cls.exe = test_mode.emulator(cls.dir)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.dir)

    def go(self, ini, keys, *files):
        """-> the screen's rows, CONFIG.INI afterwards (None: there is none)"""
        with tempfile.TemporaryDirectory() as d:
            name = os.path.join(d, "CONFIG.INI")
            if ini is not None:
                with open(name, "wb") as f:
                    f.write(ini.encode().ljust((len(ini) + 127) // 128 * 128, b"\x1a"))
            for x in files:
                open(os.path.join(d, x), "wb").close()
            with open(os.path.join(d, "KEYS"), "wb") as f:
                f.write(keys)
            out = subprocess.run([self.exe, SETUP, d, os.path.join(d, "KEYS"), "-v"], stdout=subprocess.PIPE, timeout=30).stdout
            text = None
            if os.path.exists(name):
                with open(name, "rb") as f:
                    text = f.read().split(b"\x1a")[0].decode()
            self.assertNotIn("CONFIG.$$$", os.listdir(d))
            return [l[20:60].decode("latin1") for l in out.split(b"\n")[:25]], text

    def shown(self, ini, *files):
        rows, _ = self.go(ini, NOW, *files)
        return {r[2:20].strip(): r[22:38].strip() for r in rows[2:20]}

    def test_shows(self):
        s = self.shown("[DISPLAY]\r\nSCREEN=CO80 ; x\r\nCOLOR=LGREEN,1\r\nFONT=A\r\n[KEYBOARD]\r\nDELAY=20\r\n[SOUND]\r\nVOL=15\r\nBELL=OFF\r\n"
                       "[MOUSE]\r\nshape=box\r\n[KEYS]\r\nRATE=5\r\nSMOOTH=2", "A.FNT", "B.FN1", "C.FNX")
        self.assertEqual((s["Screen"], s["Text colour"], s["Background"]), ("80, colour", "light green", "dark grey"))
        self.assertEqual((s["Key delay, 1/60 s"], s["Volume"], s["Bell"], s["Pointer"]), ("20", "15", "off", "box"))
        self.assertEqual((s["Key repeats / s"], s["Smooth scrolling"], s["Font"]), ("not set", "not set", "A.FNT"))

    def test_changes_only_what_changed(self):
        ini = "; mine\r\n[DISPLAY]\r\ncolor=white ; text\r\nLIGHTS=ON\r\n\r\n[NET]\r\nPROXY=1.2.3.4:8\r\n"
        _, t = self.go(ini, DOWN * 2 + b"  s" + NOW)
        self.assertEqual(t, ini.replace("color=white", "COLOR=WHITE,DGREY"))
        self.assertEqual(self.go(ini, b"s" + NOW)[1], ini)

    def test_new_sections_and_foreign_words(self):
        """a section that is not there comes at the end; a line with words SETUP does not know stays, ours after it"""
        _, t = self.go("[SOUND]\r\nBELL 0 PITCH=500\r\n", DOWN * 8 + b" " + UP * 3 + b" s" + NOW)
        self.assertEqual(t, "[SOUND]\r\nBELL 0 PITCH=500\r\nBELL=1\r\n\r\n[KEYBOARD]\r\nDELAY=24\r\n")

    def test_not_set_goes(self):
        _, t = self.go("[KEYBOARD]\r\nDELAY=1 ; short\r\nRATE=9\r\n", DOWN * 5 + LEFT + b"s" + NOW)
        self.assertEqual(t, "[KEYBOARD]\r\nRATE=9 ; short\r\n")

    def test_types(self):
        ini = "[OPEN]\r\nTXT=VI\r\nASM=VI ; asm\r\n"
        rows, t = self.go(ini, b"f" + DOWN * 2 + b"\rdrw=2:gsxdraw\rs" + NOW)
        self.assertEqual(rows[4][2:34].rstrip(), ".DRW  opens with 2:GSXDRAW")
        self.assertIn("TXT=VI\r\nASM=VI\r\nDRW=2:GSXDRAW\r\n", t)
        _, t = self.go(ini, b"f\r" + b"\x7f" * 9 + b"\rs" + NOW)
        self.assertNotIn("TXT", t)
        rows, _ = self.go(ini, b"f\r" + b"\x7f" * 9 + b"LONG=X\r" + NOW)
        self.assertIn("at most 3 letters", rows[21])

    def test_all_types_that_fit(self):
        """none is lost, and there is no line for one more"""
        ini = "[OPEN]\r\n" + "".join("T%02d=P%d\r\n" % (i, i) for i in range(17))
        rows, t = self.go(ini, b"f" + UP + b"\r\x7f9\rs" + NOW)
        self.assertEqual(rows[18][2:28].rstrip(), ".T16  opens with P19")
        self.assertIn("T15=P15\r\nT16=P19\r\n", t)

    def test_quit(self):
        rows, t = self.go(None, b" q" + NOW)
        self.assertIn("Not saved!", rows[21])
        self.assertIsNone(t)

    def test_no_room(self):
        ini = "; " + "x" * 4080 + "\r\n"
        rows, t = self.go(ini, b" s" + NOW)
        self.assertIn("No room", rows[21])
        self.assertEqual(t, ini)


if __name__ == "__main__":
    unittest.main()
