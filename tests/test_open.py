"""OPEN.COM (src/test/cpm/open.hz) on a real BDOS on the host (tests/bdosrun.c): which program it starts, in which
user area and with what. A probe takes the programs' place and prints what it was given."""

import os, re
import shutil
import subprocess
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASL, P2BIN = (os.path.join(ROOT, "tools/bin", n) for n in ("asl", "p2bin"))
OPEN, BDOS = (os.path.join(ROOT, "build", n) for n in ("open.com", "bdos.bin"))
CC = shutil.which("cc")
PROBE = """
        CPU   Z80
        ORG   0100h
        LD    E,0FFh
        LD    C,32
        CALL  5
        ADD   A,'A'
        CALL  PUT
        LD    C,25
        CALL  5
        ADD   A,'A'
        CALL  PUT
        LD    A,TAG
        CALL  PUT
        LD    HL,0080h
        LD    B,(HL)
        LD    A,'<'
        CALL  PUT
        INC   B
        JR    T2
T1:     INC   HL
        LD    A,(HL)
        CALL  PUT
T2:     DJNZ  T1
        LD    A,'>'
        CALL  PUT
        LD    HL,005Ch
        CALL  NAME
        LD    HL,006Ch
NAME:   LD    A,(HL)
        ADD   A,'@'
        LD    B,12
N1:     CALL  PUT
        INC   HL
        LD    A,(HL)
        DJNZ  N1
        LD    A,'|'
PUT:    PUSH  HL
        PUSH  BC
        LD    E,A
        LD    C,2
        CALL  5
        POP   BC
        POP   HL
        RET
        DB    LAST-$ DUP (0)
LAST:   DB    0
"""
INI = """[SOUND]\r
VOLUME=8\r
[OPEN]\r
TXT=VI\r
BBC=BASIC\r
UA2=2:TE\r
UA7=A7:VI\r
UA1=1:TE\r
BAD=NOTHERE\r
xyz = te ; a comment\r
[RUN]\r
GAME=USER 5, CO40\r
[NET]\r
OPEN PRE=VI\r
"""


