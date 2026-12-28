#!/usr/bin/env python3
"""narrate.py: the lines of narration.txt as build/film/voice/NAME.aiff, by the
Mac's voices. A line that has its file already is left alone."""
import os
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.environ.get("FILMDIR", os.path.join(HERE, "../build/film")), "voice")
VOICES = {"Isha": "Isha (Enhanced)", "Jamie": "Jamie (Premium)"}


def lines():
    with open(os.path.join(HERE, "narration.txt")) as f:
        for line in f:
            if line.strip() and line[0] != "#":
                yield line.rstrip("\n").split(" ", 2)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for name, voice, text in lines():
        f = os.path.join(OUT, name + ".aiff")
        if not os.path.exists(f):
            subprocess.run(["say", "-v", VOICES[voice], "-o", f, text], check=True)
