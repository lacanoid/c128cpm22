#!/usr/bin/env python3
"""playlist.py: build/video/playlist.m3u8 for VLC: the newest cut of each film, in the order one is likely to
watch them (ORDER in films.py). cut.py makes it again after each film."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import describe  # noqa: E402
import films  # noqa: E402


def write():
    newest = {}
    for f in os.listdir(describe.OUT):
        name = describe.film_of(f)[0] if f.endswith(".mp4") else None
        t = os.path.getmtime(os.path.join(describe.OUT, f))
        if name and t > newest.get(name, (0,))[0]:
            newest[name] = t, f
    out = os.path.join(describe.OUT, "playlist.m3u8")
    order = films.ORDER + sorted(set(newest) - set(films.ORDER))        # (one not in ORDER yet: at the end)
    with open(out, "w") as h:
        h.write("#EXTM3U\n#PLAYLIST:New CP/M for Commodore 128\n")
        for name in order:
            if name in newest:
                f = newest[name][1]
                h.write("#EXTINF:%.0f,%s\n%s\n" % (describe.seconds(os.path.join(describe.OUT, f)),
                                                   films.TITLES[name], f))
    return out


if __name__ == "__main__":
    print(os.path.relpath(write()))
