"""GSXPLOT.COM, GPLOT with menus (src/test/cpm/gsxplot.hz), on the simulated C128: pictures, the menus by keys and mouse, files."""
import math
import os
import shutil
import subprocess
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TOP = os.path.dirname(HERE)
RUN = os.path.join(TOP, "build", "cpm128")
COM = os.path.join(TOP, "build", "gsxplot.com")
IMG = os.path.join(TOP, "build", "cpmimg")
START = "wait 60\ntype MODE CO80\\r\nwait\ntype MODE MOUSE ON\\r\nwait\ntype GSXPLOT%s\\r\nrun %d\n"
CYAN, YELLOW, GREEN, MAGENTA, RED, WHITE, BLUE = (85, 255, 255), (255, 255, 85), (85, 255, 85), (255, 85, 255), (255, 85, 85), (255, 255, 255), (85, 85, 255)


@unittest.skipUnless(os.path.exists(RUN) and os.path.exists(COM) and shutil.which("ffmpeg"), "make unix build/gsxplot.com")
class Gsxplot(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        if "KEEP" not in os.environ:
            self.addCleanup(shutil.rmtree, self.dir)
        else:
            print(self.dir)
        self.disk = os.path.join(self.dir, "d.d81")
        shutil.copy(os.path.join(TOP, "build", "cpm22.d81"), self.disk)
        self.img("era", "2:*.TXT")
        b = os.path.join(TOP, "build")
        for f, n in (COM, "GSXPLOT.COM"), (b + "/hills.plt", "HILLS.PLT"), (b + "/days.dat", "DAYS.DAT"), (b + "/gsx.sys", "GSX.SYS"), \
                (b + "/ddc128.prl", "DDC128.PRL"), (b + "/ddc400.prl", "DDC400.PRL"), (b + "/meta.prl", "META.PRL"):
            self.img("era", "0:" + n)
            subprocess.run([IMG, self.disk, "put", "-u", "0", f + "=" + n], check=True, stdout=subprocess.DEVNULL)

    def img(self, *a):
        return subprocess.run([IMG, self.disk, *a], capture_output=True).stdout

    def script(self, text, args="", first=8):
        r = subprocess.run([RUN, "-w", "-s", "-", self.disk], input=START % (args, first) + text + "\nrom\n", capture_output=True, text=True, timeout=110)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return r.stdout

    def p(self, n):
        return os.path.join(self.dir, n + ".png")

    def colours(self, n, high=400):
        """the picture: rows of (r, g, b), 200 or 400 of them"""
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", self.p(n), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
        self.assertEqual(len(raw), 640 * high * 3)
        return [[tuple(raw[(y * 640 + x) * 3:][:3]) for x in range(640)] for y in range(0, high, 2)]

    def count(self, rows, colour, top=16):
        return sum(c == colour for r in rows[top:] for c in r)

    def on_curve(self, rows, f, high=200):
        """how many columns have a point where f, from -1 to 1, should be"""
        left, right = 118 * .625, 1003 * .625
        low, up = ((1 - y * 38.5 / 32767) * (high - 1) for y in (72, 760))
        hits = n = 0
        for x in range(round(left) + 8, round(right) - 8):
            y = round(low + (up - low) * (f(-10 + 20 * (x - left) / (right - left)) + 1) / 2)
            hits += any(rows[y + d][x] != (0, 0, 0) for d in range(-2, 3))
            n += 1
        return hits / n

    def test_pictures(self):
        """a sine is where it should be, in its colour; the grid; monochrome; 640 x 400"""
        out = self.script("""send \\e
run 1
send n
run 1
send p
run 1
send \\x15sin(x)\\r
run 9
png %s
send g
run 12
png %s
send g
run 12
click 28 0
run 1
click 29 10
run 20
png %s
""" % (self.p("a"), self.p("b"), self.p("c")))
        a, b, c = self.colours("a"), self.colours("b"), self.colours("c")
        self.assertGreater(self.on_curve(a, math.sin), .98)
        self.assertGreater(self.count(a, CYAN), 500)
        self.assertEqual(self.count(a, BLUE), 0)
        self.assertGreater(self.count(b, BLUE), 1000)
        self.assertGreater(self.on_curve(b, math.sin), .98)
        self.assertEqual({x for r in c[16:] for x in r} - {(0, 0, 0)}, {WHITE})     # (Monochrome)
        self.assertGreater(self.on_curve(c, math.sin), .98)

    def test_tall(self):
        self.script("""send \\e
run 1
send n
send p
run 1
send \\x15sin(x)\\r
run 9
click 28 0
run 1
png %s
click 29 11
run 20
png %s
""" % (self.p("m"), self.p("t")))
        rows = self.colours("t", 800)
        self.assertGreater(self.on_curve(rows, math.sin, 400), .98)

    def test_styles(self):
        """each curve has its colour; styles by with, and by the menu"""
        self.script("""send \\x15sin(x), cos(x) with points, x/10 with linespoints, 0.5 with dots, x/12 with impulses, x/30 with boxes\\r
run 60
png %s
send p
run 1
send \\x15cos(x)\\r
run 9
png %s
click 19 0
run 1
click 21 3
run 12
png %s
""" % (self.p("a"), self.p("b"), self.p("c")))
        a = self.colours("a")
        for c in CYAN, YELLOW, GREEN, MAGENTA, RED, WHITE:
            self.assertGreater(self.count(a, c), 40, c)
        self.assertNotEqual(self.colours("b"), self.colours("c"))

    def test_picture(self):
        """a plot saved as .GEM looks the same in GSXDRAW; Grid needs no new arithmetic"""
        b = os.path.join(TOP, "build")
        for what in "1:*.*", "2:TE.*", "5:*.*", "3:*.*":
            self.img("era", what)
        for f, n, u in ("gsxdraw.com", "GSXDRAW.COM", "2"), ("gem.fts", "GEM.FTS", "0"), ("gem.ftd", "GEM.FTD", "0"), ("open.com", "OPEN.COM", "0"):
            self.img("era", "%s:%s" % (u, n))
            subprocess.run([IMG, self.disk, "put", "-u", u, "%s/%s=%s" % (b, f, n)], check=True, stdout=subprocess.DEVNULL)
        for name, keys in ("s", "send s\nrun 1\nsend \\r\nrun 50"), ("p", "send p\nrun 1\nsend \\x15sin(x), cos(x) with points, x/12 with impulses\\r\nrun 50"):
            self.script("""send \\x1b
run 1
%s
png %s
send v
run 6
send TEST\\r
run 70
png %s
send i
run 6
send \\r
run 92
png %s
""" % (keys, self.p("a"), self.p("b"), self.p("c")))
            a, c = self.colours("a"), self.colours("c")
            b_ = self.colours("b")
            self.assertEqual([(y, x) for y in range(16, 200) for x in range(640) if a[y][x] != b_[y][x]][:5], [], name)
            lit = [(y, x) for y in range(20, 200) for x in range(640) if a[y][x] != (0, 0, 0)]
            self.assertGreater(len(lit), 2000)
            # every point is there, at most one aside (the file has 32767 steps, GSX 32768); most are in the same place
            black = (0, 0, 0)
            gone = [(y, x) for y, x in lit if all(c[min(y + j, 199)][min(max(x + i, 0), 639)] == black for j in (-1, 0, 1) for i in (-1, 0, 1))]
            self.assertLess(len(gone), 20, (name, gone[:20]))      # (an element's frame is XORed: a few)
            self.assertGreater(sum(a[y][x] == c[y][x] for y, x in lit) / len(lit), .85, name)
            self.assertNotIn(b"TEST.$$$", self.img("dir", "0:*.*"))
            self.img("era", "0:TEST*.GEM")

    def test_names(self):
        """what the save boxes offer: the plot's own name, another number for a picture; a letter typed takes its place"""
        self.img("era", "2:*.*")
        self.script("""send x
run 40
send x
run 40
send v
run 6
png %s
send \\r
run 30
send v
run 6
send \\r
run 30
click 9 0
run 1
click 12 3
run 6
send \\r
run 3
send r
run 8
click 9 0
run 1
click 12 3
run 6
send ONCE\\r
run 8
send v
run 6
send \\r
run 30
""" % self.p("box"), " HILLS", 40)
        names = self.img("dir", "0:*.*").decode()
        got = {n for n in ("HILLS.GEM", "HILLS2.GEM", "HILLS3.GEM", "ONCE.PLT", "ONCE.GEM", "HILLSONC.PLT") if n in names.replace(" ", "")}
        self.assertEqual(got, {"HILLS.GEM", "HILLS2.GEM", "ONCE.PLT", "ONCE.GEM"}, names)
        self.script("send \\r\nrun 30\nsend v\nrun 6\nsend \\r\nrun 20\nsend v\nrun 6\nsend \\r\nrun 20")
        names = self.img("dir", "0:*.*").decode().replace(" ", "")
        self.assertIn("PLOT.GEM", names)
        self.assertIn("PLOT2.GEM", names)

    def test_accessory(self):
        """a desk accessory over a plot (CP/M 2.2: the least room): the plot is there afterwards, and its points: Grid draws it again"""
        self.script("""send \\r
run 40
png %s
send \\r
run 2
send \\x18\\x18\\x18\\r
run 12
png %s
send \\x1b
run 30
png %s
send g
run 60
send g
run 60
png %s""".replace("\\\\", "\\") % tuple(self.p(x) for x in "abcd"), "", 12)
        a, b, c, d = (self.colours(x) for x in "abcd")
        differ = lambda p, q: [y for y in range(8, 200) if p[y] != q[y]]
        self.assertTrue(differ(a, b))
        self.assertEqual(differ(a, c), [])
        self.assertEqual(differ(a, d), [])
        self.assertTrue(any(x != a[7][479] for r in a[1:7] for x in r[472:552]))      # (the free memory, top right)

    def test_hills(self):
        """the example, by a key, by the button; it is saved, and what is saved draws the same"""
        self.script("""png %s
send x
run 15
png %s
click 40 12
run 15
run 25
send c
run 1
send \\x15a = 2; f(x) = a*x\\r
run 2
send e
run 1
send \\x15My title\\t\\x15east\\t\\x15high\\t\\x150:6\\t\\t\\t\\x1560\\r
run 25
png %s
click 9 0
run 1
click 12 3
run 6
send \\x15MINE\\r
run 6
png %s
send q
wait
expect A>
type GSXPLOT MINE\\r
run 25
move 40 12
run 1
png %s
""" % tuple(self.p(n) for n in "abcde"), " HILLS", 35)
        a = self.colours("a")
        self.assertGreater(self.count(a, CYAN), 5000)
        self.assertGreater(self.count(self.colours("b"), YELLOW), 300)
        out = os.path.join(self.dir, "mine")
        os.mkdir(out)
        subprocess.run([IMG, self.disk, "get", "0:MINE.PLT"], cwd=out, check=True, capture_output=True)
        with open(os.path.join(out, os.listdir(out)[0]), "rb") as f:
            text = f.read().split(b"\x1a")[0].decode("ascii").replace("\r", "")
        self.assertEqual(text, """# GPLOT
s(n,x) = sin(n*x)/n
a = 2
f(x) = a*x
set title "My title"
set xlabel "east"
set ylabel "high"
set xrange [0:6]
set samples 60; set isosamples 20; set view 60,30
set style data points
set style function lines
plot [0:2*pi] s(1,x), s(1,x)+s(3,x), s(1,x)+s(3,x)+s(5,x)
""")
        c, e = self.colours("c"), self.colours("e")
        self.assertEqual(c[16:], e[16:])
        self.assertGreater(self.count(c, GREEN), 200)

    def test_surface(self):
        """turned by the cursor keys, all round: the same again"""
        turn = "key RIGHT\nrun 18\n"
        self.script("""send \\e
run 1
send c
run 1
send set isosamples 8; splot x*x-y*y\\r
run 18
png %s
%spng %s
%spng %s
send r
run 18
""" % (self.p("a"), turn, self.p("b"), turn * 5 + "key LEFT\nrun 18\n" * 6, self.p("c")))
        a, b, c = (self.colours(n)[16:] for n in "abc")
        self.assertGreater(sum(x != (0, 0, 0) for r in a for x in r), 2000)
        self.assertNotEqual(a, b)
        self.assertEqual(a, c)

    def test_data_and_wrong(self):
        """a data file by its dialog; an error comes in a box, the picture stays; an accessory"""
        self.script("""send \\e
run 1
send d
run 4
send \\x15DAYS.DAT\\r
run 15
png %s
send c
run 1
send plot foo(x)\\r
run 2
png %s
send \\r
run 1
send \\r
run 1
key DOWN
key DOWN
send \\r
run 5
png %s
send \\e
run 2
png %s
""" % tuple(self.p(n) for n in "abcd"))
        a, b, c, d = (self.colours(n)[16:] for n in "abcd")
        self.assertGreater(self.count(a, CYAN, 0), 150)
        self.assertNotEqual(a, b)
        self.assertNotEqual(a, c)
        self.assertEqual(a, d)


if __name__ == "__main__":
    unittest.main()
