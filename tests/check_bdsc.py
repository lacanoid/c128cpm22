"""Check the disk the C compiler's test wrote to in `make shots`
(build/bdsctest-run.d81; Makefile): the programs are there, and OOPS.C's
errors in PROGERRS.$$$. Usage: python3 tests/check_bdsc.py IMAGE"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
import mkd64  # noqa: E402


def main(path) -> int:
    img = mkd64.Image("d81")
    img.data = bytearray(open(path, "rb").read())
    cpm = mkd64.Cpm1581.load(img)
    bad = []
    for name, text in (("HELLO.COM", b"Hello %d from C"), ("SIEVE.COM", b"%d primes")):
        try:
            if text not in cpm.read_file(name):
                bad.append(f"{name}: its text is not in it")
        except Exception as e:
            bad.append(f"{name}: {e}")
    try:
        err = cpm.read_file("PROGERRS.$$$").split(b"\x1a")[0].decode("latin1").splitlines()
        if [e.split(":")[1].strip() for e in err] != ["10", "11", "11"]:
            bad.append(f"PROGERRS.$$$: {err}")
    except Exception as e:
        bad.append(f"PROGERRS.$$$: {e}")
    for b in bad:
        print("FAIL:", b)
    if not bad:
        print(f"{path}: CC, CLINK, the programs, PROGERRS.$$$ OK")
    return bool(bad)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
