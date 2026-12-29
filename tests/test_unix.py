"""unix/cpm128: our disks booted on this computer (docs/UNIX.md). The Z80 against z80run.c's, then the real CP/M
2.2 and 3 with keys and the mouse. build/cpm22.d81 and build/cpm3/cpm3.d81, or the images in images/."""
import os
import shutil
import subprocess
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TOP = os.path.dirname(HERE)
RUN = os.path.join(TOP, "build", "cpm128")


def image(built, kept):
    p = os.path.join(TOP, "build", built)
    return p if os.path.exists(p) else os.path.join(TOP, "images", kept)


def read(name):
    with open(name, "rb") as f:
        return f.read()


class Unix(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir)

    def script(self, text, *args):
        r = subprocess.run([RUN, "-s", "-", *args], input=text, capture_output=True, text=True, timeout=120)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return r.stdout

    def test_z80(self):
        """20,000 random instructions: both our Z80s end in the same state"""
        out = []
        for flags in ["-DOLD"], []:
            exe = os.path.join(self.dir, "z" + str(len(flags)))
            subprocess.run(["cc", "-O2", "-w", *flags, "-o", exe, os.path.join(HERE, "z80cmp.c")], check=True)
            out.append(subprocess.run([exe, "20000"], capture_output=True, text=True).stdout.split("\n"))
        self.assertEqual(len(out[0]), len(out[1]))
        self.assertGreater(len(out[0]), 20000)
        self.assertLess(out[0].count("skipped"), 1000)
        for old, new in zip(*out):
            if old != "skipped":
                self.assertEqual(old, new)

    def desk(self, img):
        """in colour: the mouse is there in colour only, and a disk may start in monochrome"""
        return self.script("""wait 60
type MODE CO80\\r
type TWDESK\\r
until TWDESK
wait
without files,
dclick 3 3
expect files,
click 17 0
expect Sort by name
key ESC
without Sort by name
type q
expect Leave the desktop?
type \\r
expect A>
""", img)

    def test_twdesk_22(self):
        self.desk(image("cpm22.d81", "cpm22.d81"))

    def test_twdesk_3(self):
        self.desk(image("cpm3/cpm3.d81", "cpm3.d81"))

    def test_files(self):
        """a file is written, copied to M: and back; the image changes with -w only"""
        img = os.path.join(self.dir, "t.d81")
        shutil.copy(image("cpm22.d81", "cpm22.d81"), img)
        before = read(img)
        text = """wait 60
type SAVE 40 NEW.BIN\\r
type PIP M:=NEW.BIN[V]\\r
type PIP BACK.BIN=M:NEW.BIN[V]\\r
type DIR *.BIN\\r
expect BACK
without Bad
"""
        self.script(text, img)
        self.assertEqual(read(img), before)
        self.script(text, "-w", img)
        self.assertNotEqual(read(img), before)
        self.script("wait 60\ntype DIR *.BIN\\r\nexpect BACK\n", img)

    def test_gsx_keys(self):
        """keys and many of the timer's ticks while GSX has the disk cache's memory (v0.9 lost its way in both)"""
        img = os.path.join(TOP, "build", "cpm22.d81")
        if not os.path.exists(img):
            self.skipTest("no build/cpm22.d81")
        self.script("""wait 60
type USER 6\\r
send CKGSX\\r
run 60
send \\x20
run 5
send \\x20
run 5
send q
until >
wait
rom
type DIR\\r
expect CKGSX
""", img)

    def test_failing(self):
        r = subprocess.run([RUN, "-s", "-", image("cpm22.d81", "cpm22.d81")], input="wait 60\nexpect NOT THERE\n",
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 1)
        self.assertIn("not on the screen: NOT THERE", r.stdout)

    def test_picture(self):
        name = os.path.join(self.dir, "a.png")
        self.script("wait 60\npng " + name + "\n", image("cpm22.d81", "cpm22.d81"))
        self.assertEqual(read(name)[:8], b"\x89PNG\r\n\x1a\n")


if __name__ == "__main__":
    unittest.main()
