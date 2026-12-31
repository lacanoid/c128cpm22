"""Writes .WMF files (16-bit Windows metafiles, docs/FTL.md "WMF") for the tests of WMF.FTD."""
import os
import struct
import sys

HATCHES = "level", "upright", "down", "up", "cross", "diagonal"


def words(values):
    return struct.pack("<%dH" % len(values), *(round(v) & 0xFFFF for v in values))


def rgb(c):
    return [c[0] | c[1] << 8, c[2]]


class Wmf:
    """a picture of 640 x 400 units, y downwards; its calls as GDI's, in GDI's order (the file has the last parameter first)"""
    def __init__(self, window=(0, 0, 640, 400), box=None, mode=8):
        self.records, self.objects = [], []
        self.head = b""
        if box:
            head = [0xCDD7, 0x9AC6, 0, *box, 96, 0, 0]
            total = 0
            for v in head:
                total ^= v & 0xFFFF
            self.head = words(head + [total])
        if mode:
            self.call(0x0103, mode)
        if window:
            self.call(0x020B, window[1], window[0]).call(0x020C, window[3], window[2])

    def call(self, function, *params):
        """params as they are in the file"""
        self.records.append(struct.pack("<IH", len(params) + 3, function) + words(params))
        return self

    def made(self):
        n = next((i for i, used in enumerate(self.objects) if not used), len(self.objects))
        self.objects[n:n + 1] = [True]
        self.call(0x012D, n)
        return n

    def pen(self, colour, width=0, style=0):
        self.call(0x02FA, style, width, 0, *rgb(colour))
        return self.made()

    def brush(self, colour, style=0, hatch=0):
        self.call(0x02FC, style, *rgb(colour), hatch)
        return self.made()

    def font(self, height, turned=0):
        self.call(0x02FB, height, 0, turned, turned, 400, 0, 0, 0, *struct.unpack("<3H", b"Arial\0"))
        return self.made()

    def delete(self, n):
        self.objects[n] = False
        return self.call(0x01F0, n)

    def line(self, points):
        return self.call(0x0325, len(points), *[v for p in points for v in p])

    def polygon(self, points):
        return self.call(0x0324, len(points), *[v for p in points for v in p])

    def polygons(self, many):
        return self.call(0x0538, len(many), *map(len, many), *[v for ps in many for p in ps for v in p])

    def box(self, function, x0, y0, x1, y1, *before):
        return self.call(function, *before, y1, x1, y0, x0)

    def text(self, x, y, s):
        b = s.encode() + b"\0" * (len(s) & 1)
        return self.call(0x0521, len(s), *struct.unpack("<%dH" % (len(b) // 2), b), y, x)

    def text_in(self, x, y, s, options=0, box=(), widths=()):
        b = s.encode() + b"\0" * (len(s) & 1)
        return self.call(0x0A32, y, x, len(s), options, *box, *struct.unpack("<%dH" % (len(b) // 2), b), *widths)

    def data(self, end=True):
        body = b"".join(self.records) + (struct.pack("<IH", 3, 0) if end else b"")
        most = max(len(r) for r in self.records) // 2
        return self.head + words([1, 9, 0x300]) + struct.pack("<I", 9 + len(body) // 2) + words([len(self.objects)]) + struct.pack("<I", most) + words([0]) + body

    def done(self):
        d = self.data()
        return d + b"\x1a" * (-len(d) % 128)


def trial():
    """something of everything"""
    w = Wmf(box=(0, 0, 640, 400))
    black, none = w.pen((0, 0, 0)), None
    for i, c in enumerate(((255, 0, 0), (0, 128, 0), (0, 0, 255), (0, 255, 255), (255, 255, 0), (255, 0, 255), (0, 0, 0), (192, 192, 192), (255, 200, 200), (128, 128, 128))):
        b = w.brush(c)
        w.box(0x041B, 20 + i * 60, 20, 70 + i * 60, 60).delete(b)
    for i in range(6):
        b = w.brush((0, 0, 200), 2, i)
        w.box(0x041B, 20 + i * 60, 70, 70 + i * 60, 110).delete(b)
    w.brush((255, 220, 0))
    w.box(0x0418, 400, 70, 480, 120).box(0x0418, 500, 70, 550, 120).box(0x061C, 560, 70, 630, 120, 20, 20)
    w.pen((200, 0, 0), 5)
    w.line([(20, 200), (100, 130), (180, 200), (260, 130)])
    w.box(0x0817, 280, 130, 380, 200, 165, 280, 165, 380)               # the upper half
    w.box(0x081A, 400, 130, 480, 210, 130, 440, 170, 480)               # a quarter, upper right
    w.box(0x0830, 500, 130, 600, 210, 210, 550, 130, 550)               # the left half
    w.pen((0, 100, 0))
    w.brush((0, 200, 0))
    w.polygons([[(20, 220), (160, 220), (160, 320), (20, 320)], [(60, 250), (120, 250), (120, 290), (60, 290)]])
    w.polygon([(180, 320), (240, 220), (300, 320)])
    w.font(-20)
    w.call(0x0209, *rgb((0, 0, 255))).text(330, 230, "Hello, Windows")
    w.call(0x012E, 6).text(480, 270, "in the middle").call(0x012E, 0)
    w.font(-20, 900)
    w.text(610, 380, "UPWARDS")
    for i in range(5):
        w.pen((0, 0, 0), 0, i)
        w.call(0x0214, 330 + i * 12, 20).call(0x0213, 330 + i * 12, 580)
    return w.done()


if __name__ == "__main__":
    with open(os.path.join(sys.argv[1], "TRIAL.WMF"), "wb") as f:
        f.write(trial())
