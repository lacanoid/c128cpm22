"""The function keys (src/test/cpm/fkeys.inc): MODE's own code, with a keyboard scan of ours
behind it and bank 0 taken from the same memory."""
import os
import re
import shutil
import subprocess
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASL = os.path.join(ROOT, "tools", "bin", "asl")
P2BIN = os.path.join(ROOT, "tools", "bin", "p2bin")
SRC = os.path.join(ROOT, "src", "test", "cpm")

PROGRAM = """
        CPU   Z80
CFGPGM  EQU   0
BDOS    EQU   5
        ORG   100H
        LD    SP,STACK
        LD    HL,LINES
MAIN:   LD    A,(HL)            ; the commands
        INC   A
        JR    Z,TYPE
        LD    (TP),HL
        CALL  DOKEY
        CALL  FKPUT
        LD    HL,(TP)
        INC   HL
        JR    MAIN
TYPE:   LD    HL,KEYS           ; the keys: number, modifiers
TY1:    LD    A,(HL)
        INC   A
        JP    Z,SHOWALL
        DEC   A
        LD    (NEXTK),A
        INC   HL
        LD    A,(HL)
        LD    (NEXTM),A
        INC   HL
        PUSH  HL
TY2:    LD    DE,(FULL)         ; E = KHEAD, D = KTAIL
        LD    HL,041EH
        LD    C,0
        LD    IX,(VEC)
        CALL  CALLIX
        LD    A,D
        OR    A
        JR    Z,TY3
        LD    A,E
        OR    A
        JR    Z,TY2
        LD    E,A
        LD    A,D
        CP    2                 ; without a click: in lower case below
        CALL  PUTC
        JR    TY2
TY3:    LD    A,(FULL)          ; it was full: now there is room
        OR    A
        JR    Z,TY4
        XOR   A
        LD    (FULL),A
        JR    TY2
TY4:    POP   HL
        LD    E,'|'
        PUSH  HL
        CALL  PUTC
        POP   HL
        JR    TY1
CALLIX: JP    (IX)
SHOWALL: LD   DE,MCRLF
        CALL  PSTR
        LD    HL,NONE
        LD    (TP),HL
        XOR   A
        LD    (FKHAVE),A        ; as the next MODE KEY would
        CALL  DOKEY
; our scan: the key in NEXTK once
SCAN:   LD    (KRPT),HL
        LD    HL,NEXTK
        LD    A,(HL)
        LD    (HL),0FFH
        LD    (KREP),A
        LD    B,0
        LD    DE,0
        INC   A
        RET   Z
        LD    A,(NEXTM)
        LD    (KMODS),A
        LD    DE,013FH          ; "?" by itself
        RET
CMCALL: LD    A,C               ; 7, 8: B bytes HL -> DE
        LD    C,B
        LD    B,0
        LDIR
        RET
NOTOUR: LD    E,'!'
        CALL  PUTC
        JP    0
NOARG:  LD    E,'#'
        JR    ERR
BADTOK: LD    E,'~'
        JR    ERR
ERR2:   LD    E,'%'
ERR:    CALL  PUTC
        LD    SP,STACK
        LD    HL,(LASTTP)
        LD    HL,(TP)
SK1:    LD    A,(HL)
        INC   HL
        OR    A
        JR    NZ,SK1
        JP    MAIN
@PIECES@
        INCLUDE "fkeys.inc"
VER:    DB    17
CMV3:   DB    @V3@
QUIET:  DB    0
MCRLF:  DB    13,10,'$'
DBLK:   DW    FDDEV
FDDEV:  DB    8,9
        DW    VEC
VEC:    DW    SCAN
FULL:   DB    @FULL@,0
KREP:   DB    0FFH
KCNT:   DB    0
KMODS:  DB    0
KSCAP:  DB    0
KRPT:   DW    0
NEXTK:  DB    0FFH
NEXTM:  DB    0
LASTTP: DW    0
TP:     DW    0
NONE:   DB    0
LINES:  @LINES@
        DB    0FFH
KEYS:   @KEYS@
        DB    0FFH
TOK:    DS    16
FKNEW:  DS    64
FKBUF:  DS    512
        DS    100
STACK:
        END
"""


