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


def patch(d):
    for form in FORMS.values():
        form = [(bytes.fromhex(o), bytes.fromhex(n)) for o, n in form]
        if all(d.count(o) == 1 for o, n in form):
            for o, n in form:
                d = d.replace(o, n)
            return d
    raise SystemExit('bdos3patch: not a BDOS this knows')


if __name__ == '__main__':
    with open(sys.argv[1], 'rb') as f:
        data = patch(f.read())
    with open(sys.argv[2], 'wb') as f:
        f.write(data)
