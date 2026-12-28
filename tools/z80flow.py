#!/usr/bin/env python3
"""z80flow.py - what a Z80 routine changes, needs and how deep its stack goes.

Used by tools/hzm.py (docs/LANGUAGE.md). It works on the assembled bytes, so
includes and conditional assembly are what they are; an asl listing gives the
labels and the lines. Each path through a routine is followed with, for every
register, the value it had at the start or "changed at address x".

What it does not know: a value kept in memory and fetched again counts as
changed; so does everything after a jump to an address in a register.
"""
import re

REGS = "BCDEHLAF"
R8 = "BCDEHL?A"
PAIRS = {"BC": "BC", "DE": "DE", "HL": "HL", "AF": "AF", "IX": "XX", "IY": "YY"}
ALL = "ABCDEHLF"


class Image:
    """the bytes at their addresses, labels, and each address's source line"""

    def __init__(self, data, org, listing=None):
        self.mem = {org + i: b for i, b in enumerate(data)}
        self.syms, self.lines, self.names = {}, {}, {}
        if listing:
            self.read(listing)

    def read(self, path):
        text = open(path, encoding="latin1").read()
        for m in re.finditer(r"(?:^|\|)\s*\*?([A-Za-z_][\w.]*) :\s+([0-9A-F]+) ([C-])", text, re.M):
            self.syms[m[1].upper()] = int(m[2], 16)
        for m in re.finditer(r"^(\(\d+\))?\s*(\d+)/\s*([0-9A-F]+) : (?:[0-9A-F]{2} ){1,8}\s*(.*)$", text, re.M):
            self.lines[int(m[3], 16)] = m[4].split(";")[0].strip()
        for n, a in self.syms.items():
            self.names.setdefault(a, n)

    def where(self, a):
        """the label before a, and the line there"""
        b = a
        while b not in self.names and b > a - 2000:
            b -= 1
        n = self.names.get(b, "?") + ("+%d" % (a - b) if a != b else "")
        return "%04X %s: %s" % (a, n, re.sub(r"\s+", " ", self.lines.get(a, "")))


class Summary:
    """keeps: the registers that come out as they went in; needs: those whose
    value at the start is used; depth: bytes of stack below the return address"""

    def __init__(self, keeps="", needs="", depth=0, returns=True):
        self.keeps, self.needs, self.depth, self.returns = set(keeps), set(needs), depth, returns
        self.culprit, self.faults = {}, []


class Flow:
    def __init__(self, image, outside=None, trusted=None, outdepth=4):
        """outside: {address: Summary} of routines not in the image (BDOS);
        trusted: the same for routines in it that are not to be followed"""
        self.im, self.memo, self.active = image, {}, set()
        self.known = dict(outside or {})
        self.known.update(trusted or {})
        self.outdepth = outdepth

    def summary(self, a):
        if a in self.known:
            return self.known[a]
        if a in self.memo:
            return self.memo[a]
        if a not in self.im.mem:
            return Summary("", "", self.outdepth)
        if a in self.active:        # calls itself: nothing is sure
            s = Summary()
            s.faults.append((a, "calls itself"))
            return s
        self.active.add(a)
        self.memo[a] = s = self.follow(a)
        self.active.discard(a)
        return s

    def follow(self, start):
        s, kept, seen, todo = Summary(returns=False), None, {}, []
        faults = {}
        first = {r: "i" + r for r in "ABCDEHLFXYabcdefhl"}
        todo.append((start, first, ()))
        while todo:
            pc, regs, stack = todo.pop()
            while True:
                old = seen.get(pc)
                if old:
                    if len(old[1]) != len(stack):
                        faults[pc] = "the stack is not the same on two ways here"
                        break
                    r = {k: join(old[0][k], regs[k], pc) for k in regs}
                    st = tuple(join(x, y, pc) for x, y in zip(old[1], stack))
                    if r == old[0] and st == old[1]:
                        break
                    regs, stack = r, st
                seen[pc] = (dict(regs), stack)
                regs = dict(regs)
                m = Machine(self, pc, regs, stack, s)
                try:
                    nxt = m.step()
                except Lost as e:
                    faults[pc] = str(e)
                    break
                stack = m.stack
                s.depth = max(s.depth, len(stack) + m.extra)
                if m.returned:
                    s.returns = True
                    if stack:
                        faults[pc] = "returns with %d bytes on the stack" % len(stack)
                    for k in ALL:
                        if m.at_return[k] != "i" + k:
                            s.culprit.setdefault(k, m.at_return[k])
                    k = {k for k in ALL if m.at_return[k] == "i" + k}
                    kept = k if kept is None else kept & k
                if not nxt:
                    break
                for n in nxt[1:]:
                    todo.append((n, dict(regs), stack))
                pc = nxt[0]
        s.keeps = kept if kept is not None else set(ALL)
        s.faults = sorted(faults.items())
        return s


