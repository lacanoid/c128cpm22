"""hzmgen.py - HZ/M's second half: instructions from steps (tools/hzm.py).

While it writes a proc it knows what value each register and memory place
holds (a "token": a base and a number added to it), so nothing is fetched
twice and HL walks through a struct by INC. Where there is more than one way,
all are tried and the shortest is kept.

Which local lives in which register is found the same way: the proc is made
over and over with one local moved to another place, as long as it gets better.
A way that would overwrite a register still needed is no way (Illegal).

A local in a register can also be parked: PUSHed for a stretch of steps that do
not use it, so that others have its register there, and POPped after it (Plan).
"""
import functools
import itertools
import json
import os
import pickle
import random
import re
import select
import traceback

PAIR = {"B": "BC", "C": "BC", "D": "DE", "E": "DE", "H": "HL", "L": "HL"}
SPEED = 1 / 40          # what a cycle counts against a byte, outside loops
FLAGS = set("ADD SUB AND OR XOR CP SBC INC DEC SRL RR RRA CCF SCF BIT NEG LDIR".split())
INV = {"Z": "NZ", "NZ": "Z", "C": "NC", "NC": "C"}


class Illegal(Exception):
    pass


def const(e):
    return sym(e.a[0], e.a[1])


def sym(base, n):
    if not base:
        return str(n & 65535 if n < 0 else n)
    n = (n + 32768 & 65535) - 32768
    return base + ("%+d" % n if n else "")


@functools.lru_cache(None)
def measure(t):
    """bytes and cycles of an instruction"""
    m, _, r = t.partition(" ")
    a, _, b = r.partition(",")
    pair = ("BC", "DE", "HL")
    r8 = "ABCDEHL"
    if m == "LD":
        if b == "(HL)" or a == "(HL)" and b in tuple(r8):
            return 1, 7
        if a == "(HL)":
            return 2, 10
        if b in ("(BC)", "(DE)") or a in ("(BC)", "(DE)"):
            return 1, 7
        if b[:1] == "(":
            return (3, 13) if a == "A" else (3, 16) if a == "HL" else (4, 20)
        if a[:1] == "(":
            return (3, 13) if b == "A" else (3, 16) if b == "HL" else (4, 20)
        if a in pair:
            return 3, 10
        return (1, 4) if b in tuple(r8) else (2, 7)
    if m in ("INC", "DEC"):
        return (1, 6) if r in pair else (1, 11) if r == "(HL)" else (1, 4)
    if m == "ADD" and a == "HL":
        return 1, 11
    if m == "SBC":
        return 2, 15
    if m in ("ADD", "SUB", "AND", "OR", "XOR", "CP"):
        x = b or a
        return (1, 4) if x in tuple(r8) else (1, 7) if x == "(HL)" else (2, 7)
    if m in ("PUSH", "POP"):
        return 1, 11
    if m in ("SRL", "RR", "BIT"):
        return (2, 12) if "(HL)" in r else (2, 8)
    if m == "LDIR":
        return 2, 60
    if m in ("NEG", "ADC"):
        return 2, 8
    if m in ("EX", "RRCA", "RLCA", "RRA", "CCF", "SCF", "CPL"):
        return 1, 4
    raise AssertionError(t)


def lo(t):
    b, n = t
    if b == "":
        return ("", n & 255)
    if isinstance(b, tuple) and b[0] == "w":
        return (b[1][0], b[1][1] + n & 255)
    return (("lo", b), n & 255)


def hi(t):
    b, n = t
    if b == "":
        return ("", n >> 8 & 255)
    if isinstance(b, tuple) and b[0] == "w" and n == 0:
        return ("", 0)
    return (("hi", b, n), 0)


class X:
    """an expression made here (tools/hzm.py's E is the same shape)"""
    __slots__ = ("op", "t", "a", "at")

    def __init__(self, op, t, *a):
        self.op, self.t, self.a, self.at = op, t, a, None


def is8(t):
    return t in ("byte", "bool")


def variables(e, out):
    if hasattr(e, "op"):
        if e.op == "v":
            out.add(e.a[0])
        for x in e.a:
            variables(x, out)
    elif isinstance(e, (list, tuple)):
        for x in e:
            variables(x, out)
    return out


def orders(moves, to, uses):
    """the orders to try for moves into registers: all of a few; of many, one
    where nobody overwrites what a later one needs, and its neighbours"""
    moves = list(moves)
    if len(moves) <= 3:
        return list(itertools.permutations(moves))
    good, left = [], moves[:]
    while left:
        free = [m for m in left if not any(set(to(m)) & uses(o) for o in left if o is not m)] or left
        m = max(free, key=lambda m: (len(uses(m)) > 0, len(to(m))))
        good.append(m)
        left.remove(m)
    return [good] + [good[:i] + [good[i + 1], good[i]] + good[i + 2:] for i in range(len(good) - 1)]


class Asm:
    """what a call of LDIR looks like to docall"""

    def __init__(self, targets, clobbers, emit):
        self.targets, self.clobbers, self.emit, self.retreg, self.ret = targets, set(clobbers), emit, None, "void"


class Plan:
    """which locals are parked on the stack where. inside[i]: the pairs on the stack
    at step i, the last one pushed last; gone[i]: the locals that are there and not in
    their registers; push[i], pop[i]: how many go there before step i, come back after
    it; leave[i]: how many come back when step i jumps"""

    def __init__(self, parks=(), inside={}, gone={}, push={}, pop={}, leave={}):
        self.parks, self.inside, self.gone, self.push, self.pop, self.leave = parks, inside, gone, push, pop, leave