def piece(text, first, end):
    a = re.search(r"^%s:" % first, text, re.M).start()
    return text[a:re.compile(r"^%s" % end, re.M).search(text, a + 5).start()]


@unittest.skipUnless(os.path.exists(ASL) and shutil.which("cc"), "needs asl and cc")
class FKeys(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.mkdtemp()
        cls.run80 = os.path.join(cls.dir, "z80run")
        subprocess.run(["cc", "-O2", "-w", "-o", cls.run80, os.path.join(ROOT, "tests", "z80run.c")], check=True)
        open(os.path.join(cls.dir, "none"), "w").close()
        with open(os.path.join(SRC, "mode.z80")) as f:
            mode = f.read()
        cls.pieces = piece(mode, "UPPER", "; LOOKUP") + piece(mode, "LOOKUP", "; NUMBER") + piece(mode, "PSTR", "; PDEC")

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.dir)

    def keys(self, lines, keys=(), v3=0, full=0):
        text = PROGRAM.replace("@PIECES@", self.pieces).replace("@V3@", str(v3)).replace("@FULL@", str(full))
        text = text.replace("@LINES@", "\n        ".join("DB " + ",".join(str(ord(c)) for c in s) + ",0" for s in lines) or "DB 0FFH")
        text = text.replace("@KEYS@", "\n        ".join("DB %d,%d" % k for k in keys) or "DB 0FFH")
        b = os.path.join(self.dir, "t")
        with open(b + ".z80", "w") as f:
            f.write(text)
        r = subprocess.run([ASL, "-q", "-i", SRC, "-i", os.path.join(ROOT, "src", "bios"), "-o", b + ".p", b + ".z80"],
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding="latin1")
        self.assertEqual(r.returncode, 0, r.stdout)
        subprocess.run([P2BIN, "-q", "-l", "$00", "-r", "$0100-$", b + ".p", b + ".com"], check=True)
        out = subprocess.run([self.run80, b + ".com", self.dir, os.path.join(self.dir, "none")], stdout=subprocess.PIPE,
                             timeout=20, encoding="latin1", env=dict(os.environ, Z80MAX="20000000")).stdout
        return [l.rstrip() for l in out.split("\n")[:25] if l.strip()]

    def test_keys(self):
        lines = ["F1=DIR A^;B^^", "F2 =  two^ ", "SHIFT+F3=four", "CTRL+K=K", "HELP=x", "help=yes"]
        for v3 in (0, 1):
            out = self.keys(lines, [(4, 0), (4, 1), (5, 1), (5, 0), (0x25, 2), (0x25, 3), (0x25, 0), (0x40, 0)], v3)
            self.assertEqual(out[0], "DIR A;B^|two |four|?|K|K|?|yes|")
            self.assertEqual(out[1:6], ["F1=DIR A^;B^^", "F2=two^", "F4=four", "CTRL+K=K", "HELP=yes"])

    def test_waits_for_room(self):
        """the key buffer full (KHEAD just behind KTAIL): nothing of it is lost"""
        self.assertEqual(self.keys(["F1=abc"], [(4, 0)], full=15)[0], "abc|")

    def test_away_and_off(self):
        self.assertEqual(self.keys(["F1=a", "F3=bb", "F1="], [(4, 0), (5, 0)])[:2], ["?|bb|", "F3=bb"])
        self.assertIn("No keys", self.keys(["F1=a", "F3=bb", "OFF"], [(4, 0)])[1])
        self.assertEqual(self.keys(["F1=a", "OFF", "F1=b"], [(4, 0)])[0], "b|")

    def test_mistakes(self):
        self.assertEqual(self.keys(["F9=a", "F1", "ALTO+A=b", "F1=ok"], [(4, 0)])[0], "~#~ok|")

    def test_full(self):
        """as much as fits, and no byte more"""
        out = self.keys(["F1=" + "a" * 63, "F2=" + "b" * 63, "F3=" + "c" * 63, "F4=" + "d" * 18, "F5=e"], [(4, 0), (4, 1), (5, 1), (6, 0)])
        text = "\n".join(out)
        self.assertEqual(text.count("%"), 2)
        self.assertIn("b" * 63 + "|" + "d" * 18 + "|?|", text.replace("\n", ""))


if __name__ == "__main__":
    unittest.main()
