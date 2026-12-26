#!/usr/bin/env python3
"""cpmtris (Russell Marks, GPL v2+, refs/cpmtris) for this system.

mktris.py [--plain] OUT.z80: the author's three source files as one for
asl, with our changes (below); --plain without them, which assembles to
the author's own CPMTRIS.COM byte for byte (tests/test_mktris.py).
"""
import re
import sys

SRC = ["cpmtris.z", "rand.z", "conio.z"]

# (what the source has, what we put there); each must be there once
CHANGES = [
    (";Cpmtris v1.0", ";CHANGED for the Commodore 128's CP/M (tools/mktris.py, "
     "2026-12-26):\n;our terminal, the cursor keys, blocks in reverse, "
     "fits 40 columns\n;\n;Cpmtris v1.0"),
    # the terminal (type 0: the patch area's routines): ADM-3A
    ("mhz10: defb 80 ", "mhz10: defb 20"),
    ("termtype: defb 1", "termtype: defb 0"),
    ("""hackcls:
ld de,mcls
ld c,9
jp 5
mcls: defb 27,'[H',27,'[J$'
""", """hackcls:
ld a,26
jp 0183h
defb 0,0,0,0,0,0,0,0,0,0
"""),
    ("""ld a,27
call 0183h
ld a,'['
call 0183h
ld e,c
inc e
ld d,0
call 0180h
ld a,';'
call 0183h
ld e,b
inc e
;d still 0
call 0180h
ld a,'H'
jp 0183h

;140h""", """ld a,27
call 0183h
ld a,'='
call 0183h
ld a,c
add a,32
call 0183h
ld a,b
add a,32
jp 0183h
defb 0,0,0,0,0,0,0,0,0,0

;140h"""),
    # the text beside the screen: from column 22, at most 18 characters
    ("xstatpos: defb 30", "xstatpos: defb 22"),
    ("'K - left, L - right'", "'Left, right: move'"),
    ("'S - rotate, D - drop'", "'Up turn, down drop'"),
    ("stashcur:\nld b,22", "stashcur:\nld b,21"),
    # the cursor keys (^S ^D ^E ^X) besides k l s d; RUN/STOP as ESC. Only
    # BDOS function 6: the others take ^S for "wait"
    ("""inkey:
call kbhit
ld a,0
ret nc
jp getch
""", """inkey:
ld e,0ffh
ld c,6
call 5
ld hl,inktab
ld b,5
inklp:
cp (hl)
inc hl
jr z,inkfnd
inc hl
djnz inklp
ret
inkfnd:
ld a,(hl)
ret
inktab: defb 13h,'k',4,'l',5,'s',18h,'d',3,27
"""),
    ("push hl\nld e,a\nld c,2\ncall 5", "push hl\nld e,a\nld c,6\ncall 5"),
    ("""dispdec:
call itoa
ld c,9
jp 5
""", """dispdec:
call itoa
ddlp:
ld a,(de)
cp '$'
ret z
call putchar
inc de
jr ddlp
"""),
    # blocks in reverse; ESC G only when it changes
    ("dblkon:\n", "dblkon:\npush af\nld a,'4'\ncall setrev\npop af\n"),
    ("dblkoff:\ndblkskip:\n", "dblkoff:\ndblkskip:\ncall norm\n"),
    (";multiply hl by 10\n", """;norm - normal characters from here; setrev - as a = '4' (reverse), '0'
norm:
push af
ld a,'0'
call setrev
pop af
ret
setrev:
push hl
ld hl,revnow
cp (hl)
ld (hl),a
pop hl
ret z
push af
ld a,27
call putchar
ld a,'G'
call putchar
pop af
jp putchar
revnow: defb '0'

;multiply hl by 10
"""),
    ("mvaddstr:\n", "mvaddstr:\ncall norm\n"),
    ("endhit:\n", "endhit:\ncall norm\n"),
]


def main():
    args = [a for a in sys.argv[1:] if a != "--plain"]
    t = "\n".join(open("refs/cpmtris/" + f, encoding="latin1").read()
                  for f in SRC)
    if "--plain" not in sys.argv:
        for old, new in CHANGES:
            if t.count(old) != 1:
                sys.exit(f"mktris.py: {t.count(old)} times: {old!r}")
            t = t.replace(old, new)
    # asl: only labels start in column 1
    t = re.sub(r"(?m)^(?![\w]+:|\w+\s+equ\b|;|\s|$)", "\t", t)
    open(args[0], "w", encoding="latin1").write("\tcpu z80\n" + t + "\n\tend\n")


main()
