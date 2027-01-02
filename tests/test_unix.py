"""unix/cpm128: our disks booted on this computer (docs/UNIX.md). The Z80 against z80run.c's, then the real CP/M
2.2 and 3 with keys and the mouse. build/cpm22.d81 and build/cpm3/cpm3.d81, or the images in images/."""
import base64
import fcntl
import glob
import os
import pty
import random
import re
import select
import shutil
import struct
import subprocess
import tempfile
import termios
import time
import unittest
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
TOP = os.path.dirname(HERE)
RUN = os.path.join(TOP, "build", "cpm128")


def image(built, kept):
    p = os.path.join(TOP, "build", built)
    return p if os.path.exists(p) else os.path.join(TOP, "images", kept)


def read(name):
    with open(name, "rb") as f:
        return f.read()


def tek_spot(x, y):
    """our column and row for a place on the Tektronix's tube"""
    return x * 5 >> 3, 199 - (199 if y >= 776 else (y >> 2) + (y >> 7))


def tek_line(want, a, b, kind=0xFF):
    (x, y), (u, v) = sorted((tek_spot(*a), tek_spot(*b)), key=lambda t: t[0])
    if x == u and tek_spot(*a) != (x, y):
        y, v = v, y
    wide, rows, step = u - x, abs(v - y), 1 if v >= y else -1
    major, minor = max(wide, rows), min(wide, rows)
    e = major >> 1
    for i in range(major + 1):
        if kind >> (7 - i % 8) & 1:
            want[y][x] = 1
        e -= minor
        turn = e < 0
        if turn:
            e += major
        if wide >= rows:
            x, y = x + 1, y + step * turn
        else:
            x, y = x + turn, y + step


def tek_page(data):
    """what whole places after GS, line types and text at a place draw: the lines' spots, and (column, row, letters) of each text"""
    want, texts, kind, at = [bytearray(640) for _ in range(200)], [], 0xFF, None
    dark, i = True, data.index(b"\x1b\x0c") + 2
    while i < len(data):
        c = data[i]
        i += 1
        if c == 29:
            dark = True
        elif c == 27:
            c = data[i]
            i += 1
            if c == 91:
                while data[i] < 64:
                    i += 1
                i += 1
            elif c >= 96:
                kind = (0xFF, 0xAA, 0xE4, 0xCC, 0xFC, 0xFF, 0xFF, 0xFF)[c & 7]
        elif c == 31:
            n = i
            while n < len(data) and data[n] >= 32:
                n += 1
            texts.append(tek_spot(*at) + (n - i,))
            i = n
        elif c >= 32:
            y, x = (c & 31) << 5 | data[i] & 31, (data[i + 1] & 31) << 5 | data[i + 2] & 31
            i += 3
            if not dark:
                tek_line(want, at, (x, y), kind)
            at, dark = (x, y), False
    return want, texts


def lit(name):
    """cpm128's picture as 200 rows of 640 spots"""
    png, i, idat = read(name), 8, b""
    while i < len(png):
        n = int.from_bytes(png[i:i + 4], "big")
        if png[i + 4:i + 8] == b"IDAT":
            idat += png[i + 8:i + 8 + n]
        i += n + 12
    rows = zlib.decompress(idat)
    size = len(rows) // 400
    assert size == 1 + 320                                      # two points a byte
    out = []
    for y in range(200):
        row = rows[y * 2 * size:][:size]
        assert row[0] == 0
        out.append(bytearray(int(row[1 + (x >> 1)] >> (4 - 4 * (x & 1)) & 15 != 0) for x in range(640)))
    return out


