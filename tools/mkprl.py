#!/usr/bin/env python3
"""mkprl.py OUT.PRL AT100.BIN AT200.BIN LISTING - a DRI .PRL file, which can be
loaded at any page: GSX's drivers are such files (docs/GRAPHICS.md).

The program is assembled twice, for 0100h and for 0200h: the bytes that differ,
by one each, are the high bytes to relocate (mkspr.py). What it keeps in memory
behind its code, up to the listing's symbol HZEND, is in the file as zeros: DRI's loader
clears nothing.

mkprl.py ... AT100.BIN AT200.BIN LISTING, once more: a second program goes behind the
first in the same file, where a loader of .PRLs does not look: a record "DDC0" and
the number of groups, each a record of relocation bits and eight of code. The first one loads it
(src/gsx/ddc128.hz) to 10K at most. More files go before its groups as they are.
"""
import re
import sys
import mkspr


def make(at100, at200, end):
    n = end - 0x100
    if len(at100) > n:
        raise ValueError("HZEND is before the end of the code")
    return mkspr.make(at100.ljust(n, b"\0"), at200.ljust(n, b"\0"))


ROOM = 10240 - 256         # (the last page is the function keys': fkeys.inc)


def end_of(lst):
    with open(lst, encoding="latin1") as f:
        return int(re.search(r"\bHZEND : *([0-9A-F]+) ", f.read()).group(1), 16)


def behind(at100, at200, end, first=b""):
    """the second program, in groups of 1K"""
    prl = make(at100, at200, end)
    n = end - 0x100
    if n > ROOM:
        raise ValueError("the second program takes %d bytes of %d" % (n, ROOM))
    code, bits = prl[256:256 + n], prl[256 + n:]
    groups = -(-n // 1024)
    code, bits = code.ljust(groups * 1024, b"\0"), bits[:-(-n // 8)].ljust(groups * 128, b"\0")
    out = (b"DDC0" + bytes([groups])).ljust(128, b"\0") + first
    for g in range(groups):
        out += bits[g * 128:g * 128 + 128] + code[g * 1024:g * 1024 + 1024]
    return out


def read(name):
    with open(name, "rb") as f:
        return f.read()


if __name__ == "__main__":
    out, a, b, lst = sys.argv[1:5]
    data = make(read(a), read(b), end_of(lst))
    print("%s: %d bytes in memory" % (out, end_of(lst) - 0x100))
    if len(sys.argv) > 5:
        a, b, lst = sys.argv[5:8]
        data = data.ljust(-(-len(data) // 128) * 128, b"\0") + behind(read(a), read(b), end_of(lst),
                                                                   b"".join(read(f) for f in sys.argv[8:]))
        print("%s: %d bytes of %d in bank 0" % (out, end_of(lst) - 0x100, ROOM))
    with open(out, "wb") as f:
        f.write(data)