@unittest.skipUnless(CC and all(map(os.path.exists, (ASL, P2BIN, OPEN, BDOS))), "needs cc, asl, build/open.com, build/bdos.bin")
class Open(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        d = cls.dir = cls.tmp.name
        subprocess.run([CC, "-O1", "-w", "-o", d + "/run", os.path.join(ROOT, "tests/bdosrun.c")], check=True)
        # V, T, G, A, B: probes that say which one they are; T is 20K, so in two extents
        for tag, end in ("V", 0x200), ("T", 0x5100), ("G", 0x200), ("A", 0x200), ("B", 0x200):
            src = PROBE.replace("TAG", f"'{tag}'").replace("        DB    LAST-$ DUP (0)\n", f"        ORG   {end - 1}\n")
            open(d + "/p.z80", "w").write(src)
            subprocess.run([ASL, "-q", "-o", d + "/p.p", d + "/p.z80"], check=True)
            subprocess.run([P2BIN, "-q", "-l", "$00", "-r", "$0100-$", d + "/p.p", f"{d}/{tag}.com"], check=True)
        open(d + "/c.ini", "w", newline="").write(INI)
        open(d + "/demo.app", "w", newline="").write("[APP]\r\nNAME=A demo\r\nuser = 9\r\n\x1a")
        open(d + "/x.txt", "w").write("hello")
        open(d + "/big.com", "wb").write(bytes(56000))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def run_(self, tail, user=0, ini=14, more=""):
        d = self.dir
        files = (f"0:VI.COM={d}/V.com;2:TE.COM={d}/T.com;3:GAME.COM={d}/G.com;13:GONE.COM={d}/G.com;6:DEMO.COM={d}/A.com;6:DEMO.APP={d}/demo.app;"
                 f"0:BASIC.COM={d}/B.com;7:VI.COM={d}/G.com;0:L.TXT={d}/x.txt;5:S.BBC={d}/x.txt;0:M.XYZ={d}/x.txt;0:N.BAD={d}/x.txt;"
                 f"0:N.PRE={d}/x.txt;0:N.ZZZ={d}/x.txt;4:CALC.ACC={d}/x.txt;1:BIGGY.COM={d}/big.com")
        if ini is not None:
            files += f";{ini}:CONFIG.INI={d}/c.ini"
        r = subprocess.run([d + "/run", BDOS, OPEN, tail], capture_output=True, text=True,
                           env=dict(os.environ, ADD=files + more, USER_=str(user)))
        self.assertEqual(r.returncode, 0, r.stderr)
        return re.sub(r"(Looking|Loading \w+) \.\.\.[\r\n]", "", r.stdout).split("\n1 X ")[0].strip()

    def ran(self, got, user, tag, tail, one="", two=""):
        def fcb(n):
            drive, _, n = n.rpartition(":")
            a, _, b = n.partition(".")
            return (drive or "@") + a.ljust(8) + b.ljust(3) + "|"
        self.assertEqual(got, f"{chr(65 + user)}A{tag}<{tail}>{fcb(one)}{fcb(two)}")

    def test_a_file_with_its_program(self):
        self.ran(self.run_("L.TXT"), 0, "V", " A:L.TXT", "A:L.TXT")
        self.ran(self.run_("a:l.txt"), 0, "V", " A:L.TXT", "A:L.TXT")

    def test_config_ini_in_user_0(self):
        self.ran(self.run_("L.TXT", ini=0), 0, "V", " A:L.TXT", "A:L.TXT")

    def test_a_file_in_another_user_area(self):
        self.ran(self.run_("S.BBC"), 5, "B", " A:S.BBC", "A:S.BBC")

    def test_lower_case_spaces_and_a_comment(self):
        self.ran(self.run_("M.XYZ"), 0, "T", " A:M.XYZ", "A:M.XYZ")

    def test_a_program_in_the_user_area_given(self):
        def with_(n):
            return self.run_("P." + n, more=f";5:P.{n}={self.dir}/x.txt")
        self.ran(with_("UA2"), 5, "T", " A:P.UA2", "A:P.UA2")          # 2:TE; the file's user area is current
        self.ran(with_("UA7"), 5, "G", " A:P.UA7", "A:P.UA7")          # A7:VI, not the one in 0
        self.assertIn("not found", with_("UA1"))                       # TE is in 2, not in 1

    def test_the_sections_name_in_the_line(self):
        self.ran(self.run_("N.PRE"), 0, "V", " A:N.PRE", "A:N.PRE")

    def test_a_program_alone_runs_where_it_is(self):
        self.ran(self.run_("TE"), 2, "T", "")
        self.ran(self.run_("TE.COM"), 2, "T", "")

    def test_a_user_area_typed(self):
        self.ran(self.run_("2:TE"), 2, "T", "")
        self.ran(self.run_("A2:TE X"), 0, "T", " X", "X")
        self.assertIn("not found", self.run_("1:TE"))

    def test_a_description_says_the_user_area(self):
        self.ran(self.run_("DEMO"), 9, "A", "")
        self.ran(self.run_("DEMO X"), 9, "A", " X", "X")
        self.ran(self.run_("*DEMO X"), 9, "A", " X", "X")

    def test_with_arguments_the_user_area_stays(self):
        self.ran(self.run_("TE L.TXT B:NEW.TXT"), 0, "T", " L.TXT B:NEW.TXT", "L.TXT", "B:NEW.TXT")

    def test_the_current_user_area_first(self):
        self.ran(self.run_("VI", user=7), 7, "G", "")
        self.ran(self.run_("VI", user=3), 0, "V", "")

    def test_run_section(self):
        self.ran(self.run_("GAME"), 5, "G", "")
        self.ran(self.run_("GAME X"), 5, "G", " X", "X")

    def test_messages(self):
        self.assertEqual(self.run_("NOPE"), "NOPE not found")
        self.assertEqual(self.run_("NOPE.TXT"), "NOPE.TXT not found")
        self.assertIn("ZZZ=PROGRAM", self.run_("N.ZZZ"))
        self.assertIn("TXT=PROGRAM", self.run_("L.TXT", ini=None))
        self.assertIn("NOTHERE", self.run_("N.BAD"))
        self.assertIn("TWDESK", self.run_("CALC.ACC"))
        self.assertIn("not found", self.run_("GONE"))         # in the trash
        self.assertIn("OPEN NAME.TYP", self.run_(""))
        self.assertIn("OPEN NAME.TYP", self.run_("*.TXT"))
        self.assertIn("memory", self.run_("BIGGY"))

    def test_a_drive(self):
        more = f";0:TWDESK.COM={self.dir}/V.com"
        self.ran(self.run_("B:", more=more), 0, "V", " B:", "B:")
        self.ran(self.run_(".", more=more), 0, "V", " A:", "A:")


if __name__ == "__main__":
    unittest.main()
