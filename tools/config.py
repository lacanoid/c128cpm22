#!/usr/bin/env python3
"""Choose the build's options: make config.

A menu (curses) of the options in config.mk. Only what differs from
config.mk's defaults is written, to local.mk, which the Makefile reads after
config.mk and git ignores; other lines in local.mk are kept.

    tools/config.py                  the menu
    tools/config.py --show           the options as they are now
    tools/config.py --set NAME=VALUE ...   change them without the menu
    tools/config.py --defaults       back to config.mk's
"""
import argparse
import os
import re
import sys
import textwrap

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# title, [(choice, {variable: value})] (None: a text), help
OPTIONS = [
    ("Screen at boot", [
        ("monochrome", {"VDCATTR": "0"}),
        ("colour", {"VDCATTR": "1"})],
     "Monochrome is faster. Colour adds a colour for each character, blink, "
     "underline and half intensity. MODE MONO and MODE CO80 switch while "
     "CP/M runs; CONFIG.INI can choose too."),
    ("Size of a new M:", [
        ("1 MB", {"REUNEW": "1024"}),
        ("512K", {"REUNEW": "512"}),
        ("2 MB", {"REUNEW": "2048"}),
        ("4 MB", {"REUNEW": "4096"})],
     "The RAM disk that CP/M makes at boot in a REU over 512K that has none; "
     "less if less is free. Commodore's CP/M 3 can read 512K only. The whole "
     "system disk needs about 890K (REU INSTALL). An M: that exists stays as "
     "it is: REU SIZE n changes it."),
    ("Drive lights", [
        ("yes", {"LIGHTS": "1"}),
        ("no", {"LIGHTS": "0"})],
     "A row below the screen shows which drive works, green reading and red "
     "writing. No leaves it out of the system, M:'s light too."),
    ("Light for drive M:", [
        ("yes", {"LIGHTM": "1"}),
        ("no", {"LIGHTM": "0"})],
     "The RAM disk gets a light below the screen, as the real drives have. "
     "Reading from M: takes about 2% longer with it. MODE LIGHTS OFF turns "
     "all the lights off while CP/M runs. Only with the drive lights."),
    ("Low-res graphics", [
        ("yes", {"LOWRES": "1"}),
        ("no", {"LOWRES": "0"})],
     "160 x 100 pixels in 16 colours for programs, on a VDC with 64K (ESC V). "
     "Without it printing is about 2% faster, the boot a little shorter, and "
     "the BIOS has more room."),
    ("Mouse", [
        ("yes", {"MOUSE": "1"}),
        ("no", {"MOUSE": "0"})],
     "A 1351 mouse in port 1, with copy and paste (MODE MOUSE ON). Without it "
     "TWDESK and SETUP work with the keys only."),
    ("Joystick", [
        ("no", {"JOYSTICK": "0"}),
        ("yes", {"JOYSTICK": "1"})],
     "A joystick in port 2 types the cursor keys, its button RETURN. Not yet "
     "tried with a real one."),
    ("Faster BDOS", [
        ("yes", {"BDOSFAST": "1"}),
        ("no", {"BDOSFAST": "0"})],
     "CP/M 2.2 only: DRI's BDOS with short cuts for printing a character and for "
     "the directory. No: exactly as DRI made it."),
    ("Smooth scrolling", [
        ("yes", {"SMOOTH": "1"}),
        ("no", {"SMOOTH": "0"})],
     "Lines slide up as on a VT220 instead of jumping, once MODE SMOOTH ON or "
     "CONFIG.INI turns it on. No leaves it out of the system."),
    ("Printer", [
        ("yes", {"PRINTER": "1"}),
        ("no", {"PRINTER": "0"})],
     "A printer on the serial bus, device 4 or another (MODE PRT), Commodore's "
     "or one that takes ASCII: ^P, PIP LST:=FILE and all programs that print."),
    ("Serial port", [
        ("yes", {"RS232": "1"}),
        ("no", {"RS232": "0"})],
     "RS-232 on the user port, 300 to 9600 baud (MODE BAUD): RDR: and PUN:, "
     "or AUX: on CP/M 3. A user port adapter is needed, as for the KERNAL's "
     "device 2."),
    ("BBC BASIC", [
        ("yes", {"BBCBASIC": "1"}),
        ("no", {"BBCBASIC": "0"})],
     "BBC BASIC with eight sample programs in user area 5 of the system disks "
     "(HELP BASIC)."),
    ("C compiler", [
        ("yes", {"BDSC": "1"}),
        ("no", {"BDSC": "0"})],
     "BDS C with its menu around vi, on a disk of its own beside each system "
     "disk: build/bdsc.d81 and build/cpm3/bdsc.d81."),
    ("SamaruX", [
        ("yes", {"SAMARUX": "1"}),
        ("no", {"SAMARUX": "0"})],
     "A Unix-like shell with ls, grep, sort, man and pipes in user area 2 of "
     "the CP/M 2.2 disk (HELP SX)."),
    ("1581 reads", [
        ("our drive code", {"FD81CODE": "1", "FD81PHYS": "0"}),
        ("the ROM's burst", {"FD81CODE": "0", "FD81PHYS": "0"}),
        ("the ROM's, whole tracks", {"FD81CODE": "0", "FD81PHYS": "1"})],
     "Our own code in the drive reads a long file about a third faster than "
     "the drive's ROM. Take the ROM's burst if a drive has trouble with it. "
     "Whole tracks (as CP/M 3) is 1% faster than the ROM's burst for long "
     "files, but takes twice as long for short ones."),
    ("SD2IEC (JiffyDOS)", [
        ("yes", {"JIFFY": "1"}),
        ("no", {"JIFFY": "0"})],
     "A drive without burst that knows JiffyDOS's protocol, an SD2IEC, is read "
     "that way. No ROM is needed. The code stays in memory only if there is such "
     "a drive."),
    ("1581 serial clock", [
        ("7 us a bit, as the ROM", {"FD81CLK": "6"}),
        ("5 us a bit", {"FD81CLK": "4"}),
        ("4 us a bit", {"FD81CLK": "3"})],
     "Only for our drive code. The two faster ones work in VICE and have not "
     "been tried on a real drive and cable."),
    ("VICE's x128", None,
     "The C128 emulator that make run and make shots start: a command on the "
     "PATH or the whole path of the program. Not part of the disk."),
]
TEXTS = {"VICE's x128": "X128"}
TEXTDEF = {"X128": "x128"}
MARK = "# written by make config (tools/config.py); config.mk has the defaults"


