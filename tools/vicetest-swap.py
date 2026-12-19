#!/usr/bin/env python3
"""vicetest-swap.py - boot a disk in x128 and change a disk mid-run.

    tools/vicetest-swap.py IMAGE.d81 OUT.png NEW.d81 [CYCLES]

Like tools/vicetest.sh (x128 in the background, warp, 80 columns, a
1581 on drive 8, the screen saved to OUT.png when CYCLES run out), but
with a second 1581 as drive 9 (VICE_OPTS attaches its first image) and
the remote monitor on. When CKSWAP.COM (src/test/cpm/ckswap.z80) sets FD05
to 5Ah, NEW.d81 goes into drive 9 and FD06 = A5h lets CKSWAP go on.
X128 picks the binary; VICE_TIMEOUT (default 300 s) ends a hung run.
Exit status 0 if the swap happened, 1 if not.
"""

import os
import shlex
import socket
import subprocess
import sys
import time

PORT = 6521


def mon(sock, cmd, wait=0.4):
    sock.sendall((cmd + "\n").encode())
    out, end = b"", time.time() + wait
    while time.time() < end:
        try:
            d = sock.recv(65536)
            if not d:
                break
            out += d
            end = time.time() + wait
        except socket.timeout:
            pass
    return out.decode("latin1")


def main() -> int:
    if len(sys.argv) < 4:
        print(__doc__, file=sys.stderr)
        return 2
    img, out, new = (os.path.abspath(a) for a in sys.argv[1:4])
    cycles = sys.argv[4] if len(sys.argv) > 4 else "300000000"
    x128 = os.environ.get("X128", "x128")
    limit = float(os.environ.get("VICE_TIMEOUT", "300"))
    if os.path.exists(out):
        os.remove(out)
    env = dict(os.environ, SDL_MAC_BACKGROUND_APP="1")
    args = [x128, "-default", "-80col", "-warp", "-drive8type", "1581",
            "-drive9type", "1581"] + shlex.split(os.environ.get("VICE_OPTS", "")) + [
            "-8", img, "-remotemonitor",
            "-remotemonitoraddress", f"ip4://127.0.0.1:{PORT}",
            "-limitcycles", cycles, "-exitscreenshot", out]
    p = subprocess.Popen(args, env=env, stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL)
    start, swapped = time.time(), False
    try:
        sock = None
        while sock is None and time.time() - start < 20:
            try:
                sock = socket.create_connection(("127.0.0.1", PORT))
            except OSError:
                time.sleep(0.5)
        if sock is None:
            print("no monitor connection", file=sys.stderr)
            return 1
        sock.settimeout(0.2)
        while time.time() - start < limit and not os.path.exists(out):
            mon(sock, "bank ram00")
            r = mon(sock, "m fd05 fd05", 0.8)
            if ":fd05  5a" in r.lower():
                mon(sock, f'attach "{new}" 9', 1.0)
                mon(sock, "bank ram00")
                mon(sock, "> fd06 a5")
                swapped = True
                mon(sock, "x")
                break
            mon(sock, "x", 0.1)
            time.sleep(1.0)
        sock.close()
        while time.time() - start < limit and p.poll() is None:
            time.sleep(0.5)
    finally:
        if p.poll() is None:
            p.kill()
        # the macOS wrapper may leave the real x128 running
        subprocess.run(["pkill", "-f", "--", f"-exitscreenshot {out}"],
                       stderr=subprocess.DEVNULL)
    print("swapped" if swapped else "no swap request seen")
    return 0 if swapped else 1


if __name__ == "__main__":
    sys.exit(main())
