"""The copied text (src/test/cpm/clip.z80) must not be where the disk cache's
tables are (src/boot/bios8502.s): it was, from v0.5 to v0.7."""
import os
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def read(name):
    with open(os.path.join(ROOT, name)) as f:
        return f.read()


class ClipRoom(unittest.TestCase):
    def test_text_is_not_in_the_cache_tables(self):
        clip = read("src/test/cpm/clip.z80")
        equ = {n: int(v, 16) for n, v in
               re.findall(r"^(CL\w+)\s+EQU\s+([0-9A-F]+)h", clip, re.M)}
        s8502 = read("src/boot/bios8502.s")
        used = [int(v, 16) for v in re.findall(r"^\w+\s*= \$([12][0-9A-F]{3})\b", s8502, re.M)]
        self.assertGreater(len(used), 20)
        self.assertEqual(equ["CLBEND"], min(v for v in used if v >= 0x1C00))
        for start, last in (("CLT22", "CLL22"), ("CLT30", "CLL30")):
            end = equ[last] * 256 + 255
            self.assertFalse([hex(v) for v in used if equ[start] <= v <= end])


if __name__ == "__main__":
    unittest.main()
