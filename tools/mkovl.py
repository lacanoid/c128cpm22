#!/usr/bin/env python3
"""mkovl.py ALL.BIN LISTING OUT.COM OUT.OVL - TWDESK.COM and its overlays, assembled
together, as two files: ALL.BIN is all from 0100h on; the listing's symbols PRGEND, OVFILE and
OVFEND say where the program ends and where the other file is (src/test/cpm/twdesk.z80)."""
import re
import sys

if __name__ == "__main__":
    all_, lst, com, ovl = sys.argv[1:]
    with open(lst, encoding="latin1") as f:
        text = f.read()
    end, ov, ove = (int(re.search(r"\b%s : +([0-9A-F]+) " % n, text).group(1), 16) for n in ("PRGEND", "OVFILE", "OVFEND"))
    with open(all_, "rb") as f:
        d = f.read()
    assert len(d) == ove - 0x100, (len(d), ove)
    part = d[ov - 0x100:]
    with open(com, "wb") as f:
        f.write(d[:end - 0x100])
    with open(ovl, "wb") as f:
        f.write(part + bytes(-len(part) % 128))
    print("%s: %d bytes, %s: %d" % (com, end - 0x100, ovl, len(part)))
