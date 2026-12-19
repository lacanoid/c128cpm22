"""cpm3d64.py - list, read and add files on C128 CP/M 3 disks (.d64, .d71).

Commodore's CP/M 3 for the C128 formats 1541 and 1571 disks its own way
(cxdisk.asm dpb$c128$SS and dpb$c128$DS, docs/STORAGE.md). Its 256-byte
logical sectors were worked out from Commodore's disks (the 28 May 1987
system disk, and refs/c128cpm/releases/cpm+128.d71): on each side they
run through the DOS tracks in order (1-35, then 36-70), with a skew of
5 inside each track (position i is sector 5*i mod the track's sector
count), leaving out the first track's first two positions (sectors 0
and 5, the boot sectors) and the 18th track's first (sector 0): 680
sectors a side.

  .d64 (1541, single sided): 1K blocks, 170 of them, 64 directory entries
  .d71 (1571, double sided): 2K blocks, 170 of them, 128 entries, EXM 1

    cpm3d64.py IMAGE                     list the directory
    cpm3d64.py IMAGE get NAME.EXT OUT    copy a file out
    cpm3d64.py IMAGE put NAME.EXT PATH   add a file (user 0; replaces one
                                         of the same name)

Only the Python standard library is used.
"""

import sys

SECTOR = 256
NBLOCKS = 170


def spt(track):
    t = track if track <= 35 else track - 35
    return 21 if t <= 17 else 19 if t <= 24 else 18 if t <= 30 else 17


def offsets(sides):
    """Logical sector -> byte offset in the image."""
    start, o = {}, 0
    for t in range(1, 35 * sides + 1):
        start[t] = o
        o += spt(t) * SECTOR
    out = []
    for t in range(1, 35 * sides + 1):
        n = spt(t)
        f = (t - 1) % 35 + 1
        for i in range(n):
            if (f == 1 and i < 2) or (f == 18 and i == 0):
                continue
            out.append(start[t] + ((5 * i) % n) * SECTOR)
    assert len(out) == 680 * sides
    return out


OFS = offsets(1)        # kept for the tests that import it


class Disk:
    def __init__(self, data):
        if len(data) in (174848, 175531):
            self.sides, self.block, self.dirent_n, self.exm = 1, 1024, 64, 0
        elif len(data) in (349696, 351062):
            self.sides, self.block, self.dirent_n, self.exm = 2, 2048, 128, 1
        else:
            raise SystemExit("not a 35-track .d64 or a 70-track .d71")
        self.data = bytearray(data)
        self.ofs = offsets(self.sides)
        self.spb = self.block // SECTOR          # sectors a block
        self.rpb = self.block // 128             # records a block
        self.dirblocks = self.dirent_n * 32 // self.block
        self.wide = False                        # DSM < 256: 8-bit blocks

    def sector(self, n):
        o = self.ofs[n]
        return self.data[o:o + SECTOR]

    def put_sector(self, n, b):
        o = self.ofs[n]
        self.data[o:o + SECTOR] = bytes(b).ljust(SECTOR, b"\x1a")

    def record(self, block, r):
        s = self.sector(block * self.spb + r // 2)
        return s[(r & 1) * 128:(r & 1) * 128 + 128]

    def dirent(self, i):
        return self.sector(i // 8)[(i % 8) * 32:(i % 8) * 32 + 32]

    def put_dirent(self, i, e):
        s = bytearray(self.sector(i // 8))
        s[(i % 8) * 32:(i % 8) * 32 + 32] = e
        self.put_sector(i // 8, s)

    def entries(self):
        return [self.dirent(i) for i in range(self.dirent_n)]

    @staticmethod
    def name(fname):
        base, _, ext = fname.upper().partition(".")
        if not base or len(base) > 8 or len(ext) > 3:
            raise SystemExit(f"bad CP/M file name {fname}")
        return (base.ljust(8) + ext.ljust(3)).encode("ascii")

    def used_blocks(self):
        used = set(range(self.dirblocks))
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

    def records(self, e):
        """Records in a directory entry (its last logical extent's RC)."""
        return (e[12] & self.exm) * 128 + e[15]

    def get(self, fname):
        exts = self.files().get((0, self.name(fname)))
        if not exts:
            raise SystemExit(f"{fname}: not found")
        data = b""
        for e in sorted(exts, key=lambda e: (e[14], e[12])):
            for r in range(self.records(e)):
                data += self.record(e[16 + r // self.rpb], r % self.rpb)
        return data

    def erase(self, fname):
        n = self.name(fname)
        for i, e in enumerate(self.entries()):
            if e[0] == 0 and bytes(c & 0x7F for c in e[1:12]) == n:
                self.put_dirent(i, b"\xe5" + e[1:])

    def put(self, fname, data):
        self.erase(fname)
        recs = [data[i:i + 128] for i in range(0, len(data), 128)]
        nblk = (len(recs) + self.rpb - 1) // self.rpb
        free = [b for b in range(NBLOCKS) if b not in self.used_blocks()]
        if nblk > len(free):
            raise SystemExit(f"{fname}: {nblk} blocks needed, {len(free)} free")
        blocks = free[:nblk]
        for k, r in enumerate(recs):
            b = blocks[k // self.rpb]
            rr = k % self.rpb
            s = bytearray(self.sector(b * self.spb + rr // 2))
            o = (rr & 1) * 128
            s[o:o + 128] = r.ljust(128, b"\x1a")
            self.put_sector(b * self.spb + rr // 2, s)
        slots = [i for i, e in enumerate(self.entries())
                 if e[0] == 0xE5 and not self._sfcb_slot(i)]
        per = 128 * (self.exm + 1)                  # records an entry
        nx = max(1, (len(recs) + per - 1) // per)
        if nx > len(slots):
            raise SystemExit("directory full")
        for x in range(nx):
            n = min(per, len(recs) - per * x)
            ext = x * (self.exm + 1) + (max(n - 1, 0) // 128)
            e = bytearray(32)
            e[1:12] = self.name(fname)
            e[12] = ext & 0x1F
            e[14] = ext >> 5
            e[15] = n - (ext & self.exm) * 128
            for k, b in enumerate(blocks[16 * x:16 * x + 16]):
                e[16 + k] = b
            self.put_dirent(slots[x], e)

    def _sfcb_slot(self, i):
        """With date stamps (INITDIR), every 4th entry is an SFCB (21h)."""
        return i % 4 == 3 and any(self.dirent(j)[0] == 0x21
                                  for j in range(3, self.dirent_n, 4))


def main(argv):
    if not argv:
        print(__doc__)
        return 2
    path = argv[0]
    d = Disk(open(path, "rb").read())
    if len(argv) == 1:
        for (u, n), exts in sorted(d.files().items()):
            recs = sum(d.records(e) for e in exts)
            print(f"{u}:{n[:8].decode().strip()}.{n[8:].decode().strip():3} {recs * 128 // 1024:4}K")
        print(f"{(NBLOCKS - len(d.used_blocks())) * d.block // 1024}K free")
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
