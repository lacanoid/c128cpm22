#!/usr/bin/env python3
"""paper.py: what the printer printed in the takes UD and UF (record.py lets VICE's MPS-801 write its page as a
picture), as photographs: continuous paper on a desk, in the light of a lamp. Takes of their own for cut.py (crop
"p"): UP the picture, UQ the text, UR both sheets; the camera moves in slowly. The dots are the printer's, the desk and the
light are made here. Names of takes: only these. Needs numpy (the Python that has Kokoro has it, too)."""
import glob
import os
import subprocess
import sys

import numpy as np

WORK = os.environ.get("FILMDIR", os.path.join(os.path.dirname(os.path.abspath(__file__)), "../build/film"))
W, H = 1440, 1080
BIG = 2                         # the photograph is this much larger than a picture of the film
FPS = 25


def page(take):
    """the printed dots, without the empty paper below"""
    f = sorted(glob.glob(os.path.join(WORK, take, "paper*.bmp")))[0]
    w = 480
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-f", "rawvideo", "-pix_fmt", "gray", "-"],
                         capture_output=True, check=True).stdout
    h = len(raw) // w
    dots = np.frombuffer(raw, np.uint8).reshape(h, w) < 128
    rows = np.nonzero(dots.any(axis=1))[0]
    return dots[:rows[-1] + 1]


def save(take, frames, fps):
    d = os.path.join(WORK, take)
    os.makedirs(d + "/f", exist_ok=True)
    for f in glob.glob(d + "/f/*.png"):
        os.remove(f)
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-i", "-",
                          "-compression_level", "1", "-start_number", "0", d + "/f/%05d.png"], stdin=subprocess.PIPE)
    n = 0
    for f in frames:
        p.stdin.write(f.tobytes())
        n += 1
    p.stdin.close()
    p.wait()
    with open(d + "/times", "w") as t:
        t.write("".join("%05d %.4f\n" % (i, i / fps) for i in range(n)))
    print(take, "%.1f s" % (n / fps))


def soft(a, n):
    """blurred by n pixels or so (three box filters)"""
    a = a.astype(np.float32)
    for axis in (0, 1) * 3:
        k = max(int(n), 1)
        pad = [(0, 0)] * a.ndim
        pad[axis] = (k + 1, k)
        c = np.cumsum(np.pad(a, pad, mode="edge"), axis=axis, dtype=np.float64)
        n_ = a.shape[axis]
        a = ((np.take(c, range(2 * k + 1, n_ + 2 * k + 1), axis) - np.take(c, range(n_), axis)) / (2 * k + 1)).astype(np.float32)
    return a


