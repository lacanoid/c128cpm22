#!/usr/bin/env python3
"""record.py TAKE...: x128 at its real speed, without a window, driven through
VICE's monitor by the events in takes.py.

Of each take there is then build/film/TAKE/: f/NNNNN.png, the pictures; times,
when each was taken (seconds of the C128's time, so a slow Mac does no harm);
s.wav, the sound, and woff, the time it starts at. Needs `make images` (and the
listings in build/), VICE and free time: a take is as long as it says."""
import os
import re
import shutil
import socket
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import takes  # noqa: E402

BUILD = os.environ.get("CPMBUILD", os.path.join(ROOT, "build"))
WORK = os.environ.get("FILMDIR", os.path.join(ROOT, "build/film"))
X128 = os.environ.get("X128", "/Applications/vice-x86-64-sdl2-3.10/bin/x128")
VICE = os.path.dirname(X128)
PORT = int(os.environ.get("PORT", "6790"))
CLOCK = 985248.0
BTN = 0x21FF                    # bank 0: the buttons, as we want them
CTRL = {"~": "\r", "^E": "\x05", "^D": "\x04", "^S": "\x13", "^X": "\x18", "^[": "\x1b"}


def symbols(name):
    d = {}
    with open(os.path.join(BUILD, name)) as f:
        for line in f:
            for m in re.finditer(r"(?:^|\|)\s*\*?([A-Z][A-Z0-9]*) :\s+([0-9A-F]+) [C-]", line):
                d[m[1]] = int(m[2], 16)
    return d


def data(name):
    return os.path.join(HERE, "data", name)


