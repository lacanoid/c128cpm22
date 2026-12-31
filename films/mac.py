#!/usr/bin/env python3
"""mac.py TAKE...: the takes M* of the film about cpm128 (docs/UNIX.md): not VICE but cpm128 itself, by one of its
scripts, each picture put in a window as a terminal on a Mac shows it. The window is drawn here,
what is in the window comes from cpm128, at the speed it had: a compiler is done in one picture.

Then build/film/TAKE/ is as record.py leaves it, for cut.py (crop "p"). Needs numpy, `make unix` and the disks."""
import os
import re
import shutil
import subprocess
import sys
import textwrap
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
BUILD = os.environ.get("CPMBUILD", os.path.join(ROOT, "build"))
WORK = os.environ.get("FILMDIR", os.path.join(ROOT, "build/film"))
MENLO = "/System/Library/Fonts/Menlo.ttc"
W, H, X, Y, BAR = 1440, 1080, 80, 120, 40       # the picture; the window's inside, and its title bar


def raw(args, size, data=None):
    r = subprocess.run(["ffmpeg", "-v", "error", *args, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], input=data,
                       capture_output=True, check=True).stdout
    return np.frombuffer(r, np.uint8).reshape(size)


def letters():
    """Menlo, a cell of 16 x 32: each letter's brightness"""
    text = "".join(map(chr, range(32, 127)))
    with open(WORK + "/letters.txt", "w") as f:
        f.write(text)
    a = raw(["-f", "lavfi", "-i", "color=black:s=1520x32", "-vf",
             f"drawtext=fontfile={MENLO}:textfile={WORK}/letters.txt:expansion=none:fontsize=26:fontcolor=white:x=0:y=1:y_align=font",
             "-frames:v", "1"], (32, 1520, 3))[:, :, 0] / 255
    return {c: a[:, round(i * 15.652):][:, :16] for i, c in enumerate(text)}


