#!/usr/bin/env python3
"""cut.py [-n] FILM...: a film of films.py from its takes and the voices, 4:3,
to build/video/FILM-RELEASE-DATE.mp4 (never over one that is there), with a text
for YouTube beside it (describe.py). -n only prints
where each scene is, and marks those too short for what is said."""
import concurrent.futures
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import describe  # noqa: E402
import films  # noqa: E402
import playlist  # noqa: E402

WORK = os.environ.get("FILMDIR", os.path.join(HERE, "../build/film"))
OUT = os.environ.get("VIDEODIR", os.path.join(HERE, "../build/video"))
FONT = "/System/Library/Fonts/Supplemental/Arial.ttf"
CODEC = ["-c:v", "libx264", "-crf", "12", "-preset", "veryfast", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
         "-ac", "2"]
PAUSE = .75                     # between two lines
NAME = "New CP/M", "Commodore CP/M"


def crop(w, h, x, y, height=1512):
    """a part of VICE's picture, each dot 3 wide and 7 high, then 4:3"""
    return (f"crop={w}:{h}:{x}:{y},scale={w * 3}:{height}:flags=neighbor,"
            "scale=1440:1080:flags=area,setsar=1")


CROP = {"t": crop(656, 216, 104, 33),           # the text and the row of lights
        "w": crop(656, 216, 120, 33), "b": crop(672, 216, 104, 33),     # 40 columns
        "l": crop(656, 208, 104, 29, 1456),
        # 25 rows, a picture to the edge: with a margin, as players and YouTube round a film's corners
        "f": crop(640, 200, 112, 33, 1400) + ",scale=1360:1020:flags=area,pad=1440:1080:40:30,setsar=1",
        "p": "setsar=1",                        # paper.py's
        "c": "scale=1536:1088:flags=neighbor,scale=1440:1080:flags=area,setsar=1"}      # a C64


def ffmpeg(*args):
    subprocess.run(["ffmpeg", "-v", "error", "-y", *args], check=True)


def seconds(f):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f],
                                capture_output=True, text=True, check=True).stdout)


def times(take):
    r = []
    with open(os.path.join(WORK, take, "times")) as f:
        for line in f:
            n, t = line.split()
            p = os.path.abspath(os.path.join(WORK, take, "f", "%05d.png" % int(n)))
            if (not r or r[-1][1] <= float(t) < r[-1][1] + 30) and os.path.exists(p):
                r.append((p, float(t)))
    return r


def pictures(take, a, b, out, fast=1):
    """a list for ffmpeg: the take's pictures from a to b, each as long as it was there"""
    p = [x for x in times(take) if x[1] < b]
    p = p[max([i for i, x in enumerate(p) if x[1] <= a] or [0]):]
    ends = [t for _, t in p[1:]] + [b]
    with open(out, "w") as f:
        for (png, t), e in zip(p, ends):
            f.write("file '%s'\nduration %.4f\n" % (png, max(e - max(t, a), .001) / fast))
        f.write("file '%s'\n" % p[-1][0])


def scene(out, take, a, b, crop="t", fast=1, vol=.35):
    n = (b - a) / fast
    pictures(take, a, b, out + ".txt", fast)
    wav = os.path.join(WORK, take, "s.wav")
    if fast == 1 and vol and os.path.exists(wav) and os.path.getsize(wav) > 1000:    # (none in warp)
        with open(os.path.join(WORK, take, "woff")) as f:
            sound = ["-ss", str(max(a - float(f.read()), 0)), "-t", str(n), "-i", os.path.join(WORK, take, "s.wav")]
    else:
        sound = ["-f", "lavfi", "-t", str(n), "-i", "anullsrc=r=48000:cl=stereo"]
    ffmpeg("-f", "concat", "-safe", "0", "-i", out + ".txt", *sound, "-map", "0:v", "-map", "1:a",
           "-vf", f"fps=30,format=rgb24,{CROP[crop]},format=yuv420p,tpad=stop_mode=clone:stop_duration=1",
           "-af", f"volume={vol},afade=t=in:d=0.05,afade=t=out:st={max(n - .1, 0):.2f}:d=0.1,apad",
           "-t", f"{n:.3f}", *CODEC, out)