class Take:
    def __init__(self, name):
        self.name, self.dir = name, os.path.join(WORK, name)
        if os.path.exists(self.dir):            # keep the last one
            os.rename(self.dir, self.dir + time.strftime(".%Y%m%d-%H%M%S"))
        os.makedirs(self.dir + "/f")
        self.disk, self.opts, self.program = self.dir + "/a.d81", ["-reu", "-reusize", "512"], X128
        self.last, self.shots = 0.0, []
        self.setup()

    def put(self, disk, *files):
        subprocess.run([os.path.join(BUILD, "cpmimg"), disk, "put", *files], check=True, stdout=subprocess.DEVNULL)

    def c1541(self, *args):
        subprocess.run([os.path.join(VICE, "c1541"), *args], check=True, stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL)

    def drive9(self):
        """a CP/M disk with some files in drive 9"""
        b = self.dir + "/b.d81"
        subprocess.run([os.path.join(BUILD, "cpmimg"), b, "format"], check=True, stdout=subprocess.DEVNULL)
        self.put(b, *[data("b/" + f) for f in ("CAT.SCR", "LETTER.TXT", "SUNSET.SCR", "TODO.TXT")])
        self.opts += ["-drive9type", "1581", "-9", b]

    def commodore(self, disk):
        """a C64's disk; only LETTER is more than a name"""
        files = [("space invaders", "prg", 83), ("maze runner", "prg", 36), ("hi-scores", "prg", 12),
                 ("letter", "seq", 0), ("budget 1986.dat", "seq", 12), ("sprite editor", "prg", 36)]
        args = ["-format", "my c64 disk,64", "d64", disk]
        for i, (n, t, blocks) in enumerate(files):
            f = "%s/c%d" % (self.dir, i)
            with open(f, "wb") as h:
                h.write(bytes(blocks * 254 - 9) if blocks else
                        b"dear friend,\rthis letter was written on a commodore 64\r"
                        b"and is read here under cp/m 3.\r\ryours, the c128\r")
            args += ["-write", f, "%s,%s" % (n, t[0])]
        self.c1541(*args)

    def setup(self):
        """the machine and its disks, by the take's first letter"""
        n = self.name
        self.sys, img = "cpm22", "cpm22.d81"
        if n == "C64":                          # the disk of take KA, in a C64
            self.sys, self.program = "c64", os.path.join(VICE, "x64sc")
            shutil.copy(os.path.join(WORK, "KA/c.d64"), self.disk[:-3] + "d64")
            self.disk, self.opts = self.disk[:-3] + "d64", ["-drive8type", "1541"]
            return
        if n[0] == "K":
            self.sys, img = "cpm3", "cpm3/cpm3.d81"
        if n[0] == "F":
            img = "bdsc.d81"
        shutil.copy(os.path.join(BUILD, img), self.disk)
        if n == "OB":                           # one file on a disk that does not start
            shutil.copy(os.path.join(BUILD, "cpm22.prg"), self.dir + "/cpm22.prg")
            self.c1541("-format", "one file,01", "d81", self.disk, "-write", self.dir + "/cpm22.prg", "cpm22")
        if n[0] == "K":
            self.commodore(self.dir + "/c.d64")
            self.put(self.disk, data("HELLO.TXT"))
            self.opts += ["-drive9type", "1541", "-9", self.dir + "/c.d64"]
        if n[0] == "N" or n == "TG":            # a WiC64: the real Internet
            self.opts += ["-userportdevice", "23"]
        if n[0] == "D" or n == "CB":
            self.drive9()
        if n[0] == "P" or n == "CD":
            self.put(self.disk, data("NOTE.TXT"), data("LETTER.TXT"))
        if n == "CB":
            self.put(self.disk, data("GREET.TXT"))
        self.opts += ["-80col", "-drive8type", "1581"]

    # --- the monitor
    def mon(self, cmd, wait=.05):
        self.s.sendall((cmd + "\n").encode())
        out, end = b"", time.time() + wait
        while time.time() < end:
            try:
                out += self.s.recv(65536)
                end = time.time() + wait
            except socket.timeout:
                pass
        return out.decode("latin1")

    def now(self):
        t = [int(x) / CLOCK for x in re.findall(r"(?<!\d)(\d{3,10})(?!\d)", self.mon("sw", .012))]
        t = [x for x in t if self.last <= x < self.last + 60]
        if t:
            self.last = t[-1]
            return self.last
        return None

    def read(self, bank, a, n):
        for _ in range(12):
            self.mon("bank " + bank)
            r = []
            for m in re.finditer(r">C:[0-9a-f]{4}\s+((?:[0-9a-f]{2}\s+){1,16})",
                                 self.mon("m %x %x" % (a, a + n - 1), .15)):
                r += [int(x, 16) for x in m[1].split()]
            if len(r) >= n:
                return r[:n]
            time.sleep(.2)
        raise RuntimeError("no answer from the monitor")

    def poke(self, bank, a, *v):
        self.mon("bank " + bank, .008)
        self.mon("> %x %s" % (a, " ".join("%02x" % x for x in v)), .008)

    # --- the C128
    def find(self):
        """where the BIOS keeps its variables"""
        if self.sys == "cpm3":
            self.sym, self.kb = symbols("cpm3/bios0.lst"), "ram00"
            with open(os.path.join(BUILD, "cpm3/cpm3.prg"), "rb") as f:
                p = f.read()
            d = p.index(b"CP/M AREA") - 2 + (p[0] | p[1] << 8) - self.sym["CPMAREA"]
            self.sym = {k: v + d for k, v in self.sym.items()}
        else:
            self.sym, self.kb = symbols("bios.lst"), "ram01"

    def keys(self, text):
        """at once: as many as the buffer takes, then wait"""
        kbuf = self.sym["KBUF"]
        for i in range(0, len(text), 12):
            for _ in range(200):
                h, t = self.read(self.kb, kbuf + 16, 2)
                if h & 15 == t & 15:
                    break
                self.mon("x")
                time.sleep(.1)
            for j, c in enumerate(text[i:i + 12]):
                self.mon("> %x %02x" % (kbuf + (h + j & 15), ord(c)), .02)
            self.mon("> %x %02x" % (kbuf + 16, h + len(text[i:i + 12]) & 15))
            self.mon("x")

    def typekey(self):
        """one key a turn; as a person does, only into an empty buffer"""
        kbuf = self.sym["KBUF"]
        h, t = self.read(self.kb, kbuf + 16, 2)
        if (h & 15 == t & 15) if self.slow else (h + 1 & 15 != t & 15):
            self.mon("> %x %02x" % (kbuf + (h & 15), ord(self.typing[0])), .008)
            self.mon("> %x %02x" % (kbuf + 16, h + 1 & 15), .008)
            self.typing = self.typing[1:]

    def event(self, what, t):
        k, _, v = what.partition(":")
        sym = self.sym
        if k in "kKT" and k:
            for a, b in CTRL.items():
                v = v.replace(a, b)
        if k == "K":
            self.keys(v)
        elif k in ("k", "T"):
            self.typing, self.slow = v, k == "T"
        elif k == "patch":                      # the driver reads its buttons at BTN
            a = sym["MTICK0"]
            m = self.read("ram00", a, 40)
            i = next(i for i in range(36) if m[i:i + 5] == [1, 1, 0xDC, 0xED, 0x78])
            self.poke("ram00", BTN, 0xFF)
            self.poke("ram00", a + i, 0x3A, BTN & 255, BTN >> 8, 0, 0)
        elif k == "kpd":
            m = [0] * 11
            for z in v.split("+"):
                m[int(z, 16) >> 3] |= 1 << (int(z, 16) & 7)
            self.poke("ram00", sym["KSCAN"], 0xC9)
            self.poke("ram00", sym["KMAT"], *m)
            self.poke(self.kb, sym["KIDLE"], 0)
        elif k == "kpu":
            self.poke("ram00", sym["KMAT"], *[0] * 11)
            self.scan = t + .15
        elif k == "m":
            c, r = map(int, v.split(","))
            self.glide = [(c * 4 + 2, r * 8 + 4)]
        elif k == "g":
            c, r, n = map(int, v.split(","))
            x, y = self.pos
            self.glide = [(round(x + (c * 4 + 2 - x) * i / n), round(y + (r * 8 + 4 - y) * i / n))
                          for i in range(1, n + 1)]
        elif k == "b":
            self.poke("ram00", BTN, {"l": 0xEF, "r": 0xFE, "0": 0xFF}[v])
        elif k == "V":
            if self.sys == "c64":
                self.typing = re.findall(r"\\x..|\\.|.", v)
            else:
                self.mon("keybuf " + v)
        elif k in ("w0", "w1"):
            self.mon("warp " + ("on" if k == "w1" else "off"))
        elif k in ("rec", "stop"):
            self.filming = k == "rec"
        elif k == "end":
            self.done = True

    def picture(self, t):
        if not self.shots:
            n = os.path.getsize(self.dir + "/s.wav") - 44
            with open(self.dir + "/s.wav", "rb") as f:
                h = f.read(44)
            if n > 0:                           # else the sound begins now, too
                n /= 2 * h[22] * int.from_bytes(h[24:28], "little")
            with open(self.dir + "/woff", "w") as f:
                f.write(str(t - max(n, 0)))
        self.mon('screenshot "%s/f/%05d.png" 2' % (self.dir, len(self.shots)), .012)
        self.shots.append(t)

    def run(self):
        self.pos, self.glide, self.typing, self.slow, self.scan = (320, 100), [], "", False, 0
        self.filming = self.done = False
        self.sym = {}
        if self.sys != "c64":
            self.find()
        env = dict(os.environ, SDL_VIDEODRIVER="dummy", SDL_MAC_BACKGROUND_APP="1")
        address = "ip4://127.0.0.1:%d" % PORT
        log = open(self.dir + "/vice.log", "w")
        vice = subprocess.Popen([self.program, "-default", "-warp", "-8", self.disk, *self.opts, "-sound",
                                 "-sounddev", "wav", "-soundarg", self.dir + "/s.wav", "-remotemonitor",
                                 "-remotemonitoraddress", address, "-limitcycles", "900000000"],
                                env=env, stdout=log, stderr=subprocess.STDOUT)
        try:
            for _ in range(80):
                time.sleep(.25)
                try:
                    self.s = socket.create_connection(("127.0.0.1", PORT))
                    break
                except OSError:
                    pass
            self.s.settimeout(.01)
            self.mon("x")
            events, typed = list(takes.TAKES[self.name]), 0
            while not self.done:
                t = self.now()
                if t is None:
                    self.mon("x", .01)
                    time.sleep(.05)
                    continue
                if self.glide:
                    x, y = self.pos = self.glide.pop(0)
                    self.poke("ram00", self.sym["MX"], x & 255, x >> 8, y)
                    self.poke("ram00", self.sym["MBUT"] + 1, 1)
                if self.typing and self.sys == "c64":
                    if t - typed > .09:
                        self.mon("keybuf " + self.typing.pop(0), .01)
                        typed = t
                elif self.typing:
                    self.typekey()
                while events and events[0][0] <= t and not self.typing and not self.glide and not self.done:
                    at, what = events.pop(0)
                    if t - at > .15 and self.filming:   # late: all the rest too
                        events = [(a + t - at, w) for a, w in events]
                    self.event(what, t)
                if self.scan and t > self.scan:
                    self.poke("ram00", self.sym["KSCAN"], 0x21)
                    self.scan = 0
                if self.filming:
                    self.picture(t)
                self.mon("x", .004)
                time.sleep(.04 if self.filming else .1)
        finally:
            vice.terminate()
            time.sleep(1)
            vice.kill()
            # (on a Mac, VICE is a script that starts another program)
            subprocess.run(["pkill", "-f", "--", address])
            with open(self.dir + "/times", "w") as f:
                f.write("".join("%05d %.4f\n" % x for x in enumerate(self.shots)))
        print(self.name, len(self.shots), "pictures")


if __name__ == "__main__":
    for take in sys.argv[1:]:
        Take(take).run()
