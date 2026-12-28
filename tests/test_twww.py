"""TWWW.COM on a host Z80 with a VDC (tests/z80run.c -v), against a small proxy
that speaks the page format, version 1 (docs/WWW.md)."""
import http.server
import os
import re
import shutil
import subprocess
import tempfile
import threading
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B = os.path.join(ROOT, "build")
WAIT = b"\xff"          # no key for a while: the rest of the page comes in


def screen(rows, places=()):
    body = bytes([len(places)]) + b"".join(bytes([r, c, w, k]) + n.to_bytes(2, "little") for r, c, w, k, n in places)
    body += b"".join(r + b"\x01" for r in rows) + b"\0"
    return len(body).to_bytes(2, "little") + body


def answer(screens, first=0, total=None, name=b"AAAAAAAA", title=b"Title", row=0):
    return (b"WWW1\0" + bytes([80, 23]) + (total or len(screens)).to_bytes(2, "little") + first.to_bytes(2, "little")
            + bytes([len(screens)]) + row.to_bytes(2, "little") + name + bytes([len(title)]) + title + b"\3url"
            + b"".join(screens))


HOME = answer([screen([b"plain \x04\x01link\x04\0 end", b"", b"\x02\x05=\x03\x03x\x05\x99y\x12\1\2z", b"Name: \x04\x0a\x03\x0a"],
                      [(0, 6, 4, 0, 7), (3, 6, 10, 1, 9)])])
LONG = [screen([b"screen %d" % i, b"."]) for i in range(40)]


class Proxy(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.server.seen.append(self.path)
        q = dict(re.findall(r"[?&](\w+)=([^&]*)", self.path))
        if q.get("u") == "broken" or q.get("p") == "CCCCCCCC":
            out = answer([HOME[32:]], name=b"CCCCCCCC")[:60]
        elif q.get("u") == "junk":
            out = b"<html>not ours</html>" * 3
        elif self.path.startswith("/go") or q.get("p") == "BBBBBBBB":
            n = int(q.get("n", 0))
            out = answer(LONG[n:n + 4], n, 40, b"BBBBBBBB", b"Long")
        else:
            out = HOME
        self.send_response(200)
        self.send_header("Content-Length", str(len(out)))
        self.end_headers()
        self.wfile.write(out)

    def log_message(self, *a):
        pass


@unittest.skipUnless(os.path.exists(os.path.join(B, "twww.com")) and shutil.which("curl"), "make build/twww.com first")
class Twww(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.mkdtemp()
        cls.run80 = os.path.join(cls.dir, "z80run")
        subprocess.run(["cc", "-O2", "-w", "-o", cls.run80, os.path.join(ROOT, "tests", "z80run.c")], check=True)
        cls.proxy = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Proxy)
        cls.proxy.seen = []
        threading.Thread(target=cls.proxy.serve_forever, daemon=True).start()
        cls.files = os.path.join(cls.dir, "disk")
        os.mkdir(cls.files)
        with open(os.path.join(cls.files, "CONFIG.INI"), "wb") as f:
            f.write(b"[NET]\r\n; PROXY=no.no\r\nproxy=127.0.0.1:%d ; ours\r\n\x1a" % cls.proxy.server_port)

    @classmethod
    def tearDownClass(cls):
        cls.proxy.shutdown()
        cls.proxy.server_close()
        shutil.rmtree(cls.dir)

    def go(self, keys, *args):
        """-> the screen's rows, their attributes"""
        del self.proxy.seen[:]
        k = os.path.join(self.dir, "keys")
        with open(k, "wb") as f:
            f.write(keys)
        env = dict(os.environ, no_proxy="*")
        out = subprocess.run([self.run80, os.path.join(B, "twww.com"), self.files, k, "-n", "http", "-v", *args],
                             stdout=subprocess.PIPE, timeout=100, env=env).stdout.split(b"\n")
        self.why = out[-2].split()[0]
        if self.why == b"keys":
            self.assertEqual(len(out), 52)
        return out[:25], [bytes.fromhex(x.decode()) for x in out[25:50]] if self.why == b"keys" else None

    def test_page(self):
        s, a = self.go(WAIT)
        self.assertRegex(self.proxy.seen[0], r"^/page\?h=23&w=80&m=\d+&u=$")
        self.assertTrue(s[0].startswith(b" Title") and b" 1/1" in s[0], s[0])
        self.assertEqual(s[1].rstrip(), b"plain link end")
        self.assertEqual(s[3].rstrip(), b"=====   xyz")
        self.assertEqual([x & 0x7F for x in a[1][5:11]], [0x0E] + [0x47] * 4 + [0x0E])   # chosen

    def test_address(self):
        self.go(WAIT, "HTTP://X.Y/^A", "B")
        self.assertTrue(self.proxy.seen[0].endswith("&u=http://x.y/A"), self.proxy.seen)
        self.go(b"gp q\x7f\x7f z\r" + WAIT)
        self.assertTrue(self.proxy.seen[1].endswith("&u=p%20z"), self.proxy.seen)

    def test_long(self):
        """a screen that is not here is fetched; back finds the old place"""
        s, _ = self.go(b"\r" + WAIT + b"   " + WAIT)
        self.assertTrue(self.proxy.seen[1].startswith("/go?p=AAAAAAAA&l=7&m="))
        self.assertEqual((s[1].rstrip(), len(self.proxy.seen)), (b"screen 3", 2))
        s, _ = self.go(b"\r    " + WAIT)
        self.assertIn("p=BBBBBBBB&n=4&", self.proxy.seen[2])
        self.assertEqual(s[1].rstrip(), b"screen 4")
        s, _ = self.go(b"\r>b" + WAIT)
        self.assertEqual(s[1].rstrip(), b"screen 38")
        self.assertIn(b"39/40", s[0])
        s, _ = self.go(b"\r> \x7f" + WAIT)
        self.assertIn("p=AAAAAAAA&n=0&", self.proxy.seen[-1])
        self.assertEqual(s[1].rstrip(), b"plain link end")

    def test_field(self):
        s, a = self.go(b"\t\rab&c longer text\t" + WAIT)
        self.assertEqual(s[4].rstrip(), b"Name: onger text")
        self.go(b"\t\rab&c d\r" + WAIT)
        self.assertRegex(self.proxy.seen[1], r"^/go\?p=AAAAAAAA&l=9&v9=ab%26c\+d&m=\d+$")

    def test_faults(self):
        for u in ("broken", "junk"):
            s, _ = self.go(WAIT, u)
            self.assertIn(b"No answer from the proxy", s[24])
        s, _ = self.go(b"r" + WAIT, "junk")      # R asks again
        self.assertEqual(len(self.proxy.seen), 2)
        self.go(b"q")
        self.assertEqual(self.why, b"exit")


if __name__ == "__main__":
    unittest.main()
