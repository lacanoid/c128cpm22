#!/usr/bin/env python3
"""mkpic.py [-p RELEASE] OUT.inc [PREVIEW.png] - CKTERM's low-res pixel art (asl
source): a 160 x 100 picture, packed, and sprites for CONMODE 13. Each release
has a picture of its own, tools/pictures/ (docs/SCREENS.md "A picture for each release").

A byte is two pixels, the left one its low half (docs/CONSOLE.md "Low-res"). LRPICT is
the picture, then what turns in it (turning()), packed together: n < 80h: n bytes as
they are; 80h + n, d: n + 3 bytes again from d + 1 back; C0h + n, d (2 bytes): n + 4
from d back; 0: the end. Dither patterns repeat, so this takes half of what runs did."""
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
        flags = sum({"bob": 1, "alone": 4, "stay": 8, "orbit": 16}[h] for h in how) + (2 if other else 0)
        first = "LRCAT1" if name == "LRCAT2" else name
        out += (f" DB    {x},{y},{end},{step - 1},{flags}\n        DW    {name},{'LRSV' if 'alone' in how else 'LRSV+130'},"
                f"{first},{other or name}\n       ")
    bob = [b["sprites"][n][1] for n in b["sprites"] if "bob" in b["moves"][n][0]]
    assert len(bob) <= 1 and len(b["stars"]) == 8 and len(b["twinkle"]) == 4
    out = out.rstrip() + f"\nLRNOBJ  EQU   {len(b['sprites'])}\nLRLEFT  EQU   {b['left']}\n"
    out += "LRBOB:  DB    " + ",".join(str((bob or [0])[0] + n) for n in (0, 0, 1, 1, 2, 2, 3, 3, 3, 3, 2, 2, 1, 1, 0, 0)) + "\n"
    out += "LRSTRS: DB    " + ",".join(f"{32 + y},{32 + x}" for y, x in b["stars"]) + "\n"
    way = b.get("way", [])                      # places on a round way, for "orbit"
    assert len(way) < 256 and all(x > b["left"] and x % 2 == 0 for x, _ in way)
    assert all(abs(x - way[i - 1][0]) <= 2 and abs(y - way[i - 1][1]) <= 1 for i, (x, y) in enumerate(way))
    out += f"LRNWAY  EQU   {len(way)}\nLRWAY:\n" + db(bytes(n for xy in way for n in xy))
    return out + 'LRTWNK: DB    "%s"\n' % "".join(chr(48 + c) for c in b["twinkle"])


def turning(p):
    """what turns in the picture (turns() and bands() of a release's file): the bands' places,
    (asl source), and all phases one after the other, each band with its size (bytes)"""
    bands = p.bands() if hasattr(p, "turns") else []
    phases = list(p.turns()) if bands else []
    raw = b""
    for blocks in phases:
        for (_, _, w, h), rows in zip(bands, blocks):
            assert (len(rows[0]), len(rows)) == (w, h) and w % 2 == 0
            raw += bytes([w // 2, h]) + b"".join(bytes_of(rows))
    out = f"LRNPHA  EQU   {len(phases)}\nLRNBND  EQU   {len(bands)}\nLRTSIZ  EQU   {len(raw)}\n"
    out += f"LRTPH   EQU   {len(raw) // max(1, len(phases))}\n"
    return out + "LRBNDS:\n" + db(bytes(n for x, y, _, _ in bands for n in (x, y))), raw


def bytes_of(rows):
    return [bytes(r[i] | r[i + 1] << 4 for i in range(0, len(r), 2)) for r in rows]


def pack(data):
    """as small as these pieces can make it: the cheapest way from each byte to the end, last first"""
    n = len(data)
    seen, found = {}, []
    for i in range(n):                          # the longest copy from near (a byte for how far) and from anywhere
        near = far = (0, 0)
        places = seen.setdefault(data[i:i + 3], []) if i + 3 <= n else []
        for j in reversed(places):
            m = 3
            while m < 67 and i + m < n and data[j + m] == data[i + m]:
                m += 1
            if i - j <= 256 and m > near[0]:
                near = m, i - j
            if m > far[0]:
                far = m, i - j
            if far[0] == 67:
                break
        places.append(i)
        found.append((near, far))
    cost, how = [0] * (n + 1), [None] * n
    for i in range(n - 1, -1, -1):
        (near, d), (far, e) = found[i]
        ways = [(1 + m + cost[i + m], m, 0) for m in range(1, min(127, n - i) + 1)]
        ways += [(2 + cost[i + m], m, d) for m in range(3, min(near, 66) + 1)]
        ways += [(3 + cost[i + m], m, e) for m in range(4, far + 1) if e > 256]
        best = min(ways)
        cost[i], how[i] = best[0], best[1:]
    out, i = bytearray(), 0
    while i < n:
        m, d = how[i]
        if not d:
            out += bytes([m]) + data[i:i + m]
        elif d <= 256:
            out += bytes([0x80 + m - 3, d - 1])
        else:
            out += bytes([0xC0 + m - 4, d & 255, d >> 8])
        i += m
    return bytes(out) + b"\0"


def unpack(data):
    out, i = bytearray(), 0
    while data[i]:
        n = data[i]
        if n < 0x80:
            out += data[i + 1:i + 1 + n]
            i += 1 + n
            continue
        if n < 0xC0:
            n, d, i = n - 0x80 + 3, data[i + 1] + 1, i + 2
        else:
            n, d, i = n - 0xC0 + 4, data[i + 1] | data[i + 2] << 8, i + 3
        for _ in range(n):
            out.append(out[-d])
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
    wheel, turns = turning(p)
    raw = b"".join(bytes_of(pic)) + turns
    packed = pack(raw)
    assert unpack(packed) == raw
    out = "; made by tools/mkpic.py\n" + places(p) + "LRPICT:\n" + db(packed) + wheel
    for name in p.SPRITES:
        s = bytes_of(sprite(p.SPRITES, name))
        out += f"{name}:\n" + db(bytes([len(s[0]), len(s)]) + b"".join(s))
    with open(args[0], "w", encoding="ascii") as f:
        f.write(out)
    if len(args) > 1:                           # with the sprites somewhere on their way
        import scr
        for k, name in enumerate(p.BEACH["sprites"]):
            x, y, end = p.BEACH["sprites"][name]
            if "orbit" not in p.BEACH["moves"][name][0]:
                x = (x + 30 + k * 24) % end if end else x
            for j, r in enumerate(sprite(p.SPRITES, name)):
                for i, c in enumerate(r):
                    if c:
                        pic[y + j][x + i] = c
        scr.write_png(args[1], pic, 5, 6)
    print(f"{args[0]}: {len(raw)} bytes packed to {len(packed)}")


if __name__ == "__main__":
    main()
