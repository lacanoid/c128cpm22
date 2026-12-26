#!/usr/bin/env python3
"""mkfn1.py - the language sets for font 1 (codes 80-FF, colour mode).

Each set is a .FN1 file: 128 glyphs of 8 bytes, top row first, bit 7
the left pixel, for codes 80-FF; FONT.COM loads it (docs/CONSOLE.md).
A code's character comes from Python's codec for the set (APL: the map
in aplfont.py, IBM 907's); its glyph
from the set's sources, the first that has it:

  font8x8   Daniel Hepper's font8x8 (public domain; from IBM's VGA
            font): refs/fonts/font8x8/*/font8x8_*.h, least significant
            bit the left pixel
  own       ours, drawn in font8x8's manner (OWN, below): what neither
            source has; the APL set's are in aplfont.py ("apl")
  kbd:NAME  a Linux console font of kbd 2.9.0 (GPL): refs/fonts/kbd/NAME,
            PSF 1 or 2, by its Unicode table, or by position (ISO) if
            it has none

Codes the set has no character for (8859's 80-9F, control codes) are
blank, and so is the no-break space (A0; lat9 draws a mark). Usage: mkfn1.py OUTDIR [SET ...]; with -l, what each set takes
from where.
"""
import glob
import os
import re
import struct
import sys

import aplfont

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
FONTS = os.path.join(ROOT, "refs", "fonts")

# set: (file name, codec, sources in order)
SETS = {
    "latin1": ("LATIN1.FN1", "iso8859_1", ["font8x8", "own"]),
    "latin2": ("LATIN2.FN1", "iso8859_2", ["kbd:lat2-08.psfu"]),
    "latin9": ("LATIN9.FN1", "iso8859_15", ["iso:lat9-08.psf"]),
    "cp437":  ("CP437.FN1", "cp437", ["font8x8", "own"]),
    "cyrillic": ("CYRILLIC.FN1", "iso8859_5", ["kbd:LatArCyrHeb-08.psfu"]),
    "greek": ("GREEK.FN1", "iso8859_7", ["own", "font8x8", "kbd:LatArCyrHeb-08.psfu"]),
    "apl": ("APL.FN1", aplfont.MAP, ["apl", "font8x8", "own"]),
    "arabic": ("ARABIC.FN1", "iso8859_6", ["kbd:LatArCyrHeb-08.psfu"]),
}


