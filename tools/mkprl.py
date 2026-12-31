#!/usr/bin/env python3
"""mkprl.py OUT.PRL AT100.BIN AT200.BIN LISTING - a DRI .PRL file, which can be
loaded at any page: GSX's drivers are such files (docs/GRAPHICS.md).

The program is assembled twice, for 0100h and for 0200h: the bytes that differ,
by one each, are the high bytes to relocate (mkspr.py). What it keeps in memory
behind its code, up to the listing's symbol HZEND, is in the file as zeros: DRI's loader
clears nothing. -b before all: that part is left out, its length goes into the head's word 4 ("extra memory" in DRI's format), and
the loader clears it (file translators: src/test/cpm/ftl.hz).

mkprl.py ... AT100.BIN AT200.BIN LISTING MONO.BIN FAST.BIN FASTMONO.BIN: a second program goes behind the
first in the same file, where a loader of .PRLs does not look: a record "DDC0" and
the number of groups, each a record of relocation bits and eight of code. The first one loads it
(src/gsx/ddc128.hz) to 10K at most. Before its groups goes the 8502's part, as it is.

Both of these are there in a second kind (MONO = 1 when they are assembled), as long as the first: the file has patches,
records with the bytes that differ, behind each. Last come the driver's answers to "open workstation".
"""
import re
import struct
import sys
import mkspr


def make(at100, at200, end):
    n = end - 0x100
    if len(at100) > n:
        raise ValueError("HZEND is before the end of the code")
    return mkspr.make(at100.ljust(n, b"\0"), at200.ljust(n, b"\0"))


ROOM = 10240 - 256         # (the last page is the function keys': fkeys.inc)


NONE = 0xFFFF


def about(colours, high=200):
    """what the driver answers to function 1, "open workstation": 45 numbers and 6 points"""
    return struct.pack("<57H",
                       639, high - 1, 1, 325, 130000 // high,           # size; not exact; a point's size in micrometres
                       8, 5, 1, 5, 8,                   # text sizes, line styles, widths, markers, their sizes
                       1, 6, 6, colours, 4,             # fonts, halftones, hatches, colours, primitives:
                       1, 2, 3, 4, NONE, NONE, NONE, NONE, NONE, NONE,
                       3, 0, 3, 3, NONE, NONE, NONE, NONE, NONE, NONE,
                       int(colours > 2), 1, 1, 0, colours,      # colour, turned text, fills, no reading; colours
                       1, 0, 0, 1, 2,                   # locator, no valuator, no choice, strings; in and out
                       0, 7, 0, 56, 1, 0, 1, 0, 0, 5, 0, 40).ljust(128, b"\0")


def end_of(lst, name="HZEND"):
    with open(lst, encoding="latin1") as f:
        return int(re.search(r"\b" + name + r" : *([0-9A-F]+) ", f.read()).group(1), 16)


def patches(one, other, moved=()):
    """records: how many bytes (125 at most), where, the bytes; then one with 0. moved: bytes that are relocated, which
    cannot differ and are never patched"""
    if len(one) != len(other):
        raise ValueError("the second kind is %d bytes, not %d" % (len(other), len(one)))
    differ = [i for i in range(len(one)) if one[i] != other[i]]
    out, i = b"", 0
    while i < len(differ):
        at = end = differ[i]
        while i < len(differ) and differ[i] < at + 125 and not any(k in moved for k in range(end, differ[i] + 1)):
            end = differ[i]
            i += 1
        if at in moved:
            raise ValueError("a patch at %04X would have to be relocated" % at)
        out += (bytes([end + 1 - at, at & 255, at >> 8]) + other[at:end + 1]).ljust(128, b"\0")
    return out + bytes(128)


def behind(at100, at200, end, first=b"", last=b""):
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
    return out + last


def read(name):
    with open(name, "rb") as f:
        return f.read()


if __name__ == "__main__":
    tall = sys.argv[1] == "-t"                          # DDC400: two colours only, so nothing to patch
    if tall:
        del sys.argv[1]
    short = sys.argv[1] == "-b"
    if short:
        del sys.argv[1]
    out, a, b, lst = sys.argv[1:5]
    if short:
        n = end_of(lst, "HZBSS")
        data = bytearray(mkspr.make(read(a)[:n - 0x100], read(b)[:n - 0x100]))
        data[4:6] = (end_of(lst) - n).to_bytes(2, "little")
    else:
        data = make(read(a), read(b), end_of(lst))
    print("%s: %d bytes in memory" % (out, end_of(lst) - 0x100))
    if len(sys.argv) > 5:
        if tall:
            sys.argv += [sys.argv[5], sys.argv[8]]
        a, b, lst, two, fast, fast2 = sys.argv[5:8] + (sys.argv[9:10] + sys.argv[8:9] * 2 if tall else sys.argv[8:11])
        one, moved = read(a), read(b)
        moved = {i for i in range(len(one)) if one[i] != moved[i]}
        data = data.ljust(-(-len(data) // 128) * 128, b"\0") + behind(
            one, read(b), end_of(lst), read(fast) + patches(read(fast), read(fast2)), patches(one, read(two), moved) + (about(2, 400) * 2 if tall else about(16) + about(2)))
        print("%s: %d bytes of %d in bank 0" % (out, end_of(lst) - 0x100, ROOM))
    with open(out, "wb") as f:
        f.write(data)
