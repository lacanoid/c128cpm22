#!/usr/bin/env python3
"""cpm3sys.py CPM3.SYS OUT.PRG [ENTRY [LOWEST]] | --dat TEXT GENCPM.DAT - GENCPM's system as a loadable file.

CPM3.SYS: two header records (top page + 1 and pages of the resident
part, then of the banked part, the cold boot address), then the resident
part and the banked part, each as records from the top of memory down.
OUT.PRG is one range for the KERNAL's LOAD into bank 0, whose RAM is the
common memory too: from the banked part's first page to the resident
part's last, with its load address in front. ENTRY (hex): fail if the
BIOS is not there (the loader, src/boot/startcpm.inc, jumps to it).
LOWEST (hex): fail if the banked part starts below it: the sector
cache (src/boot/bios8502.s CPAGE, NLINE) is there.
"""
import sys


def load(sys3):
    """(start address, bytes, BIOS address) of a CPM3.SYS."""
    rtop, rlen, btop, blen = sys3[:4]
    entry = sys3[4] | sys3[5] << 8
    start = (btop - blen) << 8
    mem = bytearray((rtop << 8) - start)
    pos = 256
    for top, n in ((rtop, rlen), (btop, blen)):
        a = top << 8
        for _ in range(n * 2):
            a -= 128
            rec = sys3[pos:pos + 128]
            pos += 128
            if len(rec) != 128:
                raise ValueError("CPM3.SYS is too short")
            mem[a - start:a - start + 128] = rec
    return start, bytes(mem), entry


def main():
    if sys.argv[1] == "--dat":      # GENCPM.DAT from our text: CR LF, ^Z
        with open(sys.argv[2], "rb") as f:
            d = f.read().replace(b"\n", b"\r\n") + b"\x1a"
        with open(sys.argv[3], "wb") as f:
            f.write(d + b"\x1a" * (-len(d) % 128))
        return
    data = open(sys.argv[1], "rb").read()
    start, mem, entry = load(data)
    if mem[entry - start] != 0xC3:
        sys.exit("no BIOS jump table at %04X" % entry)
    if len(sys.argv) > 3 and int(sys.argv[3], 16) != entry:
        sys.exit("the BIOS is at %04X, not %s (config.mk BIOS3_ORG)" % (entry, sys.argv[3]))
    if len(sys.argv) > 4 and start < int(sys.argv[4], 16):
        sys.exit("the banked part starts at %04X, in the sector cache (below %s): "
                 "make bios3.z80's banked part smaller" % (start, sys.argv[4]))
    with open(sys.argv[2], "wb") as f:
        f.write(start.to_bytes(2, "little") + mem)
    r0 = (data[0] - data[1]) << 8
    print("CPM3: bank 0 %04X-%04X, common %04X-%04X, BIOS %04X, TPA %.2fK"
          % (start, (data[2] << 8) - 1, r0, (data[0] << 8) - 1, entry, (r0 - 256) / 1024))


if __name__ == "__main__":
    main()
