#!/usr/bin/env python3
"""mksfx.py IN.s OUT.SFX - a sonido64 KLING table (.byte rows of 12,
each with "; n NAME") as a .SN64 file: 00 C0, "SFX", 1, n, the rows,
then the 8-byte names (upper case, spaces). SOUND.COM loads it."""
import re, sys

def parse(path):
    rows, names = [], []
    for line in open(path, encoding='ascii'):
        m = re.match(r'\s*\.byte\s+([^;]*);\s*\d+\s+(.*)$', line)
        if not m:
            continue
        vals = []
        for v in m.group(1).split(','):
            v = v.strip()
            vals.append(int(v[1:], 16) if v.startswith('$') else int(v))
        if len(vals) != 12 or any(not 0 <= v <= 255 for v in vals):
            sys.exit(f'{path}: a row is not 12 bytes: {line.strip()}')
        rows.append(bytes(vals))
        names.append(m.group(2).split('(')[0].strip(' -\t').upper()[:8].ljust(8).encode('ascii'))
    if not 1 <= len(rows) <= 255:
        sys.exit(f'{path}: {len(rows)} rows')
    return rows, names

def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    rows, names = parse(sys.argv[1])
    data = b'\x00\xc0SFX\x01' + bytes([len(rows)]) + b''.join(rows) + b''.join(names)
    open(sys.argv[2], 'wb').write(data)

if __name__ == '__main__':
    main()
