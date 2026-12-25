#!/usr/bin/env python3
"""mkspr.py OUT.SPR AT0.BIN AT100.BIN [--resident N] - a DRI .SPR file.

GENCPM wants the BIOS relocatable: the code for address 0, then a bit map
of the bytes to add the load page to. asl makes no such file, so the BIOS
is assembled twice, for 0000h and for 0100h: the bytes that differ, by one
each, are the high bytes to relocate. The system control block, FE00h in
the source, is relocated too: the source has it at FE00h + the origin.
--resident N: a banked BIOS's first N bytes stay in common memory (its
CSEG; the rest, from the next page, is the DSEG, for bank 0).

The file: a 256-byte header (1-2 the length, 0A-0B the resident length),
the code, the bit map (bit 7 = the first byte), to whole records of 1Ah.
"""
import argparse
import re


def make(at0, at100, resident=0):
    if len(at0) != len(at100):
        raise ValueError("the two binaries have different lengths")
    if len(at0) > 0xFFFF or resident > len(at0):
        raise ValueError("bad length")
    bits = bytearray((len(at0) + 7) // 8)
    for i, (a, b) in enumerate(zip(at0, at100)):
        if a == b:
            continue
        if (a + 1) & 0xFF != b:
            raise ValueError("offset %04X: %02X and %02X, not a page apart" % (i, a, b))
        bits[i >> 3] |= 0x80 >> (i & 7)
    head = bytearray(256)
    head[1:3] = len(at0).to_bytes(2, "little")
    head[10:12] = resident.to_bytes(2, "little")
    out = bytes(head) + at0 + bytes(bits)
    return out + b"\x1a" * (-len(out) % 128)


def split(spr):
    """An .SPR file as (at0, at100, resident)."""
    n = spr[1] | spr[2] << 8
    at0, bits = spr[256:256 + n], spr[256 + n:]
    at100 = bytes((c + (bits[i >> 3] >> (7 - (i & 7)) & 1)) & 0xFF for i, c in enumerate(at0))
    return at0, at100, spr[10] | spr[11] << 8


def main():
    p = argparse.ArgumentParser()
    p.add_argument("out")
    p.add_argument("at0")
    p.add_argument("at100")
    p.add_argument("--resident", type=lambda s: int(s, 0), default=0)
    p.add_argument("--listing", help="asl's listing: N is its symbol RESLEN")
    a = p.parse_args()
    if a.listing:
        with open(a.listing, encoding="latin-1") as f:
            a.resident = int(re.search(r"RESLEN : *([0-9A-F]+) ", f.read()).group(1), 16)
    spr = make(open(a.at0, "rb").read(), open(a.at100, "rb").read(), a.resident)
    open(a.out, "wb").write(spr)


if __name__ == "__main__":
    main()
