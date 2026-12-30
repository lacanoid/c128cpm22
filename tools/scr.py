#!/usr/bin/env python3
"""scr.py - .SCR files (docs/SCREENS.md): SCREEN.COM's pictures of the screen,
low-res pictures and sprites.

  scr.py info FILE.SCR
  scr.py png FILE.SCR OUT.png [-z N]     (frame n: OUT-n.png)
  scr.py make OUT.SCR IN.png ... [-t]    low-res, a frame each PNG;
        -t: colour 0 (and what is transparent in the PNG) is see-through"""
import os
import struct
import sys
import zlib

RGB = [(0, 0, 0), (85, 85, 85), (0, 0, 170), (85, 85, 255), (0, 170, 0),
       (85, 255, 85), (0, 170, 170), (85, 255, 255), (170, 0, 0),
       (255, 85, 85), (170, 0, 170), (255, 85, 255), (170, 85, 0),
       (255, 255, 85), (170, 170, 170), (255, 255, 255)]


def pack(data):
    out, lit, i = bytearray(), bytearray(), 0
    while i < len(data):
        n = 1
        while i + n < len(data) and n < 127 and data[i + n] == data[i]:
            n += 1
        if n >= 3 or len(lit) == 127:
            if lit:
                out += bytes([0x80 + len(lit)]) + lit
                lit = bytearray()
        if n >= 3:
            out += bytes([n, data[i]])
            i += n
        else:
            lit.append(data[i])
            i += 1
    if lit:
        out += bytes([0x80 + len(lit)]) + lit
    return bytes(out + b"\0")


def unpack(data, i):
    out = bytearray()
    while data[i]:
        n = data[i]
        if n < 0x80:
            out += bytes([data[i + 1]]) * n
            i += 2
        else:
            out += data[i + 1:i + 1 + n - 0x80]
            i += 1 + n - 0x80
    return bytes(out), i + 1


def lowres(frames, see=False, title=""):
    """frames: lists of rows of colours 0-15, all of one size -> a file"""
    h, w = len(frames[0]), len(frames[0][0])
    if w % 2 or w > 160 or h > 100:
        raise ValueError("at most 160 x 100, an even width")
    head = b"SCR1" + bytes([1, w, h, int(see), len(frames)]) + bytes(7) \
        + title.encode("ascii")[:16].ljust(16, b"\0")
    out = head
    for f in frames:
        out += pack(bytes(r[x] | r[x + 1] << 4 for r in f for x in range(0, w, 2)))
    return out + b"\x1a" * (-len(out) % 128)


def pictures(data):
    """-> (kind, flags, list of rows of colours, a frame each)"""
    if data[:4] != b"SCR1":
        raise ValueError("not a .SCR file")
    kind, w, h, flags, n, fg, bg = data[4:11]
    at = 32
    if kind == 1:
        out = []
        for _ in range(n):
            raw, at = unpack(data, at)
            if len(raw) != w // 2 * h:
                raise ValueError("a frame is not whole")
            out.append([[v >> s & 15 for v in raw[y * w // 2:(y + 1) * w // 2]
                         for s in (0, 4)] for y in range(h)])
        return kind, flags, out
    chars, at = unpack(data, at)
    attrs = bytes([fg]) * len(chars)
    if flags & 1:
        attrs, at = unpack(data, at)
    glyphs = {}
    if flags & 2:
        raw, at = unpack(data, at)
        k = 64
        for g in range(512):
            if raw[g >> 3] >> (g & 7) & 1:
                glyphs[g] = raw[k:k + 8]
                k += 8
    if len(chars) != w * h or len(attrs) != w * h:
        raise ValueError("the text is not whole")
    rows = []
    for y in range(h):
        for line in range(8):
            row = []
            for x in range(w):
                a = attrs[y * w + x]
                g = glyphs.get(chars[y * w + x] | (a >> 7 << 8 if flags & 1 else 0), bytes(8))
                bits = g[line]
                if flags & 1 and a & 0x20 and line == 7:
                    bits = 0xFF
                if flags & 1 and a & 0x40:
                    bits ^= 0xFF
                row += [a & 15 if bits >> (7 - b) & 1 else bg for b in range(8)]
            rows.append(row)
    return kind, flags, [rows]


def chunk(t, d):
    return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))