def variables():
    """All the variables we may write."""
    names = list(TEXTS.values())
    for _, choices, _ in OPTIONS:
        for _, values in choices or []:
            names += [n for n in values if n not in names]
    return names


def read(path):
    """The variables a make file sets: {name: value}."""
    found = {}
    if os.path.exists(path):
        with open(path) as f:
            for line in f:
                m = re.match(r"\s*(\w+)\s*[:?]?=\s*(.*?)\s*(#.*)?$", line)
                if m:
                    found[m[1]] = m[2]
    return found


class Config:
    def __init__(self, root=ROOT):
        self.path = os.path.join(root, "local.mk")
        base = read(os.path.join(root, "config.mk"))
        self.default = {n: base.get(n, TEXTDEF.get(n, "")) for n in variables()}
        local = read(self.path)
        self.value = {n: local.get(n, d) for n, d in self.default.items()}
        self.saved = dict(self.value)

    def index(self, choices, values=None):
        """Which choice the values are; None if no choice has them."""
        values = values or self.value
        for i, (_, want) in enumerate(choices):
            if all(values[n] == v for n, v in want.items()):
                return i
        return None

    def text(self, option, values=None):
        title, choices, _ = option
        values = values or self.value
        if choices is None:
            return values[TEXTS[title]]
        i = self.index(choices, values)
        if i is None:
            return ", ".join(f"{n}={values[n]}" for n in choices[0][1])
        return choices[i][0]

    def step(self, option, by):
        """The next or previous choice."""
        choices = option[1]
        i = self.index(choices)
        i = 0 if i is None else (i + by) % len(choices)
        self.value.update(choices[i][1])

    def set(self, name, value):
        """One variable, checked (ValueError)."""
        if name not in self.value:
            raise ValueError(f"no option {name}: {' '.join(self.value)}")
        if name in TEXTS.values():
            if not value or re.search(r"[#$\n]", value):
                raise ValueError(f"{name}: not a usable path: {value!r}")
        else:
            allowed = sorted({v[name] for _, c, _ in OPTIONS for _, v in c or []
                              if name in v})
            if value not in allowed:
                raise ValueError(f"{name} can be {' '.join(allowed)}, "
                                 f"not {value!r}")
        self.value[name] = value

    def changed(self):
        return self.value != self.saved

    def save(self):
        """Write local.mk; without anything to say it is removed."""
        ours = re.compile(r"\s*(%s)\s*[:?]?=" % "|".join(self.value))
        keep = []
        if os.path.exists(self.path):
            with open(self.path) as f:
                keep = [l.rstrip("\n") for l in f
                        if not ours.match(l) and l.rstrip("\n") != MARK]
        while keep and not keep[-1].strip():
            keep.pop()
        lines = []
        for n, v in self.value.items():
            if v != self.default[n]:
                # ?=: the environment's X128 still counts
                lines.append(f"{n} {'?=' if n in TEXTDEF else '='} {v}")
        if lines or keep:
            tmp = self.path + ".new"
            with open(tmp, "w") as f:
                f.write("\n".join(([MARK] + lines if lines else []) + keep) + "\n")
            os.replace(tmp, self.path)
        elif os.path.exists(self.path):
            os.remove(self.path)
        self.saved = dict(self.value)


