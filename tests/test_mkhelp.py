"""tools/mkhelp3.py: the help of the disks, with and without the options."""

import os
import sys
import unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "tools"))
import mkhelp3  # noqa: E402


def read(name):
    with open(os.path.join(ROOT, "src/help", name)) as f:
        return f.read()


class Help(unittest.TestCase):
    def test_options(self):
        text = read("help.hlp")
        for on in ([], ["SX"], ["BBC"], ["SX", "BBC"]):
            out = mkhelp3.pick(text, on)
            names = [n for n, _ in mkhelp3.topics(out)]
            self.assertNotIn("{", "".join(l[:1] for l in out.splitlines(True)))
            self.assertEqual("SX" in names, "SX" in on)
            self.assertEqual("BASIC" in names, "BBC" in on)
            self.assertEqual("SamaruX" in out, "SX" in on)
            self.assertIn("PIP", names)
            self.assertLessEqual(max(map(len, mkhelp3.topics(out)[0][1].splitlines())), 80)

    def test_cpm3(self):
        for on in (["SX"], ["SX", "BBC"]):
            out = mkhelp3.merge(*(mkhelp3.pick(read(n), on) for n in ("help.hlp", "help3.hlp")))
            names = [n for n, _ in mkhelp3.topics(out)]
            self.assertEqual("BASIC" in names, "BBC" in on)
            self.assertIn("NET", names)
            self.assertNotIn("SX", names)


if __name__ == "__main__":
    unittest.main()
