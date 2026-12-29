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
| [narrate.py](narrate.py) | speaks the lines with the Mac's voices |
| [screens.py](screens.py) | the first and the last screen, and their tunes |
| [cut.py](cut.py) | puts a film together |
| [describe.py](describe.py) | writes the text for YouTube beside a film: title, description, chapters, links |
| [planned.md](planned.md) | scripts of films not made yet |
| [sheet.py](sheet.py) | a take on one sheet of pictures with times, to choose the cuts from |

## Making a film

It needs a Mac (the voices Isha (Enhanced) and Jamie (Premium), from System
Settings), VICE and ffmpeg. First the disks, as in [docs/TOOLCHAIN.md](../docs/TOOLCHAIN.md):

```
make system cpm3 bdsc cpmimg
python3 films/narrate.py
python3 films/record.py CA PA PB PC
python3 films/screens.py
python3 films/cut.py copy-and-paste
```

Take CA is always needed: its low-res picture is behind the first and last
screens. `cut.py -n FILM` only prints the scenes, with those marked that are too
short for their lines. The takes and all that is in between go to `build/film/`,
the films to `build/video/`, with the release
(`RELEASE` in films.py) and the date in the name: `the-desktop-v0.9-2026-12-29.mp4`. Beside each is a `.txt`
for YouTube, from `ABOUT` in films.py; one that is there already is not changed.

- A take runs at the C128's own speed, and a picture gets the time the C128 had,
  not the Mac's: on a busy Mac there are fewer pictures, but the film keeps time.
- Takes N*, and TG use a WiC64 in VICE, so they show the Internet of that day.
  Look at them before showing them: some boards print the caller's address.
- C64 is take KA's disk in a C64, so record KA first.
- The speed comparison (`race`) needs Commodore's CP/M disk, which is not ours to
  give away. Both systems print the same text with BDOS call 2; the takes go to
  `build/film/race-new` and `race-commodore`, and `RACE` in films.py says when
  each text begins.
