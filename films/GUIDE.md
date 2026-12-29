# How to make films of a Commodore program: a guide for agents

For an agent (or a person) who is to make such films for another project. It says what a film should be, how ours are
made, what to take from here, and what went wrong so that it need not go wrong again. How to run our own tools is in
[README.md](README.md).

A film is made from text files: what is typed, what is said, and what is cut from where. Nothing is edited by hand, so
a film can be made again for each release.

## What a film should be

The rules of the person we make them for:

- **About two minutes, one subject.** An introduction may be longer, three to four minutes.
- **The same first and last screen in all films.** First: the project's name, below it the film's subject, over a picture
  from the program itself. Last: what it is ("Free and open source"), the address of the project, the year in Roman
  numerals (© MMXXVI). Each with a short tune.
- **4:3, cropped to the text**, 1440 x 1080. No wide borders, no window of the emulator.
- **Two voices take turns**, a line or two each, with a pause between the lines (we use 0.75 s). Ours are George and Alice.
- **Short, plain sentences.** Say what one can do with it, and why that is nice. A little humour is welcome. No
  advertising, and nothing that the picture does not show.
- **Only what is true.** Real recordings of the released version, no mock-ups. If something was never tried on the
  real machine, say so. Look at every number in the text again for each release.
- **Clear names**: `SUBJECT-RELEASE-DATE.mp4` (`the-desktop-v0.9-2026-12-29.mp4`). Never overwrite an earlier cut.
- **A text for YouTube beside each film**, `.txt` with the same name: title, two sentences, chapters, links, tags.
- **Films go on YouTube, not on GitHub.** The person uploads them. The scripts and tools are committed, the films are not.
  Links go into the README once the films are online: remind the person of it.

### Which films

- **An introduction**, renewed with every release: what it is, the best ten or fifteen things, where to get it.
- **The changelog as a film**, one for each release: "What is new in 0.9". A short line to each thing, with scenes that the
  other films have already. Make it last.
- **One film for each big feature.** Write down ideas for later ones in a file ([planned.md](planned.md)).
- **Something to compare**: the old way and the new one, on one screen, running at the same time.
- **A picture of its own for each release**, on the first screen. Ours are tarot cards, a new one each time; the old ones
  are kept.

## How it is done

1. **Write the script first**: the lines ([narration.txt](narration.txt): name, voice, text) and beside each the scene that
   shows it. Show it to the person before recording.
2. **Make the voices**, and measure how long each line is. The scenes are cut to the lines, not the other way round.
3. **Record takes** ([takes.py](takes.py), [record.py](record.py)): a take is a list of (time, what is typed or clicked).
   The emulator runs without a window, driven through its remote monitor. Pictures are screenshots, each with the
   machine's own time. A take is longer than needed and is used by several films.
4. **Look at each take** as one sheet of small pictures with their times ([sheet.py](sheet.py)), and choose the cuts there.
5. **Write the scenes** ([films.py](films.py)): take, from, to, which lines, how fast. `cut.py -n FILM` prints the plan
   and says where a scene is too short for its lines.
6. **Cut** ([cut.py](cut.py)), then **look at the film itself**: a sheet with a picture every four seconds, its length,
   its loudness (`ffmpeg -af volumedetect`). An agent cannot hear: say so, and ask the person to listen.
7. **Write the YouTube text** ([describe.py](describe.py)). Chapters: three at least, 10 s or more each, the first at 0:00.

### The voices

