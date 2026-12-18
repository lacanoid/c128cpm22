#!/usr/bin/env python3
"""mkd64.py - build a bootable C128 disk image (.d64, .d71 or .d81).

Makes a freshly formatted, empty CBM DOS image, writes a C128 boot
sector to track 1 sector 0 and optional extra raw sectors after it,
and marks every sector it writes as used in the BAM, so the drive's
DOS will not hand them out to files later.

  mkd64.py OUT.d64 --boot bootsect.bin [--extra z80code.bin] [--name NAME] [--id ID]
           [--prg NAME=PATH,ADDR ...]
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

    def add_prg(self, name: str, data: bytes) -> None:
        """Write a closed PRG file (data includes the load address)."""
        chunks = [data[i:i + 254] for i in range(0, len(data), 254)] or [b""]
        where = []
        free = self._free_sectors()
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
        dt, ds = (40, 3) if self.kind == "d81" else (18, 1)
        dirsec = bytearray(self.read(dt, ds))
        for slot in range(8):
            o = slot * 32
            if dirsec[o + 2] == 0:
                break
        else:
            raise SystemExit("directory full (8 files)")
        dirsec[o + 2] = 0x82                         # PRG, closed
        dirsec[o + 3], dirsec[o + 4] = where[0]
        dirsec[o + 5:o + 21] = self._pet(name, 16, b"\xA0")
        dirsec[o + 30:o + 32] = len(chunks).to_bytes(2, "little")
        self.write(dt, ds, dirsec)

    def finish(self, name: str, disk_id: str) -> None:
        self._write_bam(name, disk_id)


def build(out: str, boot: bytes, extra: bytes, name: str, disk_id: str,
          prgs=()) -> Image:
    kind = out.lower().rsplit(".", 1)[-1]
    img = Image(kind if kind in ("d71", "d81") else "d64")
    img.format(name, disk_id)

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
    for fname, data in prgs:
        img.add_prg(fname, data)

    img.finish(name, disk_id)
    return img


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("out", help="output image, .d64, .d71 or .d81")
    ap.add_argument("--boot", required=True, help="boot sector binary (<= 256 bytes)")
    ap.add_argument("--extra", help="raw data for track 1 sector 1 onwards")
    ap.add_argument("--name", default="CPM22", help="disk name (16 chars)")
    ap.add_argument("--id", default="22", help="disk ID (2 chars)")
    ap.add_argument("--prg", action="append", default=[], metavar="NAME=PATH,ADDR",
                    help="add PATH as PRG file NAME loading at ADDR (hex)")
    a = ap.parse_args(argv)

    prgs = []
    for spec in a.prg:
        try:
            fname, rest = spec.split("=", 1)
            path, addr = rest.rsplit(",", 1)
            load = int(addr, 16)
        except ValueError:
            raise SystemExit(f"--prg {spec}: want NAME=PATH,ADDR")
        prgs.append((fname, load.to_bytes(2, "little") + open(path, "rb").read()))

    boot = open(a.boot, "rb").read()
    extra = open(a.extra, "rb").read() if a.extra else b""
    img = build(a.out, boot, extra, a.name, a.id, prgs)
    with open(a.out, "wb") as f:
        f.write(img.data)
    n = (len(extra) + SECTOR - 1) // SECTOR
    files = "".join(f", {f} ({(len(d) + 253) // 254} blocks)" for f, d in prgs)
    print(f"{a.out}: boot sector + {n} extra sector(s){files}, {len(img.data)} bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