def race(out, n):
    """our screen over Commodore's, the same text from its first letter on"""
    for i, (take, a) in enumerate((films.RACE[0], films.RACE[1])):
        pictures(take, a, a + n, f"{out}.{i}.txt")
    half = ("fps=30,format=rgb24,crop=640:208:112:39,scale=1920:1456:flags=neighbor,scale=704:528:flags=area,"
            "setsar=1,tpad=stop_mode=clone:stop_duration=1")

    def text(s, colour, size, y):
        return f"drawtext=fontfile={FONT}:text='{s}':fontsize={size}:fontcolor={colour}:x=728+(712-tw)/2:y={y}"
    ffmpeg("-f", "concat", "-safe", "0", "-i", out + ".0.txt", "-f", "concat", "-safe", "0", "-i", out + ".1.txt",
           "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-f", "lavfi", "-i", "color=black:s=1440x1080:r=30",
           "-filter_complex", f"[0:v]{half}[a];[1:v]{half}[b];[3:v][a]overlay=6:6[c];[c][b]overlay=6:546," + ",".join([
               text(NAME[0], "0x55ffff", 84, 190), text("1300 characters a second", "white", 44, 300),
               text(NAME[1], "0xff55ff", 72, 730), text("260 characters a second", "white", 44, 840),
               "drawbox=x=0:y=538:w=1440:h=4:color=0x555555:t=fill"]) + ",format=yuv420p[v]",
           "-map", "[v]", "-map", "2:a", "-t", f"{n:.3f}", *CODEC, out)


def film(name, dry):
    first, last = (os.path.join(WORK, "screens", x) for x in (f"first_{name}.mp4", "last.mp4"))
    parts, jobs, voices, at = [first], [], [], seconds(first)
    print(name)
    for i, (take, a, b, said, *opt) in enumerate(films.FILMS[name]):
        opt, out = opt[0] if opt else {}, os.path.join(WORK, "scenes", f"{name}_{i}.mp4")
        n, t = (b - a) / opt.get("fast", 1), .4
        for v in said:
            v, t0 = v if isinstance(v, tuple) else (v, 0)
            t, f = max(t, t0), os.path.join(WORK, "voice", v + ".aiff")
            voices.append((f, at + t))
            t += seconds(f) + PAUSE
        print(f"  {take:4} {at:6.1f}-{at + n:5.1f}, said until {t - PAUSE:.1f} of {n:.1f}" +
              ("  <- too short" if t - PAUSE > n + .3 else ""))
        jobs.append((race, (out, n), {}) if take == "race" else (scene, (out, take, a, b), opt))
        parts.append(out)
        at += n
    print("  %.1f s" % (at + seconds(last)))
    if dry:
        return
    parts.append(last)
    os.makedirs(os.path.join(WORK, "scenes"), exist_ok=True)
    os.makedirs(OUT, exist_ok=True)
    with concurrent.futures.ThreadPoolExecutor(3) as ex:
        for r in [ex.submit(f, *a, **k) for f, a, k in jobs]:
            r.result()
    k = len(parts)
    fc = "".join(f"[{i}:v]setsar=1[p{i}];" for i in range(k)) + "".join(f"[p{i}][{i}:a]" for i in range(k))
    fc += f"concat=n={k}:v=1:a=1[v][c];"
    for i, (_, t) in enumerate(voices):
        fc += f"[{k + i}:a]aresample=48000,aformat=channel_layouts=stereo,adelay={int(t * 1000)}:all=1[v{i}];"
    fc += "[c]" + "".join(f"[v{i}]" for i in range(len(voices)))
    fc += f"amix=inputs={len(voices) + 1}:normalize=0:duration=first,alimiter=limit=0.9[a]"
    out = os.path.join(OUT, name + "-" + films.RELEASE + time.strftime("-%Y-%m-%d.mp4"))
    if os.path.exists(out):
        out = out[:-4] + time.strftime("-%H%M%S.mp4")
    ffmpeg(*[x for p in parts + [f for f, _ in voices] for x in ("-i", p)], "-filter_complex", fc, "-map", "[v]",
           "-map", "[a]", "-c:v", "libx264", "-crf", "18", "-preset", "medium", "-pix_fmt", "yuv420p", "-c:a", "aac",
           "-b:a", "192k", "-movflags", "+faststart", "-f", "mp4", out + ".part")
    os.rename(out + ".part", out)       # (another cut.py may be reading the folder for the playlist)
    print(" ", os.path.relpath(out), os.path.relpath(describe.describe(out)))
    playlist.write()


if __name__ == "__main__":
    for x in sys.argv[1:]:
        if x != "-n":
            film(x, "-n" in sys.argv)
