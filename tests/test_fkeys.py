"""The function keys (src/test/cpm/keytext.hz, fkeys.inc): CONFIG.COM takes [KEYS] from a file and puts its page into
bank 0; that page then runs here with a keyboard scan of ours behind it. MODE KEY must show the same."""
import os
import shutil
import subprocess
import tempfile
import unittest

import test_mode

ROOT = test_mode.ROOT
ASL = os.path.join(ROOT, "tools", "bin", "asl")
P2BIN = os.path.join(ROOT, "tools", "bin", "p2bin")

# The scan is at 9100h and KREP at 9250h: z80run's model of bank 0 says so (mstart)
PROGRAM = """
        CPU   Z80
        ORG   100H
        LD    SP,STACK
        LD    HL,KEYS           ; the keys: number, modifiers
TY1:    LD    A,(HL)
        INC   A
        JP    Z,0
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
        CALL  PAGE
        LD    A,D
        OR    A
        JR    Z,TY3
        LD    A,E
        OR    A
        JR    Z,TY2
        CALL  PUTC
        JR    TY2
TY3:    LD    A,(FULL)          ; it was full: now there is room
        OR    A
        JR    Z,TY4
        XOR   A
        LD    (FULL),A
        JR    TY2
TY4:    LD    E,'|'
        CALL  PUTC
        POP   HL
        JR    TY1
PUTC:   LD    C,2
        JP    5
FULL:   DB    @FULL@,0
NEXTK:  DB    0FFH
NEXTM:  DB    0
KEYS:   @KEYS@
        DB    0FFH
        DS    100
STACK:
PAGE    EQU   @PAGE@
        ORG   PAGE
        @BYTES@
        ORG   9100H             ; our scan: the key in NEXTK once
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
        ORG   9250H
KREP:   DB    0FFH
KCNT:   DB    0
KMODS:  DB    0
KSCAP:  DB    0
KRPT:   DW    0
        END
"""


@unittest.skipUnless(os.path.exists(ASL) and test_mode.have(), "needs asl, cc and build/mode.com, build/config.com")
class FKeys(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.mkdtemp()
        cls.run80 = test_mode.emulator(cls.dir)
        open(os.path.join(cls.dir, "none"), "w").close()

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.dir)

    def keys(self, lines, keys=(), v3=False, full=0):
        """-> what CONFIG says, what the keys type, what MODE KEY shows"""
        said, _, bank, _ = test_mode.run(self.run80, "config", "", "[KEYS]\r\n" + "".join(l + "\r\n" for l in lines), v3)
        shown = test_mode.run(self.run80, "mode", "KEY", None, v3, bank=bank)[0]
        page = 0x8700 if v3 else 0xCF00
        self.assertEqual(bank[0x9000:0x9002], bytes((0, page >> 8)) if "No keys" not in shown else b"\x00\x91")
        text = PROGRAM.replace("@FULL@", str(full)).replace("@PAGE@", str(page))
        text = text.replace("@KEYS@", "\n        ".join("DB %d,%d" % k for k in keys) or "DB 0FFH")
        data = bank[page:page + 256]
        text = text.replace("@BYTES@", "\n        ".join("DB " + ",".join(map(str, data[i:i + 16])) for i in range(0, 256, 16)))
        b = os.path.join(self.dir, "t")
        with open(b + ".z80", "w") as f:
            f.write(text)
        r = subprocess.run([ASL, "-q", "-o", b + ".p", b + ".z80"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding="latin1")
        self.assertEqual(r.returncode, 0, r.stdout)
        subprocess.run([P2BIN, "-q", "-l", "$00", "-r", "$0100-$", b + ".p", b + ".com"], check=True)
        typed = subprocess.run([self.run80, b + ".com", self.dir, os.path.join(self.dir, "none")], stdout=subprocess.PIPE,
                               timeout=20, encoding="latin1", env=dict(os.environ, Z80MAX="20000000")).stdout
        return said, typed.split("exit")[0].replace("\n", "").rstrip(), [l for l in shown.split("\n") if l and not l.startswith("exit")]

    def test_keys(self):
        lines = ["F1=DIR A^;B^^", "F2 =  two^ ", "SHIFT+F3=four", "CTRL+K=K", "HELP=x", "help=yes"]
        for v3 in (False, True):
            said, typed, shown = self.keys(lines, [(4, 0), (4, 1), (5, 1), (5, 0), (0x25, 2), (0x25, 3), (0x25, 0), (0x40, 0)], v3)
            self.assertNotIn("KEY", said)
            self.assertEqual(typed, "DIR A;B^|two |four|?|K|K|?|yes|")
            self.assertEqual(shown, ["F1=DIR A^;B^^", "F2=two^", "F4=four", "CTRL+K=K", "HELP=yes"])

    def test_waits_for_room(self):
        """the key buffer full (KHEAD just behind KTAIL): nothing of it is lost"""
        self.assertEqual(self.keys(["F1=abc"], [(4, 0)], full=15)[1], "abc|")

    def test_away_and_off(self):
        self.assertEqual(self.keys(["F1=a", "F3=bb", "F1="], [(4, 0), (5, 0)])[1:], ("?|bb|", ["F3=bb"]))
        self.assertIn("No keys", self.keys(["F1=a", "F3=bb", "OFF"])[2][0])
        self.assertEqual(self.keys(["F1=a", "OFF", "F1=b"], [(4, 0)])[1], "b|")

    def test_mistakes(self):
        said, typed, _ = self.keys(["F9=a", "F1", "ALTO+A=b", "F1=ok"], [(4, 0)])
        self.assertEqual(typed, "ok|")
        self.assertEqual([l for l in said.split("\n") if "MODE" in l], ['MODE: what is "F9"?', "MODE: a word is missing at the end.", 'MODE: what is "ALTO"?'])

    def test_full(self):
        """as much as fits, and no byte more"""
        lines = ["F1=" + "a" * 63, "F2=" + "b" * 63, "F3=" + "c" * 63, "F4=" + "d" * 18, "F5=e"]
        said, typed, shown = self.keys(lines, [(4, 0), (4, 1), (5, 1), (6, 0)])
        self.assertEqual(said.count("no room"), 2)
        self.assertIn("a" * 63 + "|" + "b" * 63 + "|" + "d" * 18 + "|?|", typed)

    def test_long(self):
        self.assertIn("no room", self.keys(["F1=" + "a" * 64])[0])


if __name__ == "__main__":
    unittest.main()
