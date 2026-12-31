#!/usr/bin/env python3
"""describe.py [FILM.mp4 ...]: a text for YouTube beside each film (FILM.txt):
its title, description, chapters, links and tags. Without names: for all films
in build/video that have none yet. cut.py makes it for each new film.

The chapters come from films.py, so a film cut from older scenes (its length
is another) gets none. A text that is there is left alone: it may have been
changed by hand. YouTube wants chapters of 10 s or more, three at least, the
first at 0:00, and no < or > in the text."""
import glob
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import films  # noqa: E402

OUT = os.environ.get("VIDEODIR", os.path.join(HERE, "../build/video"))
FIRST, LAST = 4.6, 7            # the first and the last screen (screens.py)
REPO = "https://github.com/lacanoid/c128cpm22"
TAGS = "#Commodore128 #CPM #C128 #retrocomputing #8bit"


def seconds(f):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f],
                                capture_output=True, text=True, check=True).stdout)


def chapters(film):
    """(start, name) of each chapter, and the film's length"""
    starts, at = [], FIRST
    for _, a, b, _, *opt in films.FILMS[film]:
        starts.append(at)
        at += (b - a) / (opt[0] if opt else {}).get("fast", 1)
    r = [(starts[i] if i else 0, name) for i, name in films.ABOUT[film][1]]
    ends = [t for t, _ in r[1:]] + [at + LAST]
    if len(r) < 3 or any(e - t < 10 for (t, _), e in zip(r, ends)):
        raise SystemExit(f"{film}: YouTube needs three chapters or more, each 10 s or longer")
    return r, at + LAST


def film_of(path):
    """(film, release) of a file's name; the first films have no release in it"""
    m = re.fullmatch(r"(?:(\d{4}-\d\d-\d\d)-)?(.+?)(?:-(v\d+\.\d+))?(?:-(\d{4}-\d\d-\d\d))?(?:-long|-\d+)?\.mp4",
                     os.path.basename(path))
    return (m[2], m[3] or "v0.8") if m and m[2] in films.ABOUT else (None, None)


def describe(path, release=None):
    film, r = film_of(path)
    out = path[:-4] + ".txt"
    if not film or os.path.exists(out):
        return None
    release = release or r
    marks, length = chapters(film)
    text = [f"{films.TITLES[film]} - New CP/M for Commodore 128", "", films.ABOUT[film][0], ""]
    if abs(length - seconds(path)) < .5:
        text += ["%d:%02d %s" % (*divmod(int(t), 60), name) for t, name in marks] + [""]
    text += ["Free and open source, with disk images to download:", REPO, "",
             f"This is release {release}: {REPO}/releases/tag/{release}",
             films.SEEN.get(film, "Filmed in VICE, the Commodore emulator: https://vice-emu.sourceforge.io"), "", TAGS, ""]
    text = "\n".join(text)
    assert "<" not in text and ">" not in text and len(text) < 5000 and len(text.split("\n")[0]) <= 100
    with open(out, "w") as f:
        f.write(text)
    return out


if __name__ == "__main__":
    for p in sys.argv[1:] or sorted(glob.glob(os.path.join(OUT, "*.mp4"))):
        o = describe(p)
        if o:
            print(os.path.relpath(o))
