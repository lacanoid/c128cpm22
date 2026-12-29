"""What the pictures are drawn with (from v0.9 on)."""
import random

from mkpic import BAYER, H, W


class Canvas:
    def __init__(self, seed):
        self.pic = [[0] * W for _ in range(H)]
        self.rnd = random.Random(seed)

    def put(self, x, y, c):
        x, y = int(x), int(y)
        if 0 <= x < W and 0 <= y < H:
            self.pic[y][x] = c

    def box(self, x0, y0, x1, y1, c):
        """to x1 and y1; c: a colour, or a function of x and y"""
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.put(x, y, c(x, y) if callable(c) else c)

    def line(self, x0, y0, x1, y1, c, wide=1):
        n = int(max(abs(x1 - x0), abs(y1 - y0))) or 1
        for i in range(n + 1):
            for k in range(wide):
                self.put(round(x0 + (x1 - x0) * i / n) + k, round(y0 + (y1 - y0) * i / n), c)


def dith(x, y, f, a, b):
    return b if f * 16 > BAYER[int(y) % 4][int(x) % 4] + .5 else a