class Take:
    def __init__(self, name):
        self.name, self.dir = name, os.path.join(WORK, name)
        if os.path.exists(self.dir):
            os.rename(self.dir, self.dir + time.strftime(".%Y%m%d-%H%M%S"))
        os.makedirs(self.dir + "/f")
        self.script, self.frames, self.t, self.at, self.n = [], [], 1.0, None, 0
        self.lines, self.note, self.disks, self.title = ["$ "], None, [], "c128-cpm22"

    # --- a shell
    def shell(self, t):
        self.frames.append((self.t, list(self.lines), self.at, self.note))
        self.t += t

    def cmd(self, text, *answer, hold=1.0):
        for c in text:
            self.lines[-1] += c
            self.shell(.07)
        self.shell(.5)
        self.lines += [*answer, "$ "] if answer or hold else []
        self.lines = self.lines[-24:]
        self.shell(hold)

    # --- cpm128
    def boot(self, *disks):
        for i, d in enumerate(disks):
            shutil.copy(d, "%s/%d.d81" % (self.dir, i))
        self.disks = ["%s/%d.d81" % (self.dir, i) for i in range(len(disks))]
        self.do("wait 90")

    def do(self, *lines):
        self.script += lines

    def shot(self, t):
        self.script.append("png %s/p%05d.png" % (self.dir, self.n))
        self.frames.append((self.t, self.n, self.at, self.note))
        self.n, self.t = self.n + 1, self.t + t

    def keys(self, text, each=.09):
        """as a person types; \\r too"""
        for c in text:
            self.do("send " + {"\r": "\\r", " ": "\\x20", "\x1b": "\\e", "\\": "\\\\"}.get(c, c), "wait" if c == "\r" else "wait 5")
            self.shot(each if c != "\r" else .35)

    def glide(self, c, r, n=12):
        c0, r0 = self.at or (40, 12)
        for i in range(1, n + 1):
            x, y = c0 + (c - c0) * i / n, r0 + (r - r0) * i / n
            if (round(x), round(y)) != (round(c0), round(r0)) or i == n:
                self.do("move %d %d" % (round(x), round(y)))
            self.at = (x, y)
            self.shot(.045)

    def click(self, what="click", hold=.6):
        self.do("%s %d %d" % (what, *map(round, self.at)))
        self.shot(hold)

    def drag(self, c, r, n=16):
        self.do("down")
        self.shot(.15)
        self.glide(c, r, n)
        self.do("up")
        self.shot(.6)

    # --- the pictures
    def make(self):
        if self.disks:
            with open(self.dir + "/script", "w") as f:
                f.write("\n".join(self.script) + "\n")
            r = subprocess.run([BUILD + "/cpm128", "-s", self.dir + "/script", *self.disks], capture_output=True, text=True)
            if r.returncode:
                raise SystemExit(self.name + ": " + (r.stdout + r.stderr)[-1500:])
        glyphs = letters()
        y, x = np.mgrid[0:H, 0:W]
        desk = np.stack([30 + 50 * x / W, 60 + 50 * y / H, 110 + 60 * (1 - y / H)], -1)
        desk[Y - BAR + 14:Y + 814, X - 8:X + 1288] *= .7                 # the shadow
        desk[Y - BAR:Y, X:X + 1280] = 222
        for i, c in enumerate(((255, 95, 87), (254, 188, 46), (40, 200, 64))):
            desk[(x - X - 26 - i * 28) ** 2 + (y - Y + 20) ** 2 < 81] = c

        def write(p, text, x0, y0, colour, back):
            for i, c in enumerate(text):
                a = glyphs.get(c, glyphs["?"])[:, :, None]
                p[y0:y0 + 32, x0 + i * 16:x0 + i * 16 + 16] = np.array(back) * (1 - a) + np.array(colour) * a
        write(desk, self.title, X + 640 - len(self.title) * 8, Y - 36, (70, 70, 70), (222, 222, 222))
        out = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                                "-i", "-", "-start_number", "0", "-compression_level", "1", self.dir + "/f/%05d.png"],
                               stdin=subprocess.PIPE)
        last = None
        for _, what, _, note in self.frames:
            p = desk.copy()
            if isinstance(what, int):
                if last is None or last[0] != what:
                    last = what, raw(["-i", "%s/p%05d.png" % (self.dir, what)], (400, 640, 3)).repeat(2, 0).repeat(2, 1)
                p[Y:Y + 800, X:X + 1280] = last[1]
            else:
                p[Y:Y + 800, X:X + 1280] = (24, 26, 32)
                for i, line in enumerate(what):
                    write(p, line[:80], X, Y + i * 32, (225, 228, 232), (24, 26, 32))
                p[Y + (len(what) - 1) * 32 + 3:Y + len(what) * 32 - 1, X + len(what[-1][:79]) * 16:][:, :14] = 200
            if note:                                            # a smaller window: the script, and where it is
                lines, now = note
                nx, ny, nw, nh = 760, 640, 620, len(lines) * 34 + 60
                p[ny + 12:ny + nh + 14, nx - 8:nx + nw + 10] *= .4
                p[ny:ny + 36, nx:nx + nw] = 222
                p[ny + 36:ny + nh, nx:nx + nw] = (250, 248, 238)
                write(p, "test.txt", nx + 240, ny + 2, (70, 70, 70), (222, 222, 222))
                for i, line in enumerate(lines):
                    back = (255, 226, 120) if i == now else (250, 248, 238)
                    p[ny + 46 + i * 34:ny + 80 + i * 34, nx:nx + nw] = back
                    write(p, line, nx + 14, ny + 47 + i * 34, (40, 40, 60), back)
            out.stdin.write(np.clip(p, 0, 255).astype(np.uint8).tobytes())
        out.stdin.close()
        if out.wait():
            raise SystemExit("ffmpeg")
        for i in range(self.n):
            os.remove("%s/p%05d.png" % (self.dir, i))
        with open(self.dir + "/times", "w") as f:
            f.write("".join("%05d %.4f\n" % (i, x[0]) for i, x in enumerate(self.frames)))
        print(self.name, len(self.frames), "pictures, %.1f s" % self.t)


def desktop(k, disk=None):
    k.boot(disk or BUILD + "/cpm22.d81")
    k.do("type MODE CO80\\r", "wait")


def ma(k):                                      # the desktop: windows, a file to the trash
    k.title = "cpm128"
    desktop(k)
    k.do("type MODE MOUSE ON\\r", "wait", "type TWDESK\\r", "wait", "move 40 14")
    k.at = (40, 14)
    k.shot(1)
    k.glide(3, 3)
    k.click("dclick", 1.5)
    k.glide(33, 13)
    k.shot(6)