# ours: Unicode -> 8 rows, bit 7 the left pixel
OWN = {
    0x00B3: [0x38, 0x0C, 0x18, 0x0C, 0x38, 0x00, 0x00, 0x00],  # superscript 3
    0x00B4: [0x0C, 0x0C, 0x18, 0x00, 0x00, 0x00, 0x00, 0x00],  # acute (as `)
    0x221E: [0x00, 0x00, 0x6C, 0x92, 0x92, 0x6C, 0x00, 0x00],  # infinity
    0x2229: [0x00, 0x3C, 0x66, 0x66, 0x66, 0x66, 0x00, 0x00],  # intersection
    0x2261: [0x00, 0x7E, 0x00, 0x7E, 0x00, 0x7E, 0x00, 0x00],  # identical
    0x2265: [0x30, 0x18, 0x0C, 0x18, 0x30, 0x00, 0x7E, 0x00],  # >=
    0x2264: [0x0C, 0x18, 0x30, 0x18, 0x0C, 0x00, 0x7E, 0x00],  # <=
    0x2320: [0x0E, 0x1B, 0x1B, 0x18, 0x18, 0x18, 0x18, 0x18],  # integral top
    0x2321: [0x18, 0x18, 0x18, 0x18, 0x18, 0xD8, 0xD8, 0x70],  # integral bottom
    0x2248: [0x00, 0x76, 0xDC, 0x00, 0x76, 0xDC, 0x00, 0x00],  # almost equal
    0x2219: [0x00, 0x00, 0x00, 0x18, 0x18, 0x00, 0x00, 0x00],  # bullet operator
    0x221A: [0x0F, 0x0C, 0x0C, 0x0C, 0xEC, 0x6C, 0x3C, 0x1C],  # square root
    0x207F: [0x78, 0x6C, 0x6C, 0x6C, 0x00, 0x00, 0x00, 0x00],  # superscript n
    # Greek: the accented capitals and what else font8x8 lacks
    0x0384: [0x0C, 0x0C, 0x18, 0x00, 0x00, 0x00, 0x00, 0x00],  # tonos
    0x0385: [0x0C, 0xDB, 0xDB, 0x00, 0x00, 0x00, 0x00, 0x00],  # with dialytika
    0x037A: [0x00, 0x00, 0x00, 0x00, 0x00, 0x30, 0x30, 0x18],  # iota below
    0x20AC: [0x3C, 0x60, 0xF8, 0x60, 0xF8, 0x60, 0x3C, 0x00],  # euro
    0x20AF: [0xC0, 0xA0, 0xAC, 0xAA, 0xCC, 0x08, 0x15, 0x0A],  # drachma
    0x0386: [0x4C, 0x9E, 0x33, 0x33, 0x3F, 0x33, 0x33, 0x00],  # Alpha
    0x0388: [0x7F, 0xB0, 0x30, 0x3C, 0x30, 0x30, 0x3F, 0x00],  # Epsilon
    0x0389: [0x73, 0xB3, 0x33, 0x3F, 0x33, 0x33, 0x33, 0x00],  # Eta
    0x038A: [0x5E, 0x8C, 0x0C, 0x0C, 0x0C, 0x0C, 0x1E, 0x00],  # Iota
    0x038C: [0x5E, 0xB3, 0x33, 0x33, 0x33, 0x33, 0x1E, 0x00],  # Omicron
    0x038E: [0x73, 0xB3, 0x33, 0x1E, 0x0C, 0x0C, 0x1E, 0x00],  # Upsilon
    0x038F: [0x5E, 0xB3, 0x33, 0x33, 0x33, 0x12, 0x33, 0x00],  # Omega
    0x03AA: [0xCC, 0x00, 0x78, 0x30, 0x30, 0x30, 0x78, 0x00],  # Iota, dialytika
    0x03AB: [0xCC, 0x00, 0xCC, 0xCC, 0x78, 0x30, 0x78, 0x00],  # Upsilon, same
    0x03CA: [0xCC, 0x00, 0x30, 0x30, 0x30, 0x34, 0x18, 0x00],  # iota, same
    0x03CB: [0xCC, 0x00, 0xCC, 0xCC, 0xCC, 0xCC, 0x78, 0x00],  # upsilon, same
    0x03CC: [0x1C, 0x00, 0x78, 0xCC, 0xCC, 0xCC, 0x78, 0x00],  # omicron, tonos
    0x03CD: [0x1C, 0x00, 0xCC, 0xCC, 0xCC, 0xCC, 0x78, 0x00],  # upsilon, tonos
    0x03CE: [0x1C, 0x00, 0x6C, 0xC6, 0xD6, 0xFE, 0x6C, 0x00],  # omega, tonos
    0x25A0: [0x00, 0x00, 0x3C, 0x3C, 0x3C, 0x3C, 0x00, 0x00],  # black square
}


def rev(b):
    return int("{:08b}".format(b)[::-1], 2)


def font8x8():
    """Unicode -> 8 bytes, from the C headers (U+ in each row's comment)."""
    g = {}
    pat = re.compile(r"\{\s*((?:0x[0-9A-Fa-f]{2}\s*,\s*){7}0x[0-9A-Fa-f]{2})\s*\}"
                     r"\s*,?\s*//\s*U\+([0-9A-Fa-f]{4})")
    for h in sorted(glob.glob(os.path.join(FONTS, "font8x8", "*", "font8x8_*.h"))):
        if os.path.basename(h) in ("font8x8_hiragana.h", "font8x8_sga.h"):
            continue
        for m in pat.finditer(open(h, encoding="latin-1").read()):
            u = int(m.group(2), 16)
            rows = [rev(int(x, 16)) for x in m.group(1).split(",")]
            g.setdefault(u, rows)
    return g


