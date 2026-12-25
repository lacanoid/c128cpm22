"""VI.COM (src/test/cpm/vi.z80) on tests/z80run.c, a host Z80 with a
small BDOS and an ADM-3A screen.

The expected texts are what vim -u NONE -N gives for the same keys
(startofline on; no u here: fed from a script vim undoes everything at
once, test_undo has it instead); VI_VIM=1 checks them against the vim here again. After
each script the screen must also be what a redraw (^L) gives.
"""
import json
import os
import random
import subprocess
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
RUN = os.path.join(ROOT, "build", "z80run")
COM = os.path.join(ROOT, "build", "vi.com")
WANT = os.path.join(HERE, "vi_expected.json")

BASE = """The quick brown fox
  jumps over the lazy dog.
foo(bar, baz) = foo_bar + 12;

second paragraph here
with two lines

\tif (x == 1) {
\t\treturn x;
\t}
last line of all
"""
E, R, B = "\x1b", "\r", "\x08"
SCRIPTS = [
    "wdwjdd3GP", "jjcwqux" + E + "w.", "3dw", "dwjdwjdw", "$dwjD",
    "ihello " + E + "A end" + E + "oNEW" + R + "two" + E + "Oabove" + E,
    "yyjp3Pjddp", "yww2PP", "GddggP", "ddGpggP", "jd$jD0x",
    "/foo" + R + "cwX" + E + "n.", "Gk?the" + R + "dw?o" + R + "x", "fqx;x",
    "$FuDFhX", "jjf(dt)$x0d2f ", "JJ", "5J", "J",
    "rZl3rYjrq4Gjr1", "3G~~~~3~", "wbbiA" + E, "wwbiB" + E + "eaC" + E,
    "WWiA" + E + "BBiB" + E + "EaC" + E, "}iA" + E, "G{iC" + E,
    "d}p", "Gd{P", "wd}", "ccnew line" + E + "jSother" + E,
    "jj2ccone" + E + "p", "3GdGP", "dGiempty now" + E, "ggdGP",
    "oabc" + B + B + B + "xyz" + E + ".", "A one two\x17three" + E,
    "3G$bdbywP", "yyG10p", "jwyejP",
    "cwthe" + E + "j.j.", "3GCgone" + E + "u:3" + R + "x:$" + R + "x",
     "y$jpjyyP", "8Gwyyp0D", "2G^yG$p",
     "Gea!" + E + "Tei," + E, "8GdwAx" + E, "9G$i(" + E,
    "4Go" + E + "ix" + E, "3G2~wrx.", "ggyGGp5Gdd", "2G2Yp", "3s12" + E + ".",
    "jI>" + E + "j.j.", "wyw$pbP", "3GwdeeldEp", "GoEND" + E + "kddp",
    "d2j.", "Gdk", "c2wone" + E, "wcwx" + E + "0cwy" + E, "jyjGp",
    "y}Gp", "3Gyw10P5x.", "jjd0$d0", "3Gwd^", "dHGdH", "ggdL",
    "3G$F(ct)a, b" + E, "2GfoTsD", "ddpkJ", "wDjp", "bix" + E,
    "5Gdwdwdw", "7Gx", "xj0Xx", "G$x$xo" + R + R + E, "d/foo" + R,
    "3Gd?quick" + R, "3Ge2dbP", "jyypddkP", "2wd3e",
]


def run(keys, text=BASE, args=("T.TXT",), files=None, opts=()):
    """keys through VI: (screen lines, last line, the files after)"""
    with tempfile.TemporaryDirectory() as d:
        if text is not None:
            with open(d + "/T.TXT", "w", newline="") as f:
                f.write(text.replace("\n", "\r\n"))
        for name, data in (files or {}).items():
            with open(f"{d}/{name}", "wb") as f:
                f.write(data)
        with tempfile.NamedTemporaryFile() as k:
            k.write(keys.encode("latin1"))
            k.flush()
            p = subprocess.run([RUN, COM, d, k.name, *args, *opts],
                               capture_output=True, timeout=60, check=False)
        if p.returncode:
            raise AssertionError(f"{keys!r}: {p.stderr.decode()}")
        lines = p.stdout.decode("latin1").split("\n")
        out = {}
        for name in os.listdir(d):
            with open(f"{d}/{name}", "rb") as f:
                out[name] = f.read()
        return lines[:25], lines[25], out


