"""tools/config.py: local.mk as make config writes it."""
import contextlib
import io
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
import config  # noqa: E402


class ConfigTest(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.root = d.name
        self.local = os.path.join(self.root, "local.mk")
        with open(os.path.join(config.ROOT, "config.mk")) as f:
            text = f.read()
        with open(os.path.join(self.root, "config.mk"), "w") as f:
            f.write(text)

    def run_(self, *args):
        with contextlib.redirect_stdout(io.StringIO()) as out, \
                contextlib.redirect_stderr(io.StringIO()):
            rc = config.main(list(args), self.root)
        return rc, out.getvalue()

    def test_defaults_are_choices(self):
        cfg = config.Config(self.root)
        for option in config.OPTIONS:
            if option[1]:
                self.assertIsNotNone(cfg.index(option[1]), option[0])

    def test_only_changes_are_written(self):
        self.assertEqual(self.run_("--set", "LIGHTM=0", "VDCATTR=0")[0], 0)
        self.assertEqual(config.read(self.local), {"LIGHTM": "0"})
        self.assertIn("default: yes", self.run_("--show")[1])
        self.run_("--defaults")
        self.assertFalse(os.path.exists(self.local))

    def test_other_lines_stay(self):
        with open(self.local, "w") as f:
            f.write("ASL = /opt/asl\nFD81CLK = 4\n")
        self.run_("--set", "X128=/Applications/x 1/x128")
        self.run_("--set", "FD81CLK=3")
        self.assertEqual(config.read(self.local), {
            "ASL": "/opt/asl", "FD81CLK": "3",
            "X128": "/Applications/x 1/x128"})
        self.run_("--defaults")
        with open(self.local) as f:
            self.assertEqual(f.read(), "ASL = /opt/asl\n")

    def test_bad_values(self):
        for bad in ("LIGHTM=2", "LIGHTS=2", "MOUSE=2", "SMOOTH=on", "LOWRES=", "NOPE=1", "LIGHTM", "X128=$(shell x)"):
            self.assertEqual(self.run_("--set", bad)[0], 1, bad)
        self.assertFalse(os.path.exists(self.local))

    def test_step_goes_round(self):
        cfg = config.Config(self.root)
        reads = [o for o in config.OPTIONS if o[0] == "1581 reads"][0]
        seen = []
        for _ in reads[1]:
            cfg.step(reads, 1)
            seen.append(cfg.text(reads))
        self.assertEqual(sorted(seen), sorted(c for c, _ in reads[1]))
        self.assertFalse(cfg.changed())


if __name__ == "__main__":
    unittest.main()