class Gen:
    def __init__(self, p, loc, flow, plan=Plan()):
        self.p, self.loc, self.f, self.plan = p, loc, flow, plan
        self.on, self.off = (), 0
        self.out, self.tok, self.clob, self.z = [], {}, set(), None
        self.sum, self.limit, self.ways = 0, 1e9, {}
        self.i, self.seq, self.kills = -1, 0, 0
        self.snaps, self.dead, self.line, self.w = {}, False, p.at, SPEED

    # --- emission
    def em(self, t):
        m = t.partition(" ")[0]
        s, c = measure(t)
        if m in FLAGS and not (m in ("INC", "DEC") and t[4:] in ("BC", "DE", "HL")):
            self.z = None
            if not m in ("INC", "DEC", "BIT"):
                self.tok.pop("CF", None)
            if m in ("AND", "OR", "XOR"):
                self.tok["CF"] = False
            if m == "SCF":
                self.tok["CF"] = True
        self.add(("i", t, s, c, self.line, self.w), s + c * self.w)

    def add(self, x, c):
        self.out.append(x)
        self.sum += c
        if self.sum >= self.limit:
            raise Illegal                               # dearer than a way we have

    def cost(self, items):
        n = 0
        for x in items:
            k = x[0]
            if k == "i":
                n += x[2] + x[3] * x[-1]
            elif k == "j":
                n += 2 + 11 * x[-1]
            elif k == "c":
                n += 3 + 17 * x[-1]
            elif k == "r":
                n += 1 + 10 * x[-1]
            elif k == "t":
                n += 3 + 10 * x[-1]
        return n

    def best(self, *tiers):
        """the cheapest way; the ways of a later tier only if none before works"""
        n, tok, z, clob, total, limit = len(self.out), self.tok, self.z, self.clob, self.sum, self.limit
        if len(tiers) == 1 and len(tiers[0]) == 1:
            return tiers[0][0]()
        res = None
        for alts in tiers:
            for f in alts:
                self.tok, self.clob, self.z, self.sum = dict(tok), set(clob), z, total
                try:
                    f()
                    if res is None or self.sum < res[0]:
                        res = (self.sum, self.out[n:], self.tok, self.z, self.clob)
                        self.limit = min(limit, self.sum - 1e-9)
                except Illegal:
                    pass
                del self.out[n:]
            if res:
                break
        self.tok, self.z, self.clob, self.sum, self.limit = tok, z, clob, total, limit
        if res is None:
            raise Illegal
        self.out += res[1]
        self.sum, self.tok, self.z, self.clob = res[0], res[2], res[3], res[4]

    def near(self, e):
        """can e be an operand as it is: known, in a register or in memory"""
        if e.op in ("k", "v", "t", "addrv") or self.place(e):
            return True
        if e.op in ("lo", "hi", "w"):
            return self.near(e.a[0])
        return self.val(e)[0] == "" or self.val(e) in [self.tok.get(x) for x in ("A", "B", "C", "D", "E", "H", "L", "BC", "DE", "HL")]

    # --- what holds what
    def fresh(self, *what):
        """a value we know nothing of. Its name says where it came from, so that
        the same step from the same state always gives the same names"""
        if not what:
            self.seq += 1
            what = (self.seq,)
        return (("?", self.i, self.kills) + what, 0)

    def setr(self, r, t):
        self.tok[r] = t
        self.tok.pop(PAIR.get(r), None)
        self.clob.add(r)

    def setp(self, p, t):
        self.tok[p] = t
        self.tok[p[0]], self.tok[p[1]] = hi(t), lo(t)
        self.clob.update(p)

    def chk(self, regs, busy):
        for r in regs:
            if r in busy:
                raise Illegal

    def vr(self, *es):
        """the registers of the locals in es"""
        s = set()
        for v in variables(es, set()):
            s.update(self.loc.get(v) or "")
        return s

    def val(self, e):
        op, a, tok = e.op, e.a, self.tok
        eight = is8(e.t)
        if op == "k":
            return (a[0], a[1] & 255 if eight else a[1] & 65535)
        if op == "t":
            return a[0]
        if op == "addrv":
            return (a[0].label, 0)
        if op == "v":
            v = a[0]
            r = self.loc.get(v)
            k = r or ("v", v.id)
            t = tok.get(k)
            if t is None:
                if r and len(r) == 2 and r[0] in tok and r[1] in tok and tok[r[0]] == ("", 0):
                    t = (("w", tok[r[1]]), 0)
                else:
                    t = self.fresh("v", v.id)
                if r and len(r) == 2:
                    c = self.clob
                    self.clob = set()
                    self.setp(r, t)
                    self.clob = c
                else:
                    tok[k] = t
            return t
        if op == "m":
            k = (self.val(a[0]), 1 if eight else 2)
            t = tok.get(k)
            if t is None:
                t = tok[k] = self.fresh(k)
            return t
        if op == "lo":
            return lo(self.val(a[0]))
        if op == "hi":
            return hi(self.val(a[0]))
        if op == "w":
            t = self.val(a[0])
            return t if t[0] == "" else (("w", t), 0)
        x = self.val(a[0])
        y = a[1] if isinstance(a[1], int) else self.val(a[1])
        top = 255 if eight else 65535
        if op == "+" and isinstance(y, tuple):
            if y[0] == "":
                return (x[0], x[1] + y[1] & top)
            if x[0] == "":
                return (y[0], x[1] + y[1] & top)
        if op == "-" and y[0] == "":
            return (x[0], x[1] - y[1] & top)
        return ((op, eight, x, y), 0)

    def kill(self, at, n):
        self.kills += 1
        b, o = at
        for k in [k for k in self.tok if isinstance(k, tuple) and k[0] != "v"]:
            (b2, o2), n2 = k
            if b == b2:
                d = o2 - o
                if d >= n or d + n2 <= 0:
                    continue
            elif isinstance(b, str) and isinstance(b2, str):
                continue
            del self.tok[k]

    def killall(self):
        self.kills += 1
        for k in [k for k in self.tok if isinstance(k, tuple) and k[0] != "v"]:
            del self.tok[k]

    def place(self, e):
        """the address of a value in memory, or None"""
        if e.op == "m":
            return e.a[0]
        if e.op == "v" and not self.loc.get(e.a[0]):
            return X("addrv", ("ptr", e.t), e.a[0])
        return None

    # --- bytes
    def known(self, make, e, d, busy):
        """make(e, d, busy), but the same thing from the same state only once"""
        k = (id(e), d, frozenset(busy), frozenset(self.tok.items()), self.z)
        room = self.limit - self.sum
        c = self.ways.get(k)
        if c and c[1] is None and room <= c[2]:
            raise Illegal
        if not c or c[1] is None:
            n, total, clob = len(self.out), self.sum, self.clob
            self.clob = set()
            try:
                make(e, d, busy)
                c = (e, self.out[n:], self.sum - total, dict(self.tok), self.z, self.clob, self.seq)
            except Illegal:
                self.ways[k] = (e, None, room)
                raise
            finally:
                self.clob = clob
            self.ways[k] = c
            self.clob |= c[5]
            return
        if c[2] >= room:
            raise Illegal
        self.out += c[1]
        self.sum += c[2]
        self.tok, self.z = dict(c[3]), c[4]
        self.clob |= c[5]
        self.seq = max(self.seq, c[6])

    def ev8(self, e, d, busy):
        if e.op in ("k", "v", "t", "addrv") or self.tok.get(d) == self.val(e):
            return self.do8(e, d, busy)
        self.known(self.do8, e, d, busy)

    def ev16(self, e, d, busy):
        if e.op in ("k", "v", "t", "addrv") or self.tok.get(d) == self.val(e):
            return self.do16(e, d, busy)
        self.known(self.do16, e, d, busy)

    def do8(self, e, d, busy):
        t = self.val(e)
        tok = self.tok
        if tok.get(d) == t:
            return
        self.chk(d, busy)
        for r in "BCDEHLA":
            if tok.get(r) == t:
                self.em("LD %s,%s" % (d, r))
                self.setr(d, t)
                return
        if t[0] == "":
            self.em("XOR A" if d == "A" and t[1] == 0 else "LD %s,%d" % (d, t[1]))
            self.setr(d, t)
            return
        h = tok.get(d)
        if h and h[0] == t[0]:
            n = (t[1] - h[1] + 128 & 255) - 128
            if abs(n) <= 2:
                for _ in range(abs(n)):
                    self.em(("INC " if n > 0 else "DEC ") + d)
                self.setr(d, t)
                self.z = t
                return
        m = self.place(e)
        op, a = e.op, e.a
        if m:
            self.ld8(m, d, busy, t)
        elif op in ("lo", "hi"):
            m = self.place(a[0])
            if m:
                self.ld8(m if op == "lo" else X("+", m.t, m, X("k", "word", "", 1)), d, busy, t)
            else:
                def half(p):
                    self.ev16(a[0], p, busy)
                    if self.tok.get(d) != t:
                        self.em("LD %s,%s" % (d, p[op == "lo"]))
                self.best([lambda p=p: half(p) for p in ("HL", "DE", "BC")])
        else:
            alts = [lambda: self.viaA(e, t, d, busy)]
            if op == "+" and d != "A" and a[1].op == "k" and not a[1].a[0] and a[1].a[1] in (1, 255):
                def bump():
                    self.ev8(a[0], d, busy)
                    self.em(("INC " if a[1].a[1] == 1 else "DEC ") + d)
                    self.setr(d, t)
                    self.z = t
                alts.append(bump)
            self.best(alts)
        self.setr(d, t)

    def viaA(self, e, t, d, busy):
        self.chk("A", busy)
        z = self.math8(e, busy)
        self.setr("A", t)
        if z:
            self.z = t
        if d != "A":
            self.em("LD %s,A" % d)
            self.setr(d, t)

    def math8(self, e, busy):
        """e into A; True if Z tells whether it is 0"""
        op, a = e.op, e.a
        if op in ("+", "-", "&", "|", "^"):
            if op == "+" and a[1].op == "k" and not a[1].a[0] and a[1].a[1] in (1, 255):
                self.ev8(a[0], "A", busy)
                self.em("INC A" if a[1].a[1] == 1 else "DEC A")
                return True
            if op == "^" and a[1].op == "k" and not a[1].a[0] and a[1].a[1] == 255:
                self.ev8(a[0], "A", busy)
                self.em("CPL")
                return False
            self.alu({"+": "ADD A,", "-": "SUB ", "&": "AND ", "|": "OR ", "^": "XOR "}[op], a[0], a[1], busy, op != "-")
            return True
        if op == "<<":
            self.ev8(a[0], "A", busy)
            n = a[1]
            if n <= 8 - n + 2:
                for _ in range(n):
                    self.em("ADD A,A")
                return True
            for _ in range(8 - n):
                self.em("RRCA")
            self.em("AND %d" % (255 << n & 255))
            return True
        if op == ">>":
            self.ev8(a[0], "A", busy)
            n = a[1]
            if n < 3:
                for _ in range(n):
                    self.em("SRL A")
                return True
            for _ in range(min(n, 8 - n)):
                self.em("RRCA" if n <= 4 else "RLCA")
            self.em("AND %d" % (255 >> n))
            return True
        if op == "*":
            n = a[1].a[1]

            def times(r):
                self.ev8(a[0], "A", busy)
                self.chk(r, busy)
                self.em("LD %s,A" % r)
                self.setr(r, self.tok["A"])
                for b in bin(n)[3:]:
                    self.em("ADD A,A")
                    if b == "1":
                        self.em("ADD A," + r)
                self.setr("A", self.fresh())
            self.best([lambda r=r: times(r) for r in "BCDEL"])
            return True
        raise AssertionError(op)

    def opn(self, e, busy):
        """e as the second operand of an ADD, CP ...: text"""
        t = self.val(e)
        if t[0] == "":
            return str(t[1])
        for r in "BCDEHLA":
            if self.tok.get(r) == t:
                return r
        m = self.place(e)
        if e.op in ("lo", "hi"):
            m = self.place(e.a[0])
            if m and e.op == "hi":
                m = X("+", m.t, m, X("k", "word", "", 1))
        if not m:
            raise Illegal
        self.ev16(m, "HL", busy)
        return "(HL)"

    def alu(self, mn, a, b, busy, swap):
        if mn != "CP ":
            self.chk("A", busy)

        def first(a, b):
            self.ev8(a, "A", busy | self.vr(b))
            self.em(mn + self.opn(b, busy | {"A"}))

        def second(r):
            self.ev8(b, r, busy | self.vr(a))
            self.ev8(a, "A", busy | {r})
            self.em(mn + r)
        na, nb = self.near(a), self.near(b)
        rs = [r for r in "CBELDH" if r not in busy]
        one, two = [], []
        if nb:
            one.append(lambda: first(a, b))
        if swap and na and b.op != "k":
            one.append(lambda: first(b, a))
        if b.op != "k":
            two = [lambda r=r: second(r) for r in rs[:3]]
            if not one:
                one, two = two, []
        self.best(one, two)

    def ld8(self, m, d, busy, t):
        """the byte at m, whose value is t, into d"""
        at = self.val(m)
        tok = self.tok
        if tok.get("HL") == at:
            self.em("LD %s,(HL)" % d)
            return
        if d == "A":
            for p in ("DE", "BC"):
                if tok.get(p) == at:
                    self.em("LD A,(%s)" % p)
                    return
        alts = []

        def by(p):
            self.ev16(m, p, busy)
            self.em("LD %s,(%s)" % (d, p))
        if isinstance(at[0], str):
            def direct():
                self.chk("A", busy)
                self.em("LD A,(%s)" % sym(*at))
                self.setr("A", t)
                if d != "A":
                    self.em("LD %s,A" % d)
            alts.append(direct)
        alts.append(lambda: by("HL"))
        if d == "A" and not isinstance(at[0], str):
            alts += [lambda: by("DE"), lambda: by("BC")]
        self.best(alts)

    # --- words
    def do16(self, e, d, busy):
        t = self.val(e)
        tok = self.tok
        if tok.get(d) == t:
            return
        self.chk(d, busy)
        for p in ("HL", "DE", "BC"):
            if tok.get(p) == t:
                if "BC" not in (p, d) and not busy & set(p):
                    x, y = tok.get("DE"), tok.get("HL")
                    q = [tok.get(r) for r in "DEHL"]
                    self.em("EX DE,HL")
                    for k, v in zip(("HL", "DE", "H", "L", "D", "E"), [x, y] + q):
                        if v is None:
                            tok.pop(k, None)
                        else:
                            tok[k] = v
                    self.clob.update("DEHL")
                    return
                self.em("LD %s,%s" % (d[0], p[0]))
                self.em("LD %s,%s" % (d[1], p[1]))
                self.setp(d, t)
                return
        h = tok.get(d)
        fixed = isinstance(t[0], str)
        if h and h[0] == t[0]:
            n = (t[1] - h[1] + 32768 & 65535) - 32768
            if abs(n) <= (2 if fixed else 4):
                for _ in range(abs(n)):
                    self.em(("INC " if n > 0 else "DEC ") + d)
                self.setp(d, t)
                return
        if fixed:
            if t[0] == "" and tok.get(d[0]) == hi(t):
                self.em("LD %s,%d" % (d[1], t[1] & 255))
            elif t[0] == "" and tok.get(d[1]) == lo(t):
                self.em("LD %s,%d" % (d[0], t[1] >> 8))
            else:
                self.em("LD %s,%s" % (d, sym(*t)))
            self.setp(d, t)
            return
        m = self.place(e)
        op, a = e.op, e.a
        if m:
            self.ld16(m, d, busy)
        elif op == "w":
            self.ev8(a[0], d[1], busy)
            if tok.get(d[0]) != ("", 0) or self.tok.get(d[0]) != ("", 0):
                self.em("LD %s,0" % d[0])
        elif op == "+" and self.f.page(a[0]) and a[1].op == "w":
            self.ev8(a[1].a[0], d[1], busy)             # an array at a page's start: no adding
            if self.tok.get(d[0]) != hi(self.val(a[0])):
                self.em("LD %s,%s" % (d[0], "(%s)>>8" % const(a[0])))
        elif d != "HL":
            def move():
                self.ev16(e, "HL", busy)
                self.ev16(X("t", "word", t), d, busy)
            alts = [move]
            if op == "+" and a[1].op == "k" and not a[1].a[0]:   # (a number, no address)
                alts.append(lambda: self.bump(e, d, busy))
            if op in ("&", "|", "^", "<<", ">>"):
                alts.append(lambda: self.bytewise(e, d, busy))
            self.best(alts)
        elif op in ("+", "-"):
            alts = []

            def both(a, b, rr, order):
                if order:
                    self.ev16(a, "HL", busy | self.vr(b))
                    self.ev16(b, rr, busy | {"H", "L"})
                else:
                    self.ev16(b, rr, busy | self.vr(a))
                    self.ev16(a, "HL", busy | set(rr))
                if op == "+":
                    self.em("ADD HL," + rr)
                else:
                    if self.tok.get("CF") is not False:
                        self.em("OR A")
                    self.em("SBC HL," + rr)
            two = []
            na, nb = self.near(a[0]), self.near(a[1])
            for rr in ("DE", "BC"):
                (alts if nb else two).append(lambda rr=rr: both(a[0], a[1], rr, True))
                (alts if na else two).append(lambda rr=rr: both(a[0], a[1], rr, False))
                if op == "+" and a[1].op != "k":
                    (alts if na else two).append(lambda rr=rr: both(a[1], a[0], rr, True))
                    (alts if nb else two).append(lambda rr=rr: both(a[1], a[0], rr, False))
            if op == "+" and a[1].op == "k" and not a[1].a[0]:   # (a number, no address)
                alts.append(lambda: self.bump(e, d, busy))
            self.best(alts, two, [lambda: self.both(a[0], a[1], op, busy)])
        elif op == "*":
            n = a[1].a[1]

            def times(rr):
                self.ev16(a[0], "HL", busy)
                self.chk(rr, busy)
                x = self.tok["HL"]
                self.em("LD %s,H" % rr[0])
                self.em("LD %s,L" % rr[1])
                self.setp(rr, x)
                for b in bin(n)[3:]:
                    self.em("ADD HL,HL")
                    if b == "1":
                        self.em("ADD HL," + rr)
                self.setp("HL", t)
            self.best([lambda: times("DE"), lambda: times("BC")])
        elif op == "<<" and a[1] < 8:
            self.ev16(a[0], "HL", busy)
            for _ in range(a[1]):
                self.em("ADD HL,HL")
        else:
            self.bytewise(e, d, busy)
        self.setp(d, t)

    def both(self, a, b, op, busy):
        """a in HL, b in DE, by way of the stack; then the operation"""
        self.stack(a, b, busy)
        self.em("OR A") if op == "-" else None
        self.em("ADD HL,DE" if op == "+" else "SBC HL,DE")

    def stack(self, a, b, busy):
        self.chk("HLDE", busy)
        self.ev16(a, "HL", busy | self.vr(b))
        t = self.tok["HL"]
        self.em("PUSH HL")
        self.ev16(b, "DE", busy)
        self.em("POP HL")
        self.setp("HL", t)

    def bump(self, e, d, busy):
        n = (e.a[1].a[1] + 32768 & 65535) - 32768
        if abs(n) > 5:
            raise Illegal
        self.ev16(e.a[0], d, busy)
        for _ in range(abs(n)):
            self.em(("INC " if n > 0 else "DEC ") + d)
        self.setp(d, self.val(e))

    def bytewise(self, e, d, busy):
        op, a = e.op, e.a
        h, l = d
        if op in ("<<", ">>"):
            n = a[1]
            self.ev16(a[0], d, busy)
            if n >= 8:
                n -= 8
                if op == "<<":
                    self.em("LD %s,%s" % (h, l))
                    self.em("LD %s,0" % l)
                else:
                    self.em("LD %s,%s" % (l, h))
                    self.em("LD %s,0" % h)
            for _ in range(n):
                if op == "<<":
                    if d != "HL":
                        raise Illegal
                    self.em("ADD HL,HL")
                else:
                    self.em("SRL " + h)
                    self.em("RR " + l)
            self.setp(d, self.val(e))
            return
        self.chk("A", busy)
        mn = {"&": "AND ", "|": "OR ", "^": "XOR "}[op]

        def pieces(rr, x=a[0], y=a[1]):
            self.ev16(x, d, busy | self.vr(y))
            if rr:
                self.ev16(y, rr, busy | set(d))
            c = None if rr else self.val(a[1])[1]
            for r, i in ((l, 1), (h, 0)):
                if not rr:
                    b = c >> 8 & 255 if i == 0 else c & 255
                    if b == 0 and op != "&" or b == 255 and op == "&":
                        continue
                    if b == 0:
                        self.em("LD %s,0" % r)
                        continue
                self.em("LD A," + r)
                self.em(mn + (rr[i] if rr else str(b)))
                self.em("LD %s,A" % r)
            self.setr("A", self.fresh())
            self.setp(d, self.val(e))
        if a[1].op == "k" and not a[1].a[0]:            # (a number, no address)
            pieces(None)
        else:
            def last():
                if d != "HL":
                    raise Illegal
                x, y = X("t", "word", self.val(a[0])), X("t", "word", self.val(a[1]))
                self.stack(a[0], a[1], busy)
                pieces("DE", x, y)
            self.best([lambda rr=rr: pieces(rr) for rr in ("DE", "BC", "HL") if rr != d], [last])

    def ld16(self, m, d, busy):
        at = self.val(m)
        t1 = (at[0], at[1] + 1 & 65535)
        alts = []

        def walk(d2):
            self.ev16(m, "HL", busy)
            self.chk(d2, busy)
            if d2 == "HL":
                self.chk("A", busy)
                self.em("LD A,(HL)")
                self.setr("A", self.fresh())
                self.em("INC HL")
                self.em("LD H,(HL)")
                self.em("LD L,A")
                return
            self.em("LD %s,(HL)" % d2[1])
            self.em("INC HL")
            self.em("LD %s,(HL)" % d2[0])
            self.setp("HL", t1)
            if "H" in busy:
                self.chk("HL", busy if d != d2 else "")
                self.em("DEC HL")
                self.setp("HL", at)
            if d != d2:
                self.em("EX DE,HL")
                self.setp("DE", t1)
        if isinstance(at[0], str):
            alts.append(lambda: self.em("LD %s,(%s)" % (d, sym(*at))))
        if d == "HL":
            alts += [lambda: walk("HL"), lambda: walk("DE")]
        else:
            alts.append(lambda: walk(d))
        self.best(alts)

    # --- into memory
    def st(self, m, e, busy, cell=None):
        eight = is8(e.t)
        n = 1 if eight else 2
        at, t = self.val(m), self.val(e)
        key = cell or (at, n)
        fixed = isinstance(at[0], str)
        if self.tok.get(key) == t:
            return                                      # it is there already
        old = self.val(X("v", e.t, cell[2]) if cell else X("m", e.t, m))
        step = 0
        if eight and old[0] == t[0] and old[0] != "":
            step = (t[1] - old[1] + 128 & 255) - 128
        alts = []

        def first(r):                                   # the value, then where
            (self.ev8 if eight else self.ev16)(e, r, busy | self.vr(m))
            if self.tok.get("HL") != at and fixed and (r == "A" or not eight):
                self.em("LD (%s),%s" % (sym(*at), r))
                return
            if eight and r == "A" and not fixed:
                for p in ("DE", "BC"):
                    if self.tok.get(p) == at:
                        self.em("LD (%s),A" % p)
                        return
            if r == "HL":
                raise Illegal
            self.ev16(m, "HL", busy | set(r))
            put(r)

        def step2():                                    # HL is one further now
            self.setp("HL", (at[0], at[1] + 1 & 65535))
            if "H" in busy:
                self.em("DEC HL")
                self.setp("HL", at)

        def put(r):
            if eight:
                self.em("LD (HL)," + r)
            else:
                self.em("LD (HL)," + r[1])
                self.em("INC HL")
                self.em("LD (HL)," + r[0])
                step2()

        def then(r):                                    # where, then the value
            self.ev16(m, "HL", busy | self.vr(e))
            if step in (1, -1) and r is None:
                self.em("INC (HL)" if step == 1 else "DEC (HL)")
                self.z = t
                return
            if r is None:
                if t[0] != "":
                    raise Illegal
                self.em("LD (HL),%d" % (t[1] & 255))
                if not eight:
                    self.em("INC HL")
                    self.em("LD (HL),%d" % (t[1] >> 8))
                    step2()
                return
            (self.ev8 if eight else self.ev16)(e, r, busy | {"H", "L"})
            put(r)
        rs = ("A", "E", "C", "D", "B", "L", "H") if eight else ("HL", "DE", "BC")
        alts += [lambda r=r: first(r) for r in rs]
        if step in (1, -1) or t[0] == "":
            alts.append(lambda: then(None))
        alts += [lambda r=r: then(r) for r in rs[:5] if r != "HL"]
        self.best(alts)
        if not cell:
            self.kill(at, n)
        self.tok[key] = t

    def put(self, v, e, busy):
        """local v = e"""
        r = self.loc.get(v)
        if r:
            (self.ev8 if len(r) == 1 else self.ev16)(e, r, busy)
        else:
            self.st(X("addrv", ("ptr", v.t), v), e, busy, ("v", v.id, v) if False else Cell(v))

    # --- calls
    def docall(self, c, live, after=None, flags=False):
        """after(register): what is done with the result before the POPs"""
        if isinstance(c, Asm):
            p, targets = c, c.targets
        else:
            p, args = c.a
            if hasattr(p, "op"):
                targets, p = [("HL", p)], self.f.indirect
            else:
                targets = [(q[2], x) for q, x in zip(p.params, args)]
                targets = [(q[3].reg if len(q) > 3 else q[2], x) for q, x in zip(p.params, args)]
        lost = p.clobbers | {x for r, e in targets for x in r if not (e.op == "v" and self.loc.get(e.a[0]) == r)}
        save, keep = [], set()
        for v in sorted(live, key=lambda v: v.id):
            r = self.loc.get(v)
            if not r:
                continue
            if set(r) & lost:
                q = PAIR.get(r, "AF" if r == "A" else r)
                if q not in save:
                    save.append(q)
            else:
                keep.update(r)
        if flags and "AF" in save:
            raise Illegal
        for q in save:
            keep -= set(q)
        olds = []
        for q in save:
            self.em("PUSH " + q)
            olds.append({r: self.tok.get(r) for r in ([q] if q != "AF" else []) + [x for x in q if x != "F"]})

        def direct(order):
            busy = set(keep)
            for i, (r, e) in enumerate(order):
                rest = self.vr([x for _, x in order[i + 1:]])
                (self.ev8 if len(r) == 1 else self.ev16)(e, r, busy | rest)
                busy |= set(r)

        def stacked():
            for r, e in targets:
                rest = self.vr([x for _, x in targets])
                if len(r) == 1:
                    self.ev8(e, "A", keep | rest)
                    self.em("PUSH AF")
                else:
                    self.best([lambda q=q: (self.ev16(e, q, keep | rest), self.em("PUSH " + q)) for q in ("HL", "DE", "BC")])
            for r, e in reversed(targets):
                if len(r) == 1:
                    self.chk(r, keep)
                    if r != "A":
                        self.chk("A", keep)
                        self.em("POP AF")
                        self.em("LD %s,A" % r)
                    else:
                        self.em("POP AF")
                    self.setr(r, self.fresh())
                else:
                    self.chk(r, keep)
                    self.em("POP " + r)
                    self.setp(r, self.fresh())
        if targets:
            self.best([lambda o=o: direct(o) for o in orders(targets, lambda m: m[0], lambda m: self.vr(m[1]))] + ([stacked] if len(targets) > 1 else []))
        if isinstance(p, Asm):
            p.emit(self)
        else:
            self.add(("c", p.label, self.line, self.w), 3 + 17 * self.w)
        for r in p.clobbers:
            self.tok.pop(r, None)
            self.tok.pop(PAIR.get(r), None)
        self.clob |= p.clobbers
        if "F" in p.clobbers:
            self.tok.pop("CF", None)
            self.z = None
        self.killall()
        popped = {r for q in save for r in ("A", "F")[:2] if q == "AF"} | {r for q in save if q != "AF" for r in q}
        back = {"F"} if p.retreg in INV else set(p.retreg or "")
        first = after and back & popped                 # the result must go before the POPs
        if first:
            self.popped = popped
            after(p.retreg)
        self.popped = set()
        for q, o in reversed(list(zip(save, olds))):
            self.em("POP " + q)
            for r in q if q != "AF" else "A":
                self.tok.pop(r, None)
                self.tok.pop(PAIR.get(r), None)
            for r, t in o.items():
                if t is not None:
                    self.tok[r] = t
        if after and not first:
            after(p.retreg)

    def result(self, r, e):
        """after a call: a value that says where the result is"""
        t = self.fresh()
        if len(r) == 2 and r != "NC" and r != "NZ":
            self.setp(r, t)
        else:
            self.setr(r, t)
        return X("t", e.t, t)

    def copy(self, e, live):
        a = e.a
        n = a[2]
        if e.op == "copy":
            def emit(g):
                h, d = g.tok.get("HL"), g.tok.get("DE")
                if n.op == "k" and not n.a[0]:
                    g.em("LDIR")
                    k = n.a[1]
                    g.setp("HL", (h[0], h[1] + k & 65535) if h else g.fresh())
                    g.setp("DE", (d[0], d[1] + k & 65535) if d else g.fresh())
                else:
                    x = g.f.label()
                    g.em("LD A,B")
                    g.em("OR C")
                    g.out.append(("j", "Z", x, g.line, g.w))
                    g.em("LDIR")
                    g.out.append(("l", x))
            c = Asm([("HL", a[1]), ("DE", a[0]), ("BC", n)], "BCDEHLF" + ("" if n.op == "k" and not n.a[0] else "A"), emit)
        else:
            v = a[1]

            def emit(g):
                g.em("LD (HL),%s" % (v.a[1] if v.op == "k" else "A"))
                g.em("LD D,H")
                g.em("LD E,L")
                g.em("INC DE")
                g.em("LD BC,%d" % (n.a[1] - 1))
                g.em("LDIR")
            c = Asm([("HL", a[0])] + ([] if v.op == "k" else [("A", v)]), "BCDEHLF", emit)
        self.docall(c, live)

    # --- locals parked on the stack
    def park(self, q, level):
        t = self.tok
        self.em("PUSH " + q)
        t["v", "S", level] = tuple(t.get(r) for r in (("A",) if q == "AF" else (q, q[0], q[1])))

    def unpark(self, q, level):
        t = self.tok
        self.em("POP " + q)
        rs = ("A",) if q == "AF" else (q, q[0], q[1])
        old = t.pop(("v", "S", level), (None,) * 3)
        for r, x in zip(rs, old):
            t.pop(r, None)
            if x is not None:
                t[r] = x
        self.clob.update(q)
        if q == "AF":
            t.pop("CF", None)
            self.z = None

    # --- decisions
    def jump(self, cc, label):
        if self.off:                                    # out of where something is parked: it comes back on that way only
            n, self.off = self.off, 0
            tok, z, x = dict(self.tok), self.z, self.f.label()
            if cc:
                self.add(("j", INV[cc], x, self.line, self.w), 2 + 11 * self.w)
                if cc in ("C", "NC"):
                    self.tok["CF"], tok["CF"] = cc == "C", cc != "C"
            for level in range(len(self.on) - 1, len(self.on) - 1 - n, -1):
                self.unpark(self.on[level], level)
            self.jump("", label)
            if cc:
                self.out.append(("l", x))
                self.tok, self.z, self.dead = tok, z, False
            return
        t = dict(self.tok)
        if cc in ("C", "NC"):
            t["CF"] = cc == "C"
            self.tok["CF"] = cc != "C"
        self.add(("j", cc, label, self.line, self.w), 2 + 11 * self.w)
        self.snaps.setdefault(label, []).append(t)
        if not cc:
            self.dead = True

    def branch(self, e, label, sense, live):
        busy = self.regs(live)
        cc = [None]

        def go(c):
            self.jump(c if sense else INV[c], label)
        if e.op == "call":
            def after(r):
                if r in INV:
                    go(r)
                else:
                    self.em("OR A")
                    go("NZ")
            # the POPs must come before the jump: only flags may wait
            r = (e.a[0].retreg if not hasattr(e.a[0], "op") else None)
            if r not in INV:
                r = "NZ"
                self.docall(e, live, lambda x: self.em("OR A"), True)
            else:
                self.docall(e, live, None, True)
            return go(r)
        if e.op != "cmp":
            self.zero(e, busy)
            return go("NZ")
        op, a, b = e.a
        if op in ("==", "!="):
            if b.op == "k" and not b.a[0] and b.a[1] == 0:
                self.zero(a, busy)
            elif is8(a.t):
                self.alu("CP ", a, b, busy, True)
            else:
                self.cmp16(a, b, busy, False)
            return go("Z" if op == "==" else "NZ")
        if op in (">", "<="):
            a, b, op = b, a, {">": "<", "<=": ">="}[op]
        self.less(a, b, busy)
        go("C" if op == "<" else "NC")

    def less(self, a, b, busy):
        if is8(a.t):
            self.alu("CP ", a, b, busy, False)
        else:
            self.cmp16(a, b, busy, True)

    def cmp16(self, a, b, busy, order):
        t = self.val(a)

        def sub(rr, first, back, x, y):
            tx = self.val(x)
            if back:                                    # HL is needed afterwards
                # (x must not go over y, which may be in HL now)
                self.ev16(x, "HL", busy - {"H", "L"} if self.tok.get("HL") == tx else busy | self.vr(y))
                self.ev16(y, rr, busy | {"H", "L"})
            elif first:
                self.ev16(x, "HL", busy | self.vr(y))
                self.ev16(y, rr, busy | {"H", "L"})
            else:
                self.ev16(y, rr, busy | self.vr(x))
                self.ev16(x, "HL", busy | set(rr))
            if not back:
                self.chk("HL", busy)
            if self.tok.get("CF") is not False:
                self.em("OR A")
            self.em("SBC HL," + rr)
            if back:
                self.em("ADD HL," + rr)
                self.clob.update("HL")
            else:
                self.setp("HL", self.fresh())
        alts = []
        for rr in ("DE", "BC"):
            for f, k in ((True, False), (False, False), (True, True)):
                alts.append(lambda rr=rr, f=f, k=k: sub(rr, f, k, a, b))
                if not order and b.op != "k":
                    alts.append(lambda rr=rr, f=f, k=k: sub(rr, f, k, b, a))

        def last():
            self.stack(a, b, busy)
            self.em("OR A")
            self.em("SBC HL,DE")
            self.setp("HL", self.fresh())
        self.best(alts, [last])

    def zero(self, e, busy):
        """Z if e is 0"""
        t = self.val(e)
        if self.z == t:
            return
        if is8(e.t):
            def inA():
                self.ev8(e, "A", busy)
                if self.z != t:
                    self.em("OR A")
                    self.z = t
            alts = [inA]
            for r in "BCDEHL":
                if self.tok.get(r) == t:
                    def test(r=r):
                        self.em("INC " + r)
                        self.em("DEC " + r)
                        self.clob.add(r)
                        self.z = t
                    alts.append(test)
            if e.op == "&" and e.a[1].op == "k" and not e.a[1].a[0] and bin(e.a[1].a[1]).count("1") == 1:
                n = e.a[1].a[1].bit_length() - 1
                alts.append(lambda: self.em("BIT %d,%s" % (n, self.opn(e.a[0], busy))))
            self.best(alts)
            return
        self.chk("A", busy)

        def both(p):
            self.ev16(e, p, busy)
            self.em("LD A," + p[0])
            self.em("OR " + p[1])
            self.setr("A", self.fresh())
            self.z = t
        self.best([lambda p=p: both(p) for p in ("HL", "DE", "BC")])

    # --- a proc
    def regs(self, vs):
        s = set()
        for v in vs:
            s.update(self.loc.get(v) or "")
        return s

    def entry(self, live):
        todo = [q[3] for q in self.p.params if q[3] in live]
        for v in todo:
            t = self.fresh()
            c = self.clob
            self.clob = set()
            (self.setr if len(v.reg) == 1 else self.setp)(v.reg, t)
            self.clob = c
            v.first = t

        def move(order):
            done = set()
            for i, v in enumerate(order):
                rest = {r for w in order[i + 1:] for r in w.reg}
                self.put(v, X("t", v.t, v.first), done | rest)
                done |= set(self.loc.get(v) or "")
        if todo:
            self.best([lambda o=o: move(o) for o in orders(todo, lambda v: self.loc.get(v) or "", lambda v: set(v.reg))])

    def make(self, steps, live, depth):
        self.entry(live[0] if live else set())
        plan = self.plan
        for i, (s, at) in enumerate(steps):
            on = plan.inside.get(i, ())
            k = plan.push.get(i, 0)
            if k and not self.dead:
                self.line, self.w = at, SPEED * 6 ** min(depth[i - 1] if i else 0, depth[i], 3)
                for level in range(len(on) - k, len(on)):
                    self.park(on[level], level)
            self.on, self.off = on, plan.leave.get(i, 0)
            self.step(i, s, at, live[i], live[i + 1], depth[i])
            k = plan.pop.get(i, 0)
            if k and not self.dead:
                self.line, self.w = at, SPEED * 6 ** min(depth[i + 1] if i + 1 < len(depth) else 0, depth[i], 3)
                for level in range(len(on) - 1, len(on) - 1 - k, -1):
                    self.unpark(on[level], level)
        return self.out

    def step(self, i, s, at, before, after, depth):
            cache = self.f.cache
            if s[0] == "lab":
                self.label(s)
                return
            if self.dead:
                return
            gone = self.plan.gone.get(i)
            if gone:
                before, after = before - gone, after - gone
            self.i, self.seq, self.kills, self.ways = i, 0, 0, {}
            vs = self.f.named.get(i)
            if vs is None:
                vs = self.f.named[i] = frozenset(variables(s[1:], {s[1]} if s[0] in ("set", "djnz") else set()))
            vs = vs | before | after
            key = (i, frozenset((v.id, self.loc.get(v)) for v in vs), frozenset(self.tok.items()), self.z,
                   (self.on, self.off) if self.on and s[0] in ("ret", "br", "jmp", "djnz") else 0)
            if key not in cache:
                out, clob, total, limit, snaps = self.out, self.clob, self.sum, self.limit, self.snaps
                self.out, self.clob, self.sum, self.limit, self.snaps = [], set(), 0, 1e9, {}
                self.line, self.w = at, SPEED * 6 ** min(depth, 3)
                try:
                    self.one(s, after)
                    cache[key] = (self.out, self.clob, self.sum, self.snaps, dict(self.tok), self.z, self.dead)
                except Illegal:
                    cache[key] = None
                self.out, self.clob, self.sum, self.limit, self.snaps = out, clob, total, limit, snaps
            c = cache[key]
            if c is None:
                raise Illegal
            self.out += c[0]
            self.clob |= c[1]
            self.sum += c[2]
            if self.sum >= self.limit:
                raise Illegal
            for l, t in c[3].items():
                self.snaps.setdefault(l, []).extend(t)
            self.tok, self.z, self.dead = dict(c[4]), c[5], c[6]

    def one(self, s, after):
        k = s[0]
        if k == "set":
            v, e = s[1], s[2]
            rest = after - {v}
            if e.op == "call":
                if v not in after:
                    self.docall(e, rest)
                    return

                def keep(r, v=v, e=e, rest=rest):
                    self.chk(self.loc.get(v) or "", self.popped)
                    x = self.boolean(r) if r in INV else self.result(r, e)
                    self.put(v, x, self.regs(rest))
                l = self.loc.get(v)
                self.docall(e, rest, keep)
                if l and self.tok.get(l) is None:
                    pass
            elif v in after:
                self.put(v, e, self.regs(rest))
        elif k == "store":
            if s[2].op == "call":
                raise AssertionError
            self.st(s[1], s[2], self.regs(after))
        elif k == "do":
            if s[1].op in ("copy", "fill"):
                self.copy(s[1], after)
            else:
                self.docall(s[1], after)
        elif k == "br":
            self.branch(s[1], s[2], s[3], after)
        elif k == "jmp":
            self.jump("", s[1])
        elif k == "djnz":
            self.djnz(s[1], s[2], after)
        elif k == "ret":
            self.ret(s[1])

    def boolean(self, cc):
        """a flag as 0 or 1 in A"""
        if cc in ("NC", "NZ") or cc == "Z":
            x = self.f.label()
            self.em("LD A,1")
            self.out.append(("j", cc, x, self.line, self.w))
            self.em("DEC A")
            self.out.append(("l", x))
        else:
            self.em("LD A,0")
            self.em("RLA") if False else self.em("ADC A,A") if False else None
            x = self.f.label()
            self.out.append(("j", "NC", x, self.line, self.w))
            self.em("INC A")
            self.out.append(("l", x))
        t = self.fresh()
        self.setr("A", t)
        return X("t", "bool", t)

    def label(self, s):
        snaps = self.snaps.pop(s[1], [])
        if len(s) > 2 and s[2]:
            self.tok, self.dead = {}, False
        else:
            if not self.dead:
                snaps.append(self.tok)
            if not snaps:
                return
            self.dead = False
            t = snaps[0]
            self.tok = {k: v for k, v in t.items() if all(o.get(k) == v for o in snaps[1:])}
        self.z = None
        self.out.append(("l", s[1]))

    def djnz(self, v, label, after):
        r = self.loc.get(v)
        t = X("+", v.t, X("v", v.t, v), X("k", v.t, "", 255 if is8(v.t) else 65535))
        if r == "B":
            self.out.append(("j", "DJNZ", label, self.line, self.w))
            self.setr("B", self.fresh())
            self.snaps.setdefault(label, []).append(dict(self.tok))
            return
        busy = self.regs(after | {v})
        self.put(v, t, self.regs(after - {v}))
        self.zero(X("v", v.t, v), busy if r else busy)
        self.jump("NZ", label)

    def ret(self, e):
        r = self.p.retreg
        if e is not None:
            if e.op == "call":
                def after(q):
                    if q == r:
                        return
                    if r in INV:
                        if q in INV:
                            if q[-1] != r[-1]:
                                x = self.boolean(q)
                                self.em("RRA")
                            else:
                                self.em("CCF")
                        else:
                            self.em("RRA")
                    else:
                        x = self.boolean(q) if q in INV else self.result(q, e)
                        (self.ev8 if len(r) == 1 else self.ev16)(x, r, set())
                self.docall(e, set(), after)
            elif r in INV:
                if e.op == "k":
                    want = bool(e.a[1]) == (r == "C")
                    if self.tok.get("CF") is not want:
                        self.em("SCF" if want else "OR A")
                elif e.op == "cmp":
                    op, a, b = e.a
                    if op in (">", "<="):
                        a, b, op = b, a, {">": "<", "<=": ">="}[op]
                    self.less(a, b, set())
                    if (op == "<") != (r == "C"):
                        self.em("CCF")
                else:
                    self.ev8(e, "A", set())
                    self.em("RRA")
                    if r == "NC":
                        self.em("CCF")
            else:
                (self.ev8 if len(r) == 1 else self.ev16)(e, r, set())
        keep = "AF" if not r or r in INV or r == "A" else PAIR.get(r, r)
        for q in reversed(self.on):                     # what is parked is dropped
            if q == keep or q == "AF":
                q = min((x for x in ("HL", "DE", "BC") if x != keep), key=lambda x: not self.clob >= set(x))
            self.em("POP " + q)
            self.clob.update(q)
        self.out.append(("r", "", self.line, self.w))
        self.dead = True


