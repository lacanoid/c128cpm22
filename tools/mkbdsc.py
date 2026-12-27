#!/usr/bin/env python3
"""BDS C for its disk (Makefile, build/bdsc.d81): CC.COM and CLINK.COM with
three settings changed, and what is in its .LBR files.

  mkbdsc.py refs/bdsc/bdsc160 Z80RUN OUTDIR

The settings are the 10 bytes CCONFIG.C changes, at 0155 in CC.COM and 0103
in CLINK.COM: +3 poll the console (0: keys typed ahead are kept), +7 write
PROGERRS.$$$ (1: always). LBREXT.COM unpacks the libraries on the host.
"""
import os
import shutil
import subprocess
import sys

AS_SHIPPED = bytes([0xFF, 0xFF, 0, 1, 0, 1, 0, 0, 0x80, 6])


def configure(data, at):
    block = data[at:at + 10]
    if block != AS_SHIPPED:
        raise SystemExit(f"mkbdsc: the settings are not at {at:#x}: {block.hex()}")
    block = bytearray(block)
    block[1], block[3], block[7] = 0, 0, 1
    return data[:at] + bytes(block) + data[at + 10:]


def main():
    src, z80run, out = sys.argv[1:]
    shutil.rmtree(out, ignore_errors=True)
    for lbr in ("SOURCES", "EXAMPLES"):
        d = os.path.join(out, lbr.lower())
        os.makedirs(d)
        shutil.copy(os.path.join(src, lbr + ".LBR"), d)
        subprocess.run([z80run, "-t", os.path.join(src, "LBREXT.COM"), d, lbr, "*.*", "/U"],
                       check=True, stdout=subprocess.DEVNULL)
        os.remove(os.path.join(d, lbr + ".LBR"))
        if len(os.listdir(d)) < 10:
            raise SystemExit(f"mkbdsc: {lbr}.LBR did not unpack")
    for name, at in (("CC.COM", 0x55), ("CLINK.COM", 3)):
        with open(os.path.join(src, name), "rb") as f:
            data = configure(f.read(), at)
        with open(os.path.join(out, name), "wb") as f:
            f.write(data)


if __name__ == "__main__":
    main()
