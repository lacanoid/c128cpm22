"""Check that a CP/M file on one of our 1581 images matches a host file.

    python3 tests/check_cpmfile.py IMAGE.d81 NAME.EXT HOSTFILE [...]

NAME.EXT HOSTFILE pairs repeat. The CP/M copy may be longer (the rest
of its last record); the host file's bytes must all be there. Exit 1 on
a missing or different file. Used by make shots for the B: tests.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
import mkd64  # noqa: E402


def main(args) -> int:
    if len(args) < 3 or len(args) % 2 == 0:
        print(__doc__, file=sys.stderr)
        return 2
    img = mkd64.Image("d81")
    img.data = bytearray(open(args[0], "rb").read())
    cpm = mkd64.Cpm1581.load(img)
    bad = 0
    for name, host in zip(args[1::2], args[2::2]):
        want = open(host, "rb").read()
        try:
            got = cpm.read_file(name)
        except Exception as e:  # noqa: BLE001
            print(f"FAIL: {args[0]}: {name}: {e}")
            bad += 1
            continue
        if got[:len(want)] != want:
            print(f"FAIL: {args[0]}: {name} differs from {host}")
            bad += 1
        else:
            print(f"{args[0]}: {name} OK")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
