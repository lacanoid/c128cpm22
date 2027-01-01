"""CALENDAR.ACC, PUZZLE.ACC, MINES.ACC, KEYCAPS.ACC, CONTROL.ACC and SOUNDS.ACC
(src/test/cpm) on the host: their keys, and what they show."""
import calendar
import datetime
import os
import random
import shutil
import subprocess
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASL, P2BIN = (os.path.join(ROOT, "tools/bin", n) for n in ("asl", "p2bin"))
CC = shutil.which("cc")
LEFT, RIGHT, UP, DOWN = "\x13", "\x04", "\x05", "\x18"
DAY = datetime.timedelta(1)


@unittest.skipUnless(CC and os.path.exists(ASL), "needs cc and asl")
class Accs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.d = cls.tmp.name
        cls.run_ = os.path.join(cls.d, "accrun")
        subprocess.run([CC, "-O1", "-w", "-o", cls.run_, os.path.join(ROOT, "tests/accrun.c")], check=True)
        for n in ("calendar", "puzzle", "mines", "keycaps", "control", "sounds", "memory"):
            p = os.path.join(cls.d, n)
            subprocess.run([ASL, "-q", "-i", os.path.join(ROOT, "src/test/cpm"), "-i", os.path.join(ROOT, "src/bios"),
                            "-o", p + ".p", os.path.join(ROOT, "src/test/cpm", n + ".z80")], check=True)
            subprocess.run([P2BIN, "-q", "-l", "$00", "-r", "$C000-$", p + ".p", p + ".acc"], check=True)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def setUp(self):
        self.files = tempfile.TemporaryDirectory()
        self.addCleanup(self.files.cleanup)

    def show(self, name, keys):
        r = subprocess.run([self.run_, os.path.join(self.d, name + ".acc"), self.files.name],
                           input=keys.encode("latin1"), capture_output=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.log = r.stderr.decode().splitlines()
        out = r.stdout
        self.at = [bytes.fromhex(x.decode()) for x in out[25 * 81:].split(b"\n")[:25]]
        return [out[i * 81:i * 81 + 80].decode("latin1") for i in range(25)]

    def file(self, name):
        with open(os.path.join(self.files.name, name), "rb") as f:
            return f.read()

    # ---- the calendar
    def month(self, lines, day, notes):
        y, x = 4, 16
        self.assertIn(day.strftime("%B %Y"), lines[y + 1])
        text = "%s, %d %s" % (day.strftime("%A"), day.day, day.strftime("%B"))
        self.assertEqual(lines[y + 11][x + 2:x + 45].rstrip(), text)
        self.assertEqual(lines[y + 12][x + 2:x + 45].rstrip(), notes.get(day, ""))
        weeks = calendar.Calendar(0).monthdatescalendar(day.year, day.month)
        for r in range(6):
            for c in range(7):
                p = x + 3 + 6 * c
                d = weeks[r][c] if r < len(weeks) else None
                cell = lines[y + 4 + r][p:p + 3]
                if d is None or d.month != day.month:
                    self.assertEqual(cell, "   ")
                    continue
                self.assertEqual(cell, "%2d%s" % (d.day, "\xa7" if d in notes else " "), d)
                self.assertEqual(self.at[y + 4 + r][p] == 0x4F, d == day, d)

    def test_calendar(self):
        rnd = random.Random(3)
        day, notes = datetime.date(2027, 1, 1), {}
        self.month(self.show("calendar", ""), day, notes)
        self.assertEqual(os.listdir(self.files.name), [])   # looked at only
        for n in range(60):
            keys = ""
            for _ in range(rnd.randrange(1, 12)):
                k = rnd.choice([LEFT, RIGHT, UP, DOWN, "\t", "\x10", "w", "w", "w", "y", "d"])
                if k == "w":
                    t = "".join(rnd.choice("abc de") for _ in range(rnd.choice((1, 9, 50))))
                    keys += t
                    notes[day] = (notes.get(day, "") + t)[:43]
                elif k == "y":
                    keys += "\x19"
                    notes[day] = ""
                elif k == "d":
                    keys += "\x7f"
                    notes[day] = notes.get(day, "")[:-1]
                else:
                    keys += k
                    if k in "\t\x10":
                        m = day.year * 12 + day.month - 1 + (1 if k == "\t" else -1)
                        last = calendar.monthrange(m // 12, m % 12 + 1)[1]
                        day = datetime.date(m // 12, m % 12 + 1, min(day.day, last))
                    else:
                        day += DAY * {LEFT: -1, RIGHT: 1, UP: -7, DOWN: 7}[k]
                    notes = {d: t.rstrip() for d, t in notes.items() if t.rstrip()}
            self.show("calendar", keys)
            notes = {d: t.rstrip() for d, t in notes.items() if t.rstrip()}
            self.month(self.show("calendar", ""), day, notes)       # and there the next time
        text = self.file("CALENDAR.TXT").decode()
        self.assertEqual(len(text) % 128, 0)
        lines = text.split("\r\n")[:-1]
        self.assertTrue(all(len(x) == 62 for x in lines))
        self.assertEqual({x[:10]: x[11:].rstrip() for x in lines[1:] if x.strip()},
                         {str(d): t for d, t in notes.items()})

    def test_calendar_ends(self):                           # 1978 to 2077, no further
        self.assertIn("January 1978", self.show("calendar", "\x10" * 700)[5])
        self.assertIn("December 2077", self.show("calendar", "\t" * 700)[5])

    def test_calendar_clipboard(self):
        self.show("calendar", "tea\x0b" + RIGHT + "\x16 too")
        self.assertEqual(self.file("CLIPBRD"), b"tea")
        self.assertIn(b"2027-01-02 tea too ", self.file("CALENDAR.TXT"))

    # ---- the puzzle
    def tiles(self, lines):
        return [int(lines[4 + 3 + 3 * r][24 + 2 + 7 * c:][:6].strip() or 0) for r in range(4) for c in range(4)]

    def test_puzzle(self):
        b = self.tiles(self.show("puzzle", ""))
        self.assertEqual(sorted(b), list(range(16)))
        inv = sum(x > y > 0 for i, x in enumerate(b) for y in b[i:])
        self.assertEqual((inv + b.index(0) // 4) % 2, 1)    # it can be solved
        rnd, keys, moves = random.Random(4), "", 0
        for _ in range(200):
            k = rnd.choice((LEFT, RIGHT, UP, DOWN))
            keys += k
            g = b.index(0)
            r, c = divmod(g, 4)
            r, c = {LEFT: (r, c + 1), RIGHT: (r, c - 1), UP: (r + 1, c), DOWN: (r - 1, c)}[k]
            if 0 <= r < 4 and 0 <= c < 4:
                b[g], b[r * 4 + c] = b[r * 4 + c], 0
                moves += 1
        lines = self.show("puzzle", keys)
        self.assertEqual(self.tiles(lines), b)
        self.assertIn(f"{moves} moves", lines[18])

    # ---- the mines
    def mines(self, keys):
        """what each square shows, by (row, column) from 1: '#' covered, 'F' flag, '*' mine, 'X' wrong flag, ' ' or a number"""
        lines = self.show("mines", keys + "f" * 2)          # (F twice: nothing changes; the cursor stays)
        out = {}
        for r in range(1, 13):
            for c in range(1, 13):
                y, x = 4 + 1 + r, 26 + 2 * c
                ch, a = lines[y][x], self.at[y][x]
                if a == 0x47 and ch == " ":                 # the cursor's square
                    ch = "?"
                elif ch == " ":
                    ch = "#" if a & 0x40 else " "
                out[r, c] = {"\xa7": "*", "\xac": "F"}.get(ch, ch)
        return out, lines

    def test_mines(self):
        def near(p):
            return [(r, c) for r in range(p[0] - 1, p[0] + 2) for c in range(p[1] - 1, p[1] + 2)
                    if (r, c) != p and 1 <= r <= 12 and 1 <= c <= 12]

        def to(a, b):
            return (DOWN if b[0] > a[0] else UP) * abs(b[0] - a[0]) + (RIGHT if b[1] > a[1] else LEFT) * abs(b[1] - a[1])

        rnd = random.Random(7)
        seen = set()
        for first, n in (("1", 15), ("2", 24), ("n", 15), ("2n", 24)):
            start = first + " "                             # the middle: never a mine, nor its neighbours
            at, keys = (6, 6), start
            field, lines = self.mines(start)
            self.assertIn("Mines left: %d" % n, lines[5])
            self.assertTrue(all(field[p] not in "#*" for p in near(at)))
            while "A mine!" not in lines[5]:                # anywhere, until it goes off
                left = [p for p in field if field[p] == "#"]
                p = rnd.choice(left)
                keys += to(at, p) + " "
                at = p
                field, lines = self.mines(keys)
            mines = {p for p in field if field[p] == "*"} | {at}
            self.assertEqual(len(mines), n)
            seen.add(frozenset(mines))
            for p, ch in field.items():
                if ch in " 12345678":
                    self.assertEqual(int(ch.strip() or 0), sum(q in mines for q in near(p)), p)
                if ch == " ":
                    self.assertTrue(all(field[q] not in "#*" for q in near(p)), p)
            # the same field again, without stepping on one; a flag on each mine, and numbers that uncover the rest
            at, keys = (6, 6), start
            for p in sorted(mines):
                keys += to(at, p) + "f"
                at = p
            field, lines = self.mines(keys)
            self.assertIn("Mines left: 00", lines[5])
            for p in sorted(field):
                if p not in mines:
                    keys += to(at, p) + " " * rnd.choice((1, 2))
                    at = p
            field, lines = self.mines(keys)
            self.assertIn("All found!", lines[5])
            self.assertEqual({p for p in field if field[p] == "F"}, mines)
        self.assertEqual(len(seen), 4)

    # ---- key caps
    def test_keycaps(self):
        lines = self.show("keycaps", "abcD!\x7fe\x0b")
        self.assertEqual(self.file("CLIPBRD"), b"abcDe")
        self.assertIn("Typed ^K  code 0Bh  011", lines[17])
        rows = ["_1234567890+-#", "qwertyuiop@*^", "asdfghjkl:;=", "zxcvbnm,./"]
        for y, w in zip((7, 9, 11, 13), rows):
            line = self.show("keycaps", "")[y]
            self.assertIn(w, line[9:].replace(" ", ""))
        for c in range(33, 127):                            # each one is found, and lit
            lines = self.show("keycaps", chr(c))
            lit = "".join(lines[y][x] for y in range(5, 16) for x in range(80) if self.at[y][x] == 0x0F)
            self.assertIn(chr(c), lit, chr(c))

    # ---- the control panel, the sounds
    def test_control(self):
        lines = self.show("control", "")
        for t in ("arrow", "8", "off", "0.4 s", "20 a second", "Time"):
            self.assertIn(t, "\n".join(lines))
        self.show("control", RIGHT * 6)                     # the shapes, round and round
        sent = [int(x.split()[2]) for x in self.log if x.startswith("conmode 10 ")]
        self.assertEqual([x for x in sent if 32 <= x < 47], [32 + n % 5 for n in range(1, 7)])
        lines = self.show("control", DOWN * 2 + RIGHT * 20)
        self.assertIn("15", lines[9])
        lines = self.show("control", DOWN * 2 + LEFT * 20)
        self.assertIn("off", lines[9])
        lines = self.show("control", DOWN * 4 + LEFT * 20 + DOWN + RIGHT * 30)
        self.assertIn("0.1 s", lines[11])
        self.assertIn("60 a second", lines[12])
        self.assertIn("12:3_", self.show("control", "123")[15])

    def test_sounds(self):
        lines = self.show("sounds", RIGHT * 2 + " b" + RIGHT + "k" + "+" * 3)
        self.assertIn("conmode 9 2", self.log)
        self.assertRegex(lines[16], r"Volume 11 +Bell SOUND2 +Key click SOUND3")
        self.assertRegex(self.show("sounds", "n")[16], r"Key click none")


    # ---- the memory
    def memory(self, keys):
        """its rows: {address: the text behind it}, and the row for questions"""
        lines = self.show("memory", keys)
        rows = [x[4:78] for x in lines[4:20]]
        return {int(x[1:5], 16): x[5:] for x in rows}, lines[20][3:77].strip(), lines[3]

    def test_memory(self):
        rows, _, head = self.memory("gC000\r")
        self.assertIn("Bank 1", head)
        self.assertEqual(sorted(rows), list(range(0xC000, 0xC100, 16)))
        with open(os.path.join(self.d, "memory.acc"), "rb") as f:
            code = f.read()
        dots = lambda b: "".join(chr(c) if 32 <= c < 127 else "." for c in b)
        for a, x in rows.items():
            b = code[a - 0xC000:][:16]
            self.assertEqual(x[2:51].split(), ["%02X" % c for c in b])
            self.assertEqual(x[52:68].rstrip(), dots(b).rstrip())
        rows = self.memory("gC000\rv")[0]
        self.assertEqual(rows[0xC020].replace(" ", ""), code[32:64].hex().upper())
        rows = self.memory("gC000\rvv")[0]
        self.assertEqual(rows[0xC040][2:66].rstrip(), dots(code[64:128]).rstrip())
        for keys, first in ("\x18", 16), ("\x05", 0xFFF0), ("\x04", 256), ("\x04\x04\x13", 256), ("vd", 512), ("u", 0xFF00), ("gxyz\r", 0), ("g12\x1b", 0), ("g12\x083\r", 0x13):
            self.assertEqual(min(self.memory(keys)[0], key=lambda a: (a - first) % 65536), first, repr(keys))
            self.assertIn(first, self.memory(keys)[0])
            self.assertNotIn((first - 1) % 65536, self.memory(keys)[0])

    def test_memory_find(self):
        for keys, at in ("mfsound3\r", 0xDEAC), ("mf'Sound\rnn", 0xDEA4), ("mf53 4f 55 4e 44 34\r", 0xDEB4), ("mfsound\rnnnnn", 0xDE94):
            rows, said, head = self.memory(keys)
            self.assertIn("Bank 0", head)
            self.assertIn(at, rows, (keys, said))
            self.assertIn("Found at %04X" % at, said)
        self.assertEqual(self.memory("mfnowhere\r")[1], "Not found.")
        self.assertEqual(self.memory("fbank 1: what\r")[1], "Not found.")          # (its own texts are left out)
        rows, _, head = self.memory("\t\tg1234\r")
        self.assertIn("VDC", head)
        self.assertEqual(rows[0x1234][2:51].split(), ["%02X" % ((a * 7 >> 1) & 255) for a in range(0x1234, 0x1244)])


if __name__ == "__main__":
    unittest.main()
