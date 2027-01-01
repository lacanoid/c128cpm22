"""COMPILE.COM, SET.COM and SHOW.COM (src/test/cpm/compile.hz, setshow.hz) with the real CCP and BDOS on the host
(tests/bdosrun.c), DRI's ASM, LOAD and MAC, and BDS C; on CP/M 3 the command line they leave (tests/z80run.c)."""

import os
import shutil
import subprocess
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B = os.path.join(ROOT, "build")
CC = shutil.which("cc")
ASL, P2BIN = (os.path.join(ROOT, "tools/bin", n) for n in ("asl", "p2bin"))
NEED = [os.path.join(B, n) for n in ("compile.com", "set.com", "show.com", "open.com", "ccp.bin", "bdos.bin")] + [
    os.path.join(ROOT, "refs", n) for n in ("cpm22bin/ASM.COM", "cpm22bin/LOAD.COM", "macbin/MAC.COM")]
GOOD = "\tORG 100H\r\n\tMVI C,9\r\n\tLXI D,TEXT\r\n\tCALL 5\r\n\tJMP 0\r\nTEXT:\tDB 'It runs$'\r\n\tEND\r\n\x1a"
BAD = GOOD.replace("LXI D,TEXT", "LXI D,NOWHERE")
MACROS = "\tORG 100H\r\nSAY\tMACRO T\r\n\tMVI C,9\r\n\tLXI D,T\r\n\tCALL 5\r\n\tENDM\r\n\tSAY TEXT\r\n\tJMP 0\r\nTEXT:\tDB 'Macros$'\r\n\tEND\r\n\x1a"
# says its name (TAG) and what it was given
PROBE = """
        CPU   Z80
        ORG   0100h
        LD    HL,NAME
        CALL  SAY
        LD    HL,0081h
        CALL  SAY
        LD    HL,NAMEX
SAY:    LD    A,(HL)
        OR    A
        RET   Z
        PUSH  HL
        LD    E,A
        LD    C,2
        CALL  5
        POP   HL
        INC   HL
        JR    SAY
NAME:   DB    "{",TAG,0
NAMEX:  DB    "}",0
"""


def write(name, text):
    with open(name, "w", newline="") as f:
        f.write(text)