class Lost(Exception):
    pass


def join(a, b, pc):
    if a == b:
        return a
    w = [x for x in (a, b) if isinstance(x, int)]
    return min(w) if w else pc


class Machine:
    """one instruction"""

    def __init__(self, flow, pc, regs, stack, s):
        self.f, self.pc, self.at, self.r, self.stack, self.s = flow, pc, pc, regs, stack, s
        self.extra, self.returned, self.at_return = 0, False, None

    def byte(self):
        b = self.f.im.mem.get(self.pc)
        if b is None:
            raise Lost("runs out of the program")
        self.pc += 1
        return b

    def word(self):
        b = self.byte()
        return b | self.byte() << 8

    def use(self, regs):
        for x in regs:
            v = self.r[x]
            if isinstance(v, str) and v[1] in ALL:
                self.s.needs.add(v[1])

    def put(self, regs):
        for x in regs:
            self.r[x] = self.at

    def push(self, a, b):
        self.stack = self.stack + (a, b)

    def pop(self):
        if len(self.stack) < 2:
            raise Lost("takes more from the stack than it put there")
        v, self.stack = self.stack[-2:], self.stack[:-2]
        return v

    def call(self, a):
        c = self.f.summary(a)
        self.use(c.needs)
        self.put(k for k in ALL if k not in c.keeps)
        self.extra = max(self.extra, 2 + c.depth)
        return c.returns

    def ret(self):
        self.returned = True
        self.at_return = dict(self.r)

    def branch(self, a):
        """a jump: on in this routine, or out of it (a tail call)"""
        if a in self.f.known or a not in self.f.im.mem:
            if self.call(a):
                if self.stack:
                    raise Lost("jumps to %04X with something on the stack" % a)
                self.ret()
            self.extra = max(0, self.extra - 2)
            return []
        return [a]

    def step(self, ix=None):
        op = self.byte()
        x, y, z = op >> 6, op >> 3 & 7, op & 7
        p, q = y >> 1, y & 1
        hl = "HL" if ix is None else ix * 2
        rp = ("BC", "DE", hl, "SP")[p]

        def r8(i, mem=False):
            """the registers operand i stands for: itself, or HL if (HL)"""
            if i == 6:
                return hl[:1] if ix else "HL"
            if ix and i in (4, 5) and not mem:
                return ix
            return R8[i]
        cc = lambda: self.use("" if y in (2, 3) and self.r["F"] == "fA" else "F")
        dsp = lambda i: self.byte() if ix and i == 6 else None
        go = lambda: [self.pc]
        if op == 0x76:
            return go()
        if x == 1:                                          # LD r,r'
            m = y == 6 or z == 6
            if m:
                self.byte() if ix else None
            if y == 6:
                self.use(r8(6)), self.use(r8(z, True))
            elif z == 6:
                self.use(r8(6)), self.put(r8(y, True))
            else:
                self.r[r8(y)] = self.r[r8(z)]
            return go()
        if x == 2 or (x == 3 and z == 6):                   # ALU
            if x == 2:
                dsp(z)
                same = z == 7
                if not (same and y in (2, 3, 4, 5, 6)):
                    self.use(r8(z))
                    self.use("A")
                if same and y == 3:
                    self.use("F")
            else:
                self.byte()
                self.use("A")
            if y in (1, 3):
                self.use("F")
            self.put("F")
            if op in (0xA7, 0xB7) and self.r["A"] == "iA":  # OR A: C is 0, Z tells of A
                self.r["F"] = "fA"
            if not (y == 7 or (x == 2 and z == 7 and y in (4, 6))):
                self.put("A")
            return go()
        if x == 0:
            if z == 0:
                if y == 0:
                    return go()
                if y == 1:
                    for k in "AF":
                        self.r[k], self.r[k.lower()] = self.r[k.lower()], self.r[k]
                    return go()
                d = self.byte()
                t = self.pc + (d - 256 if d > 127 else d)
                if y == 3:
                    return self.branch(t)
                if y == 2:
                    self.use("B"), self.put("B")
                else:
                    cc()
                here = self.pc
                return self.branch(t) + [here]
            if z == 1:
                if q == 0:
                    self.word()
                    if rp == "SP":                          # a new stack: this path is over
                        return []
                    self.put(rp)
                else:
                    self.use(rp if rp != "SP" else ""), self.use(hl), self.put(hl), self.put("F")
                return go()
            if z == 2:
                if y < 4:
                    self.use(rp)
                    self.use("A") if not q else self.put("A")
                else:
                    self.word()
                    if y == 4:
                        self.use(hl)
                    elif y == 5:
                        self.put(hl)
                    else:
                        self.use("A") if y == 6 else self.put("A")
                return go()
            if z == 3:
                if rp == "SP":
                    raise Lost("moves the stack pointer")
                self.use(rp), self.put(rp)
                return go()
            if z in (4, 5, 6):
                dsp(y)
                if z == 6:
                    self.byte()
                if y == 6:
                    self.use(r8(6))
                else:
                    if z != 6:
                        self.use(r8(y))
                    self.put(r8(y))
                if z != 6:
                    self.put("F")
                return go()
            if y in (2, 3, 4):
                self.use("F")
            if y < 6:
                self.use("A"), self.put("A")
            self.put("F")
            return go()
        # x == 3
        if z == 0:
            cc()
            self.ret()
            return go()
        if z == 1:
            if q == 0:
                a, b = self.pop()
                t = "AF" if p == 3 else rp
                if t[0] == t[1]:
                    self.r[t[0]] = a if a == b else self.at
                else:
                    self.r[t[0]], self.r[t[1]] = a, b
                return go()
            if p == 0:
                self.ret()
                return []
            if p == 1:
                for k in "BCDEHL":
                    self.r[k], self.r[k.lower()] = self.r[k.lower()], self.r[k]
                return go()
            if p == 2:
                self.use(hl)
                raise Lost("jumps to an address in " + hl)
            return []                                       # LD SP,HL: a new stack
        if z == 2:
            cc()
            t = self.word()
            here = self.pc
            return self.branch(t) + [here]
        if z == 3:
            if y == 0:
                return self.branch(self.word())
            if y == 1:
                dsp(6)
                op = self.byte()
                x, y, z = op >> 6, op >> 3 & 7, op & 7
                k = r8(6) if ix else r8(z)
                self.use(k)
                if x == 0 and y in (2, 3):
                    self.use("F")
                if x < 2:
                    self.put("F")
                if x != 1 and z != 6:
                    self.put(k)
                return go()
            if y in (2, 3):
                self.byte()
                self.use("A")
                if y == 3:
                    self.put("A")
                return go()
            if y == 4:
                a, b = self.pop()
                self.push(self.r[hl[0]], self.r[hl[1]])
                self.r[hl[0]], self.r[hl[1]] = a, b
                return go()
            if y == 5:
                for a, b in ("DH", "EL"):
                    self.r[a], self.r[b] = self.r[b], self.r[a]
                return go()
            return go()
        if z == 4 or (z == 5 and q and p == 0):
            if z == 4:
                cc()
            t = self.word()
            old = dict(self.r)
            back = self.call(t)
            if z == 4:                                      # maybe not called
                for k in self.r:
                    self.r[k] = join(self.r[k], old[k], self.at) if back else old[k]
                return go()
            return go() if back else []
        if z == 5:
            if q == 0:
                t = "AF" if p == 3 else rp
                self.push(self.r[t[0]], self.r[t[1]])
                return go()
            if p in (1, 3):
                return self.step("X" if p == 1 else "Y")
            return self.ed()
        self.extra = 2                                      # RST
        self.put(ALL)
        return go()

    def ed(self):
        op = self.byte()
        x, y, z = op >> 6, op >> 3 & 7, op & 7
        p, q = y >> 1, y & 1
        rp = ("BC", "DE", "HL", "")[p]
        if x == 1:
            if z == 0:
                self.use("BC"), self.put("F")
                self.put(R8[y] if y != 6 else "")
            elif z == 1:
                self.use("BC"), self.use(R8[y] if y != 6 else "")
            elif z == 2:
                if rp != "HL" or q:
                    self.use(rp), self.use("HL")
                self.use("F" if self.r["F"] != "fA" else ""), self.put("HL"), self.put("F")
            elif z == 3:
                self.word()
                if not rp:
                    if q:
                        return []                           # LD SP,(nn)
                elif q:
                    self.put(rp)
                else:
                    self.use(rp)
            elif z == 4:
                self.use("A"), self.put("AF")
            elif z == 5:
                self.ret()
                return []
            elif z == 7:
                if y in (2, 3):
                    self.put("AF")
                elif y in (4, 5):
                    self.use("AHL"), self.put("AF")
            return [self.pc]
        if x == 2 and z < 4 and y >= 4:
            if z == 0:
                self.use("BCDEHL"), self.put("BCDEHLF")
            elif z == 1:
                self.use("ABCHL"), self.put("BCHLF")
            else:
                self.use("BCHL"), self.put("BHLF")
            return [self.pc]
        raise Lost("ED %02X" % op)
