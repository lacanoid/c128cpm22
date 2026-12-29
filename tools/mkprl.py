#!/usr/bin/env python3
"""mkprl.py OUT.PRL AT100.BIN AT200.BIN LISTING - a DRI .PRL file, which can be
loaded at any page: GSX's drivers are such files (docs/GRAPHICS.md).

The program is assembled twice, for 0100h and for 0200h: the bytes that differ,
by one each, are the high bytes to relocate (mkspr.py). What it keeps in memory
behind its code, up to the listing's symbol HZEND, is in the file as zeros: DRI's loader
clears nothing.
"""
import re
import sys
import mkspr


def make(at100, at200, end):
    n = end - 0x100
    if len(at100) > n:
        raise ValueError("HZEND is before the end of the code")
    return mkspr.make(at100.ljust(n, b"\0"), at200.ljust(n, b"\0"))


if __name__ == "__main__":
    out, a, b, lst = sys.argv[1:]
    end = int(re.search(r"\bHZEND : *([0-9A-F]+) ", open(lst, encoding="latin1").read()).group(1), 16)
    data = make(open(a, "rb").read(), open(b, "rb").read(), end)
    open(out, "wb").write(data)
    print("%s: %d bytes in memory" % (out, end - 0x100))
