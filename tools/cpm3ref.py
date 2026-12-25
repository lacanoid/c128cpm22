#!/usr/bin/env python3
"""cpm3ref.py Z80RUN CPMIMG DIR - build Commodore's CP/M 3 on the host.

Runs DRI's own RMAC, MAC, LINK and GENCPM and Commodore's ADDBIOS
(refs/c128cpm/cpm, the steps of its cz.sub) on tests/z80run.c -t, puts
keycode.bin in as inskycd.bas does, and compares CPM+.SYS with the one on
the released cpm+128.d71: they must be the same, byte for byte. This
proves the tools that are to build our own CP/M 3 (docs/CPM3BIOS.md);
nothing built here goes on our disks.
"""
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "refs", "c128cpm")
RMAC = "CXKRNL CXIO CXINTR CXRAMDSK CXKEY CXEM CXVT CX80 CXPRINTE CXDISK CXEXT CXSCB".split()
LINK = "CXKRNL CXEM CXINTR CXRAMDSK CXKEY CXVT CX80 CXPRINTE CXDISK CXIO CXEXT CXSCB".split()


def main():
    z80run, cpmimg = (os.path.abspath(a) for a in sys.argv[1:3])
    work = sys.argv[3]
    shutil.rmtree(work, ignore_errors=True)
    os.makedirs(os.path.join(work, "released"))
    for n in os.listdir(os.path.join(SRC, "cpm")):
        shutil.copyfile(os.path.join(SRC, "cpm", n), os.path.join(work, n.upper()))

    def run(prog, *args):
        p = subprocess.run([z80run, "-t", prog + ".COM", ".", *args], cwd=work,
                           capture_output=True, timeout=60)
        out = p.stdout.decode("latin-1")
        if p.returncode:
            sys.exit("%s %s: %s\n%s" % (prog, args, out[-600:], p.stderr.decode()))
        return out

    for m in RMAC:
        run("RMAC", m, "$PZ-S")
    for m in ("CXKYCODE", "FAST8502"):
        run("MAC", m, "$PZ-S")
    run("LINK", "BNKBIOS3[B]=" + ",".join(LINK))
    run("GENCPM", "AUTO")
    run("ADDBIOS", "FAST8502")
    subprocess.run([cpmimg, os.path.join(SRC, "releases", "cpm+128.d71"), "get", "CPM+.SYS"],
                   cwd=os.path.join(work, "released"), check=True, capture_output=True)
    ours = bytearray(open(os.path.join(work, "CPM+.SYS"), "rb").read())
    keys = open(os.path.join(work, "KEYCODE.BIN"), "rb").read()
    ours[0x100:0x100 + len(keys)] = keys
    rel = os.path.join(work, "released", os.listdir(os.path.join(work, "released"))[0])
    want = open(rel, "rb").read()
    bad = [i for i in range(max(len(ours), len(want))) if ours[i:i + 1] != want[i:i + 1]]
    if bad:
        sys.exit("CPM+.SYS: %d bytes differ, the first at %Xh" % (len(bad), bad[0]))
    print("CPM+.SYS built on the host = the released one, %d bytes OK" % len(want))


if __name__ == "__main__":
    main()