class Cell(tuple):
    """a local in memory as a key of tok: nobody else can reach it"""

    def __new__(cls, v):
        c = tuple.__new__(cls, ("v", v.id))
        c.v = v
        return c

    def __getitem__(self, i):
        return self.v if i == 2 else tuple.__getitem__(self, i)


# --- tidying up -------------------------------------------------------------
def tidy(o):
    while True:
        n, o = o, one(o)
        if o == n:
            return o


def one(o):
    at = {x[1]: i for i, x in enumerate(o) if x[0] == "l"}
    used = set()

    def first(i):
        while i < len(o) and o[i][0] == "l":
            i += 1
        return o[i] if i < len(o) else None
    out, dead = [], False
    i = 0
    while i < len(o):
        x = o[i]
        if x[0] == "l":
            dead = False
            out.append(x)
            i += 1
            continue
        if dead:
            i += 1
            continue
        if x[0] == "j" and x[1] != "DJNZ":
            j = i + 1
            here = False
            while j < len(o) and o[j][0] == "l":
                here = here or o[j][1] == x[2]
                j += 1
            if here:
                i += 1
                continue
            t = first(at[x[2]])
            if t[0] == "j" and not t[1] and t[2] != x[2]:
                x = ("j", x[1], t[2]) + x[3:]
            elif t[0] == "r" and not t[1]:
                x = ("r", x[1]) + x[3:]
            elif x[1] and i + 2 < len(o) and o[i + 1][0] == "j" and not o[i + 1][1] and o[i + 2] == ("l", x[2]):
                out.append(("j", INV[x[1]], o[i + 1][2]) + x[3:])
                i += 2
                continue
        if x[0] == "j" and x[1] and x[1] != "DJNZ" and i + 2 < len(o) and o[i + 1][0] == "r" and not o[i + 1][1] and o[i + 2] == ("l", x[2]):
            out.append(("r", INV[x[1]]) + x[3:])
            i += 2
            continue
        if x[0] == "r" and x[1] and i + 1 < len(o) and o[i + 1][0] == "r" and not o[i + 1][1]:
            i += 1
            continue
        if x[0] == "c" and i + 1 < len(o) and o[i + 1][0] == "r" and not o[i + 1][1]:
            x = ("t", x[1]) + x[2:]
            dead = True
        out.append(x)
        if (x[0] == "j" and not x[1]) or (x[0] == "r" and not x[1]):
            dead = True
        i += 1
    for x in out:
        if x[0] == "j":
            used.add(x[2])
    return [x for x in out if x[0] != "l" or x[1] in used]


