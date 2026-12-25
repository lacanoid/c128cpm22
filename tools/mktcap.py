#!/usr/bin/env python3
"""Write TCAP.Z3T, the Z-System's terminal description, for our console.

usage: mktcap.py OUT

128 bytes, as ZCPR 3.3's extended Z3TCAP entries (LOADSEG puts it into the
Z3 environment). The console is an ADM-31 (docs/CONSOLE.md); no line
drawing here: programs then use + - and |.
"""
import sys


def tcap():
    z = b"\0"
    head = b"C128 ADM-31  "                     # 13 characters
    delays = bytes([0, 0, 0])                   # CL, CM, CE
    keys = b"\x05\x18\x04\x13"                  # up, down, right, left
    strings = [b"\x1a",                         # clear screen
               b"\x1b=%+ %+ ",                  # cursor to row, column
               b"\x1bT",                        # clear to end of line
               b"\x1bG4", b"\x1bG0",            # standout on, off
               b"", b""]                        # terminal init, de-init
    more = [b"\x1bR", b"\x1bE", b"\x1bY",       # delete, insert line; clear
            b"",                                # to end of screen; set attribute
            b"", b"", b""]                      # attributes, read cursor, line
    body = keys + delays + b"".join(s + z for s in strings)
    ext = b"".join(s + z for s in more)
    graph = 16 + len(body) + len(ext)
    # graphics: delay, on, off, cursor off, on, then the frame characters
    gr = b"\0" + z * 4
    gr += b"++++-|*##++++" + z
    t = head + bytes([graph, 0x80, 0x00]) + body + ext + gr
    assert len(t) <= 128
    return t.ljust(128, z)


if __name__ == "__main__":
    open(sys.argv[1], "wb").write(tcap())
