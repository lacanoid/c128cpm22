#!/usr/bin/env python3
"""browser.py [FILE.SVG]: the take LS, a picture GSXDRAW saved as .SVG in a browser's window on a Mac. The window is drawn here; the
picture is the file itself, as rsvg-convert shows it: from take LB's disk in drive B:, where the C128 wrote it. Needs numpy,
librsvg, ffmpeg and build/cpmimg."""
import os
import subprocess
import sys
import tempfile

import numpy as np

import paper

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H, X, Y, BAR = 1440, 1080, 70, 90, 62
WIDE, HIGH = W - 2 * X, H - 2 * Y - BAR


def run(*args, **kw):
    return subprocess.run(args, check=True, capture_output=True, **kw).stdout


def main():
    svg = os.path.abspath(sys.argv[1]) if sys.argv[1:] else None
    with tempfile.TemporaryDirectory() as d:
        if not svg:
            run(os.path.join(ROOT, "build/cpmimg"), os.path.join(paper.WORK, "LB/b.d81"), "get", "2:BALLOONS.SVG", cwd=d)
            svg = os.path.join(d, next(f for f in os.listdir(d) if f.upper() == "BALLOONS.SVG"))
        run("rsvg-convert", "-w", str(WIDE * 2), "-h", str(HIGH * 2), "--keep-aspect-ratio", "-b", "black", "-o", d + "/p.png", svg)
        with open(d + "/w.svg", "w") as f:
            f.write(f'''<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{2 * W}" height="{2 * H}" viewBox="0 0 {W} {H}">
<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#5b7fb5"/><stop offset="1" stop-color="#2c3e66"/></linearGradient></defs>
<rect width="{W}" height="{H}" fill="url(#g)"/>
<rect x="{X - 2}" y="{Y + 8}" width="{WIDE + 4}" height="{HIGH + BAR + 6}" rx="16" fill="#000" opacity=".35"/>
<rect x="{X}" y="{Y}" width="{WIDE}" height="{HIGH + BAR}" rx="14" fill="#e9e9ec"/>
<circle cx="{X + 28}" cy="{Y + BAR // 2}" r="9" fill="#ff5f57"/><circle cx="{X + 58}" cy="{Y + BAR // 2}" r="9" fill="#febc2e"/>
<circle cx="{X + 88}" cy="{Y + BAR // 2}" r="9" fill="#28c840"/>
<rect x="{X + 300}" y="{Y + 13}" width="{WIDE - 600}" height="36" rx="9" fill="#fff"/>
<text x="{W // 2}" y="{Y + 38}" text-anchor="middle" font-family="Helvetica Neue" font-size="20" fill="#333">BALLOONS.SVG</text>
<rect x="{X}" y="{Y + BAR}" width="{WIDE}" height="{HIGH - 14}" fill="#000"/>
<image x="{X}" y="{Y + BAR}" width="{WIDE}" height="{HIGH - 14}" xlink:href="p.png"/></svg>''')
        photo = np.frombuffer(run("ffmpeg", "-v", "error", "-i", "-", "-f", "rawvideo", "-pix_fmt", "rgb24", "-",
                                  input=run("rsvg-convert", d + "/w.svg")), np.uint8).reshape(2 * H, 2 * W, 3)
    paper.save("LS", paper.moving(photo, (.5, .5, 1), (.5, .5, .8), 8), paper.FPS)


if __name__ == "__main__":
    main()
