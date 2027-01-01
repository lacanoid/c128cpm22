#!/usr/bin/env python3
"""still.py: the take DT, one picture of GSXDRAW in 640 x 400: the houses of take DA, drawn in cpm128 (docs/UNIX.md). VICE's own
screenshots show an interlaced screen doubled. Needs build/cpm128, build/cpm22.d81 (nothing is written to it) and magick."""
import os
import subprocess
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TAKE = os.path.join(os.environ.get("FILMDIR", os.path.join(ROOT, "build/film")), "DT")


def keys(*ks, last=3):
    return [x for k in ks[:-1] for x in (f"key {k}", "wait 1")] + [f"key {ks[-1]}", f"wait {last}"]


def clicks(*at):
    return [x for c, r in at for x in (f"click {c} {r}", "wait 1")]


SCRIPT = [x for t in ("MODE CO80", "MODE MOUSE ON", "USER 2", "GSXDRAW") for x in (f"type {t}\\r", "wait 1")] + ["wait 11"]
SCRIPT += keys("A", "B") + clicks((14, 20), (30, 13)) + keys("C", "Y")                      # the wall
SCRIPT += keys("A", "P") + clicks((11, 13), (22, 7), (33, 13)) + ["rclick 33 13", "wait 2"] + keys("C", "R")    # the roof
SCRIPT += keys("A", "B") + clicks((20, 20), (24, 16)) + keys("C", "B")                      # the door
SCRIPT += keys("A", "D") + clicks((68, 6), (73, 6)) + keys("C", "Y")                        # the sun
SCRIPT += keys("A", "B") + clicks((0, 24), (79, 20)) + keys("C", "G") + keys("E", "B")      # the meadow
SCRIPT += ["drag 9 6 36 21", "wait 4", "send \\x07", "wait 3"] + keys("E", "C")             # one group, a copy
SCRIPT += clicks((22, 20), (48, 20)) + ["wait 4", "rclick 48 20", "wait 3"]
SCRIPT += keys("V", "M", last=6) + keys("V", "6", last=12)                                  # black and white, 640 x 400

with tempfile.TemporaryDirectory() as d:
    png, script = os.path.join(d, "a.png"), os.path.join(d, "s")
    with open(script, "w") as f:
        f.write("\n".join(SCRIPT + [f"png {png}", ""]))
    subprocess.run([ROOT + "/build/cpm128", "-s", script, ROOT + "/build/cpm22.d81"], check=True, stdout=subprocess.DEVNULL)
    os.makedirs(TAKE + "/f", exist_ok=True)
    subprocess.run(["magick", png, "-filter", "box", "-resize", "1920x1600!", "-filter", "triangle", "-resize", "1360x1020!",
                    "-background", "black", "-gravity", "center", "-extent", "1440x1080", TAKE + "/f/00000.png"], check=True)
with open(TAKE + "/times", "w") as f:
    f.writelines(f"00000 {t}.0\n" for t in range(7))