def write_png(path, rows, sx, sy):
    raw = b"".join((b"\0" + b"".join(bytes([c]) * sx for c in r)) * sy for r in rows)
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(
            ">IIBBBBB", len(rows[0]) * sx, len(rows) * sy, 8, 3, 0, 0, 0))
            + chunk(b"PLTE", b"".join(bytes(c) for c in RGB))
            + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def read_png(path):
    """8 bits a channel, not interlaced -> rows of colours 0-15"""
    with open(path, "rb") as f:
        d = f.read()
    if d[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError(path + ": not a PNG")
    i, idat, plte, trns = 8, b"", b"", b""
    while i < len(d):
        n, t = struct.unpack(">I4s", d[i:i + 8])
        body = d[i + 8:i + 8 + n]
        if t == b"IHDR":
            w, h, depth, ctype, _, _, inter = struct.unpack(">IIBBBBB", body)
        elif t == b"PLTE":
            plte = body
        elif t == b"tRNS":
            trns = body
        elif t == b"IDAT":
            idat += body
        i += 12 + n
    bpp = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[ctype]
    if depth != 8 or inter:
        raise ValueError(path + ": 8 bits a channel and not interlaced, please")
    raw, old, rows, p = zlib.decompress(idat), bytearray(w * bpp), [], 0
    for _ in range(h):
        ft, line = raw[p], bytearray(raw[p + 1:p + 1 + w * bpp])
        p += 1 + w * bpp
        for x in range(len(line)):
            a = line[x - bpp] if x >= bpp else 0
            b = old[x]
            c = old[x - bpp] if x >= bpp else 0
            if ft == 4:
                q = a + b - c
                pa, pb, pc = abs(q - a), abs(q - b), abs(q - c)
                pr = a if pa <= pb and pa <= pc else b if pb <= pc else c
            line[x] = (line[x] + (0, a, b, a + b >> 1, 0)[ft] + (pr if ft == 4 else 0)) & 255
        old = line
        row = []
        for x in range(w):
            v = line[x * bpp:(x + 1) * bpp]
            alpha = 255
            if ctype == 3:
                alpha = trns[v[0]] if v[0] < len(trns) else 255
                v = plte[v[0] * 3:v[0] * 3 + 3]
            elif ctype in (4, 6):
                alpha = v[-1]
            if ctype in (0, 4):
                v = [v[0]] * 3
            row.append(0 if alpha < 128 else min(range(16), key=lambda k: sum(
                (v[j] - RGB[k][j]) ** 2 for j in range(3))))
        rows.append(row)
    return rows


def main():
    a = sys.argv[1:]
    if not a or a[0] not in ("info", "png", "make"):
        sys.exit(__doc__)
    if a[0] == "make":
        see = "-t" in a
        a = [x for x in a if x != "-t"]
        data = lowres([read_png(p) for p in a[2:]], see)
        with open(a[1], "wb") as f:
            f.write(data)
        print(f"{a[1]}: {len(data)} bytes")
        return
    with open(a[1], "rb") as f:
        data = f.read()
    kind, flags, pics = pictures(data)
    if a[0] == "info":
        print(f"{a[1]}: {'low-res' if kind else 'text'} {data[5]} x {data[6]}"
              f"{', see-through' if kind and flags & 1 else ''}, {len(pics)} frame(s), {len(data)} bytes")
        return
    z = int(a[a.index("-z") + 1]) if "-z" in a else 1
    sx, sy = (4 * z, 4 * z) if kind else ((1 if data[5] == 80 else 2) * z, 2 * z)
    for n, p in enumerate(pics):
        base, ext = os.path.splitext(a[2])
        write_png(a[2] if len(pics) == 1 else f"{base}-{n + 1}{ext}", p, sx, sy)


if __name__ == "__main__":
    main()
