"""Runs a GSX-80 driver (a .PRL) on the host Z80 with a VDC: a list of calls as GSX
makes them, points already in the screen's; then the picture and the answers."""
import functools
import os
import struct
import subprocess
import tempfile

AT = 0x1000                     # the driver goes here: any page will do
RGBI = [(r * 170 + i * 85, g * 170 + i * 85, b * 170 + i * 85)
        for r in (0, 1) for g in (0, 1) for b in (0, 1) for i in (0, 1)]


def relocated(prl, at):
    n = struct.unpack_from("<H", prl, 1)[0]
    code, bits = bytearray(prl[256:256 + n]), prl[256 + n:]
    for i in range(n):
        if bits[i >> 3] << (i & 7) & 0x80:
            code[i] = code[i] + (at >> 8) - 1 & 255
    return bytes(code)


def glyph(i):
    """a made-up character, 7 rows, none like another: a box with its number in it"""
    return bytes([0xFE] + [0x82 | (i >> n & 1) * 0x18 | (i >> n + 1 & 1) * 0x20 for n in (0, 2, 4, 6, 1)] + [0xFE, 0])


class Run:
    """calls: (function, points, numbers) or (function, points, numbers, {control index: value})"""

    def __init__(self, z80run, prl, calls, keys=b"", mouse=None):
        with open(prl, "rb") as f:
            whole = f.read()
        code = relocated(whole, AT)
        mem = AT + len(code)
        body, blocks = b"", []
        for c in calls:
            fn, pts, ints = c[:3]
            control = [fn, len(pts), 0, len(ints), 0] + [0] * 7
            for i, v in (c[3] if len(c) > 3 else {}).items():
                control[i] = v
            flat = [v for p in pts for v in p]
            parts = [control, ints + [0], flat + [0], [0x5555] * 90, [0x5555] * 24]
            at, where = mem + len(body) + 10, []
            for p in parts:
                where.append(at)
                at += 2 * len(p)
            blocks.append((mem + len(body), where))
            body += struct.pack("<5H", *where) + b"".join(struct.pack("<%dH" % len(p), *[v & 0xFFFF for v in p]) for p in parts)
        stub = b"\x31\x00\x03"                                      # LD SP,0300h
        for b, _ in blocks:
            stub += b"\x11" + struct.pack("<H", b) + b"\xcd" + struct.pack("<H", AT)
        stub += b"\xc3\0\0"
        lift = b""
        if len(stub) > 0x100:                                       # the calls themselves behind it all
            lift, stub = stub, b"\xc3" + struct.pack("<H", mem + len(body))
        com = stub.ljust(AT - 0x100, b"\0") + code + body + lift
        with tempfile.TemporaryDirectory() as d:
            text = bytearray(0x4000)                                # the text's memory: only its font matters
            for i in range(33, 127):
                text[0x2000 + i * 16:0x2008 + i * 16] = glyph(i)
            for n, b in (("T.COM", com), ("KEYS", keys), ("VDC", bytes(text)), (os.path.basename(prl).upper(), whole)):
                with open(os.path.join(d, n), "wb") as f:
                    f.write(b)
            dump = os.path.join(d, "DUMP")
            r = subprocess.run([z80run, os.path.join(d, "T.COM"), d, os.path.join(d, "KEYS"), "-v"], capture_output=True,
                               env=dict(os.environ, Z80DUMP=dump, **({"MOUSE": mouse} if mouse else {})), timeout=60)
            self.said = r.stdout.decode("latin1")
            if r.returncode or not os.path.exists(dump):
                raise RuntimeError(self.said[-300:] + r.stderr.decode("latin1"))
            with open(dump, "rb") as f:
                data = f.read()
        self.text_kept = data[:0x4000] == bytes(text)
        self.vdc, m = data[:65536], data[65536:]
        self.cycles = int(self.said.rsplit("cycles ", 1)[1])
        self.answers = []
        for _, w in blocks:
            c = struct.unpack_from("<12H", m, w[0])
            self.answers.append((list(struct.unpack_from("<%dH" % (2 * c[2]), m, w[4])), list(struct.unpack_from("<%dH" % c[4], m, w[3]))))

    def at(self, x, y):
        """the colour, RGBI, of a point; y from the bottom as GSX has it"""
        row = 199 - y
        a = self.vdc[0x8000 + (row >> 1) * 80 + (x >> 3)]
        return a & 15 if self.vdc[0x4000 + row * 80 + (x >> 3)] << (x & 7) & 0x80 else a >> 4

    def tall(self):
        """DDC400's picture: 400 rows, the even ones first, then the odd ones; a point is 1 or 0"""
        v = self.vdc
        return ["".join(eight(v[0x4000 + (r & 1) * 16000 + (r >> 1) * 80 + c], 1) for c in range(80)) for r in range(400)]

    def rows(self):
        v = self.vdc
        return ["".join(eight(v[0x4000 + r * 80 + c], v[0x8000 + (r >> 1) * 80 + c]) for c in range(80)) for r in range(200)]

    def png(self, path):
        import zlib
        raw = b"".join((b"\0" + b"".join(bytes(RGBI[int(c, 16)]) for c in r)) * 2 for r in self.rows())
        def chunk(k, b):
            return struct.pack(">I", len(b)) + k + b + struct.pack(">I", zlib.crc32(k + b))
        with open(path, "wb") as f:
            f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">2I5B", 640, 400, 8, 2, 0, 0, 0))
                    + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


@functools.lru_cache(None)
def eight(bits, colours):
    """a cell's points in one row, their colours as hex digits"""
    return "".join("%X" % (colours & 15 if bits << i & 0x80 else colours >> 4) for i in range(8))


OPEN = (1, [], [1, 1, 1, 3, 1, 1, 1, 0, 1, 1])
