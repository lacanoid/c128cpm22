#!/usr/bin/env python3
"""bdos3patch.py - CP/M 3's banked BDOS (DRI's or ZPM3's) with type-ahead.

    bdos3patch.py bnkbdos3.spr BNKBDOS3.SPR

Before each character it prints, the BDOS looks for a key (^S stops the
output) and keeps it in a byte of its own until the program reads it.
DRI's looks again when a key is waiting there already, and the new key
replaces it: of a command typed while a program prints, only the RETURN is
left. ZPM3 does the same. Here a waiting key is left alone, and the next
ones stay in the BIOS's 16-byte buffer, as with CP/M 2.2. The price is
2.2's too: ^S stops the output only when no other key is waiting.

DRI's finds a file of user area 0 from the other areas only with the SYS
attribute, which would hide our everyday programs from DIR. Here any .COM
file will do (USER0), as with our CP/M 2.2. ZPM3's stays as it is: ZCCP
searches user area 0 itself.

A few bytes change in place; those that are relocated stay where they
were. The file in refs/
stays as it is. Each change must find its place exactly once, or this fails.
"""
import sys

# In each, twice:
# - LDA kbchar; CPI ^S; JZ found  ->  LDA kbchar; ORA A; JNZ found
#   (found: ^S stops the output, any other key goes back where it was)
# - the status check of a program that wants to know of ^C only (DIR):
#   LDA kbchar; CPI ^C; JZ yes; look for a new key ... CPI ^C; JZ; keep it
#   ->  LDA kbchar; ORA A; JNZ to that second CPI ^C
FORMS = {
    'DRI': [('3a20fd fe13 ca5004 cd0c04 cd6efb',
             '3a20fd b700 c25004 cd0c04 cd6efb'),
            ('3a20fd fe03 ca9a04 cd6efb b7c8 cd74fb fe03',
             '3a20fd b700 c25e0a cd6efb b7c8 cd74fb fe03')],
    'ZPM3': [('3a20fd fe13 281b cdba06',
              '3a20fd b7201c 00 cdba06'),
             ('3a20fd fe03 ca4607 2108ff cd512d b7c8 210bff cd512d fe03',
              '3a20fd b700 c2160e 2108ff cd512d b7c8 210bff cd512d fe03')],
}


# After a file was opened in user area 0, HL at its FCB's 2nd letter of the type:
# LXI D,10; DAD D; MOV A,M; ANI 80h; JNZ it counts  ->  ... DAD D; CALL USER0; JNZ it counts
# USER0 is in the unused bytes at the BDOS's end
OPENED = bytes.fromhex('110a0019 7ee680 c2')
USER0 = bytes.fromhex('7e e680 c0'      # MOV A,M; ANI 80h; RNZ       SYS
                      '7e ee4f 57 23'   # MOV A,M; XRI 'O'; MOV D,A; INX H
                      '7e e67f ee4d'    # MOV A,M; ANI 7Fh; XRI 'M'
                      'b2 d601 9f c9')  # ORA D; SUI 1; SBB A; RET    NZ: .COM


def user0(d):
    """into a .SPR: 256 bytes, the code, a bit for each byte of it that is a page number"""
    d = bytearray(d)
    n = d[1] | d[2] << 8
    code = d[256:256 + n]
    at, to = code.index(OPENED) + 4, n - len(USER0) - 1
    if code.count(OPENED) != 1 or any(code[to - 16:]):
        raise SystemExit('bdos3patch: no room for USER0')
    d[256 + at:256 + at + 3] = bytes([0xCD, to & 255, to >> 8])
    d[256 + to:256 + to + len(USER0)] = USER0
    d[256 + n + (at + 2 >> 3)] |= 0x80 >> (at + 2 & 7)
    return bytes(d)


def patch(d):
    for name, form in FORMS.items():
        form = [(bytes.fromhex(o), bytes.fromhex(n)) for o, n in form]
        if all(d.count(o) == 1 for o, n in form):
            for o, n in form:
                d = d.replace(o, n)
            return user0(d) if name == 'DRI' else d
    raise SystemExit('bdos3patch: not a BDOS this knows')


if __name__ == '__main__':
    with open(sys.argv[1], 'rb') as f:
        data = patch(f.read())
    with open(sys.argv[2], 'wb') as f:
        f.write(data)
