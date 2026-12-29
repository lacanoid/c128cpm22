"""MODE MOUSE ON finds the type-ahead buffer by the first bytes of the BIOS's
CONST (setmode.hz set_copying): they must be what it looks for."""
import os
import re
import unittest

TOP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class Paste(unittest.TestCase):
    def check(self, bios, listing, org=None):
        paths = [os.path.join(TOP, x) for x in (bios, listing)]
        if not all(os.path.exists(p) for p in paths):
            self.skipTest(bios + " is not built")
        with open(paths[1]) as f:
            sym = {m[0]: int(m[1], 16) for m in re.findall(
                r"(?:^|\|)\s*\*?([A-Z][A-Z0-9]*) :\s+([0-9A-F]+) [C-]", f.read(), re.M)}
        with open(paths[0], "rb") as f:
            f.seek(sym["CONST"] - org)
            code = f.read(14)
        # LD A,(SHTREQ); CP n; CALL Z,SHOT; LD A,(KHEAD); LD HL,KTAIL
        self.assertEqual(code[:4], bytes((0x3A, 0x9F, 0xFF, 0xFE)))
        self.assertEqual(code[5], 0xCC)
        self.assertEqual(code[8:14], bytes((0x3A,)) + sym["KHEAD"].to_bytes(2, "little") +
                         b"\x21" + sym["KTAIL"].to_bytes(2, "little"))
        self.assertEqual(sym["KTAIL"], sym["KHEAD"] + 1)
        self.assertEqual(sym["KBUF"], sym["KTAIL"] - 17)

    def test_22(self):
        self.check("build/bios-res.bin", "build/bios.lst", 0xE800)

    def test_zsdos(self):
        self.check("build/zsys/bios-res.bin", "build/zsys/bios.lst", 0xE800)


if __name__ == "__main__":
    unittest.main()