def merge(o, name):
    """two ways that end in the same instructions share them"""
    while True:
        done = False
        ends = [i for i, x in enumerate(o) if (x[0] in "rt" and (x[0] == "t" or not x[1])) or (x[0] == "j" and not x[1])]
        best = None
        same = lambda a, b: a[:3 if a[0] in "ij" else 2] == b[:3 if b[0] in "ij" else 2] and a[0] != "l"
        for x in range(len(ends)):
            for y in range(x + 1, len(ends)):
                a, b, n, s = ends[x], ends[y], 0, 0
                while a - n > ends[x - 1] * (x > 0) - (x == 0) and b - n > a and same(o[a - n], o[b - n]) and a - n >= 0:
                    k = o[a - n]
                    s += k[2] if k[0] == "i" else {"r": 1, "t": 3, "c": 3, "j": 2}[k[0]]
                    n += 1
                if n > 1 and s > 3 and (best is None or s > best[0]):
                    best = (s, a, b, n)
        if best:
            s, a, b, n = best
            l = name()
            t = o[b - n + 1]
            o = o[:a - n + 1] + [("j", "", l) + o[a][-2:]] + o[a + 1:b - n + 1] + [("l", l)] + o[b - n + 1:]
            o = tidy(o)
            done = True
        if not done:
            return o


