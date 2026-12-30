"""MODE.COM and CONFIG.COM on the host (z80run -m, a model of our BIOS's CONMODE).

mode_expected.json has command lines and CONFIG.INI files, and for each a number made of all the program did: its text,
what it asked of the BIOS, bank 0 afterwards and what the CCP is to do next. The first ones are the assembler
versions' (up to v0.8), which the ones in HZ/M replaced. After a change that is meant: MODE_NEW=1 writes the numbers
again; look at the difference first (the test prints what the program does now)."""
import concurrent.futures
import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILD = os.path.join(ROOT, "build")
EXPECTED = os.path.join(ROOT, "tests", "mode_expected.json")
FONT = bytes(range(256)) * 4
FILES = [[], [("LATIN1.FN1", FONT), ("A.FNT", FONT), ("BIG.FNT", FONT * 2), ("ODD.FNT", FONT[:512])],
         [("NET.COM", b"x" * 128)], [("NET.COM", b"x" * 128), ("STARTZPM.COM", b"y" * 128)]]
KEY_LIST = 0x68         # where the keys' texts begin in their page (fkeys.inc FKTABL)


def have():
    return shutil.which("cc") and all(os.path.exists(os.path.join(BUILD, x)) for x in ("mode.com", "config.com"))


def emulator(d):
    exe = os.path.join(d, "z80run")
    subprocess.run(["cc", "-O2", "-w", "-o", exe, os.path.join(ROOT, "tests", "z80run.c")], check=True)
    return exe


def run(exe, prog, args="", ini=None, v3=False, built=True, files=(), bank=None):
    """-> the screen's text, the calls, bank 0, the CCP's next line (CP/M 3)"""
    with tempfile.TemporaryDirectory() as d:
        def put(name, data):
            with open(os.path.join(d, name), "wb") as f:
                f.write(data)

        def got(name):
            if not os.path.exists(os.path.join(d, name)):
                return b""
            with open(os.path.join(d, name), "rb") as f:
                return f.read()
        put("KEYS", b"")
        if ini is not None:
            put("CONFIG.INI", ini.encode("latin1").ljust((len(ini) + 128) // 128 * 128, b"\x1a"))
        if bank:
            put("BANK0", bank)
        for name, data in files:
            put(name, data)
        env = dict(os.environ, Z80MAX="400000000")
        if not built:
            env["BUILT"] = "0"
        r = subprocess.run([exe, os.path.join(BUILD, prog + ".com"), d, os.path.join(d, "KEYS")] + ([args] if args else []) +
                           ["-m"] + (["-3"] if v3 else []), stdout=subprocess.PIPE, stderr=subprocess.PIPE, encoding="latin1", env=env, timeout=60)
        text = "\n".join(l.rstrip() for l in (r.stdout + r.stderr).split("\n"))
        text = re.sub(r" cycles \d+", "", re.sub(r"\n{3,}", "\n", text)).strip()
        return text, got("TRACE").decode("latin1"), got("BANK0"), got("CHAIN")


def number(result):
    text, trace, bank, chain = result
    text = re.sub(r"build \d+", "build 0", text)          # (each commit has another)
    bank = bytearray(bank)
    for page in (0xCF00, 0x8700):                       # behind the keys' texts there may be anything
        if bank and bank[page] == 0x3A and bank[page + 2] == page >> 8:
            i = page + KEY_LIST
            while bank[i] != 255 and i < page + 256:
                i += 2 + (bank[i + 1] & 63)
            bank[i:page + 256] = bytes(page + 256 - i)
    h = hashlib.sha256()
    for x in (text.encode("latin1"), trace.encode("latin1"), bytes(bank), chain):
        h.update(b"%d:" % len(x) + x)
    return h.hexdigest()[:12]


@unittest.skipUnless(have(), "needs cc and build/mode.com, build/config.com")
class Mode(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.mkdtemp()
        cls.exe = emulator(cls.dir)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.dir)

    def test_as_before(self):
        with open(EXPECTED) as f:
            data = json.load(f)

        def one(case):
            args, ini, v3, built, files, _ = case
            return run(self.exe, "mode" if ini is None else "config", args, None if ini in (None, -1) else data["ini"][ini], bool(v3), bool(built), FILES[files])
        with concurrent.futures.ThreadPoolExecutor(6) as ex:
            results = list(ex.map(one, data["cases"]))
        if os.environ.get("MODE_NEW"):
            for case, r in zip(data["cases"], results):
                case[-1] = number(r)
            write(data)
        bad = [(c, r) for c, r in zip(data["cases"], results) if number(r) != c[-1]]
        if bad:
            c, r = bad[0]
            self.fail("%d of %d differ; the first: %r %r\n%s\n%s" % (len(bad), len(results), c, "" if c[1] in (None, -1) else data["ini"][c[1]], r[0], r[1]))

    def test_nothing_after_a_mistake(self):
        for line in ("CO40 COLOR PINK", "LIGHTS ON FOO", "BELL 3 PITCH=440 X", "DRIVE A=9", "KEY F9=x", "MOUSE ON SHAPE=EGG"):
            text, trace, _, _ = run(self.exe, "mode", line)
            self.assertIn("Nothing changed", text, line)
            self.assertNotRegex(trace, "apply|bank0|mouse|drives", line)

    def test_a_shell_and_a_drive(self):
        """what CONFIG BOOT leaves for the CCP"""
        ini = "[SYSTEM]\nSTART=M\nSHELL=twdesk a:\n"
        self.assertIn('the CCP does 11 "A:TWDESK A:" C 0C', run(self.exe, "config", "BOOT", ini)[1])
        self.assertEqual(run(self.exe, "config", "BOOT", ini, v3=True)[3], b"A:TWDESK A:")
        self.assertIn("back to the CCP", run(self.exe, "config", "", ini)[1])


def write(data):
    with open(EXPECTED, "w") as f:
        f.write('{"ini": [\n' + ",\n".join(json.dumps(x) for x in data["ini"]) + '\n],\n"cases": [\n' + ",\n".join(json.dumps(x) for x in data["cases"]) + "\n]}\n")


if __name__ == "__main__":
    unittest.main()