def show(cfg):
    for option in OPTIONS:
        now = cfg.text(option)
        std = cfg.text(option, cfg.default)
        print(f"{option[0]:21}{now}" +
              ("" if now == std else f"   (default: {std})"))


def menu(cfg):
    """The menu; True if the user saved."""
    import curses

    def key(win):
        """A key; the cursor keys as ESC [ A too, whatever terminfo says."""
        c = win.get_wch()
        if c != "\x1b":
            return c
        win.timeout(50)
        try:
            if win.get_wch() in ("[", "O"):
                return {"A": curses.KEY_UP, "B": curses.KEY_DOWN,
                        "C": curses.KEY_RIGHT,
                        "D": curses.KEY_LEFT}.get(win.get_wch(), "")
            return ""
        except curses.error:
            return c            # ESC alone
        finally:
            win.timeout(-1)

    def ask(win, y, x, width, text):
        """Edit a line of text; None if ESC."""
        curses.curs_set(1)
        while True:
            shown = text[-(width - 1):]
            win.addstr(y, x, shown.ljust(width - 1), curses.A_REVERSE)
            win.move(y, x + len(shown))
            c = key(win)
            if c in ("\n", "\r", curses.KEY_ENTER):
                break
            if c == "\x1b":
                text = None
                break
            if c in ("\x7f", "\b", curses.KEY_BACKSPACE):
                text = text[:-1]
            elif c == "\x15":
                text = ""
            elif isinstance(c, str) and c.isprintable():
                text += c
        curses.curs_set(0)
        return text

    def run(win):
        curses.curs_set(0)
        win.keypad(True)
        row, note = 0, ""
        while True:
            win.erase()
            high, wide = win.getmaxyx()

            def put(y, x, text, attr=0):
                if 0 <= y < high and x < wide - 1:
                    win.addnstr(y, x, text, wide - 1 - x, attr)

            put(0, 1, "CP/M for the C128: build options", curses.A_BOLD)
            for i, option in enumerate(OPTIONS):
                star = cfg.text(option) != cfg.text(option, cfg.default)
                put(2 + i, 1, f"{'*' if star else ' '} {option[0]:20}"
                    f"  {cfg.text(option)} ",
                    curses.A_REVERSE if i == row else 0)
            y = 3 + len(OPTIONS)
            title, choices, about = OPTIONS[row]
            for line in textwrap.wrap(about, max(20, min(wide - 4, 74))):
                put(y, 3, line)
                y += 1
            put(y, 3, "Default: " + cfg.text(OPTIONS[row], cfg.default))
            if title == "1581 serial clock" and (cfg.value["FD81CODE"] == "0"
                                                 or cfg.value["FD81PHYS"] == "1"):
                put(y + 1, 3, "Not used now: the 1581 is read by its ROM.")
            put(y + 3, 1, "Up/Down choose   Left/Right change   "
                          "D default   S save   Q quit")
            put(y + 4, 1, note or "* = not the default", curses.A_BOLD)
            note = ""
            win.refresh()
            c = key(win)
            if isinstance(c, str):
                c = c.lower()
            if c in (curses.KEY_UP, "k"):
                row = (row - 1) % len(OPTIONS)
            elif c in (curses.KEY_DOWN, "j", "\t"):
                row = (row + 1) % len(OPTIONS)
            elif c in (curses.KEY_LEFT, curses.KEY_RIGHT, "h", "l", " ",
                       "\n", "\r", curses.KEY_ENTER):
                if choices is None:
                    if 24 < wide - 8:
                        name = TEXTS[title]
                        put(y + 4, 1, "RETURN takes it, Ctrl-U clears it, "
                            "ESC leaves it as it was", curses.A_BOLD)
                        new = ask(win, 2 + row, 25, wide - 26, cfg.value[name])
                        if new is not None:
                            try:
                                cfg.set(name, new.strip() or cfg.default[name])
                            except ValueError as e:
                                note = str(e)
                else:
                    cfg.step(OPTIONS[row],
                             -1 if c in (curses.KEY_LEFT, "h") else 1)
            elif c == "d":
                for n in ([TEXTS[title]] if choices is None else choices[0][1]):
                    cfg.value[n] = cfg.default[n]
            elif c == "s":
                cfg.save()
                return True
            elif c in ("q", "\x1b"):
                if not cfg.changed():
                    return False
                put(y + 4, 1, "Save the changes? Y / N, another key: go on ",
                    curses.A_REVERSE)
                win.refresh()
                c = key(win)
                if c in ("y", "Y"):
                    cfg.save()
                    return True
                if c in ("n", "N"):
                    return False

    os.environ.setdefault("ESCDELAY", "50")
    return curses.wrapper(run)


