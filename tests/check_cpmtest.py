"""Check the disk the CCP wrote to in `make shots` (build/cpmtest-run.d81).

The test disk's $$$.SUB runs CKWRITE, SAVE, REN and ERA (Makefile,
cpmtest.d81); this reads the image back with tools/mkd64.py and checks
what those left on it: CKWRITE.DAT's 200 records, CKLEND.DAT's 192, CKLORES's file, Y.COM gone, $$$.SUB
deleted by the CCP. Usage: python3 tests/check_cpmtest.py [IMAGE [LOWRES]]
(LOWRES 0: a build without low-res, so no file from CKLORES)
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
import mkd64  # noqa: E402


def main(path="build/cpmtest-run.d81", lowres="1") -> int:
    img = mkd64.Image("d81")
    img.data = bytearray(open(path, "rb").read())
    cpm = mkd64.Cpm1581.load(img)
    live = {bytes(c & 0x7F for c in cpm.dir[32 * i + 1:32 * i + 12])
            for i in range(256) if cpm.dir[32 * i] == 0}   # (no attributes)
    bad = []
    data = cpm.read_file("CKWRITE.DAT")
    want = b"".join(bytes((r + i) & 0xFF for i in range(128)) for r in range(200))
    if data != want:
        bad.append(f"CKWRITE.DAT: {len(data)} bytes, not the 200 records written")
    if cpm.read_file("CKLEND.DAT") != b"".join(bytes((r + 3 * i) & 0xFF for i in range(128)) for r in range(192)):
        bad.append("CKLEND.DAT is not the 192 records written while the cache was lent")
    for name, there in ((b"$$$     SUB", False), (b"Y       COM", False),
                        (b"X       COM", False), (b"CKHELLO COM", True),
                        (b"LORES   OK ", lowres != "0")):
        if (name in live) != there:
            bad.append(f"{name.decode()}: {'missing' if there else 'still there'}")
    for b in bad:
        print("FAIL:", b)
    low = "low-res, " if lowres != "0" else ""
    if not bad:
        print(f"{path}: CKWRITE.DAT 200 records OK, CKLEND.DAT too, {low}SAVE/REN/ERA and $$$.SUB OK")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