# --- which local where --------------------------------------------------------
class Search:
    """the places for the locals of one proc: loc says which register (or None: memory),
    parks where a local is on the stack: (v, first step, last step). Sets of steps are
    numbers, a bit a step; bit n is the proc's start"""

    def __init__(self, f, p, steps, flow, live, depth, vs, weight):
        self.live = live                                # in use before a step, also where only jumps come to it (flow: after the step before)
        self.f, self.p, self.steps, self.flow, self.depth, self.vs = f, p, steps, flow, depth, vs
        self.n = n = len(steps)
        self.seen, self.grown = {}, {}
        self.sets, self.uses = {v: 0 for v in weight}, {v: 0 for v in weight}
        self.before, self.after = {v: 0 for v in weight}, {v: 0 for v in weight}
        self.at, self.target, self.sources = {}, {}, {}
        for i, (s, _) in enumerate(steps):
            if s[0] == "lab":
                self.at[s[1]] = i
        for i, (s, _) in enumerate(steps):
            if s[0] in ("set", "djnz"):
                self.sets[s[1]] |= 1 << i
            for v in variables(s[1:], {s[1]} if s[0] in ("set", "djnz") else set()):
                self.uses[v] |= 1 << i
            if s[0] in ("jmp", "br", "djnz"):
                t = self.target[i] = self.at[s[1] if s[0] == "jmp" else s[2]]
                self.sources.setdefault(t, []).append(i)
            for v in flow[i]:
                if v in self.before:
                    self.before[v] |= 1 << i
            for v in flow[i + 1]:
                if v in self.after:
                    self.after[v] |= 1 << i
        self.clash = {v: {} for v in weight}            # where one is set while the other is in use
        for v in weight:
            for w in weight:
                if v is not w:
                    m = self.sets[v] & self.after[w] | self.sets[w] & self.after[v]
                    if v in flow[0] and w in flow[0]:
                        m |= 1 << n
                    if m:
                        self.clash[v][w] = m

    # --- parking
    def grow(self, v, lo, hi, over):
        """the smallest stretch around steps lo to hi where v can be parked: nothing jumps
        into it; if over, nothing out of it either (else v comes back on that way)"""
        k = (v, lo, hi, over)
        if k in self.grown:
            return self.grown[k]
        busy = self.uses[v]
        while True:
            a, b = lo, hi
            for i in range(lo, hi + 1):
                for s in self.sources.get(i, ()):
                    a, b = min(a, s), max(b, s)
                t = self.target.get(i)
                if t is not None and (over or self.steps[i][0][0] == "djnz"):
                    a, b = min(a, t), max(b, t)
            if busy >> a & (2 << b - a) - 1 or not self.before[v] >> a & 1:
                r = None
                break
            if (a, b) == (lo, hi):
                r = (v, lo, hi)
                break
            lo, hi = a, b
        self.grown[k] = r
        return r

    def over(self, w, v):
        """w parked wherever v is in use too, or None"""
        o = self.before[w] & self.after[w] & ~self.uses[w] & (self.before[v] | self.after[v] | self.uses[v])
        if self.clash[v][w] & ~o:
            return None
        out, lo = [], None
        for i in range(self.n + 1):
            if o >> i & 1:
                lo, hi = i if lo is None else lo, i
            if lo is not None and (i == self.n or self.uses[w] >> i & 1):
                g = self.grow(w, lo, hi, True) or self.grow(w, lo, hi, False)
                if not g:
                    return None
                out.append(g)
                lo = None
        return out

    def gaps(self, v):
        """the longest stretches where v waits"""
        o = self.before[v] & self.after[v] & ~self.uses[v]
        out, todo, lo = [], [], None
        for i in range(self.n + 1):
            if o >> i & 1:
                lo = i if lo is None else lo
            elif lo is not None:
                todo.append((lo, i - 1))
                lo = None
        while todo:
            lo, hi = todo.pop()
            for i in range(lo, hi + 1):
                t = self.target.get(i)
                if any(not lo <= s <= hi for s in self.sources.get(i, ())) or self.steps[i][0][0] == "djnz" and not lo <= t <= hi:
                    todo += [(a, b) for a, b in ((lo, i - 1), (i + 1, hi)) if a <= b]
                    break
            else:
                if any(self.steps[i][0][0] not in ("lab", "jmp") for i in range(lo, hi + 1)):
                    out.append((v, lo, hi))
        return sorted(out, key=lambda g: g[1])

    def plan(self, loc, parks):
        """a Plan, or None if it cannot be"""
        todo = {}
        for g in parks:
            r = loc.get(g[0])
            if r:
                todo.setdefault((g[1], -g[2], PAIR.get(r, "AF" if r == "A" else r)), g)
        held = dict.fromkeys(self.sets, 0)
        used, open_, inside, gone, push, pop, leave = [], [], {}, {}, {}, {}, {}
        for (lo, hi, q), g in sorted(todo.items(), key=lambda x: x[0]):
            hi = -hi
            m = (2 << hi - lo) - 1 << lo
            mine = []
            for v in self.vs:
                r = loc.get(v)
                if not r or not set(r) <= set(q) or held[v] >> lo & 1:
                    continue
                if self.before[v] >> lo & 1 and not self.uses[v] & m:
                    mine.append(v)
                elif self.sets[v] & m and (v in self.flow[hi + 1] or any(
                        v in self.live[t] for i, t in self.target.items() if lo <= i <= hi and not lo <= t <= hi)):
                    return None                         # its new value would be lost
            if not mine:
                continue
            while open_ and open_[-1] < lo:
                open_.pop()
            if open_ and open_[-1] < hi:
                return None                             # neither in the other nor apart
            open_.append(hi)
            for v in mine:
                held[v] |= m
            used.append(g)
            for i in range(lo, hi + 1):
                inside[i] = inside.get(i, ()) + (q,)
                gone[i] = gone.get(i, frozenset()) | set(mine)
                t = self.target.get(i)
                if t is not None and not lo <= t <= hi:
                    leave[i] = leave.get(i, 0) + 1
            push[lo] = push.get(lo, 0) + 1
            pop[hi] = pop.get(hi, 0) + 1
        there = [v for v in self.vs if loc.get(v)]
        for i, v in enumerate(there):
            for w in there[:i]:
                if set(loc[v]) & set(loc[w]) and self.clash[v].get(w, 0) & ~held[v] & ~held[w]:
                    return None
        return Plan(tuple(sorted(used, key=lambda g: (g[0].id, g[1], g[2]))), inside, gone, push, pop, leave)

    # --- trying
    def trial(self, loc, parks=(), most=1e9):
        """(cost, code, clobbered, loc, the sum before tidying, parks) or None"""
        plan = self.plan(loc, parks)
        if not plan:
            return None
        key = (tuple(sorted((v.id, r) for v, r in loc.items() if r)), tuple((g[0].id, g[1], g[2]) for g in plan.parks))
        if key in self.seen:
            return self.seen[key]
        g = Gen(self.p, loc, self.f, plan)
        g.limit = most
        try:
            o = tidy(g.make(self.steps, self.flow, self.depth))
            r = (g.cost(o), o, g.clob, loc, g.sum, plan.parks)
        except Illegal:
            r = None
        self.seen[key] = r
        return r

    def fits(self, v, r, loc, parks=()):
        """the locals in v's way in r"""
        bad = [w for w in self.clash[v] if loc.get(w) and set(loc[w]) & set(r)]
        if bad and parks:
            plan = self.plan(loc, parks)
            if plan:
                off = lambda w: sum(1 << i for i, x in plan.gone.items() if w in x)
                bad = [w for w in bad if self.clash[v][w] & ~off(w)]
        return sorted(bad, key=lambda w: w.id)

    def moves(self, v, r, now, stack):
        """ways to have v in r: (loc, parks)"""
        loc, parks = now[3], now[5]
        old = loc.get(v)
        new = dict(loc)
        new[v] = r
        if not r:
            return [(new, parks)]
        bad = self.fits(v, r, loc, parks)
        if not bad:
            return [(new, parks)] + ([(new, parks + tuple(self.gaps(v)))] if stack and not old else [])
        out = dict(new)
        for w in bad:
            out[w] = None
        tries = [(out, parks)]
        if len(bad) == 1 and old and len(old) == len(r) == len(loc[bad[0]]):
            s = dict(out)
            s[bad[0]] = old
            if not self.fits(bad[0], old, {k: x for k, x in s.items() if k is not v}):
                tries.append((s, parks))
        if stack:                                       # v waits on the stack, or those in its way do
            if self.gaps(v):
                tries.append((new, tuple(g for g in parks if g[0] is not v) + tuple(self.gaps(v))))
            theirs = [g for w in bad for g in self.gaps(w)]
            if theirs:
                tries.append((new, tuple(g for g in parks if g[0] not in bad) + tuple(theirs)))
        if stack and len(bad) < 4:
            theirs = [self.over(w, v) for w in bad]
            mine = [self.over(v, w) for w in bad]
            for a, b in ((theirs, mine), (mine, theirs)):
                x = [i if i is not None else j for i, j in zip(a, b)]
                if None not in x:
                    tries.append((new, parks + tuple(g for y in x for g in y)))
        return tries

    def climb(self, loc, parks=(), stack=False):
        now = self.trial(loc, parks)
        if now is None:
            return None

        def attempt(loc, parks):
            nonlocal now, better
            x = self.trial(loc, parks, now[4] * 1.03 + 4)
            if x and x[0] < now[0] - 1e-9:
                now, better = x, True
        for _ in range(5):
            better = False
            for v in self.vs:
                for r in (list("ABCDEHL") if is8(v.t) else ["HL", "DE", "BC"]) + [None]:
                    if r != now[3].get(v):
                        for t in self.moves(v, r, now, stack):
                            attempt(*t)
                if stack and now[3].get(v):
                    for g in self.gaps(v):
                        if g not in now[5]:
                            attempt(now[3], now[5] + (g,))
            for g in now[5]:
                attempt(now[3], tuple(x for x in now[5] if x != g))
            if not better:
                break
        return now

    def good(self):
        """the best found"""
        starts = [self.climb({})]
        home = {q[3]: q[3].reg for q in self.p.params if q[3] in self.sets and not q[3].mem}
        if home:
            starts.append(self.climb(home))
        first = {}
        for v in self.vs:                # each in the first register that is free
            for r in (list("CBEDLHA") if is8(v.t) else ["BC", "DE", "HL"]):
                if not self.fits(v, r, first):
                    first[v] = r
                    break
        starts.append(self.climb(first))
        starts = [s for s in starts if s]
        starts += [self.climb(s[3], s[5], True) for s in {id(s): s for s in starts}.values()]
        rnd = random.Random(self.p.name)
        for _ in range(2 if starts and len(self.vs) > 2 else 0):
            loc = {}                     # and from anywhere: often another one is better
            for v in rnd.sample(self.vs, len(self.vs)):
                r = rnd.choice(list("ABCDEHL") if is8(v.t) else ["HL", "DE", "BC"])
                if rnd.random() < .7 and not self.fits(v, r, loc):
                    loc[v] = r
            starts.append(self.climb(loc, (), True))
        starts = [s for s in starts if s]
        return min(starts, key=lambda x: x[0]) if starts else None

    def any(self, seed):
        """for tests: any places, not the best"""
        rnd = random.Random("%s %s" % (seed, self.p.name))
        for tries in range(60):
            loc, parks = {}, ()
            for v in self.vs:
                x = rnd.choice(list("ABCDEHL") if is8(v.t) else ["HL", "DE", "BC"])
                if rnd.random() < .8 - tries * .013:
                    bad = self.fits(v, x, loc)
                    if bad:
                        ways = [rnd.choice([self.over(w, v), self.over(v, w)]) for w in bad]
                        if None in ways or not self.plan({**loc, v: x}, parks + tuple(g for y in ways for g in y)):
                            continue
                        parks += tuple(g for y in ways for g in y)
                    loc[v] = x
            for _ in range(rnd.randrange(16)):          # and some stretches for no reason
                v = rnd.choice(self.vs) if self.vs else None
                at = [i for i in range(self.n) if loc.get(v) and (self.before[v] & ~self.uses[v]) >> i & 1]
                if at:
                    i = rnd.choice(at)
                    g = self.grow(v, i, min(self.n - 1, i + rnd.randrange(12)), rnd.random() < .4)
                    if g and self.plan(loc, parks + (g,)):
                        parks += (g,)
            r = self.trial(loc, parks)
            if r:
                return r
        return self.trial({})