def psf(name):
    """(glyphs, Unicode -> glyph index or None) of a PSF 1 or 2 font."""
    d = open(os.path.join(FONTS, "kbd", name), "rb").read()
    if d[:4] == b"\x72\xb5\x4a\x86":
        _, _, hs, flags, n, cb, h, w = struct.unpack("<8I", d[:32])
        assert h == 8 and w == 8, name
        gl = [list(d[hs + i * cb:hs + i * cb + 8]) for i in range(n)]
        if not flags & 1:
            return gl, None
        t = d[hs + n * cb:]
        umap, i = {}, 0
        for k in range(n):
            j = t.index(b"\xff", i)
            first = t[i:j].split(b"\xfe")[0]
            for ch in first.decode("utf-8"):
                umap.setdefault(ord(ch), k)
            i = j + 1
        return gl, umap
    assert d[:2] == b"\x36\x04", name
    mode, cb = d[2], d[3]
    n = 512 if mode & 1 else 256
    gl = [list(d[4 + i * cb:4 + i * cb + 8]) for i in range(n)]
    if not mode & 2:
        return gl, None
    umap, i, k = {}, 4 + n * cb, 0
    while k < n:
        u, = struct.unpack("<H", d[i:i + 2])
        i += 2
        if u == 0xFFFF:
            k += 1
        elif u != 0xFFFE:
            umap.setdefault(u, k)
    return gl, umap


def build(key, log=None):
    fname, codec, sources = SETS[key]
    f8 = None
    out = []
    for code in range(0x80, 0x100):
        under = False
        if isinstance(codec, list):
            ch = codec[code - 0x80]
            if isinstance(ch, tuple):   # an underscored letter
                ch, under = ch[0], True
        else:
            try:
                ch = bytes([code]).decode(codec)
            except UnicodeDecodeError:
                ch = None
        if ch is None or ord(ch) < 0x20 or 0x7F <= ord(ch) <= 0xA0:
            out.append([0] * 8)
            continue
        u = ord(ch)
        rows = None
        for src in sources:
            if src == "apl":
                f8 = f8 or font8x8()
                rows = aplfont.GLYPHS.get(u)
                if ch in aplfont.AS:
                    rows = f8[ord(aplfont.AS[ch])]
                elif ch in "⍷⍸":        # epsilon, iota underbar
                    rows = f8[0x3B5 if ch == "⍷" else 0x3B9][1:7] + [0, 0xFE]
            elif src == "own":
                rows = OWN.get(u)
            elif src == "font8x8":
                f8 = f8 or font8x8()
                rows = f8.get(u)
            elif src.startswith("kbd:"):
                gl, umap = psf(src[4:])
                if umap is not None and u in umap:
                    rows = gl[umap[u]]
            elif src.startswith("iso:"):
                gl, _ = psf(src[4:])
                rows = gl[code]
            if rows is not None:
                if log is not None:
                    log.append("%s %02X U+%04X %s" % (key, code, u, src))
                break
        if rows is None:
            sys.exit("mkfn1: %s %02X U+%04X: in none of %s" % (key, code, u, sources))
        if under:
            # 6 rows high (one of two equal rows goes), to clear the line
            i = next((i for i in range(1, 6) if rows[i] == rows[i + 1]), 3)
            rows = rows[:i] + rows[i + 1:7] + [0, 0xFE]
        out.append(rows)
    return fname, bytes(b for rows in out for b in rows)


def main():
    args = sys.argv[1:]
    if args and args[0] == "-l":
        for key in args[1:] or SETS:
            log = []
            build(key, log)
            print("\n".join(log))
        return
    if not args:
        sys.exit(__doc__)
    outdir, keys = args[0], args[1:] or list(SETS)
    for key in keys:
        fname, data = build(key)
        assert len(data) == 1024
        open(os.path.join(outdir, fname), "wb").write(data)


if __name__ == "__main__":
    main()
