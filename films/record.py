#!/usr/bin/env python3
"""record.py TAKE...: x128 at its real speed, without a window, driven through
VICE's monitor by the events in takes.py.

Of each take there is then build/film/TAKE/: f/NNNNN.png, the pictures; times,
when each was taken (seconds of the C128's time, so a slow Mac does no harm);
s.wav, the sound, and woff, the time it starts at. Needs `make images` (and the
listings in build/), VICE and free time: a take is as long as it says."""
import glob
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


def amstrad():
    """windows and colours with the codes of Amstrad's CP/M Plus; zeros are the pauses"""
    blue, red, green, black = 3, 12, 48, 0
    white, yellow = blue + red + green, red + green

    def e(*v):
        return b"\x1b" + bytes(ord(x) if isinstance(x, str) else x + 32 for x in v)

    def window(top, left, rows, cols, ink, *text):              # inverse letters: a box in their colour
        r = e("X", top, left, rows - 1, cols - 1) + e("b", ink) + b"\x1bp\x1bE"
        for i, t in enumerate(text):
            r += e("Y", i + 1, 2)
            for c in t.encode():
                r += bytes([c]) + bytes(12)
        return r + b"\x1bq" + bytes(500)
    r = e("X", 0, 0, 23, 79) + e("c", black) + b"\x1bE" + e("b", white) + e("Y", 0, 2) + b"Amstrad CP/M Plus"
    r += window(3, 5, 7, 34, yellow, "This is a window.", "", "The Amstrad had them", "in its CP/M, in 1985.")
    r += window(8, 30, 7, 40, red, "And another, on top.", "", "Each has its own size,", "and its own colour.")
    r += window(14, 12, 6, 44, green, "The codes are Amstrad's.", "", "The computer is a Commodore.")
    return r + bytes(2500) + e("X", 0, 0, 23, 79) + e("b", white) + e("c", 0) + e("Y", 22, 0) + b"\x1a"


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

    def others(self):
        """drive 9: programs as they came, for a VT100 and an Amstrad (refs/, `make refs`), and a text with its codes"""
        def ref(name):
            return glob.glob(os.path.join(ROOT, "refs/*/**", name), recursive=True)[0]
        b, d = self.dir + "/b.d81", self.dir + "/q/"
        os.makedirs(d)
        for f, to in (("cpmtris.com", "TRIS.COM"), ("TE_CPC3.COM", "CPCEDIT.COM"), ("TE_ANSI.COM", "VTEDIT.COM")):
            shutil.copy(ref(f), d + to)
        shutil.copy(data("AMSTRAD.TXT"), d)
        with open(d + "WINDOWS.CPC", "wb") as f:
            f.write(amstrad())
        subprocess.run([os.path.join(BUILD, "cpmimg"), b, "format"], check=True, stdout=subprocess.DEVNULL)
        self.put(b, *[d + f for f in sorted(os.listdir(d))])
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
        if n[0] == "R":                         # the speed comparison: the same program on both systems
            b = os.path.join(ROOT, "tools/bin/")
            env = dict(os.environ, AS_MSGPATH=b)
            subprocess.run([b + "asl", "-q", "-o", self.dir + "/race.p", data("race.asm")], check=True, env=env)
            subprocess.run([b + "p2bin", "-q", "-r", "$100-$1fff", self.dir + "/race.p", self.dir + "/race.com"],
                           check=True, env=env)
        if n == "RC":                           # Commodore's CP/M 3, its 28 May 87 disk: one's own
            self.sys, self.disk = "other", self.dir + "/a.d64"
            shutil.copy(os.path.join(ROOT, "disks/28may87-1.d64"), self.disk)
            with open(self.dir + "/profile.sub", "w") as f:
                f.write("RACE\r\n\x1a")
            for x in ("race.com", "profile.sub"):
                subprocess.run([sys.executable, os.path.join(ROOT, "tools/cpm3d64.py"), self.disk, "put", x.upper(),
                                self.dir + "/" + x], check=True)
            self.opts += ["-80col", "-drive8type", "1571"]
            return
        if n[0] == "K":
            self.sys, img = "cpm3", "cpm3/cpm3.d81"
        if n[0] == "L":                         # what is new in 0.11, on CP/M 3; in drive 9 pictures too large for its disk
            self.sys, img = "cpm3", "cpm3/cpm3.d81"
        if n[0] == "F":
            img = "bdsc.d81"
        if n == "XR":
            img = "diag.d81"
        shutil.copy(os.path.join(BUILD, img), self.disk)
        if n == "RN":
            self.put(self.disk, self.dir + "/race.com")
        if n in ("OI", "OB"):                   # OI fills the REU (REU INSTALL), OB starts from it
            if n == "OB":
                shutil.copy(os.path.join(WORK, "OI/m.reu"), self.dir + "/m.reu")
            self.opts = ["-reu", "-reusize", "2048", "-reuimagerw", "-reuimage", self.dir + "/m.reu"]
        if n == "OB":                           # one file on a disk that does not start
            shutil.copy(os.path.join(BUILD, "cpm22.prg"), self.dir + "/cpm22.prg")
            self.c1541("-format", "one file,01", "d81", self.disk, "-write", self.dir + "/cpm22.prg", "cpm22")
        if n[0] == "K":
            self.commodore(self.dir + "/c.d64")
            self.put(self.disk, data("HELLO.TXT"))
            self.opts += ["-drive9type", "1541", "-9", self.dir + "/c.d64"]
        if n[0] in "NW" or n in ("TG", "XC"):           # a WiC64: the real Internet (W: with cbmproxy running)
            self.opts += ["-userportdevice", "23"]
        if n == "GC":                           # a picture for GSXDRAW
            self.drive9()
            self.put(self.dir + "/b.d81", data("HOUSE.DRW"))
        if n == "GD":                           # DR Graph, a copy of one's own
            b, own = self.dir + "/b.d81", os.environ.get("DRGRAPH", os.path.join(ROOT, "disks/gsx/drgraph80/files"))
            os.makedirs(self.dir + "/g")
            for f in os.listdir(own):
                shutil.copy(os.path.join(own, f), os.path.join(self.dir, "g", f.replace("GRAPH.CPM", "GRAPH.COM")))
            for f in ("SPEED", "MEMORY", "DAYS"):
                shutil.copy(os.path.join(ROOT, "src/gsx/graphs", f), self.dir + "/g")
            shutil.copy(os.path.join(BUILD, "ddc128.prl"), self.dir + "/g/DDC128.PRL")
            with open(self.dir + "/g/ASSIGN.SYS", "w", newline="") as f:
                f.write("01 @:DDC128\r\n11 @:DDC128\r\n\x1a")
            subprocess.run([os.path.join(BUILD, "cpmimg"), b, "format"], check=True, stdout=subprocess.DEVNULL)
            self.put(b, *[os.path.join(self.dir, "g", f) for f in sorted(os.listdir(self.dir + "/g"))])
            self.opts += ["-drive9type", "1581", "-9", b]
        if n[0] == "L":
            self.drive9()
            self.put(self.dir + "/b.d81", "-u", "2", os.path.join(BUILD, "AMIGA.DRW"))
        if n[0] == "D" or n == "CB":
            self.drive9()
        if n[0] == "Q":
            self.others()
        if n in ("XA", "XC"):                   # straight to the desktop; the clock from the Internet
            f = self.dir + "/CONFIG.INI"
            with open(f, "w", newline="") as o:
                o.write("[DISPLAY]\r\nSCREEN=CO80\r\nLIGHTS=ON\r\n" +
                        ("SHELL=TWDESK\r\n" if n == "XA" else "[CLOCK]\r\nSET=NET\r\n"))
            subprocess.run([os.path.join(BUILD, "cpmimg"), self.disk, "era", "14:CONFIG.INI"], check=True)
            self.put(self.disk, "-u", "14", f)
        if n[0] == "S":                         # an example of each kind; CWORDLE in 40 columns
            f = self.dir + "/CONFIG.INI"
            with open(os.path.join(ROOT, "src/help/config.ini")) as h, open(f, "w", newline="") as o:
                o.write(h.read().replace("; CWORDLE=", "CWORDLE=").replace("\r", "").replace("\n", "\r\n"))
            subprocess.run([os.path.join(BUILD, "cpmimg"), self.disk, "era", "14:CONFIG.INI"], check=True)
            self.put(self.disk, "-u", "14", f)
            self.put(self.disk, data("HELLO.ASM"))
        if n[0] == "U":                         # DUP: another disk; the printer
            self.opts[2] = "2048"               # (M: 1024K, for one round with one drive)
            self.c1541("-format", "old disk,01", "d81", self.dir + "/new.d81")
            if n == "UE":
                shutil.copy(self.disk, self.dir + "/new.d81")
            if n in ("UA", "UE"):
                self.opts += ["-drive9type", "1581", "-9", self.dir + "/new.d81"]
            if n == "UC":
                self.commodore(self.dir + "/c.d64")
                self.opts += ["-drive9type", "1541", "-9", self.dir + "/c.d64"]
            if n in ("UD", "UF"):               # (written as VICE ends: a page as a picture)
                self.opts += ["-busdevice4", "-devicebackend4", "1", "-pr4drv", "mps801", "-pr4output", "graphics",
                              "-pr4txtdev", "0", "-prtxtdev1", self.dir + "/paper"]
        if n[0] in "PS" or n == "CD":
            self.put(self.disk, data("NOTE.TXT"), (data("SHORT.TXT") if n[0] == "S" else data("LETTER.TXT")) + "=LETTER.TXT")
        if n == "CB":
            self.put(self.disk, data("GREET.TXT"))
        if n == "WE":
            self.put(self.disk, data("HOW.TXT"))
        self.opts += ["-80col", "-drive8type", "1581"]

    # --- the monitor
    def mon(self, cmd, wait=.05, until=None):
        self.s.sendall((cmd + "\n").encode())
        out, end = b"", time.time() + wait
        while time.time() < end:
            try:
                out += self.s.recv(65536)
                end = time.time() + wait
                if until and re.search(until, out):
                    break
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
        for i in range(40):                     # (a busy Mac: VICE may take a while)
            self.mon("bank " + bank, .01)
            r = []
            for m in re.finditer(r">C:[0-9a-f]{4}\s+((?:[0-9a-f]{2}\s+){1,16})",
                                 self.mon("m %x %x" % (a, a + n - 1), .15,
                                          rb"(?s)>C:%04x.*\n\(C:" % (a + (n - 1 & ~15)))):
                r += [int(x, 16) for x in m[1].split()]
            if len(r) >= n:
                return r[:n]
            time.sleep(min(.2 + i * .1, 2))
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

    def empty(self):
        """has the program taken all the keys?"""
        h, t = self.read(self.kb, self.sym["KBUF"] + 16, 2)
        return h & 15 == t & 15

    def typekey(self):
        """one key a turn; as a person does, only into an empty buffer"""
        kbuf = self.sym["KBUF"]
        h, t = self.read(self.kb, kbuf + 16, 2)
        if (h & 15 == t & 15) if self.slow else (h + 1 & 15 != t & 15):
            self.mon("> %x %02x" % (kbuf + (h & 15), ord(self.typing[0])), .008)
            self.mon("> %x %02x" % (kbuf + 16, h + 1 & 15), .008)
            self.typing = self.typing[1:]

    def solitaire(self):
        """TWSOL: a game that can be won, as keys: the cards are read from its memory, and played by its test's player"""
        import types
        sys.path.insert(0, os.path.join(ROOT, "tests"))
        import test_twsol as sol
        at = symbols("twsol.lst")
        for _ in range(40):
            self.mon("x", .3)
            count = self.read("ram01", at["COUNT"], 13)
            m = self.read("ram01", at["CARDS"], 32 * 13)
            cards = [tuple(m[32 * p:][:count[p]]) for p in range(13)]
            hidden = tuple(self.read("ram01", at["HIDDEN"], 13))
            found = sol.Twsol.win(types.SimpleNamespace(go=lambda s: (cards, hidden)), b"", False)
            if found:
                g = sol.Game(cards, hidden)
                for step in found[2]:
                    g.do(step)
                print(self.name, len(found[2]), "moves,", len(g.keys), "keys")
                return [("+.5", "k:" + g.keys.decode("latin1"))]
            self.keys("n")
            time.sleep(2)
        raise RuntimeError("no game could be won")

    def mines(self):
        """TWMINES, small, after its first square: clicks on all that is clear, two flags on the way"""
        at, r = symbols("twmines.lst")["FIELD"], []
        f = self.read("ram01", at, 32 * 11)
        shut = {(y, x) for y in range(1, 10) for x in range(1, 10) if not f[32 * y + x] & 0x40}
        bad = {p for p in shut if f[32 * p[0] + p[1]] & 0x80}
        clear, here, flags = shut - bad, (5, 5), 2

        def near(p):
            return [(p[0] + i, p[1] + k) for i in (-1, 0, 1) for k in (-1, 0, 1) if i or k]
        while clear:
            p = min(clear, key=lambda q: (abs(q[0] - here[0]) + abs(q[1] - here[1]), q))
            todo = [p]
            b = [q for q in near(p) if q in bad and q not in shut - bad]
            if flags and b:
                flags -= 1
                bad.discard(b[0])
                r += [("+.15", "g:%d,%d,6" % (29 + 2 * b[0][1], 8 + b[0][0])), ("+.15", "b:r"), ("+.2", "b:0")]
            r += [("+.15", "g:%d,%d,6" % (29 + 2 * p[1], 8 + p[0])), ("+.15", "b:l"), ("+.2", "b:0")]
            here = p
            while todo:                         # what opens with it
                q = todo.pop()
                if q in clear:
                    clear.discard(q)
                    if not f[32 * q[0] + q[1]] & 15:
                        todo += near(q)
        return r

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
            self.up = t + .2                    # let go soon, or it repeats
        elif k == "kpu":
            self.up = 0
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
        elif k == "disk":
            d, f = v.split(",")
            self.mon('attach "%s/%s" %s' % (self.dir, f, d))
        elif k == "b":
            self.poke("ram00", BTN, {"l": 0xEF, "r": 0xFE, "0": 0xFF}[v])
        elif k == "V":
            if self.sys == "c64":
                self.typing = re.findall(r"\\x..|\\.|.", v)
            else:
                self.mon("keybuf " + v)
        elif k in ("w0", "w1"):
            self.warp = k == "w1"
            self.mon("warp " + ("on" if k == "w1" else "off"))
        elif k in ("rec", "stop"):
            self.filming = k == "rec" and not os.environ.get("NOPICTURES")      # (only the printer's page)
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
        # (the next command too soon garbles the file's name in VICE, which then crashes now and then)
        self.mon('screenshot "%s/f/%05d.png" 2' % (self.dir, len(self.shots)), .1, rb"\(C:")
        self.shots.append(t)

    def run(self):
        self.pos, self.glide, self.typing, self.slow, self.scan = (320, 100), [], "", False, 0
        self.up = 0
        self.filming = self.done = self.warp = False
        self.sym = {}
        if self.sys not in ("c64", "other"):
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
            events, typed, since, still, look = list(takes.TAKES[self.name]), 0, 0, 0, 0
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
                # a time as "+2": so long after the step before is done (its keys read, the pointer there);
                # "r2": after the program has waited for a key for so long (CP/M 2.2's KWAIT)
                if self.typing or self.glide:
                    since = still = t
                if events and isinstance(events[0][0], str) and t - look > .25:
                    look = t
                    a, w = events[0]
                    if a[0] == "r":
                        if self.read("ram00", 0xFD07, 1)[0] or not self.empty():
                            still = t
                        ready = t - max(still, since) >= float(a[1:])
                    else:
                        if not self.empty():
                            since = t
                        ready = t - since >= float(a[1:])
                    if ready:
                        events[0] = (t, w)
                while events and not isinstance(events[0][0], str) and events[0][0] <= t \
                        and not self.typing and not self.glide and not self.done:
                    at, what = events.pop(0)
                    if t - at > .15 and self.filming:   # late: all the rest too
                        events = [(a if isinstance(a, str) else a + t - at, w) for a, w in events]
                    events[0:0] = getattr(self, what)() if what in ("solitaire", "mines") else self.event(what, t) or []
                    since = still = t
                if self.up and t > self.up:
                    self.event("kpu:", t)
                if self.scan and t > self.scan:
                    self.poke("ram00", self.sym["KSCAN"], 0x21)
                    self.scan = 0
                # in warp fewer pictures: VICE crashes now and then as it takes one
                if self.filming and (not self.warp or not self.shots or t - self.shots[-1] > .4):
                    self.picture(t)
                self.mon("x", .004)
                time.sleep(.04 if self.filming else .1)
        finally:
            # The address finds VICE itself: on a Mac, `vice` is a script that starts it. Asked to end, it writes the
            # sound and the printer's page, which takes a while on a busy Mac (its monitor's `quit` crashes it)
            subprocess.run(["pkill", "-f", "--", address])
            for _ in range(80):
                if subprocess.run(["pgrep", "-f", "--", address], capture_output=True).returncode:
                    break
                time.sleep(.5)
            else:
                subprocess.run(["pkill", "-9", "-f", "--", address])
            vice.kill()
            with open(self.dir + "/times", "w") as f:
                f.write("".join("%05d %.4f\n" % x for x in enumerate(self.shots)
                                if os.path.exists("%s/f/%05d.png" % (self.dir, x[0]))))     # (VICE misses one now and then)
        print(self.name, len(self.shots), "pictures")


if __name__ == "__main__":
    if os.environ.get("WARP"):                  # a quick try, to find the times
        for k, v in takes.TAKES.items():
            takes.TAKES[k] = [(t, w) for t, w in v if w != "w0"]
    for take in sys.argv[1:]:
        for _ in range(4):                      # VICE 3.10 crashes in "screenshot" now and then
            try:
                Take(take).run()
                break
            except OSError as e:
                print(take, "VICE ended:", e)
