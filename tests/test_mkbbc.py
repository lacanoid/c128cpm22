"""tools/mkbbc.py: the programs BBC BASIC's author wrote as tests, turned
into text (as LIST does) and back, are the same bytes; and our samples."""
import glob
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import mkbbc  # noqa: E402

NAMES = {}
for w, t in mkbbc.KW:
    NAMES.setdefault(t, w.rstrip("_"))
for t in range(0x8F, 0x94):
    NAMES[t + 0x40] = NAMES[t]


def lines(d):
    i = 0
    while d[i]:
        yield d[i + 1] | d[i + 2] << 8, d[i + 3:i + d[i] - 1]
        i += d[i]


def text(b):
    s, i, q = "", 0, False
    while i < len(b):
        c = b[i]
        if c == 34:
            q = not q
        if c == 0x8D and not q:
            x = b[i + 1] ^ 0x54
            s += str((x & 0x30) << 2 | b[i + 2] & 63 | ((x & 0x0C) << 4 | b[i + 3] & 63) << 8)
            i += 4
            continue
        s += chr(c) if q or c not in NAMES else NAMES[c]
        i += 1
    return s


class Mkbbc(unittest.TestCase):
    def test_authors_programs(self):
        files = glob.glob(os.path.join(ROOT, "refs/bbcbasic/*/tests/*.BBC"))
        if not files:
            self.skipTest("refs/bbcbasic is not here (tools/fetch-refs.sh)")
        n = 0
        for f in files:
            with open(f, "rb") as h:
                d = h.read()
            for no, b in lines(d):
                if any(c > 126 for c in b if c not in NAMES and c != 0x8D):
                    continue
                if b"tokens:" in b:     # odd bytes, put there on purpose
                    continue
                self.assertEqual(mkbbc.tokenise(text(b)), b, f"{f} {no}: {text(b)}")
                n += 1
        self.assertGreater(n, 800)

    def test_samples(self):
        files = glob.glob(os.path.join(ROOT, "src/basic/*.bas"))
        self.assertTrue(files)
        for f in files:
            with open(f, encoding="ascii") as h:
                src = [s.strip() for s in h.read().splitlines() if s.strip()]
            got = [text(b) for _, b in lines(mkbbc.program("\n".join(src)))]
            self.assertEqual(got, src, f)


if __name__ == "__main__":
    unittest.main()
