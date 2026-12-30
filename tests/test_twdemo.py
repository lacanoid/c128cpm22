"""TWDEMO.COM on the host with a VDC (z80run -v): its menus, windows and dialogs, and what is put back; with the mouse and a
real accessory in cpm128 (unix/). twui.hz by itself: test_twui.py."""
import os
import re
import shutil
import subprocess
import tempfile
import unittest

import test_mode
import test_unix

COM = os.path.join(test_mode.BUILD, "twdemo.com")
UP, DOWN, LEFT, RIGHT, NOW = b"\x05", b"\x18", b"\x13", b"\x04", b"\xff"
DESK = b"x"             # any key ends the tour; X closes the front window, Mouse, too


@unittest.skipUnless(shutil.which("cc") and os.path.exists(COM), "needs cc and build/twdemo.com")
class Twdemo(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.mkdtemp()
        cls.exe = test_mode.emulator(cls.dir)
        for n in ("CALC.ACC", "NOTEPAD.ACC"):
            open(os.path.join(cls.dir, n), "wb").close()

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.dir)

    def go(self, keys):
        k = os.path.join(self.dir, "KEYS")
        with open(k, "wb") as f:
            f.write(keys + NOW)
        out = subprocess.run([self.exe, COM, self.dir, k, "-v"], stdout=subprocess.PIPE, timeout=60).stdout
        rows = [out[i * 81:i * 81 + 80].decode("latin1") for i in range(25)]
        return rows, [bytes.fromhex(x.decode()) for x in out[25 * 81:].split(b"\n")[:25]]

    def same(self, a, b):
        """but for the clock and the Mouse window's count"""
        a, b = ([re.sub(r"Events  \d+", "", r[:70]) for r in self.go(k)[0]] for k in (a, b))
        self.assertEqual(a, b)

    def test_desk_menu(self):
        s, _ = self.go(DESK + b"d")
        self.assertEqual([r[4:18].strip() for r in s[2:8]], ["About TWIN...", "\x01" * 14, "Calc", "Notepad", "\x01" * 14, "Quit..."])

    def test_all_is_put_back(self):
        """what opens and closes leaves nothing behind"""
        for keys in b" \x1b", b"w\t\t\t\x1b", b"o\x05\r\x1b", b"n\x1b", b"c\x1b", b"c" + DOWN * 9 + b"\x1b", b"q\x1b", b"f ", b"5x", UP + DOWN:
            with self.subTest(keys=keys):
                self.same(DESK + b"\t" * 3 + keys, DESK + b"\t" * 3)

    def test_windows(self):
        s, a = self.go(DESK + b"1" + DOWN * 2 + RIGHT * 3)
        self.assertEqual(s[5].find(" Welcome ", 8), 7 + 21)
        self.assertEqual(a[5][7] & 0x7F, 0x0F)
        s, _ = self.go(DESK + b"1" + DOWN * 40 + RIGHT * 60)            # as far as the edge
        self.assertIn(" Welcome ", s[13])
        s, _ = self.go(DESK + b"xxxx")
        self.assertEqual({r for r in s[1:24]}, {"V" * 80})
        _, a = self.go(DESK + b"xxxxw")
        self.assertEqual([a[r][10] & 0x7F for r in (8, 9, 10, 11)], [0x4E] * 3 + [0x4F])        # nothing to close

    def test_title(self):
        s, _ = self.go(DESK + b"1n\x15My own\r")
        self.assertIn(" My own ", s[3])
        self.assertIn("A window needs a name.", "".join(self.go(DESK + b"1n\x15\r")[0]))
        self.same(DESK + b"1n\x15My own\rw" + UP * 2 + b"\r", DESK + b"1" + b"w" + UP * 2 + b"\r")      # Tidy up

    def test_settings(self):
        s, _ = self.go(DESK + b"o" + UP + b"\rs\r")
        self.assertEqual(s[1], "\xb0" * 80)
        s, a = self.go(DESK + b"c" + DOWN * 9 + b"\r")
        self.assertEqual(a[1][0] & 0x7F, 10)
        self.same(DESK + b"o" + UP + b"\rs\x1b", DESK)

    def test_cpm128(self):
        """accessories, the mouse: click, drag, and hold the button down to an item"""
        disk = os.path.join(test_mode.BUILD, "cpm22.d81")
        if not os.path.exists(test_unix.RUN) or not os.path.exists(disk):
            self.skipTest("make unix system first")
        r = subprocess.run([test_unix.RUN, "-s", "-", disk], input="""wait 60
type MODE CO80\\r
wait
type USER 6\\r
wait
send TWDEMO\\r
until TWIN demo
send 1
wait
click 3 0
wait
expect Calendar
click 6 6
wait
send \\e
wait
drag 30 3 34 6
wait
expect SPACE menus
move 10 0
down
wait
move 10 11
wait
up
run 1
without Its new name
expect TWIN: Textmode
send q
until Quit the TWIN demo?
send \\r
wait
rom
expect A>
without TWIN demo
""", capture_output=True, text=True, timeout=100)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)


if __name__ == "__main__":
    unittest.main()