class Maker:
    def __init__(self, u):
        self.u = u
        self.n = 0
        self.aligned = {n.upper(): True for n in u.vars if u.globals[n][4] % 256 == 0 and u.globals[n][4]}
        self.indirect = Asm([], "ABCDEHLF", None)
        self.indirect.label = "HZCALL"
        self.indirect.__class__ = type("Ind", (), {})
        self.calls = False

    def page(self, e):
        """a known address at the start of a page"""
        g = self.aligned.get(e.a[0]) if e.op == "k" else None
        return g and e.a[1] % 256 == 0

    def label(self):
        self.n += 1
        return "HZX%d_%d" % (self.tag, self.n)

    def liveness(self, steps):
        at = {s[0][1]: i for i, s in enumerate(steps) if s[0][0] == "lab"}
        n = len(steps)
        use, dfn, nxt = [], [], []
        for i, (s, _) in enumerate(steps):
            k = s[0]
            d = {s[1]} if k in ("set", "djnz") else set()
            u = variables(s[1:], set()) if k not in ("set",) else variables(s[2], set())
            if k == "djnz":
                u = {s[1]}
            use.append(u)
            dfn.append(d)
            if k == "jmp":
                nxt.append([at[s[1]]])
            elif k in ("br", "djnz"):
                nxt.append([i + 1, at[s[2]]])
            elif k == "ret":
                nxt.append([])
            else:
                nxt.append([i + 1])
        # a local whose address is taken (&v) is read and changed through it, where we do not see
        # it: always in use, so that no value given to it is left out
        always = {v for v in self.held if v.mem}
        live = [set(always) for _ in range(n + 1)]
        after = [set(always) for _ in range(n)]
        change = True
        while change:
            change = False
            for i in range(n - 1, -1, -1):
                o = always.union(*[live[j] for j in nxt[i]])
                s = steps[i][0]
                gone = s[0] == "set" and s[1] not in o and s[2].op != "call"
                l = o if gone else (o - (dfn[i] if s[0] != "djnz" else set())) | use[i] | always
                if l != live[i] or o != after[i]:
                    live[i], after[i], change = l, o, True
        return live, after

    def all(self, ps):
        """every proc, after those it calls; several at the same time, each in a process of
        its own (HZM_JOBS=1: one after the other). The result is the same"""
        for p in ps:
            self.conventions(p)
            for v in p.locals:
                v.label = "HZ%d" % v.id
        for i, p in enumerate(ps):
            p.tag = i + 1
        jobs = int(os.environ.get("HZM_JOBS") or min(8, os.cpu_count() or 1))
        if jobs < 2 or not hasattr(os, "fork"):
            for p in ps:
                self.proc(p)
            return
        left, busy = list(ps), {}
        while left or busy:
            wait = set(left) | {p for p, _, _ in busy.values()}
            for p in [p for p in left if not wait & (p.callees - {p})][:jobs - len(busy)]:
                left.remove(p)
                r, w = os.pipe()
                pid = os.fork()
                if not pid:
                    try:
                        self.proc(p)
                        out = p.code, p.clobbers, {v.id: x for v, x in p.loc.items()}, [v.id for v in p.frame], ""
                    except BaseException as e:
                        out = None, None, None, None, str(e) if isinstance(e, SystemExit) else traceback.format_exc()
                    with os.fdopen(w, "wb") as f:
                        pickle.dump(out, f)
                    os._exit(0)
                os.close(w)
                busy[r] = p, pid, []
            for r in select.select(list(busy), [], [])[0]:
                p, pid, got = busy[r]
                b = os.read(r, 1 << 20)
                got.append(b)
                if b:
                    continue
                os.close(r)
                os.waitpid(pid, 0)
                del busy[r]
                p.code, p.clobbers, loc, frame, bad = pickle.loads(b"".join(got))
                if bad:
                    raise SystemExit(bad)
                vs = {v.id: v for v in p.locals}
                p.loc, p.frame = {vs[i]: x for i, x in loc.items()}, [vs[i] for i in frame]

    def proc(self, p):
        self.cache, self.named, self.n, self.tag = {}, {}, 0, p.tag
        steps = p.steps
        self.held = list(p.locals) + [q[3] for q in p.params]
        live, after = self.liveness(steps)
        flow = [live[0]] + after          # after[i] is at [i + 1]
        n = len(steps)
        depth = [0] * n
        at = {s[0][1]: i for i, s in enumerate(steps) if s[0][0] == "lab" and len(s[0]) > 2 and s[0][2]}
        for l, i in at.items():
            j = max([k for k, (s, _) in enumerate(steps) if s[0] in ("jmp", "br", "djnz") and l in s[1:3]] or [i])
            for k in range(i, j + 1):
                depth[k] += 1
        vs, weight = [], {}
        for i, (s, _) in enumerate(steps):
            for v in variables(s[1:], {s[1]} if s[0] in ("set", "djnz") else set()):
                weight[v] = weight.get(v, 0) + 6 ** depth[i]
        for v in sorted(weight, key=lambda v: v.id):
            if not v.mem:
                vs.append(v)
            v.label = "HZ%d" % v.id
        for v in p.locals:
            v.label = "HZ%d" % v.id
        vs.sort(key=lambda v: (-weight[v], v.id))       # (the same each time: sets have no order)
        search = Search(self, p, steps, flow, live, depth, vs, weight)
        r = search.any(os.environ["HZM_RANDOM"]) if os.environ.get("HZM_RANDOM") else search.good()
        if not r:
            raise SystemExit("hzm: no way to make " + p.name)
        p.code, p.clobbers, p.loc, p.parks = merge(r[1], self.label), set(r[2]) | {"F"}, r[3], r[5]
        p.frame = [v for v in p.locals if v in weight and not p.loc.get(v)] + [v for v in p.locals if v.mem and v not in weight]

    def conventions(self, p):
        if p.ret != "void" and not p.retreg:
            p.retreg = "C" if p.ret == "bool" else "A" if is8(p.ret) else "HL"
        taken = set("".join(q[2] or "" for q in p.params))
        for q in p.params:
            v = q[3]
            if not v.reg:
                for r in (["A", "E", "C", "D", "B"] if is8(v.t) else ["HL", "DE", "BC"]):
                    if not set(r) & taken:
                        v.reg = r
                        taken |= set(r)
                        break
                else:
                    raise SystemExit("hzm: %s has too many parameters" % p.name)


