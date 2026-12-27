#!/usr/bin/env python3
"""mkd64.py - build a bootable C128 disk image (.d64, .d71 or .d81).

Makes a freshly formatted, empty CBM DOS image, writes a C128 boot
sector to track 1 sector 0 and optional extra raw sectors after it,
and marks every sector it writes as used in the BAM, so the drive's
DOS will not hand them out to files later.

  mkd64.py OUT.d64 --boot bootsect.bin [--extra z80code.bin] [--name NAME] [--id ID]
           [--prg NAME=PATH,ADDR ...]
  mkd64.py OUT.d81 --boot ... --cpm1581 [--cpmfile NAME.EXT=PATH[@BLOCK] ...]
           [--sub COMMAND ...]
  mkd64.py OUT.d71 ...              (double-sided 1571 image)
  mkd64.py OUT.d81 ...              (3.5" 1581 image: 80 tracks of 40 sectors)

C128 boot sector (read to $0B00 by the KERNAL's BOOT_CALL):
  +0  "CBM"
  +3  load address of the extra sectors (lo, hi)
  +5  bank
  +6  number of extra sectors, read from track 1 sector 1, 2, ...
  +7  message (0-terminated), then a file name (0-terminated), then code
Byte +6 is patched here to match --extra, so the source can leave it 0.

--prg adds a PRG file to the directory: PATH's bytes, after the 2-byte
load address ADDR (hex), so the KERNAL's LOAD with a secondary address
of 1 puts them at ADDR. Files go on the tracks next to the directory
track, as the DOS would put them; at most 8 files (one directory sector).

--cpm1581 makes a CP/M 2.2 1581 disk (src/bios/fd1581.z80,
docs/STORAGE.md): DOS tracks 1-2 are the system tracks (boot sector,
extra sectors, then the --prg files, as CBM files), DOS tracks 3-39 and
41-80 the CP/M area, filled with E5h and listed in the CBM directory as
two partitions ("CP/M AREA 1", "CP/M AREA 2") so the DOS never hands
out or frees those sectors. --cpmfile adds files to CP/M's directory
(user 0, or U:NAME.EXT for user U; NAME.EXT/S: the SYS attribute), from
the first free block or from BLOCK; --sub writes a
$$$.SUB that the CCP runs at boot, the commands in the order given.

Only the Python standard library is used.
"""

import argparse
import sys

SECTOR = 256

# sectors per track, tracks 1..35 (side 2 of a .d71 repeats it)
def sectors_per_track(track: int, kind: str = "d64") -> int:
    if kind == "d81":
        return 40
    t = track if track <= 35 else track - 35
    if t <= 17:
        return 21
    if t <= 24:
        return 19
    if t <= 30:
        return 18
    return 17


