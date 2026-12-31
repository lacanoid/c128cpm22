#!/usr/bin/env python3
"""Find That Mine! (Miguel Garcia, GPL v3+, refs/ftm) for our disks.

    mkftm.py FTM.COM OUT

FTM wants the name of a terminal (FTM VT52) and prints only a list of them
without one: all that a double click in TWDESK would show. CHANGED here
(2026-12-31): without a name it takes KAYPRO, whose codes our console knows.
The author's program itself stays as it is: it starts at a few bytes put
behind its end, which fill in the command line, put its first three bytes
back and jump to them. FTM VT52 and so on work as before (with TERM).
"""

import sys

TAIL = b"\x07 KAYPRO\x00"               # as the CCP leaves it at 0080h


def change(com):
    if com[:3] != b"\x2a\x06\x00":
        sys.exit("mkftm: not the FTM.COM we know")
    stub = 0x100 + len(com)
    code = bytes([
        0x21, com[0], com[1],           # LD HL,the first two bytes
        0x22, 0x00, 0x01,               # LD (0100h),HL
        0x3E, com[2],                   # LD A,the third
        0x32, 0x02, 0x01,               # LD (0102h),A
        0x3A, 0x80, 0x00,               # LD A,(0080h): letters in the command line
        0xB7,                           # OR A
        0xC2, 0x00, 0x01])              # JP NZ,0100h
    tail = stub + len(code) + 14
    code += bytes([
        0x21, tail & 255, tail >> 8,    # LD HL,TAIL
        0x11, 0x80, 0x00,               # LD DE,0080h
        0x01, len(TAIL), 0x00,          # LD BC,its length
        0xED, 0xB0,                     # LDIR
        0xC3, 0x00, 0x01])              # JP 0100h
    out = bytes([0xC3, stub & 255, stub >> 8]) + com[3:] + code + TAIL
    return out + b"\x1a" * (-len(out) % 128)


if __name__ == "__main__":
    with open(sys.argv[1], "rb") as f:
        out = change(f.read())
    with open(sys.argv[2], "wb") as f:
        f.write(out)
