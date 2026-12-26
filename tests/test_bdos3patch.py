"""tools/bdos3patch.py: the bytes it changes, on made-up BDOSes with
the two places in them (DRI's files are not in the repository)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "..", "tools"))
import bdos3patch  # noqa: E402


class Bdos3Patch(unittest.TestCase):
    def test_both(self):
        for form in bdos3patch.FORMS.values():
            old = b"head" + b"mid".join(bytes.fromhex(o) for o, _ in form)
            new = b"head" + b"mid".join(bytes.fromhex(n) for _, n in form)
            self.assertEqual(len(old), len(new))
            self.assertEqual(bdos3patch.patch(old), new)

    def test_unknown(self):
        one = bytes.fromhex(bdos3patch.FORMS["DRI"][0][0])
        for data in (b"", one, one * 2):
            with self.assertRaises(SystemExit):
                bdos3patch.patch(data)


if __name__ == "__main__":
    unittest.main()
