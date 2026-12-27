#!/usr/bin/env python3
"""mkrsx.py OUT.COM PROG.COM AT0.BIN AT100.BIN NAME - a CP/M 3 .COM file
with an RSX in it, as DRI's GENCOM makes them.

The RSX is assembled twice, for 0000h and 0100h (as for mkspr.py: the bytes
that differ are the ones to relocate). The file: a 256-byte header (C9h, the
program's length, C9h for "no start code", the number of RSXs at 0Fh, then 16
bytes for each: its place in the file, its length, its name), the program,
the RSX (as it is for 0100h: DRI's linker makes them so, and the loader adds
its page less 1) and its relocation map. The CCP's loader puts the RSX below the BDOS
and the program at 0100h. CP/M 2.2 can't run such a file: it returns at once.
"""
import sys
import mkspr


def make(prog, at0, at100, name):
    prog += b"\x1a" * (-len(prog) % 128)
    body = at100 + mkspr.make(at0, at100)[256 + len(at0):]
    head = bytearray(256)
    head[0] = head[3] = 0xC9
    head[1:3] = len(prog).to_bytes(2, "little")
    head[15] = 1
    head[16:18] = (256 + len(prog)).to_bytes(2, "little")
    head[18:20] = len(at0).to_bytes(2, "little")
    head[22:30] = name.upper().encode("ascii").ljust(8)[:8]
    return bytes(head) + prog + body


if __name__ == "__main__":
    out, prog, at0, at100, name = sys.argv[1:]
    open(out, "wb").write(make(*(open(f, "rb").read() for f in (prog, at0, at100)), name))