def main(argv=None, root=ROOT):
    ap = argparse.ArgumentParser(description="Choose the build's options.")
    ap.add_argument("--show", action="store_true", help="print the options")
    ap.add_argument("--set", nargs="+", metavar="NAME=VALUE", default=[],
                    help="change options without the menu")
    ap.add_argument("--defaults", action="store_true",
                    help="back to config.mk's defaults")
    args = ap.parse_args(argv)
    cfg = Config(root)
    if args.show or args.set or args.defaults:
        if args.defaults:
            cfg.value = dict(cfg.default)
        for item in args.set:
            name, eq, value = item.partition("=")
            try:
                if not eq:
                    raise ValueError(f"{item}: not NAME=VALUE")
                cfg.set(name, value)
            except ValueError as e:
                print(e, file=sys.stderr)
                return 1
        if args.set or args.defaults:
            cfg.save()
        show(cfg)
        return 0
    if not (sys.stdin.isatty() and sys.stdout.isatty()):
        show(cfg)
        print("No terminal for the menu; tools/config.py --set NAME=VALUE "
              "changes an option:\n" + " ".join(cfg.value), file=sys.stderr)
        return 1
    try:
        saved = menu(cfg)
    except KeyboardInterrupt:
        saved = False
    if saved:
        show(cfg)
        print("\nSaved. Build with make system (CP/M 2.2), make zsys, "
              "make cpm3 or make zpm3.")
    else:
        print("Nothing changed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
