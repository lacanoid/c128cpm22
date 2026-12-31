"""unix/cpm128: our disks booted on this computer (docs/UNIX.md). The Z80 against z80run.c's, then the real CP/M
2.2 and 3 with keys and the mouse. build/cpm22.d81 and build/cpm3/cpm3.d81, or the images in images/."""
import base64
import fcntl
import os
import pty
import re
import select
import shutil
import struct
import subprocess
import tempfile
import termios
import time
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

    def test_desk_folder(self):
        """TWDESK by the mouse: a folder, and out of it by ".."""
        for img, folder in (image("cpm22.d81", "cpm22.d81"), "A1: Assemblers"), (image("cpm3/cpm3.d81", "cpm3.d81"), "A2: Applications"):
            self.script("""wait 60
type MODE CO80\\r
type TWDESK A:\\r
until Games
wait
dclick 19 5
until """ + folder + """
wait
dclick 19 5
until Games
without """ + folder + """
""", img)

    def test_desk_back(self):
        """a program from TWDESK and back: both windows as they were, at once: from the video chip's memory"""
        for img, folder in (image("cpm22.d81", "cpm22.d81"), "A1: Assemblers"), (image("cpm3/cpm3.d81", "cpm3.d81"), "A2: Applications"):
            self.script("""wait 60
type MODE CO80\\r
type TWDESK A:\\r
until Games
wait
send m
until M:
wait
send w
send \\x18\\x18\\x18\\x18\\x04\\x04\\r
wait
send a
wait
send 6
until A6: Demos
wait
dclick 32 5
run 15
send \\x1b
until A6: Demos
expect TWDESK 0.3
wait
expect A6: Demos
expect 4 files
expect \u2550\u2550]
without key or a click
rom
""", img)

    def test_desktop_disk(self):
        """the desktop disk (make desktop; ZPM3 is not in the repository): it starts in TWDESK, its shell"""
        imgs = [os.path.join(TOP, "build", "zpm3", n) for n in ("desktop.d81", "desktop-new.d81")]
        imgs = sorted((i for i in imgs if os.path.exists(i)), key=os.path.getmtime)
        if not imgs:
            self.skipTest("make desktop")
        img = imgs[-1]                          # (the new one while the other is in use)
        self.script("""until README.TXT
wait
dclick 61 9
until The desktop disk
wait
click 0 1
until Applications
dclick 36 9
until A7: Pictures
wait
dclick 36 5
run 20
send \\x11
until A7: Pictures
wait
dclick 59 20
until (0-9)
send 0
until ENGLISH
send q
until A7: Pictures
wait
type Q
until Leave the desktop?
type \\r
until A>
type SHOW MEM\\r
expect 60.25K
type TWDESK\\r
until Applications
rom
""", img)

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
type SAVE 16 NEW.BIN\\r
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

    def test_bloki(self):
        """BLOKI: in Russian and in English; a piece dropped makes the score; screen and glyphs come back"""
        self.script("""wait 60
type MODE CO80\\r
type USER 3\\r
type BLOKI\\r
expect (0-9)
send 0
until E: ENGLISH
expect <!====================!>
without LEVEL
send e
until LEVEL:
until SHOW THE NEXT
send 5
run 2
expect []
expect 32
send q
until A>
type DIR\\r
expect BLOKI
without []
""", image("cpm22.d81", "cpm22.d81"))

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

    def live(self, show, *keys):
        """cpm128 in a terminal of our own; what it sent there after the last keys"""
        pid, fd = pty.fork()
        if not pid:
            os.execv(RUN, [RUN, "-show", show, image("cpm22.d81", "cpm22.d81")])
        out = b""
        for k in (b"",) + keys + (b"\x1b[21~",):
            os.write(fd, k)
            if k != b"\x1b[21~":
                out, end = b"", time.time() + 1.2
                while time.time() < end:
                    if select.select([fd], [], [], .05)[0]:
                        out += os.read(fd, 65536)
        end = time.time() + 5
        while time.time() < end:                    # F10 ends it; its last words must be read
            if select.select([fd], [], [], .05)[0]:
                try:
                    os.read(fd, 65536)
                except OSError:
                    pass
            done, status = os.waitpid(pid, os.WNOHANG)
            if done:
                os.close(fd)
                self.assertEqual(status, 0)
                return out
        os.kill(pid, 9)
        self.fail("F10 did not end it")

    def test_terminal(self):
        """two quick taps on a drive, each a press and a release at once, open its window"""
        tap = b"\x1b[<0;4;4M\x1b[<0;4;4m"
        out = self.live("text", b"MODE CO80\r", b"TWDESK\r", b"\x1b[<35;4;4M" + tap + tap)
        self.assertIn(b"files,", out)
        self.assertNotIn("\u2196".encode(), out)     # the C128's pointer: the terminal has its own

    def test_terminal_pixels(self):
        """a terminal that says the mouse's place in pixels, twice as fine as the size it gives (Retina)"""
        pid, fd = pty.fork()
        if not pid:
            time.sleep(.2)                          # the window's size first
            os.execv(RUN, [RUN, "-show", "text", image("cpm22.d81", "cpm22.d81")])
        fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack("HHHH", 25, 80, 640, 400))

        def say(data, wait):
            os.write(fd, data)
            out, end = b"", time.time() + wait
            while time.time() < end:
                if select.select([fd], [], [], .05)[0]:
                    out += os.read(fd, 65536)
            return out
        try:
            say(b"", 1.5)
            say(b"MODE CO80\r", .8)
            say(b"TWDESK\r", 1.2)
            self.assertIn(b"\x1b[?1016h", say(b"\x1b[<35;10;5M", .3))
            say(b"\x1b[0n\x1b[<35;154;146M", .3)        # the same place in pixels
            tap = b"\x1b[<0;56;112M\x1b[<0;56;112m"       # drive A:'s icon
            self.assertIn(b"files,", say(b"\x1b[<35;56;112M" + tap + tap, 1.5))
            self.assertIn(b"\x1b[?1016l", say(b"\x1b[21~", .5))
        finally:
            os.close(fd)
            os.waitpid(pid, 0)

    def test_terminal_gsx_keys(self):
        """a key typed while GSX has the disk cache's memory ends CKGSX"""
        out = self.live("text", b"MODE CO80\r", b"USER 6\r", b"CKGSX\r", b"", b"q", b"", b"XDIR\r")
        self.assertIn(b"CKGSX", out)

    def test_terminal_answers(self):
        """the terminal's answers to pictures, also in two pieces, are not typed text"""
        a = b"\x1b_Gi=0;OK\x1b\\"
        out = self.live("text", a * 20 + b"USER" + a + b" 6\r" + a[:5], a[5:] + a * 9)
        self.assertNotIn(b"OK", out)
        out = self.live("text", a * 20 + b"US" + a + b"ER 6\r" + a, b"XDIR\r")
        self.assertIn(b"CKGSX", out)
        self.assertNotIn(b"OK", out)

    def test_terminal_pictures(self):
        """the screen is a .PNG each time that something changed, in both formats"""
        out = self.live("iterm", b"DIR\r")
        rows = re.findall(rb"\x1b\]1337;File=[^:]*:([^\x07]*)\x07", out)
        answers = b"\x1b_Gi=0;OK\x1b\\" * 20            # iTerm2 gives them; they are not typed text
        out = self.live("kitty", answers + b"DI\x1b_Gi=0;OK\x1b\\R\r" + answers)
        parts = re.findall(rb"\x1b_G([^;\x1b]*);([^\x1b]*)\x1b\\", out)
        new = []
        for how, data in parts:
            self.assertLessEqual(len(data), 4096)
            if b"a=T" in how:
                new.append(b"")
            if not new:
                continue                            # the rest of one sent before
            new[-1] += data
            self.assertIn(b"m=", how)
        for rs in rows, new:
            self.assertGreater(len(rs), 1)
            for r in rs:
                r = base64.b64decode(r)
                self.assertEqual(r[:8], b"\x89PNG\r\n\x1a\n")
                self.assertEqual(r[-8:-4], b"IEND")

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
