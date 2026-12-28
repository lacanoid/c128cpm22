"""Random HZ/M programs with what they must print (tests/test_hzm.py).

Each piece is made twice: as source, and as a Python function that does the same
to an environment (the globals and the locals of a call)."""
import random

HEAD = """program random
struct S { a: byte, w: word, b: byte[3], v: word }
asm proc putc(c: byte in E) {
        LD    C,2
        JP    5
}
proc digit(b: byte) {
    if b > 9 { b += 7 }
    putc(b + '0')
}
proc hex(b: byte) {
    digit(b >> 4)
    digit(b & 15)
}
proc hexw(w: word) {
    hex(hi(w))
    hex(lo(w))
}
"""


class Env:
    def __init__(self):
        self.g, self.l = {}, [{}]
        self.left = 200000


class Maker:
    def __init__(self, seed, drop=()):
        self.drop, self.stmts = drop, 0           # statements left out: to make a failing program small
        self.r = random.Random(seed)
        self.out, self.init = [HEAD], {}
        self.locals, self.fixed, self.procs, self.count, self.loop = {}, set(), [], 0, 0

    def pick(self, *a):
        return self.r.choice(a)

    def number(self, top):
        return self.pick(0, 1, 2, self.r.randint(0, 9), self.r.randint(0, top), top, top - 1, 128, 16)

    # --- expressions: (text, function of env)
    def leaf(self, t):
        r = self.r.random()
        mine = [n for n, x in self.locals.items() if x == t]
        if mine and r < .5:
            n = self.pick(*mine)
            return n, lambda e: e.l[-1][n]
        if r < .65:
            v = self.number(255 if t == "byte" else 65535)
            return self.pick("%d" % v, "0x%X" % v), lambda e: v
        return self.memory(t)[:2]

    def memory(self, t):
        """a global: text, get, set"""
        k = self.r.randrange(4)
        if k == 0:
            n = self.pick(*(("gb0", "gb1", "gb2") if t == "byte" else ("gw0", "gw1", "gw2")))
            return n, lambda e: e.g[n], lambda e, v: e.g.__setitem__(n, v)
        if k == 1:
            n, m = ("ab", 7) if t == "byte" else ("aw", 3)
            i, f = self.expr("byte", 1)
            return "%s[(%s) & %d]" % (n, i, m), lambda e: e.g[n][f(e) & m], lambda e, v: e.g[n].__setitem__(f(e) & m, v)
        p = self.pick(None, *[n for n, x in self.locals.items() if x == "ptr"])
        if p:
            base, at = p, lambda e: e.g["as"][e.l[-1][p]]
        else:
            i, f = self.expr("byte", 1) if self.r.random() < .5 else (lambda n: ("%d" % n, lambda e: n))(self.r.randrange(4))
            base, at = "st[(%s) & 3]" % i, lambda e: e.g["as"][f(e) & 3]
        if t == "byte" and self.r.random() < .5:
            j = self.r.randrange(3)
            return "%s.b[%d]" % (base, j), lambda e: at(e)["b"][j], lambda e, v: at(e)["b"].__setitem__(j, v)
        n = "a" if t == "byte" else self.pick("w", "v")
        return "%s.%s" % (base, n), lambda e: at(e)[n], lambda e, v: at(e).__setitem__(n, v)

    def expr(self, t, d):
        if d <= 0 or self.r.random() < .2:
            return self.leaf(t)
        top = 255 if t == "byte" else 65535
        k = self.r.randrange(12)
        if k < 6:
            o = self.pick("+", "-", "+", "-", "&", "|", "^")
            a, f = self.expr(t, d - 1)
            b, g = self.expr(t, d - 1)
            if a.lstrip("(").isalnum() and a[0].isdigit() and b[0].isdigit():
                b, g = self.memory(t)[:2]
            h = {"+": lambda x, y: x + y, "-": lambda x, y: x - y, "&": lambda x, y: x & y, "|": lambda x, y: x | y,
                 "^": lambda x, y: x ^ y}[o]
            return "(%s %s %s)" % (a, o, b), lambda e: h(f(e), g(e)) & top
        a, f = self.memory(t)[:2] if self.r.random() < .5 else self.expr(t, d - 1)
        if a[0].isdigit():
            a, f = self.memory(t)[:2]
        if k == 6:
            n = self.r.randint(0, 7 if t == "byte" else 15)
            return self.pick(("(%s << %d)" % (a, n), lambda e: f(e) << n & top), ("(%s >> %d)" % (a, n), lambda e: f(e) >> n))
        if k == 7:
            n = self.r.randint(1, 13)
            return "(%s * %d)" % (a, n), lambda e: f(e) * n & top
        if k == 8:
            return self.pick(("(-%s)" % a, lambda e: -f(e) & top), ("(~%s)" % a, lambda e: ~f(e) & top),
                             ("(%s / 4)" % a, lambda e: f(e) // 4), ("(%s %% 8)" % a, lambda e: f(e) % 8))
        if k == 9 and self.procs:
            c = [p for p in self.procs if p[2] == t]
            if c:
                return self.call(self.pick(*c), d - 1)
        if t == "byte":
            a, f = self.expr("word", d - 1)
            if a[0].isdigit():
                a, f = self.memory("word")[:2]
            return self.pick(("lo(%s)" % a, lambda e: f(e) & 255), ("hi(%s)" % a, lambda e: f(e) >> 8))
        a, f = self.memory("byte")[:2]
        return "word(%s)" % a, f

    def call(self, p, d):
        n, ps, t, body = p
        args = [self.expr(q[1], min(d, 2)) for q in ps]

        def run(e):
            v = {q[0]: a[1](e) for q, a in zip(ps, args)}
            e.l.append(v)
            x = body(e)
            e.l.pop()
            return x
        return "%s(%s)" % (n, ", ".join(a[0] for a in args)), run

    def cond(self, d):
        k = self.r.randrange(6)
        if d > 0 and k == 0:
            a, f = self.cond(d - 1)
            b, g = self.cond(d - 1)
            return self.pick(("(%s && %s)" % (a, b), lambda e: f(e) and g(e)), ("(%s || %s)" % (a, b), lambda e: f(e) or g(e)))
        if d > 0 and k == 1:
            a, f = self.cond(d - 1)
            return "!(%s)" % a, lambda e: not f(e)
        if k == 2:
            c = [p for p in self.procs if p[2] == "bool"]
            if c:
                return self.call(self.pick(*c), 1)
        t = self.pick("byte", "byte", "word")
        a, f = self.expr(t, d)
        if a[0].isdigit():
            a, f = self.memory(t)[:2]
        o = self.pick("==", "!=", "<", ">", "<=", ">=")
        if self.r.random() < .5:
            v = self.r.randint(1, 200) if o not in ("==", "!=") else self.number(255)
            b, g = str(v), lambda e: v
        else:
            b, g = self.expr(t, d - 1)
            if b[0].isdigit():
                b, g = self.memory(t)[:2]
        h = {"==": lambda x, y: x == y, "!=": lambda x, y: x != y, "<": lambda x, y: x < y, ">": lambda x, y: x > y,
             "<=": lambda x, y: x <= y, ">=": lambda x, y: x >= y}[o]
        return "%s %s %s" % (a, o, b), lambda e: h(f(e), g(e))

    # --- statements: lines; the function returns None, or ("ret", v), "break", "continue"
    def block(self, d, n, ret):
        old = dict(self.locals)
        L, F = [], []
        for _ in range(n):
            self.stmts += 1
            me = self.stmts
            l, f = self.stmt(d, ret)
            if me in self.drop:
                continue
            L += ["    " + x for x in l]
            F.append(f)
        self.locals = old

        def run(e):
            e.left -= 1
            if e.left < 0:
                raise OverflowError
            for f in F:
                x = f(e)
                if x is not None:
                    return x
        return L, run

    def new(self, t):
        self.count += 1
        n = "v%d" % self.count
        self.locals[n] = t
        return n

    def stmt(self, d, ret):
        k = self.r.randrange(16)
        t = self.pick("byte", "word")
        if k < 3:
            a, f = self.expr(t, 2)
            if self.r.random() < .15:
                i, g = self.expr("byte", 1)
                n = self.new("ptr")
                return ["var %s = &st[(%s) & 3]" % (n, i)], lambda e: e.l[-1].__setitem__(n, g(e) & 3)
            n = self.new(t)
            return ["var %s: %s = %s" % (n, t, a)], lambda e: e.l[-1].__setitem__(n, f(e))
        top = 255 if t == "byte" else 65535
        if k < 9 or d <= 0:
            mine = [n for n, x in self.locals.items() if x == t and n not in self.fixed]
            if mine and self.r.random() < .5:
                n = self.pick(*mine)
                w, get, put = n, lambda e: e.l[-1][n], lambda e, v: e.l[-1].__setitem__(n, v)
            else:
                w, get, put = self.memory(t)
                while "f" in w:                 # no calls in a place: which comes first is not said
                    w, get, put = self.memory(t)
            q = self.r.random()
            if q < .2:
                return ["%s++" % w], lambda e: put(e, get(e) + 1 & top)
            a, f = self.expr(t, 2)
            if "f" in a and "(" in w:           # a call may change what the place depends on
                w, get, put = self.pick(*(("gb0", "gb1") if t == "byte" else ("gw0", "gw1"))), None, None
                n = w
                get, put = lambda e: e.g[n], lambda e, v: e.g.__setitem__(n, v)
            if q < .4:
                o = self.pick("+", "-", "^")
                h = {"+": lambda x, y: x + y, "-": lambda x, y: x - y, "^": lambda x, y: x ^ y}[o]

                def upd(e):
                    x = get(e)
                    put(e, h(x, f(e)) & top)
                if "f" in a:
                    return ["%s = %s" % (w, a)], lambda e: put(e, f(e))
                return ["%s %s= %s" % (w, o, a)], upd
            return ["%s = %s" % (w, a)], lambda e: put(e, f(e))
        if k < 12:
            c, f = self.cond(2)
            a, g = self.block(d - 1, self.r.randint(1, 3), ret)
            if self.r.random() < .5:
                b, h = self.block(d - 1, self.r.randint(1, 3), ret)
                return ["if %s {" % c] + a + ["} else {"] + b + ["}"], lambda e: g(e) if f(e) else h(e)
            return ["if %s {" % c] + a + ["}"], lambda e: g(e) if f(e) else None
        if k == 12:
            x, f = self.expr("byte", 1)
            self.loop += 1
            a, g = self.block(d - 1, self.r.randint(1, 3), ret)
            if self.r.random() < .3:
                c, h = self.cond(1)
                w = self.pick("break", "continue")
                a.append("    if %s { %s }" % (c, w))
                a.append("    gb0++")
                old = g

                def g(e):
                    v = old(e)
                    if v is None and h(e):
                        return w
                    if v is None:
                        e.g["gb0"] = e.g["gb0"] + 1 & 255
                    return v
            self.loop -= 1

            def rep(e):
                for _ in range(f(e) & 7):
                    v = g(e)
                    if v == "break":
                        break
                    if v is not None and v != "continue":
                        return v
            return ["repeat (%s) & 7 {" % x] + a + ["}"], rep
        if k == 13:
            z = self.r.randint(2, 9)
            old = dict(self.locals)
            n = self.new("byte")
            self.fixed.add(n)
            a, g = self.block(d - 1, self.r.randint(1, 3), ret)
            self.locals = old

            def loop(e):
                for i in range(z):
                    e.l[-1][n] = i
                    v = g(e)
                    if v is not None:
                        return v
            return ["for %s in 0..%d {" % (n, z)] + a + ["}"], loop
        if k == 14:
            x, f = self.expr("byte", 1)
            if x[0].isdigit():
                x, f = "gb1", lambda e: e.g["gb1"]
            cs = self.r.sample(range(6), 3)
            bs = [self.block(d - 1, 1, ret) for _ in range(4)]
            L = ["switch (%s) & 7 {" % x]
            for c, b in zip(cs, bs):
                L += ["%d {" % c] + b[0] + ["}"]
            L += ["else {"] + bs[3][0] + ["}", "}"]
            return L, lambda e: (lambda v: bs[cs.index(v)][1](e) if v in cs else bs[3][1](e))(f(e) & 7)
        if ret and self.r.random() < .5:
            return self.ret(ret)
        if self.procs:
            c, f = self.call(self.pick(*self.procs), 2)
            return [c], lambda e: (f(e), None)[1]
        return ["gb2++"], lambda e: e.g.__setitem__("gb2", e.g["gb2"] + 1 & 255)

    def ret(self, t):
        a, f = self.cond(1) if t == "bool" else self.expr(t, 2)
        return ["return " + a], lambda e: ("ret", f(e))

    def proc(self, i):
        t = self.pick("byte", "word", "bool")
        ps = [("p%d%d" % (i, j), self.pick("byte", "word")) for j in range(self.r.randint(0, 3))]
        self.locals = dict(ps)
        L, f = self.block(2, self.r.randint(1, 5), t)
        self.locals = dict(ps)
        l, g = self.ret(t)
        self.out.append("proc f%d(%s) -> %s {" % (i, ", ".join("%s: %s" % p for p in ps), t))
        self.out += L + ["    " + l[0], "}"]

        def body(e):
            v = f(e)
            return (v or g(e))[1]
        self.procs.append(("f%d" % i, ps, t, body))

    def make(self):
        """-> source, what it prints"""
        e, r = Env(), self.r
        for n in ("gb0", "gb1", "gb2", "gw0", "gw1", "gw2"):
            t = "byte" if n[1] == "b" else "word"
            v = e.g[n] = r.randint(0, 255 if t == "byte" else 65535)
            self.out.append("var %s: %s = %d" % (n, t, v))
        ab, aw = [r.randint(0, 255) for _ in range(8)], [r.randint(0, 65535) for _ in range(4)]
        e.g["ab"], e.g["aw"] = list(ab), list(aw)
        e.g["as"] = [dict(a=r.randint(0, 255), w=r.randint(0, 65535), b=[r.randint(0, 255) for _ in range(3)], v=r.randint(0, 9)) for _ in range(4)]
        self.out.append("var ab: byte[8] = { %s }" % ", ".join(map(str, ab)))
        self.out.append("var aw: word[4] = { %s }" % ", ".join(map(str, aw)))
        self.out.append("var st: S[4] = { %s }" % ", ".join("{ %d, %d, { %s }, %d }" % (s["a"], s["w"], ", ".join(map(str, s["b"])), s["v"]) for s in e.g["as"]))
        for i in range(r.randint(1, 4)):
            self.proc(i)
        self.locals = {}
        L, f = self.block(2, r.randint(2, 5), None)
        self.out += ["proc body() {"] + L + ["}", "proc main() {", "    body()"]
        for n in ("gb0", "gb1", "gb2"):
            self.out.append("    hex(%s)" % n)
        for n in ("gw0", "gw1", "gw2"):
            self.out.append("    hexw(%s)" % n)
        self.out += ["    for i in 0..8 { hex(ab[i]) }", "    for i in 0..4 { hexw(aw[i]) }",
                     "    for i in 0..4 { hex(st[i].a); hexw(st[i].w); hexw(st[i].v); for j in 0..3 { hex(st[i].b[j]) } }", "}"]
        f(e)
        g = e.g
        want = "".join("%02X" % g[n] for n in ("gb0", "gb1", "gb2")) + "".join("%04X" % g[n] for n in ("gw0", "gw1", "gw2"))
        want += "".join("%02X" % x for x in g["ab"]) + "".join("%04X" % x for x in g["aw"])
        want += "".join("%02X%04X%04X" % (s["a"], s["w"], s["v"]) + "".join("%02X" % x for x in s["b"]) for s in g["as"])
        return "\n".join(self.out) + "\n", want


def make(seed, drop=()):
    m = Maker(seed, drop)
    try:
        return m.make()
    except OverflowError:
        return None
