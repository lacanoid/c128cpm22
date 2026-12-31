#!/usr/bin/env python3
"""bdospatch.py - the DRI CP/M 2.2 BDOS with two short cuts, for asl (docs/SPEED.md "The BDOS's own time").

    bdospatch.py refs/cpm22/bdos.asm build/bdos.asm

The source in refs/ stays as DRI's. This writes the copy that is assembled; `make` with BDOSFAST=0 leaves
the BDOS as it was (only `.cpu 8080` becomes `cpu 8080`). DRI wrote it for the 8080; this machine has a Z80:

- function 2 (a character to the console) goes straight to its routine: nothing it does needs what the
  entry prepares for the disk functions. The stack is the BDOS's own, as before, and it returns the same.
- the directory's checksum adds eight bytes in each round of its loop, not one.
- `move` (FCBs, directory records) is LDIR.
- jumps to somewhere near are two bytes long, not three: that is where the room for the rest comes from.
  Not the one at +6, the BDOS's entry: it is JP in every CP/M, and the error vectors at +9 stay where they are.

What is inside moves by some bytes: bios.z80 (BDKEY, BDKEYI) knows two addresses, tests/test_bdoskey.py checks them.

No other function changes, nor what any of them gives back; tests/test_bdosfast.py compares the two. Each
change must find its place exactly once, or this fails.
"""
import re
import sys


def z80(*lines):
    return "\tcpu\tz80\n" + "".join("\t" + l.replace(" ", "\t", 1) + "\t;ours\n" for l in lines) + "\tcpu\t8080\n"


def patch(src, fast=True):
    s = re.sub(r"(?m)^[ \t]*\.cpu[ \t]", "\tcpu\t", src)
    if not fast:
        return s

    def rep(old, new):
        nonlocal s
        if s.count(old) != 1:
            sys.exit("bdospatch.py: %d places for %r" % (s.count(old), old[:50]))
        s = s.replace(old, new)

    # short jumps: the ones that are not in a loop which runs often
    lines = s.split("\n")
    at = {}
    for i, l in enumerate(lines):
        m = re.match(r"(\w+):", l)
        if m:
            at[m[1]] = i
    for i, l in enumerate(lines):
        m = re.match(r"\s+jmp\s+(\w+)\s*(;.*)?$", l)
        # 36 lines are less than 127 bytes; the assembler refuses one that is too far
        if m and m[1] in at and abs(at[m[1]] - i) < 36 and m[1] not in ("move0", "searchloop", "bdose"):
            lines[i] = z80("jr " + m[1]).rstrip("\n")
    s = "\n".join(lines)

    # the checksum
    rep("computecs0:\n\tadd\tm\t\t;cs=cs+buff(recsiz-C)\n\tinx\th\n\tdcr\tc\n\tjnz\tcomputecs0\n",
        "computecs0:\n" + "\tadd\tm\n\tinx\th\n" * 8 + "\tdcr\tc\n\tjnz\tcomputecs0\n")
    rep("\tmvi\tc,recsiz\t;size of directory buffer\n", "\tmvi\tc,recsiz/8\t;ours: 8 bytes a round\n")

    # move
    rep("\tinr\tc\t\t;in case it is zero\nmove0:\n\tdcr\tc\t\t;more to move\n\trz\n\tldax\td\t\t;one byte moved\n"
        "\tmov\tm,a\n\tinx\td\t\t;to next byte\n\tinx\th\n\tjmp\tmove0\n",
        "\tmov\ta,c\t\t;ours\n\tora\ta\n\trz\n\tmvi\tb,0\n\txchg\n" + z80("ldir") + "\txchg\n\tret\n")

    # function 2
    rep("bdose:\t\t\t\t;arrive here from user programs\n\txchg\t\t\t;info=DE, DE=info\n\tshld\tinfo\n\txchg\n",
        "func2q:\t\t\t\t;ours: function 2 at once\n\tmov\tc,e\n"
        + z80("ld (entsp),sp", "ld sp,lstack") + "\tcall\ttabout\n" + z80("ld sp,(entsp)")
        + "\tlxi\th,0\n\tmov\ta,l\n\tmov\tb,h\n\tret\n"
        "bdose:\t\t\t\t;arrive here from user programs\n\tmov\ta,c\t\t;ours\n\tcpi\t2\n" + z80("jr z,func2q")
        + z80("ld (info),de"))
    return s


if __name__ == "__main__":
    with open(sys.argv[1]) as f:
        text = f.read()
    with open(sys.argv[2], "w") as f:
        f.write(patch(text, sys.argv[3:] != ["0"]))