def noise(rng, h, w, step):
    """smooth noise, -1 to 1 or so, with spots of `step` pixels"""
    small = rng.standard_normal((h // step + 3, w // step + 3)).astype(np.float32)
    y, x = np.arange(h) / step, np.arange(w) / step
    yi, xi = y.astype(int), x.astype(int)
    fy, fx = (y - yi)[:, None], (x - xi)[None]
    a = small[yi][:, xi] * (1 - fx) + small[yi][:, xi + 1] * fx
    b = small[yi + 1][:, xi] * (1 - fx) + small[yi + 1][:, xi + 1] * fx
    return a * (1 - fy) + b * fy


SCALE = 6                       # texture pixels for a printed dot
SIDE, HEAD, FORM = 52, 26, 420  # the edge with the holes, the space above, a sheet's length, in dots


def paper(dots, rng, length):
    """continuous paper with these dots on it, seen from above: (colour, where there is paper), SCALE pixels a dot"""
    h, w = length, dots.shape[1] + 2 * SIDE
    ink = np.zeros((h, w), np.float32)
    d = dots[:h - HEAD]
    ink[HEAD:HEAD + d.shape[0], SIDE:-SIDE] = d
    # each dot a needle's round mark, a little uneven as a ribbon is
    y, x = np.mgrid[:SCALE, :SCALE] - (SCALE - 1) / 2
    mark = np.clip(1.35 - ((x * x + y * y) ** .5 / (SCALE * .56)) ** 3, 0, 1)
    ink *= (.86 + .1 * noise(rng, h, w, 40) + .07 * rng.standard_normal((h, w))).astype(np.float32)
    ink = np.clip(np.kron(ink, mark.astype(np.float32)), 0, 1)
    ink = soft(ink, 1)
    H_, W_ = ink.shape
    tone = 1 + .006 * noise(rng, H_, W_, 5) + .008 * noise(rng, H_, W_, 90)
    y = np.arange(H_)[:, None] / SCALE
    fold = (y + 6) % FORM                               # it was folded there: a small rise, a dark line
    tone = tone - .16 * np.exp(-(fold / 1.2) ** 2) + .05 * np.exp(-((fold - 8) / 9) ** 2) - .05 * np.exp(-((fold - FORM + 8) / 9) ** 2)
    col = np.array([247, 243, 230], np.float32) * tone[..., None]
    col += ink[..., None] * (np.array([52, 48, 74], np.float32) - col) * .93
    solid = np.ones((H_, W_), np.float32)
    yy, xx = np.arange(H_) / SCALE, np.arange(W_) / SCALE
    for cx in (13, w - 13):
        hole = ((xx[None] - cx) ** 2 + ((yy[:, None] % 36) - 18) ** 2) ** .5
        edge = np.clip((hole - 5) * 3, 0, 1)
        solid *= edge
        col *= (1 - .18 * np.clip(1 - np.abs(hole - 5.6), 0, 1))[..., None]
    for cx in (27, w - 27):                             # the perforated edge
        k = int(cx * SCALE)
        col[(np.arange(H_) // SCALE) % 3 < 2, k:k + 2] *= .8
    return col, solid


def desk(rng, h, w):
    """dark wood"""
    y = np.arange(h)[:, None] * np.ones((1, w))
    wave = noise(rng, h, w, 700) * 60
    grain = np.stack([np.interp((y + wave).ravel(), np.arange(-400, h + 400), v).reshape(h, w)
                      for v in (soft(rng.standard_normal((h + 800, 1)), 2)[:, 0], soft(rng.standard_normal((h + 800, 1)), 14)[:, 0])])
    t = 1 + .16 * grain[0] + .5 * grain[1] + .03 * noise(rng, h, w, 3)
    return np.array([92, 58, 36], np.float32) * t[..., None]


def onto(photo, sheet, corners):
    """a sheet with its corners (top left, top right, bottom right, bottom left) at these places, and its shadow"""
    col, solid = sheet
    h, w = photo.shape[:2]
    sh, sw = solid.shape
    a, b = [], []
    for (u, v), (x, y) in zip(((0, 0), (sw, 0), (sw, sh), (0, sh)), corners):
        a += [[x, y, 1, 0, 0, 0, -u * x, -u * y], [0, 0, 0, x, y, 1, -v * x, -v * y]]
        b += [u, v]
    m = np.linalg.solve(np.array(a, float), np.array(b, float))
    y, x = np.mgrid[:h, :w].astype(np.float32)
    z = m[6] * x + m[7] * y + 1
    u, v = (m[0] * x + m[1] * y + m[2]) / z, (m[3] * x + m[4] * y + m[5]) / z
    inside = (u >= 0) & (u < sw - 1) & (v >= 0) & (v < sh - 1)
    ui, vi = np.where(inside, u, 0).astype(int), np.where(inside, v, 0).astype(int)
    mask = inside * solid[vi, ui]
    mask = soft(mask, 1)
    for n, d, k in ((34, 26, .38), (7, 6, .45)):        # a wide shadow and a close one, away from the lamp
        photo *= (1 - k * np.roll(soft(mask, n), (d, d), (0, 1)))[..., None]
    photo += (col[vi, ui] - photo) * mask[..., None]
    return photo


def lit(photo, rng, lamp):
    """the lamp's light, the lens and the film's grain"""
    h, w = photo.shape[:2]
    y, x = np.mgrid[:h, :w].astype(np.float32)
    d = (((x - lamp[0] * w) / w) ** 2 + ((y - lamp[1] * h) / h * .8) ** 2)
    photo *= (.46 + .62 * np.exp(-d * 1.9))[..., None] * np.array([1.03, .985, .9], np.float32)
    far = np.clip((.32 - y / h) / .32, 0, 1)[..., None]        # the far end is not quite sharp
    photo = photo * (1 - far) + soft(photo, 5) * far
    photo += (soft(np.clip(photo - 205, 0, 50), 40)) * .5
    photo += (rng.standard_normal((h, w)).astype(np.float32) * 3.2)[..., None]
    x = np.clip(photo / 255, 0, 1)
    return (255 * (x + .10 * x * (1 - x) * (2 * x - 1) * 4)).clip(0, 255).astype(np.uint8)


def moving(photo, a, b, seconds=8):
    """the camera from view a to view b: (middle x, y, width), as parts of the photograph"""
    h, w = photo.shape[:2]
    photo = photo.astype(np.float32)
    n = FPS * seconds
    for i in range(n):
        t = i / (n - 1)
        cx, cy, z = (p + (q - p) * t for p, q in zip(a, b))
        xs = (cx * w + (np.arange(W) + .5 - W / 2) * z * w / W).clip(0, w - 2)
        ys = (cy * h + (np.arange(H) + .5 - H / 2) * z * h / H).clip(0, h - 2)
        xi, yi = xs.astype(int), ys.astype(int)
        fx, fy = (xs - xi)[None, :, None].astype(np.float32), (ys - yi)[:, None, None].astype(np.float32)
        r0, r1 = photo[yi], photo[yi + 1]
        yield (((r0[:, xi] * (1 - fx) + r0[:, xi + 1] * fx) * (1 - fy) + (r1[:, xi] * (1 - fx) + r1[:, xi + 1] * fx) * fy)).astype(np.uint8)


def corners(*p):
    return [(x * W * BIG, y * H * BIG) for x, y in p]


if __name__ == "__main__":
    want = sys.argv[1:] or ["UP", "UQ", "UR"]
    rng = np.random.default_rng(9)
    a, b = (paper(page(t), rng, 470) for t in ("UD", "UF"))
    wood = desk(rng, H * BIG, W * BIG)
    if "UP" in want:
        up = onto(wood.copy(), a, corners((.205, .07), (.80, .03), (.90, .93), (.12, .99)))
        save("UP", moving(lit(up, rng, (.3, .1)), (.5, .5, 1), (.5, .4, .66), 16), FPS)
    if "UQ" in want:
        uq = onto(wood.copy(), b, corners((.18, .04), (.79, .08), (.86, 1.0), (.09, .93)))
        save("UQ", moving(lit(uq, rng, (.7, .1)), (.46, .42, .8), (.41, .3, .5)), FPS)
    if "UR" in want:
        ur = onto(wood.copy(), b, corners((.47, .10), (.93, .16), (.99, .93), (.44, .86)))
        ur = onto(ur, a, corners((.07, .15), (.53, .09), (.58, .84), (.03, .93)))
        save("UR", moving(lit(ur, rng, (.5, .05)), (.5, .5, 1), (.48, .47, .88)), FPS)
