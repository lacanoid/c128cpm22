"""Read M: (the REU RAM disk, CP/M 3's layout) out of a VICE REU image.

    python3 tests/check_reu.py IMAGE                  list M:
    python3 tests/check_reu.py --make IMAGE SIZEK [NAME=FIRST-LAST ...]
                                  a REU image with an EBR of these
                                  partitions (bank:page, hex) if any;
                                  every page but M:'s (CPM) and, if a
                                  file IMAGE.base exists, its bytes at
                                  0, filled with its own number
    python3 tests/check_reu.py --installed IMAGE DISK.d81   REU INSTALL
    python3 tests/check_reu.py --installed-all IMAGE DISK.d81   the same,
                                  and nothing was left out
    python3 tests/check_reu.py --rest IMAGE   those pages still are, but
                                  for the ones the EBR gives CPM
    python3 tests/check_reu.py IMAGE NAME.EXT HOST    check that M:'s
                                  NAME.EXT holds HOST's bytes (pairs repeat)

The layout is Commodore's CP/M 3 one (refs/c128cpm/cpm/cxramdsk.asm,
src/bios/reu.z80): record n at REU address n*128 from 0, the directory
first, 8-bit block numbers, from the start of the EBR's CPM partition
(REU address 0 without an EBR). 128K: 1K blocks, 64 entries; larger: 2K
blocks, 128 entries (256K: 128 blocks, else 256). Entry 0 is CP/M 3's
directory label; over 512K ours, with the block shift in its byte 15.
Exit 1 if the label or a file is missing or wrong.
"""

import sys

import os

LABEL = b" ERTWINE VON"
OURS = b" C128CPM22  "
SIG = b"XEBR\x03"


def partitions(img):
    """[(name, first page, last page)] of the EBR, None without one."""
    ebr = img[-256:]
    if ebr[:5] != SIG:
        return None
    out = []
    for i in range(16, 80, 16):
        e = ebr[i:i + 16]
        if e[0]:
            out.append((e[:12].split(b"\0")[0].decode("latin1"),
                        e[12] | e[13] << 8, e[14] | e[15] << 8))
    return out


def mount(img):
    """M:'s bytes: the CPM partition, or the whole REU."""
    for name, first, last in partitions(img) or []:
        if name == "CPM":
            return img[(first + 31 & ~31) * 256:(last + 1 & ~31) * 256]
    return img


def geometry(m):
    if m[:12] == OURS:
        bls = 128 << m[15]
        return bls, min(64 << (m[15] - 3), 512)
    if len(m) <= 128 * 1024:
        return 1024, 64
    return 2048, 128


def make(path, sizek, parts):
    n = sizek * 4
    img = bytearray(b"".join(p.to_bytes(2, "little") * 128 for p in range(n)))
    if parts:
        ebr = bytearray(256)
        ebr[:5] = SIG
        for i, p in enumerate(parts):
            name, rng = p.split("=")
            a, b = (int(x.replace(":", ""), 16) for x in rng.split("-"))
            e = 16 + 16 * i
            ebr[e:e + len(name)] = name.encode()
            ebr[e + 12:e + 16] = a.to_bytes(2, "little") + b.to_bytes(2, "little")
        img[-256:] = ebr
    if os.path.exists(path + ".base"):
        base = open(path + ".base", "rb").read()
        img[:len(base)] = base
    open(path, "wb").write(img)
    return 0


def rest(img):
    bad = [p for p in range(len(img) // 256 - 1)
           if img[p * 256:p * 256 + 256] != p.to_bytes(2, "little") * 128
           and not any(n == "CPM" and a <= p <= b for n, a, b in partitions(img) or [])]
    for n, a, b in partitions(img) or []:
        print(f"  {n} {a >> 8:02X}:{a & 255:02X}-{b >> 8:02X}:{b & 255:02X}")
    if bad:
        print(f"FAIL: {len(bad)} pages outside CPM changed, first {bad[0]:04X}")
    else:
        print("  pages outside CPM: untouched")
    return 1 if bad else 0


def files(img):
    bls, entries = geometry(img)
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
        # 16 blocks an entry; with larger blocks an entry is EXM + 1
        # logical extents: rc counts the last one's records
        recs_per_entry = 16 * bls // 128
        last = n == len(exts) - 1
        if last:
            logical = ext_no & (bls // 1024 - 1)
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


def installed(path, d81, everything=False):
    """REU INSTALL: every file of the .d81 (cpmimg reads it) is on M:,
    the same bytes, SYS and read only as there, and M: is the boot drive.
    M: may be too small for all of user areas 2 and up."""
    import subprocess
    import tempfile
    tool = os.path.join(os.path.dirname(__file__), "..", "build", "cpmimg")
    d81, tool = os.path.abspath(d81), os.path.abspath(tool)
    img = mount(open(path, "rb").read())
    entries = geometry(img)[1]
    names = sorted(files(img)[0])
    bad = 0 if img[14:15] == b"M" else 1
    if bad:
        print("FAIL: M: is not the boot drive")
    count = left = 0
    for user in range(16):
        with tempfile.TemporaryDirectory() as d:
            subprocess.run([tool, d81, "get", f"{user}:*.*"], cwd=d,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            for f in sorted(os.listdir(d)):
                name = f.upper() if "." in f else f.upper() + "."
                if name == "$$$.SUB":
                    continue
                count += 1
                want = open(os.path.join(d, f), "rb").read()
                if (user, name) not in names and user >= 2:
                    count -= 1      # M: full: user 2 and up may miss some
                    left += 1
                elif (user, name) not in names:
                    print(f"FAIL: {user}:{name} is not on M:")
                    bad = 1
                elif read(img, name, user) != want:
                    print(f"FAIL: {user}:{name} differs")
                    bad = 1
    if everything and left:
        print(f"FAIL: {left} files left out")
        bad = 1
    attr = sum(1 for i in range(entries)
               if img[i * 32] < 16 and img[i * 32 + 10] & 0x80)
    print(f"  {count} files of {os.path.basename(d81)} compared with M:'s "
          f"{len(names)}, {attr} SYS entries, {left} of user 2 and up "
          f"left out: {'FAIL' if bad else 'OK'}")
    return 1 if bad or not count or count != len(names) else 0


def main(args):
    if args[:1] == ["--installed"]:
        return installed(args[1], args[2])
    if args[:1] == ["--installed-all"]:
        return installed(args[1], args[2], True)
    if args[:1] == ["--make"]:
        return make(args[1], int(args[2]), args[3:])
    if args[:1] == ["--rest"]:
        return rest(open(args[1], "rb").read())
    if not args or len(args) % 2 == 0:
        print(__doc__, file=sys.stderr)
        return 2
    whole = open(args[0], "rb").read()
    img = mount(whole)
    bad = 0
    if img[:12] not in (LABEL, OURS):
        print(f"FAIL: {args[0]}: no directory label on M:")
        bad += 1
    if len(args) == 1:
        fl, bls = files(img)
        print(f"{args[0]}: {len(whole) // 1024}K, M: {len(img) // 1024}K, {bls // 1024}K blocks, label"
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
