"""WBOOT keeps the key the BDOS read ahead (bios.z80 BDKEY, BDKEYI): the
addresses must be right in the BDOSes we built."""
import os
import re
import unittest

TOP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class BdosKey(unittest.TestCase):
    def check(self, bdos, part):
        path = os.path.join(TOP, bdos)
        if not os.path.exists(path):
            self.skipTest(bdos + " is not built")
        with open(os.path.join(TOP, "src/bios/bios.z80")) as f:
            both = f.read().split("BDKEY   EQU")[1:]
        key, ptr = (int(x, 16) for x in re.findall(
            r"BDOSORG\+([0-9A-F]+)h", both[part])[:2])
        with open(path, "rb") as f:
            code = f.read()
        self.assertEqual(code[ptr - 1], 0x21)               # LD HL,BDKEY
        self.assertEqual(code[ptr] + 256 * code[ptr + 1], 0xDA00 + key)
        self.assertEqual(code[key], 0)

    def test_dri(self):
        """the build's own, with or without the short cuts (BDOSFAST)"""
        opts = os.path.join(TOP, "build/options.txt")
        old = os.path.exists(opts) and "BDOSFAST=0" in open(opts).read()
        self.check("build/bdos.bin", 2 if old else 1)

    def test_zsdos(self):
        self.check("build/zsys/bdos.bin", 0)


if __name__ == "__main__":
    unittest.main()
