# The films' scripts

Short films about this CP/M, about two minutes each. The films themselves are
not here, only what makes them: nothing is filmed by hand. A script types and
clicks in VICE, takes the pictures, and puts the voices over them, so a film can
be made again when the programs have changed.

| File | What it is |
| --- | --- |
| [narration.txt](narration.txt) | what is said, film by film |
| [films.py](films.py) | the titles, and each film's scenes: which take, from when to when, which lines |
| [takes.py](takes.py) | what is typed and clicked in each take, and when |
| [data/](data/) | the small files seen on the disks (`b/`: those in drive 9) |
| [record.py](record.py) | records takes: x128 at real speed, driven through VICE's monitor |
| [narrate.py](narrate.py) | speaks the lines, with Kokoro's voices or the Mac's |
| [paper.py](paper.py) | what the printer printed, as photographs of the paper on a desk: the takes UP, UQ, UR (the dots are real, the desk is not) |
| [mac.py](mac.py) | the takes M*: cpm128 (docs/UNIX.md) by its scripts, its own pictures without a window around them; the shell's lines are written by the script |
| [browser.py](browser.py) | the take LS: pictures GSXDRAW and GSXPLOT saved, as .SVG in a browser, from real photographs of its window (build/film/safari*.png) |
| [still.py](still.py) | the take DT: one picture of GSXDRAW in 640 x 400, from cpm128 |
| [screens.py](screens.py) | the first and the last screen, and their tunes |
| [cut.py](cut.py) | puts a film together |
| [describe.py](describe.py) | writes the text for YouTube beside a film: title, description, chapters, links |
| [GUIDE.md](GUIDE.md) | for other projects: how to make such films, and what went wrong with ours |
| [playlist.py](playlist.py) | a playlist for VLC of the newest cut of each film, in a good order to watch |
| [planned.md](planned.md) | scripts of films not made yet |
| [sheet.py](sheet.py) | a take on one sheet of pictures with times, to choose the cuts from |

## Making a film

It needs a Mac, VICE and ffmpeg, and for the voices George and Emma
[Kokoro](https://github.com/thewh1teagle/kokoro-onnx) (free, Apache 2.0): its `model.onnx` and `voices.npz` in
`build/kokoro/`, and `narrate.py` started with the Python that has `kokoro_onnx`, `soundfile` and `numpy`. The films up
to v0.8 have the Mac's own voices Isha (Enhanced) and Jamie (Premium), from System Settings. First the disks, as in [docs/TOOLCHAIN.md](../docs/TOOLCHAIN.md):

```
make system cpm3 cpmimg
python3 films/narrate.py
python3 films/record.py CA PA PB PC
python3 films/screens.py
python3 films/cut.py copy-and-paste
```

The takes M* are made with `mac.py`, not record.py (Python with numpy; `make unix` before).

Take CA is always needed: its low-res picture is behind the first and last
screens. `cut.py -n FILM` only prints the scenes, with those marked that are too
short for their lines. The takes and all that is in between go to `build/film/`,
the films to `build/video/`, with the release
(`RELEASE` in films.py) and the date in the name: `the-desktop-v0.9-2026-12-29.mp4`. Beside each is a `.txt`
for YouTube, from `ABOUT` in films.py; one that is there already is not changed.

- A take runs at the C128's own speed, and a picture gets the time the C128 had,
  not the Mac's: on a busy Mac there are fewer pictures, but the film keeps time.
- A step's time in takes.py is in the C128's seconds, or `+2`: so long after the step before is done, or `r1`: when the
  prompt has waited for a key for so long. `WARP=1 python3 films/record.py TAKE` is a quick try, `PORT=` lets several
  run at once (three or so: on a Mac that is too busy the WiC64 does not answer in time).
- Takes W* are the web: [cbmproxy](https://github.com/lacanoid/cbmproxy) has to run on the same Mac.
- GD needs one's own DR Graph (`DRGRAPH=` its folder): it is not ours to give away. GC opens `data/HOUSE.DRW`, which was
  drawn in GB.
- UD and UF print on VICE's MPS-801; `paper.py` makes the paper of it.
- Takes N*, and TG and XC use a WiC64 in VICE, so they show the Internet of that day.
  Look at them before showing them: some boards print the caller's address.
- The takes QA to QE have programs for other terminals on drive 9: from refs/ (`make refs`), as they came.
- C64 is take KA's disk in a C64, so record KA first.
- The speed comparison (`race`) needs Commodore's CP/M disk, which is not ours to
  give away: put it in `disks/28may87-1.d64`. Both systems run the same program (data/race.asm)
  in the takes RN and RC, and `RACE` in films.py says when each text begins.