def operands(text):
    """the names assembler source uses: not its labels and instructions"""
    out = set()
    for l in re.sub(r";.*", "", text).upper().split("\n"):
        m = re.match(r"(?:\w+:?)?\s+\w+\s+(.*)", l)
        out |= set(re.findall(r"\w+", m.group(1))) if m else set()
    return out


def reached(u):
    labels = {p.label: p for p in u.order}
    """the procs that are used, those called before their callers"""
    order, state = [], {}
    taken = [p for p in u.procs.values() if p.taken]
    raw = "\n".join(u.asmtext) + "\n".join(p.raw or "" for p in u.order if p.kind == "asm")

    for p in u.order:                       # what the assembler parts call
        if p.kind == "asm":
            w = operands(p.raw)
            p.calls |= {labels[x] for x in w if x in labels and labels[x] is not p}
            if "HZCALL" in w:
                p.calls.add("*")

    def visit(p, way):
        if state.get(p) == 2:
            return
        if state.get(p) == 1:
            i = way.index(p)
            raise SystemExit("hzm: a circle of calls: " + " > ".join(x.name for x in way[i:] + [p]))
        state[p] = 1
        cs = set(p.calls)
        if "*" in cs:
            cs = (cs - {"*"}) | set(taken)
        p.callees = cs
        for c in sorted(cs, key=lambda c: c.name):
            visit(c, way + [p])
        state[p] = 2
        order.append(p)
    roots = u.tests if u.testing else [u.procs["main"]]
    for r in roots + taken:                 # (a table may name those)
        visit(r, [])
    for n in u.includes:
        f = u.find(n, (0, 0))
        raw += open(f, encoding="latin1").read() if f else ""
    names = operands(raw)
    for p in u.order:
        if p.kind != "extern" and p.label in names:
            visit(p, [])
    if u.testing or any(True for _ in ()):
        visit(u.fail, [])
    return order


