#!/usr/bin/env python3
"""narrate.py [NAME...]: the lines of narration.txt as build/film/voice/NAME.aiff
(all, or those named). A line that has its file already is left alone.

Two of the voices are the Mac's, the others Kokoro's (Apache 2.0): that needs
the Python of an environment with kokoro_onnx and soundfile, and in $KOKORO (build/kokoro) model.onnx
and voices.npz. PHONEMES=1 prints how Kokoro will say each line."""
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.environ.get("FILMDIR", os.path.join(HERE, "../build/film")), "voice")
KOKORO = os.environ.get("KOKORO", os.path.join(HERE, "../build/kokoro"))
MAC = {"Isha": "Isha (Enhanced)", "Jamie": "Jamie (Premium)"}
VOICES = {"George": "bm_george", "Alice": "bf_alice"}
SPEED = 1.0
SAY = [(r"CP/M", "C P M"), (r"Z80", "Z eighty"), (r"8502", "eighty-five oh two"), (r"\b128\b", "one twenty-eight"),
       (r"\bF(\d)\b", r"F \1"), (r"\bOPEN\b", "open"), (r"\bDup\b", "Dupp")]


def lines():
    with open(os.path.join(HERE, "narration.txt")) as f:
        for line in f:
            if line.strip() and line[0] != "#":
                yield line.rstrip("\n").split(" ", 2)


def kokoro(jobs):
    import numpy as np
    import onnxruntime as rt
    import soundfile as sf
    from kokoro_onnx import Kokoro
    o = rt.SessionOptions()
    o.intra_op_num_threads = 4
    s = rt.InferenceSession(KOKORO + "/model.onnx", o, providers=["CPUExecutionProvider"])
    s._model_path = KOKORO + "/model.onnx"
    k = Kokoro.from_session(s, KOKORO + "/voices.npz")
    for f, voice, text in jobs:
        for a, b in SAY:
            text = re.sub(a, b, text)
        if os.environ.get("PHONEMES"):
            print(os.path.basename(f), k.tokenizer.phonemize(text, "en-gb"))
        a, rate = k.create(text, voice=VOICES[voice], speed=SPEED, lang="en-gb")
        rms = np.sqrt(np.mean(a[np.abs(a) > .01] ** 2))         # all lines equally loud
        a = a * min(.11 / rms, .9 / np.abs(a).max())
        sf.write(f, a, rate, format="AIFF", subtype="PCM_16")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    jobs = []
    for name, voice, text in lines():
        f = os.path.join(OUT, name + ".aiff")
        if os.path.exists(f) or (sys.argv[1:] and name not in sys.argv[1:]):
            continue
        if voice in MAC:
            subprocess.run(["say", "-v", MAC[voice], "-o", f, text], check=True)
        else:
            jobs.append((f, voice, text))
    if jobs:
        kokoro(jobs)
