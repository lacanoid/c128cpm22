"""REPORT.COM (src/test/cpm/report.hz) from build/diag.d81, on the simulated C128 (unix/cpm128): what is in the file, also after a
hang, and the questions. Its drive has a KERNAL of six calls, enough for askdrive.s."""
import os
import re
import shutil
import subprocess
import tempfile
import unittest

TOP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUN, DISK, IMG, CPM3 = (os.path.join(TOP, "build", n) for n in ("cpm128", "diag.d81", "cpmimg", "cpm3/cpm3.d81"))


@unittest.skipUnless(all(os.path.exists(p) for p in (RUN, DISK, IMG)), "needs build/cpm128, diag.d81, cpmimg")
class Report(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir)
        self.disk = os.path.join(self.dir, "d.d81")
        shutil.copy(DISK, self.disk)

    def run_(self, text, *disks, args=()):
        r = subprocess.run([RUN, "-w", *args, "-s", "-", *(disks or [self.disk])], input=text, capture_output=True, text=True, timeout=120)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return r.stdout

    def file(self, name="REPORT.TXT"):
        out = os.path.join(self.dir, "out")
        os.makedirs(out, exist_ok=True)
        subprocess.run([IMG, self.disk, "get", name], cwd=out, check=True, capture_output=True)
        with open(os.path.join(out, name), "rb") as f:
            return f.read().split(b"\x1a")[0].decode("ascii")

    def names(self):
        return subprocess.run([IMG, self.disk, "dir"], capture_output=True, text=True, check=True).stdout

    def whole(self, t):
        self.assertRegex(t, r"^\r\nC128 CP/M REPORT, build \d+")
        self.assertIn("\r\n\r\nEND OF REPORT\r\n", t)
        self.assertLess(max(map(len, t.split("\r\n"))), 80)
        self.assertNotRegex(t, "WRONG|DIFFERENT|FAILED")
        for part in ("PAL, 312 lines", "64K. Its registers", "1024 times: OK", "K: OK", "characters, 0 wrong; after a line was deleted 0 wrong",
                     "reads the same twice", "73,CPM128 1581,00,00", "a 1581 disk", "the same again"):
            self.assertIn(part, t)

    def test_alone(self):
        self.run_("wait 60\ntype MODE CO80\\r\ntype REPORT A\\r\nexpect It is in REPORT.TXT\ntype DIR\\r\nexpect CKHELLO\nrom\n")
        t = self.file()
        self.whole(t)
        self.assertEqual(re.findall(r"\r\n\[(\d+)\]", t), [str(n) for n in range(1, 13)])
        self.assertIn("REU: 512K", t)
        self.assertIn("Drive 9: none", t)
        self.assertRegex(t, r"16K written and read: written in \d+ ms, read in \d+ ms, OK")
        self.assertNotIn("REPORT  .$$$", self.names())

    def test_monochrome_and_no_reu(self):
        self.run_("wait 60\ntype MODE MONO\\r\ntype REPORT A\\r\nrom\n", args=("-reu", "0", "-ntsc"))
        t = self.file()
        self.assertIn("REU: none", t)
        self.assertIn("monochrome, 80 columns", t)
        self.assertIn("a line was deleted 0 wrong", t)

    def test_forty_columns(self):
        self.run_("wait 60\ntype MODE CO40\\r\ntype REPORT A\\r\nrom\n")
        self.assertIn("80 columns only", self.file())

    def test_a_hang(self):
        """cut off in each of the checks: the file says which one it was"""
        seen = set()
        for tenths in range(5, 330, 11):
            shutil.copy(DISK, self.disk)
            self.run_("wait 60\ntype MODE CO80\\r\nsend REPORT A\\r\nrun %d.%d\n" % (tenths // 10, tenths % 10))
            if "REPORT" not in re.sub(r"REPORT\s*\.?COM", "", self.names()):
                continue
            t = self.file()
            if "END OF" not in t and t:
                last = t.split("\r\n[")[-1]
                self.assertRegex(last, r"^\d+\] ")
                seen.add(int(last.split("]")[0]))
        self.assertGreater(len(seen), 6, seen)

    def test_the_old_one_is_kept(self):
        self.run_("wait 60\ntype REPORT A 7 8 12\\r\ntype REPORT A 1 2 3 4 5 6 7 8 9 10 11 12\\r\nrom\n")
        self.assertIn("[7] REU: left out", self.file("REPORT.OLD"))
        self.assertIn("Computer: PAL", self.file("REPORT.OLD"))
        self.assertIn("Computer: left out", self.file())

    def test_screen_only(self):
        out = self.run_("wait 60\ntype REPORT A S 8\\r\ntext\nrom\n")
        self.assertIn("END OF REPORT", out)
        self.assertNotIn("It is in", out)
        self.assertNotIn("REPORT  .TXT", self.names())

    def test_questions(self):
        self.run_(re.sub("(until .*)", r"\1\nrun 1", """wait 60
type MODE CO80\\r
send REPORT 7 8 9 10 11 12\\r
until 1351
run 1
send y
until any key ends
move 0 0
run .5
move 79 24
run .5
click 79 24
run .5
rclick 40 12
run .5
send q
until go where
send y
until user port
run 1
send n
until switched on
send n
until underlined, one
send y
until steady
send rthe right edge is cut off\\r
until bell
send y
until click or type
send n
until As many lines
run 1
send A C128D, 1571 inside\\r
run 1
send picture rolls\\r
run 1
send \\r
wait 60
rom
"""))
        t = self.file()
        for part in ("columns 0 to 79, rows 0 to 24, left button yes, right button yes", "you moved it? yes", "Is there one? NO",
                     "on the screen? the right edge is cut off", "hear a bell? yes", "type fast? NO", "\r\nA C128D, 1571 inside\r\npicture rolls\r\n",
                     "END OF REPORT"):
            self.assertIn(part, t)

    @unittest.skipUnless(os.path.exists(CPM3), "needs build/cpm3/cpm3.d81")
    def test_cpm3(self):
        """from drive B: of CP/M 3"""
        boot = os.path.join(self.dir, "c.d81")
        shutil.copy(CPM3, boot)
        self.run_("wait 60\ntype MODE CO80\\r\ntype B:\\r\ntype REPORT A\\r\nexpect It is in REPORT.TXT\nrom\n", boot, self.disk)
        t = self.file()
        self.whole(t)
        self.assertIn("System: CP/M 3, BDOS 31h", t)


if __name__ == "__main__":
    unittest.main()