def text_of(data):
    return data.split(b"\x1a")[0].decode("latin1").replace("\r\n", "\n")


def vim(keys, text=BASE):
    with tempfile.TemporaryDirectory() as d:
        with open(d + "/t", "w") as f:
            f.write(text)
        with open(d + "/k", "w") as f:
            f.write(keys + E + ":wq\r")
        try:
            subprocess.run(
                ["vim", "-u", "NONE", "-N", "-n", "-i", "NONE", "--cmd",
                 "set sol nojs ww=b,s bs= cpo+=u", "-s", d + "/k", d + "/t"],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                timeout=8, check=False)
        except subprocess.TimeoutExpired:
            return None
        with open(d + "/t") as f:
            return f.read() or "\n"     # (no line at all: ours keeps one)


def expected():
    if os.environ.get("VI_VIM"):
        want = {k: vim(k) for k in SCRIPTS}
        with open(WANT, "w") as f:
            json.dump(want, f, indent=0)
        return want
    with open(WANT) as f:
        return json.load(f)


@unittest.skipUnless(os.path.exists(RUN) and os.path.exists(COM),
                     "needs build/z80run and build/vi.com")
class Vi(unittest.TestCase):
    def check_screen(self, keys, text=BASE, opts=()):
        a = run(keys, text, opts=opts)[0][:24]
        b = run(keys + "\x0c", text, opts=opts)[0][:24]
        self.assertEqual(a, b, f"{keys!r}: the screen isn't what ^L draws")

    def test_as_vim(self):
        for keys, want in expected().items():
            with self.subTest(keys=keys):
                if want is None:
                    self.fail("vim stopped in this script")
                out = run(keys + E + ":wq\r")
                self.assertTrue(out[1].startswith("exit"), out[1])
                self.assertEqual(text_of(out[2]["T.TXT"]), want)
                self.check_screen(keys)

    def test_undo(self):
        """u after any one change gives the text back, u again redoes it"""
        for keys in ("dd", "3dd", "dG", "p", "yyp", "ywP", "x", "5x", "J",
                     "4J", "rx", "~", "5~", "cwabc" + E, "cc1" + R + "2" + E,
                     "oline" + E, "Oline" + E, "ix" + R + "y" + E, "D", "dw",
                     "yy3P", "S" + E, "dgg", "d}"):
            for at in ("", "3Gw", "G", "5G$"):
                with self.subTest(keys=keys, at=at):
                    one = text_of(run(at + keys + ":w\r")[2]["T.TXT"])
                    self.assertEqual(text_of(
                        run(at + keys + "u:w!\r")[2]["T.TXT"]), BASE)
                    self.assertEqual(text_of(
                        run(at + keys + "uu:w\r")[2]["T.TXT"]), one)

    def test_long(self):
        """a long file: scrolling, pages, jumps, wide lines, 40 columns"""
        rnd = random.Random(1)
        text = "".join(f"{i} " + "word\t" * rnd.randrange(9) +
                       "x" * rnd.randrange(120) + "\n" for i in range(1, 301))
        for keys in ("30j", "j" * 30, "j" * 40 + "k" * 35, "\x06\x06\x02",
                     "150G10kdd", "GddP", "200G$", "100GA!" + E, "\x06" * 20,
                     "50Gd100Gu", "/299 \r?20 \r", "99G30oy" + E,
                     "60GO1" + R * 30 + E, "60G" + "o" + E + "j." * 9,
                     "290Gdgg", "HLM", "80G" + "dd" * 30, "3G$" + "j" * 60):
            for opts in ((), ("-c", "40")):
                with self.subTest(keys=keys, opts=opts):
                    self.check_screen(keys, text, opts)

    def test_random(self):
        """random keys: no crash, the screen right, undo undoes"""
        rnd = random.Random(2)
        cmds = ["w", "b", "e", "j", "k", "l", "h", "$", "0", "G", "gg", "{",
                "}", "x", "X", "dd", "dw", "db", "de", "d$", "yy", "yw", "p",
                "P", "J", "u", ".", "~", "3x", "2dd", "ix" + E, "a" + R + E,
                "o\tq" + E, "Oz" + E, "cwab" + E, "ccd" + E, "D", "rq", "fo",
                ";", ",", "dfo", "2J", "yG", "d}", "H", "L", "\x06", "\x02",
                "A\x05k\x18j\x13h\x04l" + E, "n", "/o" + R, "?e" + R, "S" + E]
        for _ in range(150):
            keys = "".join(rnd.choice(cmds) for _ in range(rnd.randrange(60)))
            with self.subTest(keys=keys):
                self.check_screen(keys, BASE * rnd.choice((1, 1, 4)))
                out = text_of(run(keys + ":w!\r")[2]["T.TXT"])
                self.assertTrue(out.endswith("\n"))

    def test_keys(self):
        """^C and the cursor keys, in insert mode too"""
        a = run("ione\x03x:wq\r")[2]["T.TXT"]
        self.assertTrue(text_of(a).startswith("onThe"))
        a = run("\x18\x04\x04\x13\x05ix\x03:wq\r")[2]["T.TXT"]
        self.assertTrue(text_of(a).startswith("Txhe"), text_of(a)[:9])
        a = run("iA\x18B\x04C\x05D\x13E\x03:wq\r")[2]["T.TXT"]
        self.assertEqual(text_of(a).split("\n")[:2],
                         ["ATheED quick brown fox", " B Cjumps over the lazy dog."])

    def test_files(self):
        """new files, :q, :w name, read-only, disk full, too big, :r, :e"""
        s, last, out = run("ihi" + E + ":wq\r", None, ("NEW.TXT",))
        self.assertTrue(last.startswith("exit"))
        self.assertEqual(out["NEW.TXT"], b"hi\r\n".ljust(128, b"\x1a"))
        s, last, out = run("x:q\r")
        self.assertIn("Not written", s[24])
        self.assertTrue(last.startswith("keys"))
        self.assertEqual(text_of(out["T.TXT"]), BASE)
        self.assertTrue(run("x:q!\r")[1].startswith("exit"))
        self.assertTrue(run(":q\r")[1].startswith("exit"))
        self.assertTrue(run("xZZ")[1].startswith("exit"))
        s, last, out = run("ddp:w u.txt\r")
        self.assertEqual(text_of(out["T.TXT"]), BASE)
        self.assertNotEqual(text_of(out["U.TXT"]), BASE)
        s, last, out = run("dd:w u.txt\r", files={"U.TXT": b"keep\x1a"})
        self.assertIn("exists", s[24])
        self.assertEqual(out["U.TXT"], b"keep\x1a")
        out = run("dd:w! u.txt\r", files={"U.TXT": b"keep\x1a"})[2]
        self.assertNotEqual(out["U.TXT"], b"keep\x1a")
        s, last, out = run("yy50p:w\r:q\r", opts=("-f", "3"))
        self.assertIn("Not written", s[24])
        self.assertEqual(text_of(out["T.TXT"]), BASE)
        self.assertEqual(list(out), ["T.TXT"])
        s, last, out = run("x:w\r:e u.txt\r", files={"U.TXT": b"z" * 60000})
        self.assertIn("Too big", s[24])
        s, last, out = run("x:w\r:e u.txt\rix" + E + ":w\r",
                           files={"U.TXT": b"z" * 60000})
        self.assertEqual(out["U.TXT"], b"z" * 60000)
        out = run(":r u.txt\r:w\r", files={"U.TXT": b"a\r\nb"})[2]
        self.assertEqual(text_of(out["T.TXT"]).split("\n")[1:3], ["a", "b"])
        out = run(":r u.txt\ru:w\r", files={"U.TXT": b"a\r\nb"})[2]
        self.assertEqual(text_of(out["T.TXT"]), BASE)
        for bad in (":r no.txt\r", ":w a*b\r", ":foo\r", ":e toolongname\r"):
            self.assertIn("bells 1", run(bad)[1])

    def test_big(self):
        """a 38K file: whole; deleting and putting all of it"""
        text = "".join(f"line {i} of a big file\n" for i in range(1600))
        out = run("GoEND" + E + ":wq\r", text)[2]
        self.assertEqual(text_of(out["T.TXT"]), text + "END\n")
        out = run("dG:w!\r", text)[2]     # too big to keep: refused
        self.assertEqual(text_of(out["T.TXT"]), text)
        half = text[:20000].rsplit("\n", 1)[0] + "\n"
        self.assertEqual(text_of(run("dGu:w!\r", half)[2]["T.TXT"]), half)


if __name__ == "__main__":
    unittest.main()
