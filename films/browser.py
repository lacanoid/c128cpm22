#!/usr/bin/env python3
"""browser.py: the take LS, pictures our programs saved as .SVG in a real browser, 4 seconds each: balloons and the Amiga (GSXDRAW), a
plot (GSXPLOT's .GEM, saved as .SVG by GSXDRAW). They are photographs of the browser's window, made on a Mac with Cmd-Shift-4,
SPACE and a click: build/film/safari.png, safari-amiga.png, safari-ripple.png, the window as large in each. The files shown are as
the C128's programs wrote them. Only the plain colour behind the window is from here. Needs numpy and ffmpeg."""
import os
import subprocess

import numpy as np

import paper

W, H = 1440 * 2, 1080 * 2
SECONDS = 4


def photo(name):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", f"color=0xb4bac4:s={W}x{H}", "-i",
                          os.path.join(paper.WORK, name + ".png"), "-filter_complex",
                          f"[1:v]scale={W}:{H}:force_original_aspect_ratio=decrease:flags=lanczos[p];[0:v][p]overlay=(W-w)/2:(H-h)/2:format=rgb",
                          "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], check=True, capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(H, W, 3)


def main():
    def frames():
        for name, a, b in ("safari", 1, .965), ("safari-amiga", .965, .93), ("safari-ripple", 1, .965):
            yield from paper.moving(photo(name), (.5, .5, a), (.5, .5, b), SECONDS)
    paper.save("LS", frames(), paper.FPS)


if __name__ == "__main__":
    main()