def lines(p, u, src):
    """the instructions as text, JR where it reaches"""
    o = p.code
    far = set()
    while True:
        pc, pos, size = 0, {}, []
        for i, x in enumerate(o):
            if x[0] == "l":
                pos[x[1]] = pc
            n = {"l": 0, "r": 1, "c": 3, "t": 3}.get(x[0]) if x[0] != "i" else x[2]
            if x[0] == "j":
                n = 2 if i not in far else 4 if x[1] == "DJNZ" else 3
            size.append(pc)
            pc += n
        more = {i for i, x in enumerate(o) if x[0] == "j" and i not in far and not -126 <= pos[x[2]] - size[i] <= 129}
        if not more:
            break
        far |= more
    p.size = pc
    out, last = [], None
    for i, x in enumerate(o):
        k = x[0]
        if k == "l":
            out.append(x[1] + ":")
            continue
        if k == "i":
            m, _, r = x[1].partition(" ")
            t = "%-5s %s" % (m, r)
        elif k == "r":
            t = "RET   " + x[1]
        elif k == "c":
            t = "CALL  " + x[1]
        elif k == "t":
            t = "JP    " + x[1]
        elif x[1] == "DJNZ":
            t = "DJNZ  " + x[2] if i not in far else "DEC   B\n        JP    NZ," + x[2]
        else:
            t = ("JP    " if i in far else "JR    ") + (x[1] + "," if x[1] else "") + x[2]
        at = x[-2]
        c = ""
        if at != last and at[1]:
            c = "%*s; %d: %s" % (max(1, 24 - len(t)), "", at[1], src(at))
            last = at
        out.append("        " + t.rstrip() + c)
    return out


def program(u, files):
    texts = {}

    def src(at):
        if at[0] not in texts:
            texts[at[0]] = open(files[at[0]], encoding="latin1").read().split("\n")
        return texts[at[0]][at[1] - 1].strip()
    order = reached(u)
    mk = Maker(u)
    mk.all([p for p in order if p.kind == "own"])
    base = {}
    size = u.checker.size
    for p in reversed(order):
        b = base.setdefault(p, 0)
        n = sum(size(v.t) for v in getattr(p, "frame", []))
        for c in p.callees:
            base[c] = max(base.get(c, 0), b + n)
    total = max([base[p] + sum(size(v.t) for v in getattr(p, "frame", [])) for p in order] or [0])
    o = ["; made by tools/hzm.py from %s.hz: change that, not this" % u.name, "        CPU   Z80", "        ORG   %s" % ("HZORG" if u.driver else "0100h"),
         "        LD    SP,HZSTK"]
    if u.head:
        o[-1:-1] = [u.head.strip("\n")]
    if u.driver:                                        # called with DE = main's parameter, on the caller's stack
        o[-1:] = ["        LD    (HZSP),SP", "        LD    SP,HZSTK", "        EX    DE,HL"]
    zero = [n for n in u.vars if u.globals[n][2] is None]
    nz = sum(size(u.globals[n][0]) for n in zero)
    if nz and not u.driver:                             # (a driver's are 0 in the file and stay from call to call)
        o += ["        LD    HL,HZBSS", "        LD    DE,HZBSS+1", "        LD    BC,HZBSSE-HZBSS-1", "        LD    (HL),0", "        LDIR"]
    if u.testing:
        for t in u.tests:
            o += ["        CALL  " + t.label]
        o += ["        LD    DE,HZOK", "        LD    C,9", "        CALL  5"]
        o += ["        JP    0", 'HZOK:   DB    "all %d passed$"' % len(u.tests)]
    else:
        o += ["        CALL  MAIN"] + (["        LD    SP,(HZSP)", "        RET", "HZSP:   DW    0"] if u.driver else ["        JP    0"])
    where = {p: i for i, p in enumerate(u.order)}
    for p in sorted(order, key=lambda p: where.get(p, 1 << 30)):
        if p.kind == "extern":
            continue
        o.append("")
        if p.kind == "asm":
            o += [p.label + ":", p.raw.strip("\n")]
            continue
        o += ["; proc %s: %s" % (p.name, ", ".join(["%s in %s" % (q[0], q[3].reg) for q in p.params]
              + ["%s: %s" % (v.name, r) for v, r in p.loc.items() if r and v not in [q[3] for q in p.params]])),
              p.label + ":"] + lines(p, u, src)
    if any("HZCALL" in x for x in o):
        o += ["HZCALL: JP    (HL)"]
    o += u.asmtext
    for n in u.includes:
        o.append('        INCLUDE "%s"' % n)
    o.append("; data")
    for n, d in u.dataout:
        o += [n + ":"] + ["        " + x for x in d]
    for s, n in u.strings.items():
        b = list(s) + [0]
        o.append(n + ":")
        o += ["        DB    " + ",".join(map(str, b[i:i + 16])) for i in range(0, len(b), 16)]
    o.append("HZBSS:")
    plain = [(n.upper(), size(u.globals[n][0])) for n in zero if not u.globals[n][4]]
    paged = [n for n in zero if u.globals[n][4]]
    # Arrays at the start of a page: first of all, and what fits goes into the gap in front of them. Only the assembler
    # knows how wide that is, so it decides, by HZGn: is the n-th variable in it?
    if paged:
        a = u.globals[paged[0]][4]
        o.append("HZPAGE EQU ($+%d)/%d*%d" % (a - 1, a, a))
        for i, (n, k) in enumerate(plain):
            o += ["        IF    $+%d<=HZPAGE" % k, "HZG%d EQU 1" % i, n + ":", "        DS    %d" % k, "        ELSE", "HZG%d EQU 0" % i, "        ENDIF"]
        for n in paged:
            a = u.globals[n][4]
            o += ["        ORG   ($+%d)/%d*%d" % (a - 1, a, a), n.upper() + ":", "        DS    %d" % size(u.globals[n][0])]
    for i, (n, k) in enumerate(plain):
        o += ["        IF    HZG%d=0" % i] * bool(paged) + [n + ":", "        DS    %d" % k] + ["        ENDIF"] * bool(paged)
    o += ["HZBSSE:", "HZLOC:"]
    for p in order:
        b = base[p]
        for v in getattr(p, "frame", []):
            o.append("HZ%d EQU HZLOC+%d ; %s.%s" % (v.id, b, p.name, v.name))
            b += size(v.t)
    o += (["        DS    %d" % total] if total else []) + ["        DS    %d" % u.stack, "HZSTK:", "HZEND:"]
    if u.driver:                                        # the page behind it
        o += ["HZNEXT EQU HZORG+(HZEND-HZORG+255)/256*256"]
    o += ["        END"]
    facts = {"name": u.name, "stack": u.stack, "limit": u.limit, "testing": u.testing, "main": [], "procs": [],
             "consts": [[n.upper(), u.consts[n].a[1], n] for n in u.extconst if not u.consts[n].a[0]]}
    for p in order + [p for p in u.procs.values() if p.kind == "extern" and p not in order]:
        given = "".join(q[3].reg if p.kind == "own" else q[2] for q in p.params)
        facts["procs"].append([p.name, p.label, p.kind, given, "".join(sorted(set("ABCDEHLF") - p.clobbers)), p.trusted, p.taken])
    o.append(";@ " + json.dumps(facts))
    return "\n".join(o) + "\n"