@unittest.skipUnless(CC and all(map(os.path.exists, NEED + [ASL, P2BIN])), "needs cc, asl and the programs in build/")
class Handover(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        d = cls.dir = cls.tmp.name
        for n in "bdosrun", "z80run":
            subprocess.run([CC, "-O1", "-w", "-o", f"{d}/{n}", os.path.join(ROOT, f"tests/{n}.c")], check=True)
        for n in "MODE", "FONT", "REU", "XDIR", "STAT", "TWCLOCK", "PIP", "SOUND", "SCREEN":
            write(d + "/p.z80", PROBE.replace("TAG", f'"{n}"'))
            subprocess.run([ASL, "-q", "-o", d + "/p.p", d + "/p.z80"], check=True)
            subprocess.run([P2BIN, "-q", "-l", "$00", "-r", "$0100-$", d + "/p.p", f"{d}/{n}.com"], check=True)
        for n, t in ("good", GOOD), ("bad", BAD), ("macros", MACROS):
            write(f"{d}/{n}.asm", t)
        write(d + "/c.ini", "[COMPILE]\r\nXYZ=MODE *,X! PIP * ; a comment\r\n\x1a")

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def ccp(self, keys, files="", user=0, build=B):
        d = self.dir
        r2, rm = os.path.join(ROOT, "refs/cpm22bin"), os.path.join(ROOT, "refs/macbin")
        have = (f"0:COMPILE.COM={B}/compile.com;0:SET.COM={B}/set.com;0:SHOW.COM={B}/show.com;0:OPEN.COM={B}/open.com;"
                f"1:ASM.COM={r2}/ASM.COM;1:LOAD.COM={r2}/LOAD.COM;1:MAC.COM={rm}/MAC.COM")
        r = subprocess.run([d + "/bdosrun", build + "/bdos.bin", "-", "-"], capture_output=True, text=True, errors="replace",
                           env=dict(os.environ, CCP=build + "/ccp.bin", KEYS=keys.replace("\r", "^M"), USER_=str(user),
                                    ADD=have + files))
        self.assertEqual(r.returncode, 0, r.stderr + r.stdout)
        out, _, there = r.stdout.partition("\n1 X ")
        names = {l[:l.index(" ")] + ":" + "".join(l.split()[1:-2]) for l in there.splitlines()[1:]}
        return out, names

    def probes(self, *names):
        return "".join(f";0:{n}.COM={self.dir}/{n}.com" for n in names)

    # ---- COMPILE
    def test_asm(self):
        for name in "HELLO.ASM", "HELLO", "a:hello":
            out, names = self.ccp(f"COMPILE {name}\rHELLO\r", f";0:HELLO.ASM={self.dir}/good.asm")
            self.assertIn("HELLO.COM is ready", out)
            self.assertIn("It runs", out)
            self.assertIn("0:HELLO.COM", names)
            self.assertFalse([n for n in names if n[-3:] in ("HEX", "PRN", "SUB", "SYM")], names)

    def test_in_the_assemblers_user_area(self):
        out, names = self.ccp("COMPILE HELLO\rHELLO\r", f";1:HELLO.ASM={self.dir}/good.asm", user=1)
        self.assertIn("It runs", out)
        self.assertIn("1:HELLO.COM", names)

    def test_mistakes(self):
        out, names = self.ccp("COMPILE HELLO\rDIR\r", f";0:HELLO.ASM={self.dir}/bad.asm;0:HELLO.COM={self.dir}/MODE.com")
        self.assertIn("There are mistakes", out)
        self.assertNotIn("LOAD", out)
        self.assertIn("0:HELLO.COM", names)             # the old one stays
        self.assertIn("0:HELLO.PRN", names)             # to look at
        self.assertNotIn("0:HELLO.HEX", names)
        self.assertFalse([n for n in names if n.endswith("SUB")])

    def test_macros(self):
        out, names = self.ccp("COMPILE HELLO\rHELLO\r", f";0:HELLO.ASM={self.dir}/macros.asm")
        self.assertIn("MACRO ASSEM", out)
        self.assertIn("HELLO.COM is ready", out)
        self.assertIn("Macros", out.split("is ready")[1])

    def test_a_rule_in_config_ini(self):
        out, names = self.ccp("COMPILE L.XYZ\r", self.probes("MODE", "PIP") + f";14:CONFIG.INI={self.dir}/c.ini;0:L.XYZ={self.dir}/good.asm")
        self.assertIn("{MODE L,X}", out)
        self.assertIn("{PIP L", out)
        self.assertIn("mistakes", out)                  # as there is no L.COM

    def test_messages(self):
        self.assertIn("COMPILE NAME.TYP", self.ccp("COMPILE\r")[0])
        self.assertIn("NONE.ASM not found", self.ccp("COMPILE NONE.ASM\r")[0])
        self.assertIn("NONE not found", self.ccp("COMPILE NONE\r")[0])
        self.assertIn("TXT=PROGRAM", self.ccp("COMPILE Y.TXT\r")[0])

    def test_zsdos(self):
        z = B + "/zsys"
        if not os.path.exists(z + "/ccp.bin"):
            self.skipTest("make zsys")
        out, names = self.ccp("COMPILE HELLO\rHELLO\r", f";1:HELLO.ASM={self.dir}/good.asm", user=1, build=z)
        self.assertIn("It runs", out)
        # ZCPR's buffer is shorter: what lay behind it was overwritten, and then no program was found any more
        have = self.probes("MODE", "STAT", "REU", "SCREEN")
        out = self.ccp("SHOW TERM\rSTAT\rSET CO80\rSHOW MEM\rSHOW PICTURE X\rSTAT\r", have, build=z)[0]
        for w in "{MODE", "{MODE CO80", "{REU", "{SCREEN X", "A>STAT":
            self.assertIn(w, out)
        self.assertEqual(out.count("{STAT"), 2, out)
        self.assertNotIn("?", out)

    def test_bds_c(self):
        bds = os.path.join(ROOT, "refs/bdsc/bdsc160")
        found = {n + ".COM": f"{B}/bdsc/{n}.COM" for n in ("CC", "CLINK")}
        found.update({n: f"{bds}/{n}" for n in ("CC2.COM", "C.CCC", "DEFF.CRL", "DEFF2.CRL")})
        found["STDIO.H"] = f"{bds}/work/STDIO.H"
        if not all(map(os.path.exists, found.values())):
            self.skipTest("no BDS C in build/")
        files = "".join(f";0:{n}={p}" for n, p in found.items())
        c = os.path.join(ROOT, "src/c")
        out, names = self.ccp("COMPILE HELLO.C\rHELLO\r", files + f";0:HELLO.C={c}/hello.c")
        self.assertIn("HELLO.COM is ready", out)
        self.assertNotIn("0:HELLO.CRL", names)
        out, names = self.ccp("COMPILE OOPS\r", files + f";0:OOPS.C={c}/oops.c")
        self.assertIn("mistakes", out)
        self.assertNotIn("0:OOPS.COM", names)

    # ---- SET and SHOW
    def test_set(self):
        have = self.probes("MODE", "FONT", "STAT", "REU")
        for line, wants in (("SET SCREEN CO80", "{MODE CO80}"), ("SET MOUSE ON", "{MODE MOUSE ON}"), ("SET CO40", "{MODE CO40}"),
                            ("SET FONT LATIN1", "{FONT LATIN1}"), ("SET KEY F1=DIR", "{MODE KEY F1=DIR}"),
                            ("SET VOLUME 8", "{MODE SOUND VOL=8}"), ("SET VOLUME=8", "{MODE SOUND VOL=8}"),
                            ("SET COLOR=WHITE,BLUE", "{MODE COLOR=WHITE,BLUE}"),
                            ("SET Y.TXT [RO]", "{STAT Y.TXT $R/O}"), ("SET *.COM[ SYS ]", "{STAT *.COM $SYS}"),
                            ("SET B:[RO]", "{STAT B:=R/O}"), ("SET Y.TXT [RO,SYS]", "One at a time"),
                            ("SET [PASSWORD]", "Only with"), ("SET PATH M:", "Only with"),
                            ("SET", "SET SCREEN"), ("SET NONSENSE", "SET SCREEN")):
            out = self.ccp(line + "\r", have)[0]
            self.assertIn(wants, out, line)
            self.assertNotIn("$$$", out)

    def test_show(self):
        have = self.probes("MODE", "FONT", "STAT", "REU", "XDIR", "PIP", "SCREEN")
        for line, wants in (("SHOW TERM", "{MODE}"), ("SHOW SCREEN", "{MODE}"), ("SHOW KEYS", "{MODE KEY}"), ("SHOW FONT", "{FONT CHARS}"), ("SHOW PICTURE", "{SCREEN"), ("SHOW PICTURE X", "{SCREEN X}"),
                            ("SHOW", "{STAT "), ("SHOW B:", "{STAT B:}"), ("SHOW B:[DRIVE]", "{STAT B:DSK:}"), ("SHOW [USERS]", "{STAT USR:}"),
                            ("SHOW B: [SPACE]", "{STAT B: }"), ("SHOW *.COM", "{XDIR *.COM}"), ("SHOW CONFIG", "{PIP CON:=A:CONFIG.INI[G14]}"),
                            ("SHOW PATH", "Only with"), ("SHOW ?", "SHOW TERM"), ("SHOW NONSENSE", "SHOW TERM")):
            self.assertIn(wants, self.ccp(line + "\r", have)[0], line)
        out = self.ccp("SHOW MEM\r", have)[0]
        for t in "0100-D9FF  54.25K  programs", "D200-D9FF   2K     ", "DA00-E7FF   3.5K   BDOS", "E800-FFFF   6K", "{REU}":
            self.assertIn(t, out)

    def test_from_another_drive_and_user_area(self):
        have = self.probes("MODE") + f";2:TWCLOCK.COM={self.dir}/TWCLOCK.com"
        self.assertIn("{MODE MOUSE ON}", self.ccp("B:\rA:SET MOUSE ON\r", have)[0])
        self.assertIn("{MODE MOUSE ON}", self.ccp("USER 7\rSET MOUSE ON\r", have)[0])
        self.assertIn("{TWCLOCK 14:30}", self.ccp("SET TIME 14:30\r", have)[0])
        self.assertIn("{TWCLOCK}", self.ccp("SHOW TIME\r", have)[0].replace("{TWCLOCK }", "{TWCLOCK}"))

    # ---- CP/M 3
    def cpm3(self, prog, tail, files=(), waiting=None):
        d = tempfile.mkdtemp(dir=self.dir)
        if waiting:
            write(d + "/WAITING", waiting)
        for n, p in files:
            shutil.copy(p, f"{d}/{n}")
        write(d + "/keys", "")
        r = subprocess.run([self.dir + "/z80run", f"{B}/{prog}.com", d, d + "/keys", tail, "-3"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        if not os.path.exists(d + "/CHAIN"):
            return r.stdout
        with open(d + "/CHAIN") as f:
            return f.read()

    def test_cpm3(self):
        asm = [("HELLO.ASM", self.dir + "/good.asm"), ("OPEN.COM", self.dir + "/MODE.com"), ("COMPILE.COM", self.dir + "/MODE.com")]
        self.assertEqual(self.cpm3("compile", "HELLO", asm), "OPEN ASM HELLO!COMPILE *1 HELLO.ASM")
        have = [(n + ".COM", self.dir + "/MODE.com") for n in ("DRISET", "DRISHOW", "MODE", "SETDEF", "XDIR", "DATE", "DEVICE")]
        for prog, tail, wants in (("set", "X.TXT [RO,SYS]", "DRISET X.TXT [RO,SYS]"), ("set", "MOUSE ON", "MODE MOUSE ON"),
                                  ("set", "PATH M:,*", "SETDEF M:,*"), ("show", "", "DRISHOW "), ("show", "B:[DRIVE]", "DRISHOW B:[DRIVE]"),
                                  ("show", "PATH", "SETDEF"), ("show", "TERM", "MODE"), ("show", "TIME", "DATE")):
            self.assertEqual(self.cpm3(prog, tail, have), wants, tail)
        # the commands behind it go along, those before it do not (the CCP's place in them: |)
        for waiting, rest in (("| DIR\r", "! DIR"), (" DIR \r SET X |\r TYPE A\r DIR\r", "! TYPE A! DIR"), (" DIR \r SET X|\r", ""), ("|", "")):
            self.assertEqual(self.cpm3("set", "MOUSE ON", have, waiting), "MODE MOUSE ON" + rest, waiting)


if __name__ == "__main__":
    unittest.main()
