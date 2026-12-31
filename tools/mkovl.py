#!/usr/bin/env python3
"""mkovl.py ALL.BIN LISTING START.BIN OUT.COM OUT.OVL - TWDESK and its overlays, assembled
together, as two files: ALL.BIN is all from 0100h on; the listing's symbols PRGEND, OVFILE and
OVFEND say where the program ends and where the other file is (src/test/cpm/twdesk.z80).
The program goes behind the overlays; TWDESK.COM is START.BIN (twstart.z80), told where
the program is, and the sums of its pieces."""
import re
import struct
import sys

PIECE, MOST = 0x600, 15


def summed(b):
    """as twstart.z80 does: turned left, the byte added"""
    s = 0
    for c in b:
        s = ((s << 1 | s >> 15) & 0xFFFF) + c & 0xFFFF
    return s


if __name__ == "__main__":
    all_, lst, start, com, ovl = sys.argv[1:]
    with open(lst, encoding="latin1") as f:
        text = f.read()
    end, ov, ove = (int(re.search(r"\b%s : +([0-9A-F]+) " % n, text).group(1), 16) for n in ("PRGEND", "OVFILE", "OVFEND"))
    with open(all_, "rb") as f:
        d = f.read()
    assert len(d) == ove - 0x100, (len(d), ove)
    parts = d[ov - 0x100:]
    parts += bytes(-len(parts) % 128)
    prog = d[:end - 0x100]
    prog += bytes(-len(prog) % PIECE)
    n = len(prog) // PIECE
    assert n <= MOST, "TWDESK is too long for twstart.z80: %d pieces" % n
    with open(start, "rb") as f:
        s = bytearray(f.read())
    at = s.index(b"TWST") + 4
    struct.pack_into("<HB", s, at, len(parts) // 128, n)
    for i in range(n):
        struct.pack_into("<H", s, at + 3 + 8 * i + 4, summed(prog[i * PIECE:(i + 1) * PIECE]))
    with open(com, "wb") as f:
        f.write(s)
    with open(ovl, "wb") as f:
        f.write(parts + prog)
    print("%s: %d bytes, %s: %d + the program %d (%d pieces)" % (com, len(s), ovl, len(parts), end - 0x100, n))
