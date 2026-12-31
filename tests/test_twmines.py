"""TWMINES.COM (src/test/cpm/twmines.hz) on the host with a VDC (z80run -v), by its keys; with the mouse in cpm128 (unix/)."""
import os
import shutil
import subprocess
import tempfile
import unittest

import test_mode
import test_unix

COM = os.path.join(test_mode.BUILD, "twmines.com")
UP, DOWN, LEFT, RIGHT, NOW = b"\x05", b"\x18", b"\x13", b"\x04", b"\xff"
COVERED, FLAG, MINE, WRONG, OPEN = range(5)


@unittest.skipUnless(shutil.which("cc") and os.path.exists(COM), "needs cc and build/twmines.com")
class Twmines(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.mkdtemp()
        cls.exe = test_mode.emulator(cls.dir)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.dir)

    def go(self, keys, size=(9, 9)):
        """the screen after these keys: its rows, and the field as (kind, number)"""
        with tempfile.TemporaryDirectory() as d:
            k = os.path.join(d, "KEYS")
            with open(k, "wb") as f:
                f.write(keys + NOW)
            out = subprocess.run([self.exe, COM, d, k, "-v"], stdout=subprocess.PIPE, timeout=60).stdout
        rows = [out[i * 81:i * 81 + 80].decode("latin1") for i in range(25)]
        self.attributes = [bytes.fromhex(x.decode()) for x in out[25 * 81:].split(b"\n")[:25]]
        high, wide = size
        top, left = 1 + (23 - high - 4) // 2 + 3, (80 - 2 * wide - 4) // 2 + 2
        self.assertIn(" Mines ", rows[top - 3])
        field = {}
        for r in range(high):
            for c in range(wide):
                two = rows[top + r][left + 2 * c:left + 2 * c + 2]
                n = ord(two[0]) - 0x60
                self.assertEqual(ord(two[1]), 0x61 + n)
                self.assertTrue(self.attributes[top + r][left + 2 * c] & 0x80)
                field[r, c] = (min(n // 2, OPEN), max(n // 2 - OPEN, 0))
        self.left, self.time = rows[top - 2][left:left + 3], rows[top - 2][left + 2 * wide - 3:left + 2 * wide]
        return rows, field

    def around(self, p, field):
        return [q for q in ((p[0] + i, p[1] + k) for i in (-1, 0, 1) for k in (-1, 0, 1)) if q != p and q in field]

    def keys(self, cells, at, key=b" "):
        out = b""
        for r, c in cells:
            out += (DOWN * (r - at[0]) if r > at[0] else UP * (at[0] - r)) + (RIGHT * (c - at[1]) if c > at[1] else LEFT * (at[1] - c)) + key
            at = r, c
        return out

    def game(self, start, size, middle, mines):
        """lost first, so that all mines are seen; then the same again, won"""
        first = start + b" "
        _, field = self.go(first, size)
        self.assertEqual(field[middle], (OPEN, 0), "the first square has no mine beside it")
        self.assertEqual(self.left, "%03d" % mines)
        shut = [p for p in field if field[p][0] == COVERED]
        rows, field = self.go(first + self.keys(shut, middle), size)
        self.assertIn("A mine!", rows[24])
        there = {p for p in field if field[p][0] == MINE}
        self.assertEqual(len(there), mines)
        for p, (kind, n) in field.items():
            if kind == OPEN:
                self.assertEqual(n, sum(q in there for q in self.around(p, field)), p)
        self.assertEqual({q for q in self.around(middle, field)} & there, set())
        clear = [p for p in shut if p not in there]
        rows, field = self.go(first + self.keys(clear, middle), size)
        self.assertIn("All found, in ", rows[24])
        self.assertEqual({p for p in field if field[p][0] == FLAG}, there)
        self.assertEqual({p for p in field if field[p][0] == OPEN}, set(field) - there)
        self.assertEqual(self.left, "000")
        return there, first

    def test_small(self):
        there, first = self.game(b"", (9, 9), (4, 4), 10)
        # flags: a wrong one is shown when it is lost; one is taken away; none on an open square
        p = min(there)
        spare = min(q for q in self.go(first)[1].items() if q[1][0] == COVERED and q[0] not in there)[0]
        _, field = self.go(first + b"f" + self.keys([p, spare], (4, 4), b"f"))
        self.assertEqual((field[p][0], field[spare][0], self.left), (FLAG, FLAG, "008"))
        _, field = self.go(first + self.keys([p, spare, p], (4, 4), b"f") + b" ")
        self.assertEqual((field[p][0], self.left), (MINE, "009"))
        self.assertEqual(field[spare][0], WRONG)
        _, field = self.go(first + self.keys([p], (4, 4), b"f") + b"  ")
        self.assertEqual(field[p][0], FLAG, "a flag is not stepped on")

    def test_number(self):
        """SPACE on a number whose mines have flags uncovers the rest round it"""
        there, first = self.game(b"", (9, 9), (4, 4), 10)
        field = self.go(first)[1]
        for p, (kind, n) in sorted(field.items()):
            near = [q for q in self.around(p, field) if field[q][0] == COVERED]
            mines = [q for q in near if q in there]
            if kind == OPEN and n and len(near) > n:
                break
        else:
            self.skipTest("no such number in this game")
        keys = first + self.keys(mines, (4, 4), b"f")
        _, before = self.go(keys + self.keys([p], mines[-1], b""))
        _, after = self.go(keys + self.keys([p], mines[-1]))
        self.assertEqual([before[q][0] for q in near if q not in there], [COVERED] * (len(near) - n))
        self.assertEqual([after[q][0] for q in near if q not in there], [OPEN] * (len(near) - n))

    def test_middle(self):
        self.game(b"2", (16, 16), (7, 7), 40)

    def test_large(self):
        self.game(b"3", (16, 30), (7, 14), 99)

    def test_menus(self):
        plain = self.go(b"")[0]
        self.assertEqual(self.go(b"g\x1b")[0], plain)
        self.assertEqual(self.go(b"d\r\r")[0], plain)
        self.assertEqual(self.go(b"3g1")[0], plain)
        self.assertEqual(self.go(b" n")[0][5:20], self.go(DOWN + b"n")[0][5:20])

    def test_edges(self):
        """the cursor comes in again on the other side"""
        for key, n, at in ((UP, 6, (8, 4)), (DOWN, 6, (0, 4)), (LEFT, 6, (4, 8)), (RIGHT, 6, (4, 0))):
            _, field = self.go(key * n + b"f")
            self.assertEqual([p for p in field if field[p][0] == FLAG], [at])

    def test_cpm128(self):
        disk = os.path.join(test_mode.BUILD, "cpm22.d81")
        if not os.path.exists(test_unix.RUN) or not os.path.exists(disk):
            self.skipTest("make unix system first")
        with tempfile.TemporaryDirectory() as d:
            copy = os.path.join(d, "a.d81")
            shutil.copy(disk, copy)
            img = os.path.join(test_mode.BUILD, "cpmimg")
            subprocess.run([img, copy, "era", "3:TWMINES.COM"], capture_output=True)
            subprocess.run([img, copy, "put", "-u", "3", COM + "=TWMINES.COM"], check=True, capture_output=True)
            r = subprocess.run([test_unix.RUN, "-s", "-", copy], input="""wait 60
type MODE CO80\\r
wait
type USER 3\\r
wait
type TWMINES\\r
until Mouse: left
rclick 32 9
wait
expect 009
drag 34 6 20 3
wait
rclick 18 6
wait
expect 010
click 5 0
wait
expect Calendar
click 8 6
wait
send \\e
wait
send q
wait
rom
expect A>
without Mines
""", capture_output=True, text=True, timeout=100)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)


if __name__ == "__main__":
    unittest.main()
