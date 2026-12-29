"""The keyboard's scan (src/bios/kbscan.z80) with a joystick in port 2, on a model of the C128's matrix (z80run.c KEYMAT)."""
import os
import subprocess
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASL, P2BIN = (os.path.join(ROOT, "tools", "bin", n) for n in ("asl", "p2bin"))
Z80RUN = os.path.join(ROOT, "build", "z80run")
UP, DOWN, LEFT, RIGHT, FIRE = 1, 2, 4, 8, 16

PROGRAM = """
        CPU   Z80
CIA1    EQU   0DC00H
VICKBD  EQU   0D02FH
KLSHFT  EQU   0FH
KRSHFT  EQU   34H
KCTRL   EQU   3AH
KCBM    EQU   3DH
SHTKEY  EQU   29H
MOUSE   EQU   0
KBDB0   EQU   1
JOYSTICK EQU  1
        ORG   100H
        LD    SP,1000H
        LD    B,@N@
NEXT:   PUSH  BC
        LD    BC,0DFF0H
        OUT   (C),A
        LD    HL,0101H          ; repeats at once
        LD    C,0
        CALL  KSCN0
        LD    A,B               ; D, E, B
        PUSH  AF
        LD    A,D
        CALL  HEX
        LD    A,E
        CALL  HEX
        POP   AF
        CALL  HEX
        POP   BC
        DJNZ  NEXT
        JP    0
HEX:    PUSH  DE
        PUSH  AF
        RRCA
        RRCA
        RRCA
        RRCA
        CALL  HEX1
        POP   AF
        CALL  HEX1
        POP   DE
        RET
HEX1:   AND   15
        ADD   A,'0'
        CP    '9'+1
        JR    C,HEX2
        ADD   A,7
HEX2:   LD    E,A
        LD    C,2
        JP    5
SHTREQ: DB    0
        INCLUDE "kbscan.z80"
"""


@unittest.skipUnless(os.path.exists(Z80RUN) and os.path.exists(ASL), "make build/z80run tools first")
class Joystick(unittest.TestCase):
    def scans(self, *states):
        """(joystick, key, ...) a scan -> the characters, None: nothing new; and whether all is up"""
        with tempfile.TemporaryDirectory() as d:
            a = os.path.join(d, "a.z80")
            with open(a, "w") as f:
                f.write(PROGRAM.replace("@N@", str(len(states))))
            subprocess.run([ASL, "-q", "-i", os.path.join(ROOT, "src", "bios"), "-o", d + "/a.p", a], check=True)
            subprocess.run([P2BIN, "-q", "-l", "$00", "-r", "$0100-$", d + "/a.p", d + "/A.COM"], check=True)
            with open(d + "/KEYS", "wb"):
                pass
            r = subprocess.run([Z80RUN, d + "/A.COM", d, d + "/KEYS"], capture_output=True, timeout=30,
                               env=dict(os.environ, Z80TEXT="1", KEYMAT=";".join(",".join(map(str, s)) for s in states)))
        o = r.stdout.decode("latin1").replace("\0", "").replace("\n", "").replace(" ", "")[:6 * len(states)]
        got = [bytes.fromhex(o[i:i + 6]) for i in range(0, len(o), 6)]
        self.assertEqual(len(got), len(states), (r.stdout[:300], r.stderr))
        return [chr(e) if n else None for n, e, _ in got], [b for _, _, b in got]

    def test_each_way(self):
        for j, c in ((UP, "\x05"), (DOWN, "\x18"), (LEFT, "\x13"), (RIGHT, "\x04"), (FIRE, "\r")):
            self.assertEqual(self.scans((0,), (j,), (0,), (0,)), ([None, c, None, None], [1, 0, 1, 1]), j)

    def test_repeats(self):
        self.assertEqual(self.scans((LEFT,), (LEFT,), (LEFT,))[0], ["\x13"] * 3)

    def test_button_while_held(self):
        self.assertEqual(self.scans((LEFT,), (LEFT | FIRE,))[0], ["\x13", "\r"])

    def test_keys_as_before(self):
        self.assertEqual(self.scans((0, 0x0A), (0,), (0, 0x0A, 0x0F), (0,), (0, 0x57))[0], ["a", None, "A", None, "\x13"])

    def test_no_false_keys(self):
        """a key held in the stick's own column shows in every column: none of those is typed"""
        for j, col in ((UP, 0), (DOWN, 1), (LEFT, 2), (RIGHT, 3), (FIRE, 4)):
            for row in range(8):
                k = col * 8 + row
                if k == 0x0F:
                    continue
                got = self.scans((0, k), (j, k), (j, k), (j,))[0]
                self.assertNotIn(None, got[1:3], (j, k))
                self.assertEqual(len(set(got[1:])), 1, (j, k, got))

    def test_with_a_key_elsewhere(self):
        self.assertEqual(self.scans((UP,), (UP, 0x2A))[0], ["\x05", "l"])


if __name__ == "__main__":
    unittest.main()
