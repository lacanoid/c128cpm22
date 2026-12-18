#!/usr/bin/env python3
"""mkd64.py - build a bootable C128 disk image (.d64 or .d71).

Makes a freshly formatted, empty CBM DOS image, writes a C128 boot
sector to track 1 sector 0 and optional extra raw sectors after it,
and marks every sector it writes as used in the BAM, so the drive's
DOS will not hand them out to files later.

  mkd64.py OUT.d64 --boot bootsect.bin [--extra z80code.bin] [--name NAME] [--id ID]
  mkd64.py OUT.d71 ...              (double-sided 1571 image)

C128 boot sector (read to $0B00 by the KERNAL's BOOT_CALL):
  +0  "CBM"
  +3  load address of the extra sectors (lo, hi)
  +5  bank
  +6  number of extra sectors, read from track 1 sector 1, 2, ...
  +7  message (0-terminated), then a file name (0-terminated), then code
Byte +6 is patched here to match --extra, so the source can leave it 0.

Only the Python standard library is used.
"""

import argparse
import sys

SECTOR = 256

# sectors per track, tracks 1..35 (side 2 of a .d71 repeats it)
def sectors_per_track(track: int) -> int:
    t = track if track <= 35 else track - 35
    if t <= 17:
        return 21
    if t <= 24:
        return 19
    if t <= 30:
        return 18
    return 17


class Image:
    def __init__(self, double_sided: bool):
        self.ds = double_sided
        self.tracks = 70 if double_sided else 35
        self.offsets = {}
        off = 0
        for t in range(1, self.tracks + 1):
            self.offsets[t] = off
            off += sectors_per_track(t) * SECTOR
        self.data = bytearray(off)
        self.used = set()

    def ofs(self, track: int, sector: int) -> int:
        if not 1 <= track <= self.tracks:
            raise ValueError(f"track {track} out of range")
        if not 0 <= sector < sectors_per_track(track):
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
        # directory: one empty sector, 18/1, end of chain
        self.write(18, 1, bytes([0x00, 0xFF]))
        if self.ds:
            # 1571: track 53 holds side 2's BAM bitmaps; the whole track is
            # reserved, as the 1571 formats it
            for s in range(sectors_per_track(53)):
                self.used.add((53, s))
        self.used.add((18, 0))
        self._write_bam(name, disk_id)

    def _bitmap(self, track: int):
        n = sectors_per_track(track)
        bits = 0
        for s in range(n):
            if (track, s) not in self.used:
                bits |= 1 << s
        free = bin(bits).count("1")
        return free, bytes([bits & 0xFF, (bits >> 8) & 0xFF, (bits >> 16) & 0xFF])

    def _write_bam(self, name: str, disk_id: str) -> None:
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

    def finish(self, name: str, disk_id: str) -> None:
        self._write_bam(name, disk_id)


def build(out: str, boot: bytes, extra: bytes, name: str, disk_id: str) -> Image:
    double = out.lower().endswith(".d71")
    img = Image(double)
    img.format(name, disk_id)

    if boot[:3] != b"CBM":
        raise SystemExit("boot sector must start with 'CBM'")
    if len(boot) > SECTOR:
        raise SystemExit(f"boot sector is {len(boot)} bytes, max 256")

    nextra = (len(extra) + SECTOR - 1) // SECTOR
    if nextra > sectors_per_track(1) - 1:
        raise SystemExit(f"{nextra} extra sectors do not fit on track 1 (max 20)")
    boot = bytearray(boot.ljust(SECTOR, b"\0"))
    boot[6] = nextra
    img.write(1, 0, boot)
    for i in range(nextra):
        img.write(1, 1 + i, extra[i * SECTOR:(i + 1) * SECTOR])

    img.finish(name, disk_id)
    return img


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("out", help="output image, .d64 or .d71")
    ap.add_argument("--boot", required=True, help="boot sector binary (<= 256 bytes)")
    ap.add_argument("--extra", help="raw data for track 1 sector 1 onwards")
    ap.add_argument("--name", default="CPM22", help="disk name (16 chars)")
    ap.add_argument("--id", default="22", help="disk ID (2 chars)")
    a = ap.parse_args(argv)

    boot = open(a.boot, "rb").read()
    extra = open(a.extra, "rb").read() if a.extra else b""
    img = build(a.out, boot, extra, a.name, a.id)
    with open(a.out, "wb") as f:
        f.write(img.data)
    n = (len(extra) + SECTOR - 1) // SECTOR
    print(f"{a.out}: boot sector + {n} extra sector(s), {len(img.data)} bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