def mb(k):                                      # how it is started
    k.cmd("git clone https://github.com/lacanoid/c128cpm22", "Cloning into 'c128cpm22'...", "Receiving objects: 100%, done.", hold=.8)
    k.cmd("cd c128cpm22", hold=.3)
    k.cmd("make unix", "cc -O2 -Wall -Wno-misleading-indentation -Wno-dangling-else -Wno-parentheses -o ", "build/cpm128 unix/cpm128.c", hold=1)
    k.cmd("build/cpm128 images/cpm22.d81", hold=0)
    k.title = "cpm128"
    k.boot(BUILD + "/cpm22.d81")
    k.at = None
    k.shot(2)
    k.do("type MODE CO80\\r", "wait")
    k.shot(.5)
    k.keys("DIR\r")
    k.shot(4)
    k.keys("SHOW MEM\r")
    k.shot(4)


def mc(k):                                      # a C compiler, at this Mac's speed
    k.title = "cpm128"
    desktop(k, BUILD + "/bdsc.d81")
    k.shot(1)
    k.keys("TYPE HELLO.C\r")
    k.shot(3)
    k.keys("COMPILE HELLO.C")
    k.shot(.6)
    k.keys("\r")
    k.shot(4)
    k.keys("HELLO\r")
    k.shot(4)


def md(k):                                      # the drawing program: a polygon by the mouse
    k.title = "cpm128"
    desktop(k)
    k.do("type MODE MOUSE ON\\r", "wait", "type USER 2\\r", "wait", "send GSXDRAW HARBOUR\\r", "run 30", "move 40 14")
    k.at = (40, 14)
    k.shot(2)
    k.keys("a", 1)
    k.keys("p", 1)
    for c, r in (36, 16), (41, 9), (46, 16):
        k.glide(c, r, 10)
        k.click(hold=.4)
    k.click("rclick", 3)
    k.shot(2)


SCRIPT = ["wait", "type MODE CO80\\r", "type TWDESK\\r", "dclick 3 3", "expect CONFIG.COM", "png desk.png"]


def me(k):                                      # a script, and what it does
    k.title = "build/cpm128 -s test.txt cpm22.d81"
    k.boot(BUILD + "/cpm22.d81")
    for i, line in enumerate(SCRIPT):
        k.note = SCRIPT, i
        if "png" not in line:
            k.do(line)
        k.shot(1.3)
    k.shot(3)


def mf(k):                                      # what it found
    with open(os.path.join(ROOT, "CHANGELOG.md")) as f:
        text = f.read()
    text = text[text.index("### Fixed"):]
    text = re.sub(r"[*`]|^#+ ", "", text[:text.index("\n###", 9)])
    text = [y for x in re.split(r"\n(?=- )|\n\n", text) for y in textwrap.wrap(" ".join(x.split()), 78, subsequent_indent="  ") + [""]][:22]
    k.cmd("less CHANGELOG.md", hold=0)
    k.lines = text + [":"]
    k.shell(7)


def mg(k):                                      # one's own file, there and back
    with open(k.dir + "/idea.txt", "w") as f:
        f.write("Things to try on the 128\r\n\r\n- the new game\r\n- call the BBS\r\n")
    k.lines = ["$ "]
    k.cmd("build/cpmimg cpm22.d81 put idea.txt", "1 file copied in", hold=1)
    k.cmd("build/cpm128 -w cpm22.d81", hold=0)
    k.title = "cpm128"
    d = k.dir + "/x.d81"
    shutil.copy(BUILD + "/cpm22.d81", d)
    subprocess.run([BUILD + "/cpmimg", d, "put", k.dir + "/idea.txt"], check=True, stdout=subprocess.DEVNULL)
    k.boot(d)
    k.do("type MODE CO80\\r", "wait")
    k.shot(.6)
    k.keys("VI IDEA.TXT\r")
    k.shot(1)
    k.keys("Go- feed the cat")
    k.shot(.5)
    k.keys("\x1b")
    k.keys(":wq\r")
    k.shot(1)
    k.lines = ["$ build/cpm128 -w cpm22.d81", "$ "]
    k.cmd("build/cpmimg cpm22.d81 get IDEA.TXT", "1 file copied out", hold=.6)
    k.cmd("cat IDEA.TXT", "Things to try on the 128", "", "- the new game", "- call the BBS", "- feed the cat", hold=4)


TAKES = {"MA": ma, "MB": mb, "MC": mc, "MD": md, "ME": me, "MF": mf, "MG": mg}

if __name__ == "__main__":
    for name in sys.argv[1:]:
        take = Take(name)
        TAKES[name](take)
        take.make()
