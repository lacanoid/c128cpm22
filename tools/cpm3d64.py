#!/usr/bin/env python3
"""cpm3d64.py - list, read and add files on a C128 CP/M 3 disk (.d64).

Commodore's CP/M 3 for the C128 formats a 1541 disk its own way (the
"C128 single sided" format, cxdisk.asm dpb$c128$SS: 1K blocks, 170 of
them, 64 directory entries, OFF 0). Its 256-byte logical sectors were
worked out from Commodore's 28 May 1987 system disk (docs/STORAGE.md):
they run through DOS tracks 1-35 in order, with a skew of 5 inside each
track (position i is sector 5*i mod the track's sector count), leaving
out track 1's first two positions (sectors 0 and 5, the boot sectors)
and track 18's first (sector 0). That is 680 sectors, 170 blocks.

    cpm3d64.py IMAGE                     list the directory
    cpm3d64.py IMAGE get NAME.EXT OUT    copy a file out
    cpm3d64.py IMAGE put NAME.EXT PATH   add a file (user 0; replaces one
                                         of the same name)

Only the Python standard library is used.
"""

import sys

SECTOR = 256
BLOCK = 1024
NBLOCKS = 170
DIRENT = 64
DIRBLOCKS = 2


def spt(track):
    return 21 if track <= 17 else 19 if track <= 24 else 18 if track <= 30 else 17


def _offsets():
    """Logical sector -> byte offset in the image."""
    start, o = {}, 0
    for t in range(1, 36):
        start[t] = o
        o += spt(t) * SECTOR
    out = []
    for t in range(1, 36):
        n = spt(t)
        for i in range(n):
            if (t == 1 and i < 2) or (t == 18 and i == 0):
                continue
            out.append(start[t] + ((5 * i) % n) * SECTOR)
    assert len(out) == NBLOCKS * BLOCK // SECTOR
    return out


OFS = _offsets()


class Disk:
    def __init__(self, data):
        if len(data) not in (174848, 175531):
            raise SystemExit("not a 35-track .d64")
        self.data = bytearray(data)

    def sector(self, n):
        o = OFS[n]
        return self.data[o:o + SECTOR]

    def put_sector(self, n, b):
        o = OFS[n]
        self.data[o:o + SECTOR] = bytes(b).ljust(SECTOR, b"\x1a")

    def record(self, block, r):
        s = self.sector(block * 4 + r // 2)
        return s[(r & 1) * 128:(r & 1) * 128 + 128]

    def dirent(self, i):
        return self.record(i // 4 // 4, (i // 4) % 8)[(i % 4) * 32:(i % 4) * 32 + 32] if False else \
            self.sector(i // 8)[(i % 8) * 32:(i % 8) * 32 + 32]

    def put_dirent(self, i, e):
        s = bytearray(self.sector(i // 8))
        s[(i % 8) * 32:(i % 8) * 32 + 32] = e
        self.put_sector(i // 8, s)

    def entries(self):
        return [self.dirent(i) for i in range(DIRENT)]

    @staticmethod
    def name(fname):
        base, _, ext = fname.upper().partition(".")
        if not base or len(base) > 8 or len(ext) > 3:
            raise SystemExit(f"bad CP/M file name {fname}")
        return (base.ljust(8) + ext.ljust(3)).encode("ascii")

    def used_blocks(self):
        used = set(range(DIRBLOCKS))
        for e in self.entries():
            if e[0] < 16:                   # a file (user 0-15)
                used.update(b for b in e[16:32] if b)
        return used

    def files(self):
        out = {}
        for e in self.entries():
            if e[0] < 16:
                n = bytes(c & 0x7F for c in e[1:12])
                out.setdefault((e[0], n), []).append(e)
        return out

    def get(self, fname):
        exts = self.files().get((0, self.name(fname)))
        if not exts:
            raise SystemExit(f"{fname}: not found")
        data = b""
        for e in sorted(exts, key=lambda e: (e[14], e[12])):
            for r in range(e[15]):
                data += self.record(e[16 + r // 8], r % 8)
        return data

    def erase(self, fname):
        n = self.name(fname)
        for i, e in enumerate(self.entries()):
            if e[0] < 16 and e[0] == 0 and bytes(c & 0x7F for c in e[1:12]) == n:
                self.put_dirent(i, b"\xe5" + e[1:])

    def put(self, fname, data):
        self.erase(fname)
        recs = [data[i:i + 128] for i in range(0, len(data), 128)]
        nblk = (len(recs) + 7) // 8
        free = [b for b in range(NBLOCKS) if b not in self.used_blocks()]
        if nblk > len(free):
            raise SystemExit(f"{fname}: {nblk} blocks needed, {len(free)} free")
        blocks = free[:nblk]
        for k, r in enumerate(recs):
            b = blocks[k // 8]
            s = bytearray(self.sector(b * 4 + (k % 8) // 2))
            o = ((k % 8) & 1) * 128
            s[o:o + 128] = r.ljust(128, b"\x1a")
            self.put_sector(b * 4 + (k % 8) // 2, s)
        slots = [i for i, e in enumerate(self.entries())
                 if e[0] == 0xE5 and not self._sfcb_slot(i)]
        nx = max(1, (len(recs) + 127) // 128)
        if nx > len(slots):
            raise SystemExit("directory full")
        for x in range(nx):
            e = bytearray(32)
            e[1:12] = self.name(fname)
            e[12] = x & 0x1F
            e[14] = x >> 5
            e[15] = min(128, len(recs) - 128 * x)
            for k, b in enumerate(blocks[16 * x:16 * x + 16]):
                e[16 + k] = b
            self.put_dirent(slots[x], e)

    def _sfcb_slot(self, i):
        """With date stamps (INITDIR), every 4th entry is an SFCB (21h)."""
        return i % 4 == 3 and any(self.dirent(j)[0] == 0x21 for j in range(3, DIRENT, 4))


def main(argv):
    if not argv:
        print(__doc__)
        return 2
    path = argv[0]
    d = Disk(open(path, "rb").read())
    if len(argv) == 1:
        for (u, n), exts in sorted(d.files().items()):
            recs = sum(e[15] for e in exts)
            print(f"{u}:{n[:8].decode().strip()}.{n[8:].decode().strip():3} {recs * 128 // 1024:4}K")
        print(f"{NBLOCKS - len(d.used_blocks())}K free")
        return 0
    cmd = argv[1]
    if cmd == "get" and len(argv) == 4:
        open(argv[3], "wb").write(d.get(argv[2]))
    elif cmd == "put" and len(argv) == 4:
        d.put(argv[2], open(argv[3], "rb").read())
        open(path, "wb").write(d.data)
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
