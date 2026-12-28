#!/usr/bin/env python3
"""sheet.py TAKE [STEP [FROM TO]]: a picture every STEP seconds (2), each with
its time, on one sheet, build/film/TAKE/sheet.png: to choose the cuts from."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cut  # noqa: E402

take, step, a, b = (sys.argv[1:] + ["2", "0", "1e9"][len(sys.argv) - 2:])[:4]
pics, t0 = [], float(a)
for f, t in cut.times(take):
    if t0 <= t < float(b):
        pics.append((f, t))
        t0 = t + float(step)
pics = pics[:48]
size = "scale=328:218" if take == "C64" else "crop=656:218:104:33,scale=328:218"
fc = "".join(f"[{i}:v]{size},drawtext=fontfile={cut.FONT}:text='{t:.1f}':fontsize=16:"
             f"fontcolor=yellow:box=1:boxcolor=black:x=280:y=2[p{i}];" for i, (_, t) in enumerate(pics))
fc += "".join(f"[p{i}]" for i in range(len(pics))) + f"xstack=inputs={len(pics)}:fill=gray:layout="
fc += "|".join(f"{i % 6 * 332}_{i // 6 * 222}" for i in range(len(pics)))
cut.ffmpeg(*[x for f, _ in pics for x in ("-i", f)], "-filter_complex", fc, os.path.join(cut.WORK, take, "sheet.png"))
