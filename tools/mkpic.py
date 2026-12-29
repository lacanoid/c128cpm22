#!/usr/bin/env python3
"""mkpic.py [-p RELEASE] OUT.inc [PREVIEW.png] - CKTERM's low-res pixel art (asl
source): a 160 x 100 picture, packed, and sprites for CONMODE 13. Each release
has a picture of its own, tools/pictures/ (docs/SCREENS.md "A picture for each release").

A byte is two pixels, the left one its low half (docs/CONSOLE.md
"Low-res"). The packed picture (LRPICT): n < 80h: the next byte n times;
80h + n: n bytes as they are; 0: the end. No run crosses a row's end."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pictures  # noqa: E402

W, H = 160, 100
BLACK, GREY, BLUE, LBLUE, GREEN, LGREEN, CYAN, LCYAN, RED, LRED, PURPLE, \
    LPURPLE, BROWN, YELLOW, SILVER, WHITE = range(16)
RGB = [(0, 0, 0), (85, 85, 85), (0, 0, 170), (85, 85, 255), (0, 170, 0),
       (85, 255, 85), (0, 170, 170), (85, 255, 255), (170, 0, 0),
       (255, 85, 85), (170, 0, 170), (255, 85, 255), (170, 85, 0),
       (255, 255, 85), (170, 170, 170), (255, 255, 255)]
BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]

# . see-through; one character a pixel, rows all as wide
KEY = {'.': 0, 'g': GREY, 's': SILVER, 'w': WHITE, 'c': CYAN, 'C': LCYAN,
       'r': RED, 'R': LRED, 'y': YELLOW, 'b': BLUE, 'B': LBLUE, 'n': BROWN,
       'v': GREEN, 'V': LGREEN, 'p': PURPLE, 'P': LPURPLE}
def places(p):
    """CKTERM's sprites and stars, and how they move (asl source for lores.inc)"""
    b = p.BEACH
    out = ("; the sprites: column, row, the column to begin again at, the steps it moves in,\n"
           "; flags, the shape now, the place for what is under it, its two shapes\nLROBJS:")
    for name, (x, y, end) in b["sprites"].items():
        how, step, other = b["moves"][name]
        flags = sum({"bob": 1, "alone": 4, "stay": 8}[h] for h in how) + (2 if other else 0)
        first = "LRCAT1" if name == "LRCAT2" else name
        out += (f" DB    {x},{y},{end},{step - 1},{flags}\n        DW    {name},{'LRSV' if 'alone' in how else 'LRSV+130'},"
                f"{first},{other or name}\n       ")
    bob = [b["sprites"][n][1] for n in b["sprites"] if "bob" in b["moves"][n][0]]
    assert len(bob) == 1 and len(b["stars"]) == 8 and len(b["twinkle"]) == 4
    out = out.rstrip() + f"\nLRNOBJ  EQU   {len(b['sprites'])}\nLRLEFT  EQU   {b['left']}\n"
    out += "LRBOB:  DB    " + ",".join(str(bob[0] + n) for n in (0, 0, 1, 1, 2, 2, 3, 3, 3, 3, 2, 2, 1, 1, 0, 0)) + "\n"
    out += "LRSTRS: DB    " + ",".join(f"{32 + y},{32 + x}" for y, x in b["stars"]) + "\n"
    return out + 'LRTWNK: DB    "%s"\n' % "".join(chr(48 + c) for c in b["twinkle"])


def bytes_of(rows):
    return [bytes(r[i] | r[i + 1] << 4 for i in range(0, len(r), 2)) for r in rows]


def pack(row):
    out, lit, i = bytearray(), bytearray(), 0
    while i < len(row):
        n = 1
        while i + n < len(row) and row[i + n] == row[i]:
            n += 1
        if n >= 3:
            if lit:
                out += bytes([0x80 + len(lit)]) + lit
                lit = bytearray()
            out += bytes([n, row[i]])
        else:
            lit += row[i:i + n]
        i += n
    if lit:
        out += bytes([0x80 + len(lit)]) + lit
    return bytes(out)


def unpack(data):
    out, i = bytearray(), 0
    while data[i]:
        n = data[i]
        if n < 0x80:
            out += bytes([data[i + 1]]) * n
            i += 2
        else:
            out += data[i + 1:i + 1 + n - 0x80]
            i += 1 + n - 0x80
    return bytes(out)


def sprite(shapes, name):
    rows = shapes[name].split()
    if len({len(r) for r in rows}) != 1 or len(rows[0]) % 2:
        raise SystemExit(f"{name}: rows not as wide, or odd")
    return [[KEY[c] for c in r] for r in rows]


def db(data):
    return "".join("        DB   " + ",".join(f"0{b:02X}h" for b in data[i:i + 16])
                   + "\n" for i in range(0, len(data), 16))


def main():
    p, args = pictures.choose(sys.argv[1:])
    pic = p.beach()
    raw = bytes_of(pic)
    packed = b"".join(pack(r) for r in raw) + b"\0"
    assert unpack(packed) == b"".join(raw)
    out = "; made by tools/mkpic.py\n" + places(p) + "LRPICT:\n" + db(packed)
    for name in p.SPRITES:
        s = bytes_of(sprite(p.SPRITES, name))
        out += f"{name}:\n" + db(bytes([len(s[0]), len(s)]) + b"".join(s))
    with open(args[0], "w", encoding="ascii") as f:
        f.write(out)
    if len(args) > 1:                           # with the sprites somewhere on their way
        import scr
        for k, name in enumerate(p.BEACH["sprites"]):
            x, y, end = p.BEACH["sprites"][name]
            x = (x + 30 + k * 24) % end if end else x
            for j, r in enumerate(sprite(p.SPRITES, name)):
                for i, c in enumerate(r):
                    if c:
                        pic[y + j][x + i] = c
        scr.write_png(args[1], pic, 5, 6)
    print(f"{args[0]}: picture {len(packed)} bytes")


if __name__ == "__main__":
    main()