class Image:
    def __init__(self, kind: str = "d64"):
        if kind not in ("d64", "d71", "d81"):
            raise ValueError(f"unknown image kind {kind}")
        self.kind = kind
        self.ds = kind == "d71"
        self.tracks = {"d64": 35, "d71": 70, "d81": 80}[kind]
        self.dirtrack = 40 if kind == "d81" else 18
        self.offsets = {}
        off = 0
        for t in range(1, self.tracks + 1):
            self.offsets[t] = off
            off += self.spt(t) * SECTOR
        self.data = bytearray(off)
        self.used = set()

    def spt(self, track: int) -> int:
        return sectors_per_track(track, self.kind)

    def ofs(self, track: int, sector: int) -> int:
        if not 1 <= track <= self.tracks:
            raise ValueError(f"track {track} out of range")
        if not 0 <= sector < self.spt(track):
            raise ValueError(f"sector {sector} out of range on track {track}")
        return self.offsets[track] + sector * SECTOR

    def write(self, track: int, sector: int, data: bytes) -> None:
        if len(data) > SECTOR:
            raise ValueError("sector data longer than 256 bytes")
        o = self.ofs(track, sector)
        self.data[o:o + SECTOR] = bytes(data).ljust(SECTOR, b"\0")
        self.used.add((track, sector))

    def read(self, track: int, sector: int) -> bytes:
        o = self.ofs(track, sector)
        return bytes(self.data[o:o + SECTOR])

    def format(self, name: str, disk_id: str) -> None:
        if self.kind == "d81":
            # 1581: header 40/0, BAM 40/1 (tracks 1-40) and 40/2 (41-80),
            # first directory sector 40/3
            for s in range(3):
                self.used.add((40, s))
            self.write(40, 3, bytes([0x00, 0xFF]))
            self._write_bam(name, disk_id)
            return
        # directory: one empty sector, 18/1, end of chain
        self.write(18, 1, bytes([0x00, 0xFF]))
        if self.ds:
            # 1571: track 53 holds side 2's BAM bitmaps; the whole track is
            # reserved, as the 1571 formats it
            for s in range(self.spt(53)):
                self.used.add((53, s))
        self.used.add((18, 0))
        self._write_bam(name, disk_id)

    def _bitmap(self, track: int):
        n = self.spt(track)
        bits = 0
        for s in range(n):
            if (track, s) not in self.used:
                bits |= 1 << s
        free = bin(bits).count("1")
        nbytes = (n + 7) // 8 if self.kind == "d81" else 3
        return free, bits.to_bytes(nbytes, "little")

    @staticmethod
    def _pet(text: str, n: int, pad: bytes) -> bytes:
        return text.upper().encode("ascii", "replace")[:n].ljust(n, pad)

    def _write_bam_d81(self, name: str, disk_id: str) -> None:
        did = self._pet(disk_id, 2, b"0")
        hdr = bytearray(SECTOR)
        hdr[0], hdr[1] = 40, 3           # first directory sector
        hdr[2] = 0x44                    # 'D': 1581 DOS format
        hdr[0x04:0x14] = self._pet(name, 16, b"\xA0")
        hdr[0x14:0x16] = b"\xA0\xA0"
        hdr[0x16:0x18] = did
        hdr[0x18] = 0xA0
        hdr[0x19:0x1B] = b"3D"
        hdr[0x1B:0x1D] = b"\xA0\xA0"
        o = self.ofs(40, 0)
        self.data[o:o + SECTOR] = hdr
        for half, (link, first) in enumerate(((bytes([40, 2]), 1),
                                              (bytes([0, 0xFF]), 41))):
            bam = bytearray(SECTOR)
            bam[0:2] = link
            bam[2] = 0x44                # version 'D'
            bam[3] = 0xBB                # its complement
            bam[4:6] = did
            bam[6] = 0xC0                # I/O byte: verify on, check header CRC
            bam[7] = 0                   # auto-loader flag off
            for t in range(first, first + 40):
                free, bits = self._bitmap(t)
                o = 0x10 + 6 * (t - first)
                bam[o] = free
                bam[o + 1:o + 6] = bits
            o = self.ofs(40, 1 + half)
            self.data[o:o + SECTOR] = bam

    def _write_bam(self, name: str, disk_id: str) -> None:
        if self.kind == "d81":
            self._write_bam_d81(name, disk_id)
            return
        bam = bytearray(SECTOR)
        bam[0], bam[1] = 18, 1           # first directory sector
        bam[2] = 0x41                    # 'A': DOS format
        bam[3] = 0x80 if self.ds else 0  # double-sided flag (1571)
        for t in range(1, 36):
            free, bits = self._bitmap(t)
            o = 4 * t
            bam[o] = free
            bam[o + 1:o + 4] = bits
        pet = name.upper().encode("ascii", "replace")[:16]
        bam[0x90:0xA0] = pet.ljust(16, b"\xA0")
        bam[0xA0:0xA2] = b"\xA0\xA0"
        bam[0xA2:0xA4] = disk_id.upper().encode("ascii", "replace")[:2].ljust(2, b"0")
        bam[0xA4] = 0xA0
        bam[0xA5:0xA7] = b"2A"
        bam[0xA7:0xAB] = b"\xA0" * 4
        if self.ds:
            side2 = bytearray(SECTOR)
            for t in range(36, 71):
                free, bits = self._bitmap(t)
                bam[0xDD + (t - 36)] = free
                side2[3 * (t - 36):3 * (t - 36) + 3] = bits
            o = self.ofs(53, 0)
            self.data[o:o + SECTOR] = side2
        o = self.ofs(18, 0)
        self.data[o:o + SECTOR] = bam

    def _free_sectors(self):
        """Free sectors in the order the DOS hands them out: tracks next
        to the directory track first, going outward, interleaved."""
        step = 1 if self.kind == "d81" else 10
        d = self.dirtrack
        for k in range(1, self.tracks):
            for t in (d - k, d + k):
                if not 1 <= t <= self.tracks:
                    continue
                n = self.spt(t)
                s, left = 0, set(range(n))
                while left:
                    while s not in left:
                        s = (s + 1) % n
                    left.discard(s)
                    if (t, s) not in self.used:
                        yield t, s
                    s = (s + step) % n

    def _sys_sectors(self, tracks):
        """Free sectors of the given tracks, in order (system tracks).
        Of a 1581's directory track (40) the upper half: CP/M doesn't use
        that track, and the directory keeps 40/3-19."""
        for t in tracks:
            for s in range(20 if t == 40 else 0, self.spt(t)):
                if (t, s) not in self.used:
                    yield t, s

    def add_prg(self, name: str, data: bytes, tracks=None) -> None:
        """Write a closed PRG file (data includes the load address); on
        the given tracks only, if any."""
        chunks = [data[i:i + 254] for i in range(0, len(data), 254)] or [b""]
        where = []
        free = self._sys_sectors(tracks) if tracks else self._free_sectors()
        for _ in chunks:
            try:
                ts = next(free)
            except StopIteration:
                raise SystemExit(f"disk full writing {name}")
            self.used.add(ts)
            where.append(ts)
        for i, chunk in enumerate(chunks):
            if i + 1 < len(chunks):
                link = bytes(where[i + 1])
            else:
                link = bytes([0, len(chunk) + 1])
            self.write(*where[i], link + chunk)
        self.add_dirent(name, where[0], len(chunks))

    def add_dirent(self, name: str, first, blocks: int) -> None:
        """A closed PRG's CBM directory entry."""
        dt, ds = (40, 3) if self.kind == "d81" else (18, 1)
        dirsec = bytearray(self.read(dt, ds))
        for slot in range(8):
            o = slot * 32
            if dirsec[o + 2] == 0:
                break
        else:
            raise SystemExit("directory full (8 files)")
        dirsec[o + 2] = 0x82                         # PRG, closed
        dirsec[o + 3], dirsec[o + 4] = first
        dirsec[o + 5:o + 21] = self._pet(name, 16, b"\xA0")
        dirsec[o + 30:o + 32] = blocks.to_bytes(2, "little")
        self.write(dt, ds, dirsec)

    def add_partition(self, name: str, first: int, last: int) -> None:
        """A 1581 partition (type CBM) over whole tracks first..last."""
        dt, ds = 40, 3
        dirsec = bytearray(self.read(dt, ds))
        for slot in range(8):
            o = slot * 32
            if dirsec[o + 2] == 0:
                break
        else:
            raise SystemExit("directory full (8 files)")
        dirsec[o + 2] = 0x85                         # CBM partition, closed
        dirsec[o + 3], dirsec[o + 4] = first, 0
        dirsec[o + 5:o + 21] = self._pet(name, 16, b"\xA0")
        blocks = sum(self.spt(t) for t in range(first, last + 1))
        dirsec[o + 30:o + 32] = blocks.to_bytes(2, "little")
        self.write(dt, ds, dirsec)

    def finish(self, name: str, disk_id: str) -> None:
        self._write_bam(name, disk_id)