class Unix(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir)

    def script(self, text, *args):
        r = subprocess.run([RUN, "-s", "-", *args], input=text, capture_output=True, text=True, timeout=120)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return r.stdout

    def test_z80(self):
        """20,000 random instructions: both our Z80s end in the same state"""
        out = []
        for flags in ["-DOLD"], []:
            exe = os.path.join(self.dir, "z" + str(len(flags)))
            subprocess.run(["cc", "-O2", "-w", *flags, "-o", exe, os.path.join(HERE, "z80cmp.c")], check=True)
            out.append(subprocess.run([exe, "20000"], capture_output=True, text=True).stdout.split("\n"))
        self.assertEqual(len(out[0]), len(out[1]))
        self.assertGreater(len(out[0]), 20000)
        self.assertLess(out[0].count("skipped"), 1000)
        for old, new in zip(*out):
            if old != "skipped":
                self.assertEqual(old, new)

    def test_desk_folder(self):
        """TWDESK by the mouse: a folder, and out of it by ".."""
        for img, folder in (image("cpm22.d81", "cpm22.d81"), "A1: Assemblers"), (image("cpm3/cpm3.d81", "cpm3.d81"), "A2: Applications"):
            self.script("""wait 60
type MODE CO80\\r
type TWDESK A:\\r
until Games
wait
dclick 19 5
until """ + folder + """
wait
dclick 19 5
until Games
without """ + folder + """
""", img)

    def test_desk_tab(self):
        """TWDESK: TAB goes from the windows to the desktop, where the cursor keys and RETURN open a drive, and on to the windows"""
        self.script("""wait 60
type MODE CO80\\r
type TWDESK A:\\r
until Games
expect K free
wait
send m
until K used, 5
wait
send \\t
until Games
wait
send \\t
run 2
send \\x18\\x18\\r
until K used, 5
wait
send x
wait
without K used, 5
expect Games
send \\t
run 2
send \\x18\\x18\\r
until K used, 5
rom
""".replace("\\\\", "\\"), image("cpm22.d81", "cpm22.d81"))

    def start_from_m(self, img):
        """the question at a cold boot: Y, another key, none"""
        q = "Start from M:?"
        out = self.script("""wait 60
type CONFIG BOOT\\r
wait
without QQ
type PIP M:=CLS.COM\\r
wait
type CONFIG BOOT\\r
until QQ
run 8
type CLS\\r
run 3
without QQ
type CONFIG BOOT\\r
until QQ
send n
run 2
type DIR CONFIG.COM\\r
expect CONFIG   COM
type CLS\\r
type CONFIG BOOT\\r
until QQ
send y
run 4
type DIR\\r
expect M: CLS
text
""".replace("\\\\", "\\").replace("QQ", q), img)
        self.assertIn("M>", out)

    def test_start_from_m_boot(self):
        """two real cold boots with the same REU: the question, and the answer no; with START=A: none"""
        reu, disk = os.path.join(self.dir, "x.reu"), image("cpm22.d81", "cpm22.d81")
        d = os.path.join(self.dir, "d.d81")
        shutil.copy(disk, d)
        self.script("until A>\\nwait\\ntype PIP M:=CLS.COM\\\\r\\nwait\\n".replace("\\\\", "\\").replace("\\n", "\n"), "-w", "-reufile", reu, d)
        self.script("until Start from M:?\nrun 2\nsend n\nuntil A>\nrom\n", "-reufile", reu, d)
        self.script("until Start from M:?\nrun 8\nexpect A>\nrom\n", "-reufile", reu, d)
        self.script("until Start from M:?\nrun 2\nsend Y\nuntil M>\nrom\n", "-reufile", reu, d)
        ini = os.path.join(self.dir, "c.ini")
        with open(ini, "wb") as f:
            f.write(b"[DRIVES]\r\nSTART=A:\r\n\x1a")
        img = os.path.join(TOP, "build", "cpmimg")
        subprocess.run([img, d, "era", "14:CONFIG.INI"], check=True, stdout=subprocess.DEVNULL)
        subprocess.run([img, d, "put", "-u", "14", ini + "=CONFIG.INI"], check=True, stdout=subprocess.DEVNULL)
        self.script("until A>\nrun 9\nwithout Start from M:?\nrom\n", "-reufile", reu, d)

    def test_start_from_m_22(self):
        self.start_from_m(image("cpm22.d81", "cpm22.d81"))

    def test_start_from_m_3(self):
        self.start_from_m(image("cpm3/cpm3.d81", "cpm3.d81"))

    def test_no_reu(self):
        """without an REU the first command works: CONFIG asks the BIOS for M: at the start (2.2 stayed on that drive, "Bad Sector")"""
        for img in image("cpm22.d81", "cpm22.d81"), image("cpm3/cpm3.d81", "cpm3.d81"):
            for reu in "0", "512":
                out = self.script("until A>\nwait 1\ntype DIR ZZ.*\\r\nwait 3\ntext\n", "-reu", reu, img)
                self.assertIn("NO FILE", out.upper(), (img, reu))

    def test_reu_install(self):
        """REU INSTALL copies, whatever is in the bytes of page 0 nobody sets (0023h = FF: it hung in VICE, v0.11's first images)"""
        d = os.path.join(self.dir, "r.d81")
        shutil.copy(image("cpm22.d81", "cpm22.d81"), d)
        subprocess.run([os.path.join(TOP, "build", "cpmimg"), d, "put", os.path.join(TOP, "build", "reu.com") + "=REU.COM"], check=True, stdout=subprocess.DEVNULL)
        for byte in ("FF", "00"):
            self.script("wait 60\npoke 23 %s\ntype REU INSTALL\\r\nuntil files copied to M:\nrom\n" % byte, "-reu", "512", d)

    def another_overlay(self, img):
        """a TWDESK.OVL of another version on M:, the current drive (REU INSTALL from an older disk): TWDESK takes the one on A:,
        at the start and for its Preferences; with none that fits it says so"""
        d, t = os.path.join(self.dir, "d.d81"), os.path.join(TOP, "build", "cpmimg")
        shutil.copy(img, d)
        subprocess.run([t, d, "get", "0:TWDESK.OVL"], check=True, stdout=subprocess.DEVNULL, cwd=self.dir)
        name = [x for x in os.listdir(self.dir) if x.lower() == "twdesk.ovl"][0]
        b = bytearray(read(os.path.join(self.dir, name)))
        for i in range(4, len(b), 128):
            b[i] ^= 0x55
        with open(os.path.join(self.dir, "old"), "wb") as f:
            f.write(b)
        subprocess.run([t, d, "era", "5:*.*"], check=True, stdout=subprocess.DEVNULL)      # (room)
        subprocess.run([t, d, "put", "-u", "1", os.path.join(self.dir, "old") + "=OLD.OVL"], check=True, stdout=subprocess.DEVNULL)
        begin = "wait 60\ntype MODE CO80 MOUSE ON\\r\ntype PIP M:TWDESK.OVL=A:OLD.OVL[G1]\\r\nwait\n"
        self.script(begin + "type M:\\r\nwait\ntype A:TWDESK\\r\nuntil K free\nwait\nclick 22 0\n"
                    "run 2\nclick 24 2\nrun 9\nexpect Use the trash can\nrom\n", d)
        subprocess.run([t, d, "era", "0:TWDESK.OVL"], check=True, stdout=subprocess.DEVNULL)
        self.script(begin + "type M:\\r\nwait\ntype A:TWDESK\\r\nuntil of another TWDESK\n", d)

    def test_another_overlay_22(self):
        self.another_overlay(image("cpm22.d81", "cpm22.d81"))

    def test_another_overlay_3(self):
        self.another_overlay(image("cpm3/cpm3.d81", "cpm3.d81"))

    def test_desk_back(self):
        """a program from TWDESK and back: both windows as they were, at once: from the video chip's memory"""
        for img, folder in (image("cpm22.d81", "cpm22.d81"), "A1: Assemblers"), (image("cpm3/cpm3.d81", "cpm3.d81"), "A2: Applications"):
            self.script("""wait 60
type MODE CO80\\r
type TWDESK A:\\r
until Games
wait
send m
until M:
wait
send w
send \\x18\\x18\\x18\\x18\\x04\\x04\\r
wait
send a
wait
send 6
until A6: Demos
wait
dclick 32 5
run 15
send \\x1b
until A6: Demos
expect TWDESK 0.3
wait
expect A6: Demos
expect 5 files
expect \u2550\u2550]
without key or a click
rom
""", img)

    def test_accessory_again(self):
        """the last accessory opens again without the disk, as new; after another one it is read"""
        calc = "click 3 0\nrun 2\nclick 5 4\nrun 8\nexpect Calculator\n"
        out = self.script("wait 60\ntype MODE CO80 MOUSE ON\\r\nwait\ntype TWDESK A:\\r\nuntil Games\nrun 5\n" + calc + "send 123\nrun 1\nexpect 123\nsend \\x1b\nrun 3\n"
                          + calc + "without 123\nsend \\x1b\nrun 3\nclick 3 0\nrun 2\nclick 5 6\nrun 8\nsend \\x1b\nrun 3\n" + calc, image("cpm3/cpm3.d81", "cpm3.d81"), "-answers")
        clicks = [x for x in out.split("\n") if x.startswith("click")]
        self.assertEqual(sum("STILL" in x for x in clicks), 3, out)      # (40 disk commands or more: the first CALC, CHARMAP, the last CALC)

    def test_desk_save(self):
        """Save desktop after a program: installed programs are kept, and @ for the drive TWDESK started from"""
        with tempfile.TemporaryDirectory() as t:
            disk, ini = os.path.join(t, "d.d81"), os.path.join(t, "DESKTOP.INI")
            shutil.copy(image("cpm22.d81", "cpm22.d81"), disk)
            with open(ini, "wb") as f:
                f.write(b"[WINDOWS]\r\nWINDOW=@,0,2,15,15,60,0\r\n[ICONS]\r\nICON=@,6,19,15,CKTERM.COM\r\nAPP=REUINST,2,2\r\n\x1a")
            subprocess.run([os.path.join(TOP, "build", "cpmimg"), disk, "era", "14:DESKTOP.INI"], stdout=subprocess.DEVNULL)
            subprocess.run([os.path.join(TOP, "build", "cpmimg"), disk, "put", "-u", "14", ini + "=DESKTOP.INI"], check=True, stdout=subprocess.DEVNULL)
            self.script("""wait 60
type MODE CO80 MOUSE ON\\r
wait
type TWDESK\\r
until CKTERM
run 20
dclick 19 20
run 20
send q
run 20
until Special
wait
click 22 0
run 2
expect Save desktop
key DOWN
run 1
key DOWN
run 1
send \\r
run 20
""", disk, "-w")
            subprocess.run([os.path.join(TOP, "build", "cpmimg"), disk, "get", "14:DESKTOP.INI"], check=True, cwd=t, stdout=subprocess.DEVNULL)
            with open(ini, "rb") as f:
                text = f.read().decode("latin1")
        self.assertIn("VIEW=", text)            # (it was saved)
        self.assertIn("WINDOW=@,", text)
        self.assertIn("ICON=@,6,19,15,CKTERM.COM", text)
        self.assertEqual([x for x in text.split("\r\n") if x.startswith("APP=")], ["APP=REUINST,2,2"])

    def test_ckhires(self):
        """CKHIRES's menu: modes, a test card in 480 lines, notes, MODES.TXT; the text screen is back afterwards"""
        for img in image("cpm22.d81", "cpm22.d81"), image("cpm3/cpm3.d81", "cpm3.d81"):
            out = self.script("""wait 60
type MODE CO80\\r
wait
type USER 6\\r
wait
type CKHIRES\\r
until ESC ends
type D
run 3
send \x20
run 3
type N
until 2 colours N
type P
run 3
type 2
run 12
type Y
until 8 x 8 Y
type T
run 2
type \\r
until ESC ends
type W
until is written
type \\r
until ESC ends
type q
wait
type TYPE MODES.TXT\\r
wait
expect 20 Y 640 x 480i
type \\r
wait
expect VDC registers
rom
""", img)

    def test_desktop_disk(self):
        """the desktop disk (make desktop): it starts in TWDESK, its shell"""
        imgs = sorted(glob.glob(os.path.join(TOP, "build", "desktop", "desktop*.d81")), key=os.path.getmtime)
        if not imgs:
            self.skipTest("make desktop")
        img = imgs[-1]                          # (the new one while the other is in use)
        self.script("""until README.TXT
wait
dclick 61 9
until The desktop disk
wait
click 0 1
until Applications
dclick 36 9
until A7: Pictures
wait
dclick 36 5
run 20
send \\x11
until A7: Pictures
wait
dclick 59 20
until (0-9)
send 0
until ENGLISH
send q
until A7: Pictures
wait
type Q
until Leave the desktop?
type \\r
until A>
type SHOW MEM\\r
expect 60K     programs
type TWDESK\\r
until Applications
rom
""", img)

    def test_several_commands(self):
        """CP/M 3: SHOW, SET and OPEN in the middle of a line: each command is done once, and no memory is lost"""
        desk = os.path.join(TOP, "build", "desktop", "desktop.d81")
        starts = [(image("cpm3/cpm3.d81", "cpm3.d81"), "wait 60\n")]
        if os.path.exists(desk):
            starts.append((desk, "until README.TXT\nwait\ntype Q\nuntil Leave the desktop?\ntype \\r\nuntil A>\n"))
        for img, start in starts:
            for line, n in ("DIR *.TXT ! SHOW MEM ! SHOW MEM", 2), ("SHOW MEM ! SET KEY F6=DIR^M ! OPEN SHOW MEM", 2), ("DIR *.TXT ! SHOW MEM", 1):
                out = self.script(start + "type CLS\\r\nwait\ntype " + line + "\\r\nrun 40\ntext\n", img)
                self.assertEqual(out.count("  programs"), n, out)
                self.assertRegex(out.split("SHOW MEM")[-1], r"60K +programs")
                self.assertRegex(out.rstrip(), r"A>$")

    def test_programs_everywhere(self):
        """CP/M 3: a program of user area 0 runs from all the others, as with our CP/M 2.2; other files stay where they are"""
        out = self.script("""until A>
type USER 6\\r
wait
type XDIR\\r
until Free on
wait
text
type CLS\\r
wait
type TYPE README.TXT\\r
wait
type NONE\\r
wait
text
""", image("cpm3/cpm3.d81", "cpm3.d81"))
        self.assertIn("user 6", out)
        self.assertIn("No File", out)
        self.assertIn("NONE?", out)

    def desk(self, img):
        """in colour: the mouse is there in colour only, and a disk may start in monochrome"""
        return self.script("""wait 60
type MODE CO80\\r
type TWDESK\\r
until TWDESK
wait
without files,
dclick 3 3
expect files,
click 17 0
expect Sort by name
key ESC
without Sort by name
type q
expect Leave the desktop?
type \\r
expect A>
""", img)

    def test_loading(self):
        """a box while a program is loaded; it is in the kept picture, so it is there at once when the program is done, and goes"""
        img = image("cpm22.d81", "cpm22.d81")
        begin = "wait 60\ntype MODE CO80\\r\ntype TWDESK\\r\nuntil TWDESK\nwait\ndclick 3 3\nuntil files,\nwait\n"
        rows = self.script(begin + "text\n", img).split("\n")
        row = next(i for i, r in enumerate(rows) if "CLS.COM" in r)     # (rows[0] is the menu bar)
        steps = "".join("run 0.1\necho T%d\ntext\n" % i for i in range(60))
        out = self.script(begin + "dclick %d %d\nwait\nsend \\r\n" % (rows[row].index("CLS.COM") + 3, row - 2)
                          + steps + "wait\necho END\ntext\n", img)
        seen = ["Loading ..." in part for part in re.split(r"^(?:T\d+|END)$", out, flags=re.M)[1:]]
        changes = [a for a, b in zip(seen, [None] + seen) if a != b]
        self.assertEqual(changes, [True, False, True, False], seen)

    def test_system_files(self):
        """fonts and sounds are found in user area 4, from 0 and from another one"""
        for img in image("cpm22.d81", "cpm22.d81"), image("cpm3/cpm3.d81", "cpm3.d81"):
            self.script("wait 60\ntype MODE CO80\\r\ntype FONT CP437\\r\nwait\nexpect Language set loaded\ntype CLS\\r\nwait\n"
                        "type USER 2\\r\ntype OPEN FONT LATIN2\\r\nwait\nexpect Language set loaded\n", img)

    def app_disk(self, img):
        """a copy of the disk with MODE as a program of its own, which wants 40 columns and a font"""
        put, out = os.path.join(TOP, "build", "cpmimg"), os.path.join(self.dir, "app.d81")
        shutil.copy(img, out)
        shutil.copy(os.path.join(TOP, "build", "mode.com"), os.path.join(self.dir, "probe.com"))
        with open(os.path.join(self.dir, "probe.app"), "w", newline="") as f:
            f.write("[APP]\r\nNAME=A probe\r\nICON=GAME\r\nOPENS=PRB TXT\r\nSCREEN=CO40\r\nFONT=CP437\r\n\x1a")
        subprocess.run([put, out, "era", "2:*.DRW"], check=True, capture_output=True)      # (room)
        subprocess.run([put, out, "put", "-u", "2", "probe.com", "probe.app"], cwd=self.dir, check=True, capture_output=True)
        return out

    def described(self, img):
        """NAME.APP: installed, started by OPEN and by TWDESK, all as before afterwards (docs/CONFIG.md)"""
        img = self.app_disk(img)
        begin = "wait 60\ntype MODE CO80\\r\n"
        self.script(begin + "type OPEN PROBE.APP\\r\nwait\nexpect A probe\nexpect PRB: opened by it\nexpect TXT is opened by VI\n"
                    "send n\nwait\nexpect Installed\n"
                    "type OPEN PROBE ?!SHOW MEM\\r\nwait\nexpect Press a key\nsend x\nwait\n"
                    "type CLS\\r\nwait\ntype MODE\\r\nwait\nexpect 80 columns, colour\n".replace(
                        "!SHOW MEM", "" if "3" not in os.path.basename(self.src) else "!DIR *.INI"), img, "-w")
        desk = begin + "type TWDESK A:\\r\nuntil Applic\nwait\n"

        def at(t, name):
            row = next(i for i, r in enumerate(t) if name in r)
            return "%d %d" % (t[row].index(name) + 2, row)
        t = self.script(desk + "text\n", img).split("\n")
        col, row = at(t, "Applic").split()
        desk += "dclick %s %d\nuntil A2:\nwait\n" % (col, int(row) - 2)
        t = self.script(desk + "text\n", img).split("\n")
        col, row = at(t, "PROBE.COM").split()
        self.script(desk + "dclick %s %d\nwait\nexpect Arguments for PROBE.COM\nsend ?\\r\nwait\nexpect Press a key\n"
                    "without Desk  File\nsend x\nuntil Desk  File\nwait\nexpect A2:\nexpect PROBE.COM\n" % (col, int(row) - 2), img)
        # Special > Save desktop keeps what it knows
        menu = desk + "click 23 0\nwait\n"
        t = self.script(menu + "text\n", img).split("\n")
        self.script(menu + "click %s\nwait\n" % at(t, "Save desktop"), img, "-w")
        subprocess.run([os.path.join(TOP, "build", "cpmimg"), img, "get", "14:DESKTOP.INI", "14:CONFIG.INI"], cwd=self.dir, check=True,
                       capture_output=True)
        text = read(os.path.join(self.dir, "desktop.ini")).decode("latin-1")
        self.assertIn("[WINDOWS]", text)
        self.assertIn("\nAPP=PROBE,11,0\r\n", text)
        text = read(os.path.join(self.dir, "config.ini")).decode("latin-1")
        self.assertIn("\nPRB=2:PROBE\r\n", text)
        self.assertIn("\nTXT=VI\r\n", text)
        self.assertEqual(text.count("[OPEN]"), 1)

    def test_app_22(self):
        self.src = image("cpm22.d81", "cpm22.d81")
        self.described(self.src)

    def test_app_3(self):
        self.src = image("cpm3/cpm3.d81", "cpm3.d81")
        self.described(self.src)

    def test_twdesk_22(self):
        self.desk(image("cpm22.d81", "cpm22.d81"))

    def test_twdesk_3(self):
        self.desk(image("cpm3/cpm3.d81", "cpm3.d81"))

    def test_files(self):
        """a file is written, copied to M: and back; the image changes with -w only"""
        img = os.path.join(self.dir, "t.d81")
        shutil.copy(image("cpm22.d81", "cpm22.d81"), img)
        self.make_room(img)
        before = read(img)
        text = """wait 60
type SAVE 16 NEW.BIN\\r
type PIP M:=NEW.BIN[V]\\r
type PIP BACK.BIN=M:NEW.BIN[V]\\r
type DIR *.BIN\\r
expect BACK
without Bad
"""
        self.script(text, img)
        self.assertEqual(read(img), before)
        self.script(text, "-w", img)
        self.assertNotEqual(read(img), before)
        self.script("wait 60\ntype DIR *.BIN\\r\nexpect BACK\n", img)

    def test_bloki(self):
        """BLOKI: in Russian and in English; a piece dropped makes the score; screen and glyphs come back"""
        self.script("""wait 60
type MODE CO80\\r
type USER 3\\r
type BLOKI\\r
expect (0-9)
send 0
until E: ENGLISH
expect <!====================!>
without LEVEL
send e
until LEVEL:
until SHOW THE NEXT
send 5
run 2
expect []
expect 32
send q
until A>
type DIR\\r
expect BLOKI
without []
""", image("cpm22.d81", "cpm22.d81"))

    def test_bloki_cursor_keys(self):
        """the C128's own cursor keys move the piece: 6 times left, then dropped, it lies at the wall"""
        for key in "LEFT", "RIGHT":
            r = self.script("wait 60\ntype MODE CO80\\r\ntype USER 3\\r\ntype BLOKI E\\r\nsend 0\nuntil LEVEL:\n" +
                            "key %s\nrun 0.2\n" % key * 7 + "send 2\nrun 0.2\nsend 5\nrun 0.5\ntext\n",
                            image("cpm22.d81", "cpm22.d81"))
            rows = [x[x.index("<!") + 2:x.index("!>")] for x in r.split("\n") if "<!" in x and "!>" in x and "[]" in x]
            # (a bent piece touches the wall with its upper row only)
            at = [i // 2 for x in rows[-2:] for i in range(0, 20, 2) if x[i:i + 2] == "[]"]
            self.assertTrue(at and (0 in at if key == "LEFT" else 9 in at), (key, rows))

    def test_gsxdraw_400(self):
        """GSXDRAW with 640 x 400 points (View): menus, dialogs, handles leave no trace; and back to the colours"""
        img = os.path.join(self.dir, "tall.d81")
        shutil.copy(image("cpm22.d81", "cpm22.d81"), img)
        shots = [os.path.join(self.dir, "s%d.png" % i) for i in range(6)]
        view = "key V\nrun .5\nkey UP\nrun .3\nkey RETURN\nrun 12\n"
        self.script("""wait 60
type MODE CO80\\r
wait
type USER 2\\r
wait
type GSXDRAW HOUSE\\r
run 12
png %s
""" % shots[0] + view + "png %s\n" % shots[1] +
"""key E
run 1.5
png %s
key ESC
run 1
send \\x0f
run 5
key ESC
run 2
png %s
""" % (shots[2], shots[3]) + view.replace("key UP\n", "") + "png %s\n" % shots[4] + "key D\nrun 4\nkey ESC\nrun 1\npng %s\nrom\n" % shots[5], img)
        p = [read(x) for x in shots]
        self.assertNotEqual(p[0], p[1])
        self.assertNotEqual(p[1], p[2])
        self.assertEqual(p[1], p[3])
        self.assertEqual(p[0], p[4])
        self.assertEqual(p[0], p[5])

    def test_bloki_turns(self):
        """cursor down turns a piece as up does (the user), it does not move it down"""
        def rows(key):
            r = self.script("wait 60\ntype MODE CO80\\r\ntype USER 3\\r\ntype BLOKI E\\r\nsend 0\nuntil LEVEL:\nsend 22\nrun .3\n" + key +
                            "run 0.2\nsend 5\nrun 0.5\ntext\n", image("cpm22.d81", "cpm22.d81"))
            return [x[x.index("<!") + 2:x.index("!>")] for x in r.split("\n") if "<!" in x and "!>" in x][10:]
        self.assertEqual(rows("key DOWN\n"), rows("key UP\n"))
        self.assertNotEqual(rows("key DOWN\n"), rows(""))

    def test_bloki_looks(self):
        """the PC's look: 80 and 40 columns, in colours and white, and the terminal's; the console is as it was afterwards"""
        for mode, words, columns in ("CO80", "DOS E", 80), ("CO80", "E DOS 40", 40), ("CO40", "E", 40), ("MONO", "E BW 80", 80):
            r = self.script("""wait 60
type MODE %s\\r
wait
type MODE COLOR 6\\r
wait
type USER 3\\r
type BLOKI %s\\r
run 2
expect Your level?
send 0
until STATISTICS
expect 1:Draw next
without <!
text
send c
run 1
until SPACE:Drop
send l
until FULL LINES
expect <!==
send l
until SPACE:Drop
send w
run 1
until SPACE:Drop
send 4444444444444444
until Once more?
send n
run 2
type MODE\\r
wait
expect %s
expect characters 6
rom
""" % (mode, words, {"CO80": "80 columns, colour", "CO40": "40 columns, colour", "MONO": "80 columns, mono"}[mode]), image("cpm22.d81", "cpm22.d81"))
            self.assertEqual(max(len(x.rstrip()) for x in r.split("\n")) > 40, columns == 80, (mode, words))

    def accessories(self, img):
        """GSXDRAW's Desk menu: the picture is the same to the dot after accessories were over it (Control changes all it has
        but the mouse); Notepad moves by keys and keeps its page"""
        self.script("""wait 60
type MODE CO80\\r
type USER 2\\r
send GSXDRAW HARBOUR\\r
run 60
png DIR/a.png
send D
run 3
send \\x18\\x18\\x18\\x18\\x18\\r
run 8
png DIR/b.png
send \\x18\\x04\\x18\\x04\\x18\\x04\\x18\\x04\\x18\\x04\\x18\\x04\\x18\\x04
run 6
send \\x1b
run 5
send D
run 3
send \\x18\\x18\\x18\\r
run 12
send Written over a picture
run 3
send \\x17\\x04\\x04\\x04\\r
run 8
send \\x1b
run 20
png DIR/c.png
rom
send \\x11
until >
wait
type USER 14\\r
type TYPE NOTEPAD.TXT\\r
expect Written over a picture
rom
""".replace("DIR", self.dir), img)
        a, b, c = (read(os.path.join(self.dir, x + ".png")) for x in "abc")
        self.assertNotEqual(a, b)
        self.assertEqual(a, c)

    def test_accessories_22(self):
        self.accessories(image("cpm22.d81", "cpm22.d81"))

    def test_accessories_3(self):
        self.accessories(image("cpm3/cpm3.d81", "cpm3.d81"))

    def sounds(self, img):
        """The console's sounds: SYSTEM.SFX is in the slots after a cold boot, another table takes its place and it comes back"""
        self.script("""wait 60
type SOUND\\r
wait
expect 2 TRASH
expect LASER
expect -- a key
key SPACE
wait
expect BOING
type SOUND PLAY WON\\r
wait
type SOUND ALARMS\\r
wait
type CLS\\r
wait
type SOUND\\r
wait
expect CHIME
key SPACE
wait
key SPACE
wait
expect >
type SOUND SYSTEM\\r
wait
type CLS\\r
wait
type SOUND\\r
wait
expect TRASH
expect LASER
key SPACE
wait
expect >
""", img)

    def test_sounds_22(self):
        self.sounds(image("cpm22.d81", "cpm22.d81"))

    def test_sounds_3(self):
        self.sounds(image("cpm3/cpm3.d81", "cpm3.d81"))

    def test_accessory_outline(self):
        """^W moves only an outline: in colour and in black and white it is seen, goes away again, and the picture is the same to the dot"""
        for picture in "HARBOUR", "WAVE":
            with self.subTest(picture):
                self.script("""wait 60
type MODE CO80\\r
type USER 2\\r
send GSXDRAW NAME\\r
run 60
png DIR/a.png
send D
run 3
send \\x18\\x18\\r
run 8
png DIR/b.png
send \\x17
run 1
png DIR/c.png
send \\x04\\x04\\x04\\x04\\x18\\x18
run 2
png DIR/d.png
send \\x05\\x05\\x13\\x13\\x13\\x13
run 2
png DIR/e.png
send \\r
run 6
png DIR/f.png
send \\x1b
run 20
png DIR/g.png
rom
""".replace("DIR", self.dir).replace("NAME", picture), image("cpm3/cpm3.d81", "cpm3.d81"))
                a, b, c, d, e, f, g = (read(os.path.join(self.dir, x + ".png")) for x in "abcdefg")
                self.assertEqual(len({a, b, c, d}), 4)
                self.assertEqual(c, e)
                self.assertEqual(b, f)
                self.assertEqual(a, g)

    def test_clock_chip(self):
        """TWCLOCK sets the clock on 2.2 and 3: it runs from there, at noon and over midnight into the new year"""
        for disk in "cpm22.d81", "cpm3/cpm3.d81":
            for before, after in ("12:00 1.1.2027", "12:01 1.1.2027"), ("23:59 31.12.2026", "0:00 1.1.2027"):
                with self.subTest(disk + " " + before):
                    shots = []
                    for when, secs in (before, 77), (after, 17):
                        self.script("""wait 60
type MODE CO80\\r
type USER 2\\r
wait
send TWCLOCK WHEN NOCAL\\r
run SECS
png DIR/a.png
rom
""".replace("DIR", self.dir).replace("WHEN", when).replace("SECS", str(secs)), image(disk, os.path.basename(disk)))
                        r = subprocess.run(["ffmpeg", "-v", "error", "-i", os.path.join(self.dir, "a.png"), "-vf", "crop=310:86:22:22", "-f", "rawvideo",
                                            "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
                        shots.append(bytes(1 if r[i:i + 3] == b"\xff\xff\xff" else 0 for i in range(0, len(r), 3) if not 130 < i // 3 % 310 < 165))
                    differ = sum(x != y for x, y in zip(*shots))
                    self.assertLess(differ, 250, "the digits")      # (stars; the colon blinks: left out)

    def test_gsx_keys(self):
        """keys and many of the timer's ticks while GSX has the disk cache's memory (v0.9 lost its way in both)"""
        img = os.path.join(TOP, "build", "cpm22.d81")
        if not os.path.exists(img):
            self.skipTest("no build/cpm22.d81")
        self.script("""wait 60
type USER 6\\r
send CKGSX\\r
run 60
send \\x20
run 5
send \\x20
run 5
send q
until >
wait
rom
type DIR\\r
expect CKGSX
""", img)

    def make_room(self, img):
        """the CP/M 2.2 disk is nearly full: a big program less on this copy"""
        subprocess.run([os.path.join(TOP, "build", "cpmimg"), img, "era", "2:TE.COM"], check=True, stdout=subprocess.DEVNULL)

    def tek(self, data, script, tail=b"\xc9"):
        """a program that prints `data` under TERM TEK; the script begins when it is running"""
        code = bytes.fromhex("2A0100 110900 19 221901 210202 ED5B0002 7AB3 280C E5D54E CD0000 D1E1 231B 18F0") + tail
        com = os.path.join(self.dir, "p.com")
        with open(com, "wb") as f:
            f.write(code.ljust(0x100, b"\0") + len(data).to_bytes(2, "little") + data)
        img = os.path.join(self.dir, "t.d81")
        shutil.copy(image("cpm22.d81", "cpm22.d81"), img)
        self.make_room(img)
        subprocess.run([os.path.join(TOP, "build", "cpmimg"), img, "put", com + "=P.COM"], check=True, capture_output=True)
        return self.script("wait 60\ntype MODE CO80\\r\ntype MODE MOUSE ON\\r\nsend TERM TEK P\\r\nrun 15\n" + script, img)

    def test_tekdemo(self):
        """it starts TERM TEK by itself, RETURN goes on, Q ends in text again; on 2.2 and CP/M 3"""
        for img in image("cpm22.d81", "cpm22.d81"), image("cpm3/cpm3.d81", "cpm3.d81"):
            one, two = (os.path.join(self.dir, n) for n in ("1.png", "2.png"))
            self.script(f"""wait 60
type MODE CO80\\r
type USER 6\\r
type TEKDEMO\\r
run 15
png {one}
type \\r
run 25
png {two}
type Q
run 8
type DIR TEKDEMO.COM\\r
until TEKDEMO  COM
""", img)
            self.assertNotEqual(read(one), read(two))
            self.assertGreater(len(set(read(two))), 20)

    def test_tek_drawing(self):
        """lines, points and steps against a model of the tube at 640 x 200"""
        r = random.Random(5)
        want = [bytearray(640) for _ in range(200)]

        def place(x, y):
            return bytes([0x20 | y >> 5, 0x60 | y & 31, 0x20 | x >> 5, 0x40 | x & 31])

        def line(a, b):
            tek_line(want, a, b)
        ours = tek_spot
        data = b"\x1b\x0c"
        for i in range(60):
            at = [(r.randrange(1024), r.randrange(780)) for _ in range(r.randrange(2, 5))]
            if i % 7 == 0:
                at[1] = (at[0][0], at[1][1])                    # upright
            if i % 7 == 1:
                at[1] = (at[1][0], at[0][1])                    # level: high y is left out
                data += b"\x1d" + place(*at[0]) + place(*at[1])[1:]
                line(*at[:2])
                at = at[1:]
                data += b"".join(place(*q) for q in at[1:])
            else:
                data += b"\x1d" + b"".join(place(*q) for q in at)
            for a, b in zip(at, at[1:]):
                line(a, b)
        for i in range(40):
            q = r.randrange(1024), r.randrange(780)
            data += b"\x1c" + place(*q)
            x, y = ours(*q)
            want[y][x] = 1
        data += b"\x1d" + place(500, 300) + b"\x1eP"
        x, y = 500, 300
        for i in range(200):
            c = r.choice("ABDEFHIJ")
            x += (c in "AEI") - (c in "BFJ")
            y += (c in "DEF") - (c in "HIJ")
            data += c.encode()
            u, v = ours(x, y)
            want[v][u] = 1
        name = os.path.join(self.dir, "t.png")
        self.tek(data, "png " + name + "\nsend x\nuntil A>\nwait\nrom\n")
        for y, got in enumerate(lit(name)):
            self.assertEqual([x for x in range(640) if got[x] != want[y][x]], [], "row %d" % y)

    def test_tek_gnuplot(self):
        """a plot by the real gnuplot (6.0.6, `set term vttek`; tests/gnuplot.tek): every line where it should be, and nothing else but its text"""
        data = read(os.path.join(TOP, "tests", "gnuplot.tek"))
        name = os.path.join(self.dir, "t.png")
        self.tek(data, "run 20\npng " + name + "\nsend x\nuntil A>\nwait\nrom\n")
        want, texts = tek_page(data)
        got = lit(name)
        self.assertGreater(sum(map(sum, want)), 4000)
        self.assertEqual([(x, y) for y in range(200) for x in range(640) if want[y][x] and not got[y][x]], [])
        for x, y, n in texts:
            for v in range(max(0, y - 7), y + 1):
                self.assertTrue(n == 0 or any(any(got[u][x:x + n * 9]) for u in range(max(0, y - 7), y + 1)))
                want[v][x:x + n * 9] = got[v][x:x + n * 9]
        self.assertEqual([(x, y) for y in range(200) for x in range(640) if want[y][x] != got[y][x]], [])

    def test_tek_answers(self):
        """the cross hairs by cursor keys and by the mouse: what the program is told; and ENQ"""
        n = 12                                          # so many by the BIOS's CONIN, to 0300h
        tail = bytes([6, n]) + bytes.fromhex("110003 C5D5 2A0100 110600 19 11")
        tail += (0x121 + len(tail) + 4).to_bytes(2, "little") + bytes.fromhex("D5E9 D1C1 12 13 10")
        tail += bytes([(5 - len(tail) - 1) & 255, 0xC9])
        self.assertEqual(len(bytes.fromhex("2A0100 110900 19 221901 210202 ED5B0002 7AB3 280C E5D54E CD0000 D1E1 231B 18F0")), 0x21)
        data = b"\x1b\x0c\x1d" + bytes([0x24, 0x63, 0x29, 0x45]) + b"\x1b\x1a\x1b\x05"

        def told(moves):
            out = self.tek(data, moves + "run 2\ndump 300 10 1\nsend x\nrun 3\nsend x\nuntil A>\nwait\nrom\n", tail)
            line = [l for l in out.split("\n") if l.startswith("0300 ")][-1]
            b = bytes.fromhex(line[5:])[:n]
            self.assertEqual((b[5], b[11]), (13, 13))

            def number(k):
                return (b[k] & 31) << 5 | b[k + 1] & 31
            # ENQ: a drawing was going on until the cross hairs; the place is the drawing's
            self.assertEqual((b[6], number(7), number(9)), (0x34, 0x125, 0x83))
            return chr(b[0]), number(1), number(3)
        c, x, y = told("send \\x04\\x04\\x05z\n")            # 16 to the right, 4 up of 320, 100
        self.assertEqual(c, "z")
        self.assertLess(abs(x - 336 * 8 / 5), 3)
        self.assertLess(abs(y - 103 * 3.9), 5)
        c, x, y = told("click 20 5\n")
        self.assertEqual(c, "l")
        self.assertLess(abs(x - 164 * 8 / 5), 16)
        self.assertLess(abs(y - (199 - 44) * 3.9), 20)

    def live(self, show, *keys):
        """cpm128 in a terminal of our own; what it sent there after the last keys"""
        pid, fd = pty.fork()
        if not pid:
            os.execv(RUN, [RUN, "-show", show, image("cpm22.d81", "cpm22.d81")])
        out = b""
        for k in (b"",) + keys + (b"\x1b[21~",):
            os.write(fd, k)
            if k != b"\x1b[21~":
                out, end = b"", time.time() + 1.2
                while time.time() < end:
                    if select.select([fd], [], [], .05)[0]:
                        out += os.read(fd, 65536)
        end = time.time() + 5
        while time.time() < end:                    # F10 ends it; its last words must be read
            if select.select([fd], [], [], .05)[0]:
                try:
                    os.read(fd, 65536)
                except OSError:
                    pass
            done, status = os.waitpid(pid, os.WNOHANG)
            if done:
                os.close(fd)
                self.assertEqual(status, 0)
                return out
        os.kill(pid, 9)
        self.fail("F10 did not end it")

    def test_terminal(self):
        """two quick taps on a drive, each a press and a release at once, open its window"""
        tap = b"\x1b[<0;4;4M\x1b[<0;4;4m"
        out = self.live("text", b"MODE CO80\r", b"TWDESK\r", b"\x1b[<35;4;4M" + tap + tap)
        self.assertIn(b"files,", out)
        self.assertNotIn("\u2196".encode(), out)     # the C128's pointer: the terminal has its own

    def test_terminal_pixels(self):
        """a terminal that says the mouse's place in pixels, twice as fine as the size it gives (Retina)"""
        pid, fd = pty.fork()
        if not pid:
            time.sleep(.2)                          # the window's size first
            os.execv(RUN, [RUN, "-show", "text", image("cpm22.d81", "cpm22.d81")])
        fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack("HHHH", 25, 80, 640, 400))

        def say(data, wait):
            os.write(fd, data)
            out, end = b"", time.time() + wait
            while time.time() < end:
                if select.select([fd], [], [], .05)[0]:
                    out += os.read(fd, 65536)
            return out
        try:
            say(b"", 1.5)
            say(b"MODE CO80\r", .8)
            say(b"TWDESK\r", 1.2)
            self.assertIn(b"\x1b[?1016h", say(b"\x1b[<35;10;5M", .3))
            say(b"\x1b[0n\x1b[<35;154;146M", .3)        # the same place in pixels
            tap = b"\x1b[<0;56;112M\x1b[<0;56;112m"       # drive A:'s icon
            self.assertIn(b"files,", say(b"\x1b[<35;56;112M" + tap + tap, 1.5))
            self.assertIn(b"\x1b[?1016l", say(b"\x1b[21~", .5))
        finally:
            os.close(fd)
            os.waitpid(pid, 0)

    def test_terminal_gsx_keys(self):
        """a key typed while GSX has the disk cache's memory ends CKGSX"""
        out = self.live("text", b"MODE CO80\r", b"USER 6\r", b"CKGSX\r", b"", b"q", b"", b"XDIR\r")
        self.assertIn(b"CKGSX", out)

    def test_terminal_answers(self):
        """the terminal's answers to pictures, also in two pieces, are not typed text"""
        a = b"\x1b_Gi=0;OK\x1b\\"
        out = self.live("text", a * 20 + b"USER" + a + b" 6\r" + a[:5], a[5:] + a * 9)
        self.assertNotIn(b"OK", out)
        out = self.live("text", a * 20 + b"US" + a + b"ER 6\r" + a, b"XDIR\r")
        self.assertIn(b"CKGSX", out)
        self.assertNotIn(b"OK", out)

    def test_terminal_pictures(self):
        """the screen is a .PNG each time that something changed, in both formats"""
        out = self.live("iterm", b"DIR\r")
        rows = re.findall(rb"\x1b\]1337;File=[^:]*:([^\x07]*)\x07", out)
        answers = b"\x1b_Gi=0;OK\x1b\\" * 20            # iTerm2 gives them; they are not typed text
        out = self.live("kitty", answers + b"DI\x1b_Gi=0;OK\x1b\\R\r" + answers)
        parts = re.findall(rb"\x1b_G([^;\x1b]*);([^\x1b]*)\x1b\\", out)
        new = []
        for how, data in parts:
            self.assertLessEqual(len(data), 4096)
            if b"a=T" in how:
                new.append(b"")
            if not new:
                continue                            # the rest of one sent before
            new[-1] += data
            self.assertIn(b"m=", how)
        for rs in rows, new:
            self.assertGreater(len(rs), 1)
            for r in rs:
                r = base64.b64decode(r)
                self.assertEqual(r[:8], b"\x89PNG\r\n\x1a\n")
                self.assertEqual(r[-8:-4], b"IEND")

    def test_failing(self):
        r = subprocess.run([RUN, "-s", "-", image("cpm22.d81", "cpm22.d81")], input="wait 60\nexpect NOT THERE\n",
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 1)
        self.assertIn("not on the screen: NOT THERE", r.stdout)

    def test_picture(self):
        name = os.path.join(self.dir, "a.png")
        self.script("wait 60\npng " + name + "\n", image("cpm22.d81", "cpm22.d81"))
        self.assertEqual(read(name)[:8], b"\x89PNG\r\n\x1a\n")


if __name__ == "__main__":
    unittest.main()
