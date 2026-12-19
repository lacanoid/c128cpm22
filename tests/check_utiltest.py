"""Check the disk the utilities test wrote to in `make shots`
(build/utiltest-run.d81: PIP with verify, ASM, LOAD in user 1, PIP
run from user 1 though it is in user 0 (the CCP's fallback); Makefile).
Usage: python3 tests/check_utiltest.py [IMAGE [USER]]  (USER: where
ASM ran, 1; 0 in the ZSDOS build, whose ZCPR has no USER in $$$.SUB)
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
import mkd64  # noqa: E402

ROOT = os.path.join(os.path.dirname(__file__), "..")


def main(path="build/utiltest-run.d81", user="1") -> int:
    img = mkd64.Image("d81")
    img.data = bytearray(open(path, "rb").read())
    cpm = mkd64.Cpm1581.load(img)
    bad = []
    hlp = open(os.path.join(ROOT, "src/help/help.hlp"), "rb").read()
    if cpm.read_file("X.TXT")[:len(hlp)] != hlp:
        bad.append("X.TXT is not a copy of HELP.HLP (PIP)")
    com = cpm.read_file(f"{user}:SAMPLE.COM")
    if not com.startswith(bytes.fromhex("111b01 0e09 cd0500")):     # LXI D,MSG ...
        bad.append(f"SAMPLE.COM wrong or missing (ASM, LOAD): {com[:8].hex()}")
    if b"HELLO FROM SAMPLE.ASM." not in com:
        bad.append("SAMPLE.COM has no message")
    prn = cpm.read_file(f"{user}:SAMPLE.PRN").decode("latin1")
    if "END" not in prn:
        bad.append("SAMPLE.PRN incomplete")
    asm = open(os.path.join(ROOT, "src/help/sample.asm"), "rb").read()
    if user == "1" and cpm.read_file("1:X1.TXT")[:len(asm)] != asm:
        bad.append("1:X1.TXT is not SAMPLE.ASM (PIP from user 0, run in user 1)")
    for b in bad:
        print("FAIL:", b)
    if not bad:
        print(f"{path}: PIP copy, ASM + LOAD of SAMPLE.ASM in user {user}"
              + (", PIP from user 0 there" if user == "1" else "") + " OK")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
