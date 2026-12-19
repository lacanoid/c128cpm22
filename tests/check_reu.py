"""Read M: (the REU RAM disk, CP/M 3's layout) out of a VICE REU image.

    python3 tests/check_reu.py IMAGE                  list M:
    python3 tests/check_reu.py IMAGE NAME.EXT HOST    check that M:'s
                                  NAME.EXT holds HOST's bytes (pairs repeat)

The layout is Commodore's CP/M 3 one (refs/c128cpm/cpm/cxramdsk.asm,
src/bios/reu.z80): record n at REU address n*128 from 0, the directory
first, 8-bit block numbers. 128K: 1K blocks, 64 entries; larger: 2K
blocks, 128 entries (256K: 128 blocks, else 256). Entry 0 is CP/M 3's
directory label. Exit 1 if the label or a file is missing or wrong.
"""

import sys

LABEL = b" ERTWINE VON"


def geometry(size):
    if size <= 128 * 1024:
        return 1024, 64
    return 2048, 128


def files(img):
    bls, entries = geometry(len(img))
    out = {}
    for i in range(entries):
        e = img[i * 32:i * 32 + 32]
        if e[0] > 15:  # E5h free, 20h label, 21h stamps
            continue
        name = e[1:9].decode("latin1").rstrip()
        ext = bytes(b & 0x7F for b in e[9:12]).decode("latin1").rstrip()
        key = (e[0], name + "." + ext)
        ext_no = e[12] + 32 * e[14]
        out.setdefault(key, []).append((ext_no, e[15], list(e[16:32])))
    return out, bls


def read(img, name, user=0):
    fl, bls = files(img)
    exts = sorted(fl[(user, name)])
    data = bytearray()
    for n, (ext_no, rc, blocks) in enumerate(exts):
        # 16 blocks an entry; with EXM 1 (2K blocks) an entry is two
        # logical extents: rc counts the last one's records
        recs_per_entry = 16 * bls // 128
        last = n == len(exts) - 1
        if last:
            logical = ext_no & (0 if bls == 1024 else 1)
            recs = logical * 128 + rc
        else:
            recs = recs_per_entry
        buf = bytearray()
        for b in blocks:
            if b == 0:
                break
            buf += img[b * bls:(b + 1) * bls]
        data += buf[:recs * 128]
    return bytes(data)


def main(args):
    if not args or len(args) % 2 == 0:
        print(__doc__, file=sys.stderr)
        return 2
    img = open(args[0], "rb").read()
    bad = 0
    if img[:12] != LABEL:
        print(f"FAIL: {args[0]}: no CP/M 3 directory label at REU 0")
        bad += 1
    if len(args) == 1:
        fl, bls = files(img)
        print(f"{args[0]}: {len(img) // 1024}K, {bls // 1024}K blocks, label"
              f" {'there' if not bad else 'missing'}")
        for (user, name), exts in sorted(fl.items()):
            print(f"  {user}:{name}  {len(exts)} entr{'y' if len(exts) == 1 else 'ies'}")
        return 1 if bad else 0
    for name, host in zip(args[1::2], args[2::2]):
        want = open(host, "rb").read()
        try:
            got = read(img, name)
        except KeyError:
            print(f"FAIL: {args[0]}: no {name} on M:")
            bad += 1
            continue
        if got[:len(want)] != want:
            print(f"FAIL: {args[0]}: M:{name} differs from {host}"
                  f" ({len(got)} bytes, want {len(want)})")
            bad += 1
        else:
            print(f"{args[0]}: M:{name} OK")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
