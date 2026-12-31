"""GPLOT.COM, the small plotter: its expressions against Python's, and plots, on the simulated C128 (tests/test_unix.py)."""
import math
import os
import re
import shutil
import subprocess
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TOP = os.path.dirname(HERE)
RUN = os.path.join(TOP, "build", "cpm128")
COM = os.path.join(TOP, "build", "gplot.com")
DISK = os.path.join(TOP, "build", "cpm3", "cpm3.d81")


@unittest.skipUnless(os.path.exists(RUN) and os.path.exists(COM) and os.path.exists(DISK), "make unix build/gplot.com cpm3")
class Gplot(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir)
        self.disk = os.path.join(self.dir, "d.d81")
        shutil.copy(DISK, self.disk)
        self.img("era", "2:GPLOT.COM")
        self.img("era", "2:GSX*.*")
        for f in COM + "=GPLOT.COM", os.path.join(TOP, "src/gplot/hills.plt"), os.path.join(TOP, "src/gplot/days.dat"):
            self.img("put", "-u", "0", f)

    def img(self, *a):
        subprocess.run([os.path.join(TOP, "build", "cpmimg"), self.disk, *a], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def script(self, text):
        r = subprocess.run([RUN, "-s", "-", self.disk], input="until A>\nwait\n" + text + "\nrom\n", capture_output=True, text=True, timeout=120)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return r.stdout

    def put(self, name, text):
        p = os.path.join(self.dir, name)
        with open(p, "w", newline="\r\n") as f:
            f.write(text)
        self.img("put", "-u", "0", p)

    def spots(self, png):
        """the picture as rows of booleans (640 x 400)"""
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", png, "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True).stdout
        self.assertEqual(len(raw), 640 * 400)
        return [[v > 60 for v in raw[y * 640:y * 640 + 640]] for y in range(0, 400, 2)]

    def test_expressions(self):
        """print, by a terminal that only says it is a Tektronix: the text is on CP/M's screen"""
        env = {n: getattr(math, n) for n in "sin cos tan asin acos atan exp sqrt floor ceil sinh cosh tanh log log10 pi".split()}
        env.update(f=lambda x: 3 * x * x - 1, g=lambda x, y: x * 10 + y, h=lambda x: 3 * (x + 1) ** 2 - 1, a=2.5, abs=abs, int=math.trunc, sgn=lambda x: (x > 0) - (x < 0))
        said = """1+2*3 -2**2 2**-1**2 2**3**2 (1+2)*3 10-4-3 100/5/2 7%3 -7%3 1<2 2<=1 3!=3 3==3 1<2&&0 1<2||0 !0 !3 sin(1) cos(pi/3) tan(-1) asin(.5) acos(.1)
atan(100) exp(-3) log(10) log10(2) sqrt(2) abs(-3.5) int(-2.7) floor(-2.7) ceil(2.1) sgn(-4) sinh(1) cosh(1) tanh(.5) f(2) g(3,4) g(g(1,2),f(1)) h(1)
a*a -a**2 1.5e3 2e-3+0 .25 f(-a) g(-1,-1) 123456 1e10 1/3 ---3 2*-3""".split()
        want = []
        for e in said:
            p = e.replace("&&", " and ").replace("||", " or ")
            p = re.sub(r"!(?!=)", " not ", p)
            v = {"-7%3": -1, "2**-1**2": .5}.get(e)
            want.append(float(eval(p, env)) if v is None else v)
        self.put("E.PLT", "f(x) = 3*x*x-1\ng(x,y)=x*10+y; h(t) = f(t+1)\nA = 2.5  # a remark\n" + "".join("print %s\n" % e for e in said) + "quit\n")
        out = []
        for k in range(0, len(said), 10):
            self.put("E.PLT", "f(x) = 3*x*x-1\ng(x,y)=x*10+y; h(t) = f(t+1)\nA = 2.5  # a remark\nx = 7\n" + "".join("print %s\n" % e for e in said[k:k + 10]) + "print x, f(1), x\nprint \"done\"\npause\n")
            got = self.script("type GPLOT -- E.PLT\\r\nuntil done\ntext\ntype x\nwait")
            lines = [l.strip() for l in got.split("\n") if l.strip()]
            i = next(i for i, l in enumerate(lines) if l == "7 2 7")
            out += lines[i - len(said[k:k + 10]):i]
        self.assertEqual(len(out), len(said))
        for e, w, g in zip(said, want, out):
            self.assertLessEqual(abs(float(g) - w), max(1e-6, abs(w) * 2e-6), (e, w, g))

    def test_plots(self):
        """sin(x) and a data file, looked at in the picture; the example; a surface that hides what is behind"""
        self.put("P.DAT", "# x y\n0 0\n1 1\n2 4\n\n3 9\n4 16\n")
        a, b, c = (os.path.join(self.dir, n + ".png") for n in "abc")
        self.script("""type MODE CO80\\r
wait
type GPLOT\\r
run 4
type unset key; plot sin(x)\\r
run 20
png %s
type plot "P.DAT"\\r
run 20
png %s
type splot x*x+y*y\\r
run 40
png %s
type quit\\r
wait
type GPLOT HILLS\\r
run 60
type x
run 40
type x
run 40
type x
wait
expect A>""" % (a, b, c))
        s = self.spots(a)
        # the frame: 118 to 1003 of 1024 across, 72 to 760 of 780 up
        left, right = round(118 * .625), round(1003 * .625)
        low, high = 199 - 72 * 200 / 780, 199 - 760 * 200 / 780
        hits = 0
        for px in range(left + 8, right - 8):
            v = math.sin(-10 + 20 * (px - left) / (right - left))
            y = round(low + (high - low) * (v + 1) / 2)
            hits += any(s[min(199, max(0, y + d))][px] for d in range(-3, 4))
        self.assertGreater(hits, (right - left - 16) * .98)
        lit = sum(map(sum, s))
        self.assertLess(lit, 7000)                              # nothing else
        self.assertGreater(sum(map(sum, self.spots(b))), 1500)
        # x*x+y*y: the four corners of the net are its highest places, the middle its lowest; where they are by a drawing of its own
        s = self.spots(c)
        self.assertGreater(sum(map(sum, s)), 5000)
        sz, cz, sx, cx = (f(math.radians(d)) for d in (30, 60) for f in (math.sin, math.cos))
        near = -280 * (sz + cz) * cx

        def spot(x, y, z):
            return round((540 + (x * cz + y * sz) * 336) * .625), round(199 - (80 - near + ((y * cz - x * sz) * cx + z * sx) * 280) * 200 / 780)
        n = 20
        seen = 0
        for i in range(n):
            for x, y in ((2 * i / (n - 1) - 1, -1), (1, 2 * i / (n - 1) - 1)):          # the two near edges: nothing hides them
                px, py = spot(x, y, (x * x + y * y) / 2)
                seen += any(s[py + d][min(639, px + e)] for d in (-1, 0, 1) for e in (-1, 0, 1))
        self.assertEqual(seen, 2 * n)
        top = min(spot(x, y, 1)[1] for x in (-1, 1) for y in (-1, 1))
        self.assertEqual([y for y in range(24, top - 2) if any(s[y])], [])              # nothing above the highest corner (its name is higher)


if __name__ == "__main__":
    unittest.main()
