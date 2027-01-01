#!/usr/bin/env python3
"""screens.py [FILM...]: the first screen of each film (or those named) and the common last one, with
their tunes, in build/film/screens/. Behind the text runs take LI's low-res
page. The letters are the C128 fonts' source font8x8 (refs/fonts)."""
import array
import glob
import math
import os
import re
import subprocess
import sys
import wave

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cut  # noqa: E402
import films  # noqa: E402

W, H, RATE = 1440, 1080, 48000
OUT = os.path.join(cut.WORK, "screens")
CYAN, WHITE, YELLOW = (85, 255, 255), (255, 255, 255), (255, 255, 85)
BEHIND = 41.8                   # take LI: the picture is there


def font():
    f = glob.glob(os.path.join(HERE, "../refs/fonts/font8x8/*/font8x8_basic.h"))[0]
    with open(f) as h:
        rows = re.findall(r"\{((?:\s*0x[0-9A-Fa-f]{2},?){8})\s*\}", h.read())
    d = {chr(i): [int(x, 16) for x in re.findall("0x..", r)] for i, r in enumerate(rows)}
    d["\xa9"] = [0x3C, 0x42, 0x99, 0x85, 0x85, 0x99, 0x42, 0x3C]
    return d


def layer(glyphs, texts, band, out):
    """a see-through picture: texts (string, scale, colour, y) on a dark band"""
    p = bytearray(W * H * 4)

    def fill(x, y, w, h, c):
        for k in range(y, y + h):
            p[(k * W + x) * 4:(k * W + x + w) * 4] = bytes(c) * w
    fill(0, band[0], W, band[1] - band[0], (0, 0, 0, 205))
    for y in (band[0], band[1] - 6):
        fill(0, y, W, 6, (*CYAN, 255))
    for s, z, colour, y in texts:
        x = (W - len(s) * 8 * z) // 2
        for d, c in ((max(2, z // 2), (0, 0, 0)), (0, colour)):     # the shadow first
            for i, ch in enumerate(s):
                for r, b in enumerate(glyphs[ch]):
                    for k in range(8):
                        if b >> k & 1:
                            fill(x + (i * 8 + k) * z + d, y + r * z + d, z, z, (*c, 255))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}",
                    "-i", "-", out], input=bytes(p), check=True)


def tune(out, notes, length):
    """pulse waves, as the SID's: (start, MIDI note, length, volume)"""
    a = [0.0] * int(RATE * length)
    for start, note, n, vol in notes:
        f, first = 440 * 2 ** ((note - 69) / 12), int(start * RATE)
        for i in range(min(int((n + .35) * RATE), len(a) - first)):
            s = i / RATE
            e = min(1, s / .008) * (math.exp(-s * 1.6) if s < n else math.exp(-n * 1.6) * math.exp(-(s - n) * 12))
            ph = f * s * (1 + .002 * math.sin(s * 34)) % 1
            pulse = 1 if ph < .5 + .2 * math.sin(s * 5) else -1
            a[first + i] += vol * e * (pulse * .6 + (4 * abs(ph - .5) - 1) * .4)
    y, b = 0, array.array("h")
    for x in a:
        y += .35 * (x - y)
        b.append(int(max(-1, min(1, y)) * 26000))
    with wave.open(out, "wb") as w:
        w.setparams((1, 2, RATE, 0, "NONE", ""))
        w.writeframes(b.tobytes())


Q = .16


def arp(t, notes):
    return [(t + i * Q / 2, n, Q / 2, .16) for i, n in enumerate(notes)]


OPEN = (arp(0, [57, 60, 64, 69, 72, 76, 69, 64]) + arp(4 * Q, [53, 57, 60, 65, 69, 72, 65, 60]) +
        arp(8 * Q, [55, 59, 62, 67, 71, 74, 67, 62]) + arp(12 * Q, [60, 64, 67, 72, 76, 79, 84, 79]) +
        [(0, 45, .6, .22), (4 * Q, 41, .6, .22), (8 * Q, 43, .6, .22), (12 * Q, 48, 1.6, .25),
         (8 * Q, 83, .3, .2), (10 * Q, 86, .3, .2), (12 * Q, 88, 1.5, .22)])
CLOSE = (arp(0, [65, 69, 72, 77, 72, 69, 65, 69]) + arp(4 * Q, [67, 71, 74, 79, 74, 71, 67, 71]) +
         arp(8 * Q, [60, 64, 67, 72, 76, 79, 84, 88]) +
         [(0, 41, .6, .22), (4 * Q, 43, .6, .22), (8 * Q, 48, 2.2, .26), (0, 81, .5, .2), (4 * Q, 83, .5, .2),
          (8 * Q, 84, 2.2, .22), (8 * Q, 76, 2.2, .12)])


def film(start, length, png, wav, out, fade):
    cut.pictures("LI", start, start + length, out + ".txt")
    cut.ffmpeg("-f", "concat", "-safe", "0", "-i", out + ".txt", "-loop", "1", "-t", str(length), "-i", png,
               "-i", wav, "-filter_complex",
               f"[0:v]fps=30,format=rgb24,{cut.CROP['f']}[p];"
               "[1:v]format=rgba,fade=t=in:st=0.5:d=0.5:alpha=1[t];"
               f"[p][t]overlay,fade=t=in:d=0.4,fade=t=out:st={length - fade}:d={fade},format=yuv420p[v]",
               "-map", "[v]", "-map", "2:a", "-af", f"volume=0.55,apad,afade=t=out:st={length - .6}:d=0.6",
               "-t", str(length), *cut.CODEC, out)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    g = font()
    tune(OUT + "/open.wav", OPEN, 5)
    tune(OUT + "/close.wav", CLOSE, 8)
    name = "New CP/M for Commodore 128"
    for k, t in films.TITLES.items():
        if sys.argv[1:] and k not in sys.argv[1:]:
            continue
        layer(g, [(name, 6, WHITE, 705), (t, 6, CYAN, 785)], (660, 865), f"{OUT}/{k}.png")
        film(BEHIND, 4.6, f"{OUT}/{k}.png", OUT + "/open.wav", f"{OUT}/first_{k}.mp4", .4)
    layer(g, [(name, 6, WHITE, 545), ("Free and open source,", 4, CYAN, 635),
              ("with disk images to download", 4, CYAN, 680), ("github.com/lacanoid/c128cpm22", 5, YELLOW, 745),
              ("\xa9 MMXXVII", 5, WHITE, 820)], (505, 890), OUT + "/last.png")
    film(BEHIND + 4.6, 7, OUT + "/last.png", OUT + "/close.wav", OUT + "/last.mp4", 1)