[Kokoro](https://github.com/thewh1teagle/kokoro-onnx) (Apache 2.0) runs on the Mac itself and sounds much better than the
Mac's own voices. We use `bm_george` and `bf_alice`, British English, speed 1.0 ([narrate.py](narrate.py)).

- It needs a Python environment with `kokoro-onnx`, `soundfile` and `numpy`, and two files: `model.onnx` (325 MB) and
  `voices.npz` (4 MB). Look for them on this Mac before downloading them; ask before any download.
- Bring all lines to the same loudness; the two voices differ.
- It spells names in its own way. Keep a list of replacements (`CP/M` is said as `C P M`, `Z80` as `Z eighty`), and print
  the phonemes to check: `PHONEMES=1`.
- Play the person two or three samples before speaking a whole script.

### The emulator

- **Without a window**: `SDL_VIDEODRIVER=dummy SDL_MAC_BACKGROUND_APP=1`, else VICE takes the keyboard away from the person
  who works on the same Mac. Start it with `-default`, and never write to the person's own VICE settings.
- **Pictures**: `screenshot "FILE" 2` in the monitor. **Wait for the monitor's prompt after each one.** Without that, the
  next command got mixed into the file's name, pictures were lost and VICE crashed.
- **Time**: the monitor's `sw` gives the machine's cycles. Use those for every picture and every key, never the Mac's
  clock. Then the film keeps time even when the Mac is busy; it only has fewer pictures.
- **Sound**: `-sounddev wav -soundarg FILE` writes it while the program runs, in step with the machine at real speed. Not
  in warp. Remember how much of the file there was at the first picture (`woff` in record.py).
- **Keys**: put them into the keyboard buffer: on a C64 the monitor's `keybuf`. One key about every 0.1 s looks like a
  person typing. A whole program can be loaded in warp and unfilmed; switch warp off before the filming starts.
- **Mouse and joystick**: the monitor cannot move them. Write the positions into the program's own variables.
- **Wait for the program, not for a time**, wherever possible: "two seconds after the last key was read". Times measured
  in warp differ from those at real speed.
- **Ending VICE**: ask it to end (SIGTERM) and wait up to 40 s. It writes the sound and a printed page only then. Its
  monitor's `quit` crashed. On a Mac `x64sc` is a script that starts another program, so the real one has to be ended.
- **Two or three at once, no more**, and look at the Mac's load first (`uptime`): other agents run emulators, too. End only
  those that you started. When VICE does not answer, wait longer before giving up.
- Keep a take that is replaced until the new one was looked at.

### When the program is about sound

Then the machine's sound is the main thing, and the voices come second:

- Record at real speed, and leave those scenes at real speed: a scene that runs faster has no sound.
- Nobody speaks over a sound that is to be heard. Say what comes, let it play, then go on.
- `vol` sets the machine's loudness in a scene: ours is .35 under the voices; alone it can be 1.
- Look at the sound file, since you cannot hear it: is it silent where it should play, does it clip? `ffmpeg` can draw it
  (`showwavespic`), and such a picture is good in a film as well.
- VICE imitates the 6581 or the 8580 (`-sidenginemodel`, `-sidmodel`). Say in the text for YouTube which one is heard.

## What to take from here

Copy `films/` into your own project and change it there; do not change ours. These work for any project: `cut.py`, `films.py`
(with your films), `sheet.py`, `narrate.py`, `describe.py`, `screens.py` (its picture comes from a take, its letters from
a free font).

`record.py` knows a lot about our CP/M: where the keyboard buffer is, the pointer, the disks. What is general in it: `mon`
(a command, and waiting for its answer), `now` (the time), `picture`, `run`. Its branch for `c64` types with `keybuf`; begin with
that one. The crop `c` in cut.py is the C64's screen.

## Before you say that it is done

- The pictures were looked at from the first screen to the last: no empty screens, no mistyped command, no error message.
- Nothing private is seen: no internet address, no name of a person or a folder, no other people's disks or ROMs.
- The lines fit what is seen while they are said.
- File name, length and the YouTube text are right, and the person knows where the film is and what you could not check.
- Films, recordings and voices are in a folder that git ignores, and `make clean` does not delete them.

**Several projects film on this Mac at the same time.** Stop only your own recording: by its process number, or its
monitor's port. `pkill -f "films/record.py OR"` also ends another project's take of that name (it happened).