class Cpm1581:
    """CP/M 2.2 on a 1581 (src/bios/fd1581.z80): CP/M track t is half a
    DOS track, 40 records; DOS track = t/2 + 1, skipping track 40; DOS
    sector = (t & 1) * 20 + record / 2. DPB: SPT 40, 2K blocks, DSM 384,
    DRM 255, OFF 4 (DOS tracks 1-2: system)."""

    SPT = 40
    BLS = 2048
    DSM = 384
    DRM = 255
    OFF = 4
    TRACKS = 158                    # 79 DOS tracks x 2
    DIRBLKS = 4                     # (DRM + 1) * 32 / BLS
    RPB = BLS // 128                # records per block

    def __init__(self, img: "Image"):
        if img.kind != "d81":
            raise SystemExit("--cpm1581 needs a .d81 image")
        self.img = img
        self.dir = bytearray(b"\xE5" * ((self.DRM + 1) * 32))
        self.nent = 0
        self.used = set(range(self.DIRBLKS))
        for t in range(self.OFF, self.TRACKS):        # E5 everywhere
            for r in range(0, self.SPT, 2):
                dt, ds, _ = self.dos(t, r)
                img.write(dt, ds, b"\xE5" * SECTOR)
        img.add_partition("CP/M AREA 1", 3, 39)
        img.add_partition("CP/M AREA 2", 41, 80)

    @staticmethod
    def dos(track: int, rec: int):
        """CP/M track, record -> DOS track, DOS sector, byte offset."""
        t = track // 2 + 1
        if t >= 40:
            t += 1
        return t, (track & 1) * 20 + rec // 2, (rec & 1) * 128

    def put_record(self, n: int, data: bytes) -> None:
        """Record n of the data area (block 0 = record 0)."""
        t, s, o = self.dos(self.OFF + n // self.SPT, n % self.SPT)
        sec = bytearray(self.img.read(t, s))
        sec[o:o + 128] = bytes(data).ljust(128, b"\x1A")
        self.img.write(t, s, sec)

    def get_record(self, n: int) -> bytes:
        t, s, o = self.dos(self.OFF + n // self.SPT, n % self.SPT)
        return self.img.read(t, s)[o:o + 128]

    @staticmethod
    def _spec(fname: str):
        """[U:]NAME.EXT[/S] -> user, NAME.EXT, SYS attribute."""
        user, sys_ = 0, False
        if fname.upper().endswith("/S"):
            fname, sys_ = fname[:-2], True
        if ":" in fname:
            u, fname = fname.split(":", 1)
            if not u.isdigit() or int(u) > 15:
                raise SystemExit(f"bad user area in {u}:{fname}")
            user = int(u)
        return user, fname, sys_

    @staticmethod
    def _name(fname: str) -> bytes:
        base, _, ext = fname.upper().partition(".")
        if not base or len(base) > 8 or len(ext) > 3:
            raise SystemExit(f"bad CP/M file name {fname}")
        return base.ljust(8).encode("ascii") + ext.ljust(3).encode("ascii")

    def add_file(self, fname: str, data: bytes, start=None) -> None:
        recs = [data[i:i + 128] for i in range(0, len(data), 128)] or []
        nblk = (len(recs) + self.RPB - 1) // self.RPB
        if start is None:
            start = 0
            while any(b in self.used for b in range(start, start + nblk)):
                start += 1
        blocks = list(range(start, start + nblk))
        if blocks and (blocks[-1] > self.DSM or any(b in self.used for b in blocks)):
            raise SystemExit(f"{fname}: blocks {start}-{start + nblk - 1} not free")
        self.used.update(blocks)
        for i, r in enumerate(recs):
            b = blocks[i // self.RPB]
            self.put_record(b * self.RPB + i % self.RPB, r)
        user, fname, sys_ = self._spec(fname)
        name = bytearray(self._name(fname))
        if sys_:
            name[9] |= 0x80                             # t2: SYS
        nx = max(1, (len(recs) + 127) // 128)           # 16K extents
        for x in range(nx):
            if self.nent > self.DRM:
                raise SystemExit("CP/M directory full")
            e = bytearray(32)
            e[0] = user
            e[1:12] = name
            e[12] = x & 0x1F                            # EX
            e[14] = x >> 5                              # S2
            e[15] = min(128, len(recs) - 128 * x)       # RC
            for k, b in enumerate(blocks[8 * x:8 * x + 8]):
                e[16 + 2 * k:18 + 2 * k] = b.to_bytes(2, "little")
            self.dir[32 * self.nent:32 * self.nent + 32] = e
            self.nent += 1

    def add_shared_prg(self, fname: str, data: bytes) -> None:
        """A PRG for the KERNAL's LOAD in the CP/M area: a CBM file whose
        sectors are also the blocks of a (SYS) CP/M file of that name, so
        both sides know them as taken. For a system too long for the
        system tracks. The CP/M file shows the DOS's sector links."""
        chunks = [data[i:i + 254] for i in range(0, len(data), 254)]
        nblk = (2 * len(chunks) + self.RPB - 1) // self.RPB
        start = 0
        while any(b in self.used for b in range(start, start + nblk)):
            start += 1
        where = []
        for i in range(len(chunks)):
            r = start * self.RPB + 2 * i
            where.append(self.dos(self.OFF + r // self.SPT, r % self.SPT)[:2])
        raw = b""
        for i, c in enumerate(chunks):
            last = i + 1 == len(chunks)
            raw += (bytes([0, len(c) + 1] if last else where[i + 1]) + c).ljust(SECTOR, b"\0")
        self.add_file(fname + "/S", raw, start)
        self.img.add_dirent(fname, where[0], len(chunks))

    def add_submit(self, commands) -> None:
        """$$$.SUB: the CCP reads the last record first."""
        recs = b""
        for c in reversed(commands):
            c = c.upper().encode("ascii")
            if len(c) > 125:
                raise SystemExit(f"--sub {c!r}: too long")
            recs += (bytes([len(c)]) + c + b"\0").ljust(128, b"\0")
        self.add_file("$$$.SUB", recs)

    def finish(self) -> None:
        for i in range(len(self.dir) // 128):
            self.put_record(i, self.dir[128 * i:128 * i + 128])

    def read_file(self, fname: str) -> bytes:
        """The data of a file ([U:]NAME.EXT), by its directory entries
        (tests); attributes ignored."""
        user, fname, _ = self._spec(fname)
        name = self._name(fname)
        exts = {}
        for i in range(len(self.dir) // 32):
            e = self.dir[32 * i:32 * i + 32]
            if e[0] == user and bytes(b & 0x7F for b in e[1:12]) == name:
                exts[e[12] + 32 * e[14]] = e
        out = b""
        for x in sorted(exts):
            e = exts[x]
            blocks = [int.from_bytes(e[16 + 2 * k:18 + 2 * k], "little") for k in range(8)]
            for r in range(e[15]):
                out += self.get_record(blocks[r // self.RPB] * self.RPB + r % self.RPB)
        return out

    @classmethod
    def load(cls, img: "Image") -> "Cpm1581":
        """Read the CP/M directory of an existing image (tests)."""
        c = cls.__new__(cls)
        c.img = img
        c.dir = bytearray()
        for i in range((cls.DRM + 1) * 32 // 128):
            c.dir += c.get_record(i)
        return c


def build(out: str, boot: bytes, extra: bytes, name: str, disk_id: str,
          prgs=(), cpm1581=False, cpmfiles=(), sub=(), shared=()) -> Image:
    kind = out.lower().rsplit(".", 1)[-1]
    img = Image(kind if kind in ("d71", "d81") else "d64")
    img.format(name, disk_id)

    if boot is None:                # no boot sector: a disk that can't boot
        if extra:
            raise SystemExit("--extra needs --boot")
    else:
        if boot[:3] != b"CBM":
            raise SystemExit("boot sector must start with 'CBM'")
        if len(boot) > SECTOR:
            raise SystemExit(f"boot sector is {len(boot)} bytes, max 256")
        nextra = (len(extra) + SECTOR - 1) // SECTOR
        room = img.spt(1) - 1
        if nextra > room:
            raise SystemExit(f"{nextra} extra sectors do not fit on track 1 (max {room})")
        boot = bytearray(boot.ljust(SECTOR, b"\0"))
        boot[6] = nextra
        img.write(1, 0, boot)
        for i in range(nextra):
            img.write(1, 1 + i, extra[i * SECTOR:(i + 1) * SECTOR])
    if cpm1581:
        for fname, data in prgs:    # first in the directory: RUN"*" finds them
            img.add_prg(fname, data, tracks=(1, 2, 40))   # the system tracks
        cpm = Cpm1581(img)
        for fname, data in shared:
            cpm.add_shared_prg(fname, data)
        for fname, data, start in cpmfiles:
            cpm.add_file(fname, data, start)
        if sub:
            cpm.add_submit(sub)
        cpm.finish()
    else:
        if cpmfiles or sub:
            raise SystemExit("--cpmfile and --sub need --cpm1581")
        for fname, data in prgs:
            img.add_prg(fname, data)

    img.finish(name, disk_id)
    return img


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("out", help="output image, .d64, .d71 or .d81")
    ap.add_argument("--boot", help="boot sector binary (<= 256 bytes); none: the disk can't boot")
    ap.add_argument("--extra", help="raw data for track 1 sector 1 onwards")
    ap.add_argument("--name", default="CPM22", help="disk name (16 chars)")
    ap.add_argument("--id", default="22", help="disk ID (2 chars)")
    ap.add_argument("--prg", action="append", default=[], metavar="NAME=PATH,ADDR",
                    help="add PATH as PRG file NAME loading at ADDR (hex)")
    ap.add_argument("--shared", action="append", default=[], metavar="NAME=PATH",
                    help="a PRG (with its load address) in the CP/M area, also a CP/M file")
    ap.add_argument("--cpm1581", action="store_true",
                    help="a CP/M 2.2 1581 disk (.d81): system tracks + CP/M area")
    ap.add_argument("--cpmfile", action="append", default=[], metavar="[U:]NAME.EXT[/S]=PATH[@BLOCK]",
                    help="add PATH to the CP/M directory as NAME.EXT (in user U; /S: SYS)")
    ap.add_argument("--sub", action="append", default=[], metavar="COMMAND",
                    help="a command for $$$.SUB (run by the CCP at boot), in order")
    a = ap.parse_args(argv)

    cpmfiles = []
    for spec in a.cpmfile:
        try:
            fname, path = spec.split("=", 1)
            start = None
            if "@" in path:
                path, blk = path.rsplit("@", 1)
                start = int(blk, 0)
        except ValueError:
            raise SystemExit(f"--cpmfile {spec}: want NAME.EXT=PATH[@BLOCK]")
        cpmfiles.append((fname, open(path, "rb").read(), start))

    prgs = []
    for spec in a.prg:
        try:
            fname, rest = spec.split("=", 1)
            path, addr = rest.rsplit(",", 1)
            load = int(addr, 16)
        except ValueError:
            raise SystemExit(f"--prg {spec}: want NAME=PATH,ADDR")
        prgs.append((fname, load.to_bytes(2, "little") + open(path, "rb").read()))

    shared = [(n, open(p, "rb").read()) for n, p in (s.split("=", 1) for s in a.shared)]
    boot = open(a.boot, "rb").read() if a.boot else None
    extra = open(a.extra, "rb").read() if a.extra else b""
    img = build(a.out, boot, extra, a.name, a.id, prgs, a.cpm1581, cpmfiles, a.sub, shared)
    with open(a.out, "wb") as f:
        f.write(img.data)
    n = (len(extra) + SECTOR - 1) // SECTOR
    files = "".join(f", {f} ({(len(d) + 253) // 254} blocks)" for f, d in prgs)
    if a.cpm1581:
        files += f", CP/M: {len(cpmfiles)} file(s)" + (", $$$.SUB" if a.sub else "")
    what = f"boot sector + {n} extra sector(s)" if a.boot else "no boot sector"
    print(f"{a.out}: {what}{files}, {len(img.data)} bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
