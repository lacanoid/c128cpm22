#!/usr/bin/env python3
"""hzm.py - HZ/M, a small language for our CP/M programs (docs/LANGUAGE.md).

  hzm.py PROG.hz -o PROG.z80 [-I DIR]     source for asl
  hzm.py --check PROG.z80 PROG.com PROG.lst
        after asl: do the routines keep the promises, is the stack enough
  hzm.py --test PROG.hz -o TEST.z80       only the source's tests

The parts: this file reads the source and turns each proc into simple steps;
hzmgen.py makes instructions of them; z80flow.py checks what asl made.
"""
import json
import os
import re
import sys

import hzmgen
import z80flow


class Bad(Exception):
    pass


ERRORS = []
FILES = []


def err(at, msg):
    f, l = at
    ERRORS.append("%s:%d: %s" % (os.path.basename(FILES[f]), l, msg))


# --- words ------------------------------------------------------------------
TOK = re.compile(r"""(?P<sp>[ \t\r]+|//[^\n]*)|(?P<nl>\n)|(?P<num>0x[0-9A-Fa-f_]+|\d+)
 |(?P<chr>'(?:\\x[0-9A-Fa-f]{2}|\\.|[^'\\\n])')|(?P<str>"(?:\\.|[^"\\\n])*")
 |(?P<id>[A-Za-z_]\w*)
 |(?P<op>\+\+|--|<<=|>>=|\.\.|->|<<|>>|<=|>=|==|!=|&&|\|\||[-+*&|^]=|[-+*/%&|^~!<>=(){}\[\],:.;])""", re.X)
ESC = {"n": 10, "r": 13, "t": 9, "0": 0, "e": 27, "a": 7, "b": 8}


def unquote(s):
    out, i = [], 0
    while i < len(s):
        if s[i] == "\\":
            i += 1
            if s[i] == "x":
                out.append(int(s[i + 1:i + 3], 16))
                i += 3
                continue
            out.append(ESC.get(s[i], ord(s[i])))
        else:
            out.append(ord(s[i]))
        i += 1
    return out


def words(path):
    FILES.append(path)
    f = len(FILES) - 1
    text = open(path, encoding="latin1").read()
    out, line, i, depth = [], 1, 0, 0
    while i < len(text):
        m = TOK.match(text, i)
        if not m:
            err((f, line), "cannot read %r" % text[i])
            i += 1
            continue
        k, v = m.lastgroup, m.group()
        i = m.end()
        if k == "nl":
            if not depth and out and out[-1][0] != "nl":
                out.append(("nl", "", (f, line)))
            line += 1
            continue
        if k == "sp":
            continue
        if v in ("(", "["):
            depth += 1
        elif v in (")", "]"):
            depth -= 1
        at = (f, line)
        if k == "num":
            v = int(v.replace("_", ""), 0)
        elif k == "chr":
            k, v = "num", unquote(v[1:-1])[0]
        elif k == "str":
            v = unquote(v[1:-1])
        out.append((k, v, at))
        if k == "op" and v == "{" and len(out) > 1 and asmhead(out):    # asm text: raw up to a line "}"
            e = re.compile(r"^\}", re.M).search(text, i)
            if not e:
                err(at, "no } at the start of a line ends this asm")
                break
            raw = text[i:e.start()]
            out.append(("raw", raw, at))
            line += raw.count("\n")
            i = e.start()
    out += [("nl", "", (f, line)), ("end", "", (f, line))]
    return out


def asmhead(out):
    i = len(out) - 1
    while i > 0 and out[i - 1][0] != "nl":
        i -= 1
    return out[i][:2] == ("id", "asm")


# --- types ------------------------------------------------------------------
# "byte" "word" "bool" "void" "int" (a number whose size is not known yet)
# ("ptr", T) ("arr", T, n) ("struct", name) ("proc",)
def show(t):
    if isinstance(t, str):
        return t
    return {"ptr": lambda: "*" + show(t[1]), "arr": lambda: "%s[%s]" % (show(t[1]), t[2]),
            "struct": lambda: t[1], "proc": lambda: "proc()"}[t[0]]()


def is8(t):
    return t in ("byte", "bool")


class E:
    """an expression: op, type, operands"""
    __slots__ = ("op", "t", "a", "at")

    def __init__(self, op, t, a, at=None):
        self.op, self.t, self.a, self.at = op, t, a, at

    def __repr__(self):
        return "%s%r" % (self.op, tuple(self.a))


def K(n, t="int", base="", at=None):
    return E("k", t, (base, n), at)


class V:
    """a local"""
    n = 0

    def __init__(self, name, t, reg=None):
        self.name, self.t, self.reg = name, t, reg
        self.mem = isinstance(t, tuple) and t[0] in ("arr", "struct")
        self.label = None
        V.n += 1
        self.id = V.n

    def __repr__(self):
        return self.name


class Proc:
    def __init__(self, name, at):
        self.name, self.at = name, at
        self.params, self.ret, self.retreg = [], "void", None
        self.keeps, self.body, self.raw = set(), None, None
        self.kind = "own"           # own, asm, extern
        self.trusted = False
        self.clobbers = set("ABCDEHLF")
        self.steps, self.locals, self.calls = [], [], set()
        self.taken = False
        self.doc = ""

    @property
    def label(self):
        return self.name.upper()


REGNAMES = {"A", "B", "C", "D", "E", "H", "L", "BC", "DE", "HL"}
RESERVED = REGNAMES | {"AF", "SP", "IX", "IY", "I", "R", "F", "NC", "Z", "NZ", "PO", "PE", "P", "M"}
KEYWORDS = set("program driver stack limit const struct var data proc extern asm include uses test if else while loop repeat for in "
               "switch return break continue check true false len size copy fill lo hi word byte bool as".split())


class Unit:
    def __init__(self, paths):
        self.paths = paths
        self.consts, self.structs, self.globals, self.procs = {}, {}, {}, {}
        self.order, self.vars, self.datas, self.tests, self.asmtext, self.includes = [], [], [], [], [], []
        self.head = None                # assembler text in front of a driver
        self.driver = False             # called by another program, at its first byte (GSX's)
        self.stack, self.limit, self.name, self.strings, self.used = 128, None, "program", {}, set()
        self.extconst = {}
        self.testing = False

    def find(self, name, at):
        for d in self.paths:
            p = os.path.join(d, name)
            if os.path.exists(p):
                return p
        err(at, "no file " + name)
        return None


class Parser:
    def __init__(self, unit, toks):
        self.u, self.t, self.i = unit, toks, 0

    # words
    def peek(self, v=None, k="op"):
        a = self.t[self.i]
        return a[:2] == (k, v) if v is not None else a

    def at(self):
        return self.t[self.i][2]

    def next(self):
        a = self.t[self.i]
        self.i += 1
        return a

    def got(self, v, k="op"):
        if self.peek(v, k):
            self.i += 1
            return True
        return False

    def want(self, v, k="op"):
        if not self.got(v, k):
            a = self.peek()
            raise Bad(a[2], "expected %s, found %s" % (v, "the line's end" if a[0] == "nl" else repr(a[1])))

    def ident(self):
        a = self.next()
        if a[0] != "id":
            raise Bad(a[2], "expected a name, found " + ("the line's end" if a[0] == "nl" else repr(a[1])))
        return a[1]

    def nls(self):
        while self.t[self.i][0] == "nl":
            self.i += 1

    def eol(self):
        if self.peek("}") or self.got(";"):
            return
        a = self.peek()
        if a[0] not in ("nl", "end"):
            raise Bad(a[2], "expected the line's end, found %r" % (a[1],))
        self.nls()

    # types
    def type(self):
        if self.got("*"):
            return ("ptr", self.type())
        n = self.ident()
        if n == "proc":
            self.want("(")
            self.want(")")
            t = ("proc",)
        elif n in ("byte", "word", "bool"):
            t = n
        else:
            t = ("struct", n)
        while self.got("["):
            if self.got("]"):
                t = ("arr", t, None)
            else:
                t = ("arr", t, self.expr())
                self.want("]")
        return t

    # expressions: ("num", n) ("name", s) ("bin", op, a, b) ...; at = last
    LEVELS = [["||"], ["&&"], ["==", "!=", "<", ">", "<=", ">="], ["|", "^"], ["&"], ["<<", ">>"], ["+", "-"], ["*", "/", "%"]]

    def expr(self, lev=0):
        if lev == len(self.LEVELS):
            return self.unary()
        a = self.expr(lev + 1)
        while self.peek()[0] == "op" and self.peek()[1] in self.LEVELS[lev]:
            _, op, at = self.next()
            b = self.expr(lev + 1)
            if lev == 2 and a[0] == "bin" and a[1] in self.LEVELS[2]:
                raise Bad(at, "two comparisons in a row: use &&")
            a = ("bin", op, a, b, at)
        return a

    def unary(self):
        k, v, at = self.peek()
        if k == "op" and v in ("-", "~", "!", "*", "&"):
            self.i += 1
            return ("un", v, self.unary(), at)
        a = self.primary()
        while True:
            at = self.at()
            if self.got("["):
                a = ("idx", a, self.expr(), at)
                self.want("]")
            elif self.got("."):
                a = ("fld", a, self.ident(), at)
            elif self.got("("):
                a = ("call", a, self.args(), at)
            elif self.got("++"):
                a = ("post", a, 1, at)
            elif self.got("--"):
                a = ("post", a, -1, at)
            elif self.got("as", "id"):
                a = ("as", a, self.type(), at)
            else:
                return a

    def args(self):
        out = []
        while not self.got(")"):
            out.append(self.expr())
            if not self.got(","):
                self.want(")")
                break
        return out

    def primary(self):
        k, v, at = self.next()
        if k == "num":
            return ("num", v, at)
        if k == "str":
            return ("str", v, at)
        if k == "op" and v == "(":
            e = self.expr()
            self.want(")")
            return e
        if k == "id":
            if v in ("len", "size", "sizeof"):
                self.want("(")
                e = self.expr()
                self.want(")")
                return (v, e, at)
            return ("name", v, at)
        raise Bad(at, "expected a value, found %s" % ("the line's end" if k == "nl" else repr(v)))

    # statements
    def block(self):
        self.want("{")
        self.nls()
        out = []
        while not self.got("}"):
            if self.peek()[0] == "end":
                raise Bad(self.at(), "a } is missing")
            try:
                out.append(self.stmt())
            except Bad as e:
                err(*e.args)
                while self.peek()[0] not in ("nl", "end") and not self.peek("}"):
                    self.i += 1
                self.nls()
                if len(ERRORS) > 30:
                    raise
        return out

    def stmt(self):
        k, v, at = self.peek()
        if k == "id":
            if v == "var":
                self.next()
                n = self.ident()
                t = self.type() if self.got(":") else None
                e = self.expr() if self.got("=") else None
                self.eol()
                return ("var", n, t, e, at)
            if v == "if":
                return self.ifs()
            if v == "while":
                self.next()
                c = self.expr()
                b = self.block()
                self.eol()
                return ("while", c, b, at)
            if v == "loop":
                self.next()
                b = self.block()
                self.eol()
                return ("while", ("num", 1, at), b, at)
            if v == "repeat":
                self.next()
                n = self.expr()
                b = self.block()
                self.eol()
                return ("repeat", n, b, at)
            if v == "for":
                self.next()
                n = self.ident()
                self.want("in", "id")
                a = self.expr()
                self.want("..")
                z = self.expr()
                b = self.block()
                self.eol()
                return ("for", n, a, z, b, at)
            if v == "switch":
                self.next()
                e = self.expr()
                self.want("{")
                self.nls()
                cases, other = [], None
                while not self.got("}"):
                    if self.got("else", "id"):
                        other = self.block()
                    else:
                        ks = [self.expr()]
                        while self.got(","):
                            ks.append(self.expr())
                        cases.append((ks, self.block()))
                    self.eol()
                self.eol()
                return ("switch", e, cases, other, at)
            if v == "return":
                self.next()
                e = None if self.peek()[0] == "nl" or self.peek("}") else self.expr()
                self.eol()
                return ("return", e, at)
            if v in ("break", "continue"):
                self.next()
                self.eol()
                return (v, at)
            if v == "check":
                self.next()
                e = self.expr()
                self.eol()
                return ("check", e, at)
        a = self.expr()
        k, v, at2 = self.peek()
        if k == "op" and v == "=":
            self.next()
            e = self.expr()
            self.eol()
            return ("set", a, e, at)
        if k == "op" and v[-1] == "=" and v[:-1] in ("+", "-", "&", "|", "^", "<<", ">>", "*"):
            self.next()
            e = self.expr()
            self.eol()
            return ("upd", v[:-1], a, e, at)
        self.eol()
        if a[0] not in ("call", "post"):
            raise Bad(at, "this does nothing")
        return ("do", a, at)

    def ifs(self):
        at = self.next()[2]
        c = self.expr()
        a = self.block()
        b = []
        if self.got("else", "id"):
            if self.peek("if", "id"):
                return ("if", c, a, [self.ifs()], at)
            b = self.block()
        self.eol()
        return ("if", c, a, b, at)

    # the top level
    def top(self):
        self.nls()
        while self.peek()[0] != "end":
            try:
                self.decl()
            except Bad as e:
                err(*e.args)
                while self.peek()[0] != "end":
                    if self.peek()[0] == "nl" and self.t[self.i + 1][1] in ("proc", "var", "const", "data", "struct", "extern", "test", "asm"):
                        break
                    self.i += 1
            self.nls()

    def name(self, at):
        n = self.ident()
        u = self.u
        if n in KEYWORDS or n.upper() in RESERVED:
            raise Bad(at, "%s is a word of the language or a register" % n)
        for d in (u.consts, u.globals, u.procs):
            for o in d:
                if o.upper() == n.upper():
                    raise Bad(at, "%s is there already" % n)
        return n

    def decl(self):
        k, v, at = self.next()
        u = self.u
        if v == "program":
            u.name = self.ident()
        elif v == "driver":
            u.driver = True
        elif v == "stack":
            u.stack = self.next()[1]
        elif v == "limit":
            u.limit = self.next()[1]
        elif v == "uses":
            n = "".join(map(chr, self.next()[1]))
            if n not in u.used:
                u.used.add(n)
                p = u.find(n, at)
                if p:
                    Parser(u, words(p)).top()
        elif v == "include":
            u.includes.append("".join(map(chr, self.next()[1])))
        elif v == "const":
            n = self.name(at)
            self.want("=")
            u.consts[n] = (self.expr(), at)
            if FILES[at[0]].endswith(".hzi"):
                u.extconst[n] = at
        elif v == "struct":
            n = self.ident()
            self.want("{")
            self.nls()
            f = []
            while not self.got("}"):
                a = self.ident()
                self.want(":")
                f.append((a, self.type()))
                if not self.got(","):
                    self.eol()
                self.nls()
            u.structs[n] = [f, None, at]
        elif v in ("var", "data"):
            self.vardecl(v, at)
        elif v == "extern":
            if self.got("var", "id"):
                n = self.name(at)
                self.want(":")
                u.globals[n] = [self.type(), "extern", None, at, 0]
            else:
                self.want("proc", "id")
                self.proc("extern", at)
        elif v == "asm":
            if self.got("proc", "id"):
                self.proc("asm", at)
            elif self.got("head", "id"):            # before everything: a fixed layout
                self.want("{")
                u.head = self.next()[1]
                self.want("}")
            else:
                self.want("{")
                self.asmtext = u.asmtext.append(self.next()[1])
                self.want("}")
        elif v == "proc":
            self.proc("own", at)
        elif v == "test":
            p = Proc("hz_test%d" % (len(u.tests) + 1), at)
            p.doc = "".join(map(chr, self.next()[1]))
            p.body = self.block()
            u.tests.append(p)
        else:
            raise Bad(at, "expected a declaration, found %r" % (v,))
        self.eol()

    def vardecl(self, v, at):
        n = self.name(at)
        self.want(":")
        t = self.type()
        init, align = None, 0
        if self.got("="):
            self.nls()
            init = self.init()
        elif v == "data":
            raise Bad(at, "data needs a value")
        if self.got("align", "id"):
            align = self.next()[1]
        self.u.globals[n] = [t, v, init, at, align]
        self.u.vars.append(n)

    def init(self):
        at = self.at()
        if self.peek()[0] == "str" and self.t[self.i + 1][:2] == ("op", "+"):
            text = list(self.next()[1])         # "one line" +
            while self.got("+"):                # "and the next"
                self.nls()
                if self.peek()[0] != "str":
                    raise Bad(self.at(), "expected a string after +")
                text += self.next()[1]
            return ("str", text, at)
        if not self.got("{"):
            return self.expr()
        out = []
        self.nls()
        while not self.got("}"):
            out.append(self.init())
            if not self.got(","):
                self.nls()
                self.want("}")
                break
            self.nls()
        return ("list", out, at)

    def proc(self, kind, at):
        p = Proc(self.name(at), at)
        p.kind = kind
        self.want("(")
        while not self.got(")"):
            n = self.ident()
            self.want(":")
            t = self.type()
            r = self.ident().upper() if self.got("in", "id") else None
            p.params.append([n, t, r])
            if not self.got(","):
                self.want(")")
                break
        if self.got("->"):
            p.ret = self.type()
            if self.got("in", "id"):
                p.retreg = self.ident().upper()
        while self.peek()[0] == "id" and self.peek()[1] in ("keeps", "trusted"):
            if self.next()[1] == "trusted":
                p.trusted = True
                continue
            while True:
                r = self.ident().upper()
                if r not in RESERVED:
                    raise Bad(at, "%s is no register" % r)
                p.keeps |= set(r)
                if not self.got(","):
                    break
        if kind == "own":
            p.body = self.block()
        elif kind == "asm":
            self.want("{")
            p.raw = self.next()[1]
            self.want("}")
        if kind != "own":
            p.clobbers = set("ABCDEHLF") - p.keeps
            for a in p.params:
                if not a[2]:
                    raise Bad(at, "say in which register %s is" % a[0])
        elif p.keeps:
            raise Bad(at, "keeps is for asm and extern; here the compiler sees it itself")
        self.u.procs[p.name] = p
        self.u.order.append(p)


# --- meaning: types checked, constants worked out, side effects taken out ------
class Checker:
    NEGCMP = {"==": "!=", "!=": "==", "<": ">=", ">=": "<", ">": "<=", "<=": ">"}

    def __init__(self, u):
        self.u = u
        self.busy = set()
        self.label = 0

    # types
    def size(self, t):
        if is8(t):
            return 1
        if t == "word" or t[0] in ("ptr", "proc"):
            return 2
        if t[0] == "arr":
            return self.size(t[1]) * t[2]
        if t[0] == "struct":
            return self.struct(t)[1]
        raise AssertionError(t)

    def struct(self, t):
        s = self.u.structs[t[1]]
        if s[1] is None:
            o, d = 0, {}
            for n, ft in s[0]:
                ft = self.resolve(ft, s[2])
                d[n] = (o, ft)
                o += self.size(ft)
            s[0], s[1] = d, o
        return s

    def resolve(self, t, at):
        if isinstance(t, str) or t[0] == "proc":
            return t
        if t[0] == "ptr":
            return ("ptr", self.resolve(t[1], at))
        if t[0] == "arr":
            n = t[2]
            return ("arr", self.resolve(t[1], at), n if n is None or isinstance(n, int) else self.number(n))
        if t[1] not in self.u.structs:
            raise Bad(at, "no type " + t[1])
        return t

    def number(self, raw):
        e = self.ex(raw)
        if e.op != "k" or e.a[0]:
            raise Bad(raw[-1], "this must be a number known now")
        return e.a[1]

    def fit(self, e, t, at, what="this"):
        """e as type t, or an error"""
        if e.t == t:
            return e
        if e.t == "int":
            n = e.a[1]
            if t == "byte":
                if not -128 <= n <= 255:
                    raise Bad(at, "%d does not fit in a byte" % n)
                return K(n & 255, "byte", at=at)
            if t == "word":
                if not -32768 <= n <= 65535:
                    raise Bad(at, "%d does not fit in a word" % n)
                return K(n & 65535, "word", at=at)
            if isinstance(t, tuple) and t[0] == "ptr" and n == 0:
                return K(0, t, at=at)
        hint = ""
        if t == "word" and e.t == "byte":
            hint = ": word(...)"
        if t == "byte" and e.t == "word":
            hint = ": lo(...)"
        raise Bad(at, "%s is %s, not %s%s" % (what, show(e.t), show(t), hint))

    def typed(self, e):
        return K(e.a[1] & 255 if -128 <= e.a[1] <= 255 else e.a[1] & 65535,
                 "byte" if -128 <= e.a[1] <= 255 else "word", at=e.at) if e.t == "int" else e

    # expressions
    def lookup(self, n, at):
        for s in reversed(self.scopes):
            if n in s:
                return s[n]
        u = self.u
        if n in u.globals:
            g = u.globals[n]
            if g[0] is not None and isinstance(g[0], tuple) and g[0][0] == "arr" and not isinstance(g[0][2], int):
                self.gtype(n)
            g[0] = self.resolve(g[0], at)
            return E("m", g[0], (K(0, ("ptr", g[0]), n.upper()),), at)
        if n in u.consts:
            if n in self.busy:
                raise Bad(at, "%s needs itself" % n)
            c = u.consts[n]
            if isinstance(c, tuple):
                self.busy.add(n)
                old, self.scopes = self.scopes, []
                u.consts[n] = c = self.ex(c[0])
                self.scopes = old
                self.busy.discard(n)
                if c.op != "k":
                    raise Bad(at, "%s is no constant" % n)
            return c
        if n in u.procs:
            return E("proc", ("proc",), (u.procs[n],), at)
        if n in ("true", "false"):
            return K(int(n == "true"), "bool")
        if n == "free_memory":
            return K(0, ("ptr", "byte"), "HZEND")
        raise Bad(at, "no name %s here" % n)

    def gtype(self, n):
        g = self.u.globals[n]
        t, init = g[0], g[2]
        if t[2] is None and init is not None:
            c = len(init[1]) + (init[0] == "str")
            g[0] = ("arr", self.resolve(t[1], g[3]), c)

    def ptr(self, e):
        """an array stands for its first element's address"""
        if isinstance(e.t, tuple) and e.t[0] == "arr":
            return self.retype(e.a[0], ("ptr", e.t[1]))
        if e.op == "proc":
            e.a[0].taken = True
            return K(0, ("proc",), e.a[0].label)
        return e

    @staticmethod
    def retype(e, t):
        return E(e.op, t, e.a, e.at)

    def ex(self, r):
        """raw -> E. Calls, ++ and the like are still inside"""
        op, at = r[0], r[-1]
        if op == "num":
            return K(r[1], at=at)
        if op == "str":
            return K(0, ("ptr", "byte"), self.string(r[1]))
        if op == "name":
            return self.lookup(r[1], at)
        if op in ("len", "size", "sizeof"):
            if op != "len" and r[1][0] == "name" and r[1][1] in self.u.structs:
                return K(self.size(("struct", r[1][1])))
            e = self.ex(r[1])
            if op == "len":
                if not (isinstance(e.t, tuple) and e.t[0] == "arr"):
                    raise Bad(at, "len is for arrays")
                return K(e.t[2])
            return K(self.size(e.t))
        if op == "as":
            e = self.ptr(self.ex(r[1]))
            t = self.resolve(r[2], at)
            e = self.typed(e) if e.t != "int" else self.fit(e, "word" if self.size(t) == 2 else "byte", at)
            if self.size(t) != self.size(e.t):
                raise Bad(at, "%s and %s are not of one size" % (show(e.t), show(t)))
            return self.retype(e, t)
        if op == "fld":
            e = self.ex(r[1])
            if isinstance(e.t, tuple) and e.t[0] == "ptr":
                e = E("m", e.t[1], (e,), at)
            if not (isinstance(e.t, tuple) and e.t[0] == "struct" and e.op == "m"):
                raise Bad(at, "%s has no fields" % show(e.t))
            d = self.struct(e.t)[0]
            if r[2] not in d:
                raise Bad(at, "%s has no field %s" % (show(e.t), r[2]))
            o, t = d[r[2]]
            return E("m", t, (self.add(e.a[0], o, ("ptr", t)),), at)
        if op == "idx":
            return self.index(r)
        if op == "un":
            return self.unary(r)
        if op == "post":
            e = self.ex(r[1])
            if e.op not in ("v", "m") or not (is8(e.t) or e.t == "word" or e.t[0] == "ptr"):
                raise Bad(at, "++ and -- are for variables")
            n = r[2] * (self.size(e.t[1]) if e.t[0] == "ptr" else 1)
            return E("post", e.t, (e, n), at)
        if op == "call":
            return self.call(r)
        if op == "bin":
            return self.binary(r)
        raise AssertionError(r)

    def index(self, r):
        at = r[-1]
        e = self.ex(r[1])
        n = None
        if isinstance(e.t, tuple) and e.t[0] == "arr":
            n = e.t[2]
            e = self.ptr(e)
        if not (isinstance(e.t, tuple) and e.t[0] == "ptr"):
            raise Bad(at, "%s has no [ ]" % show(e.t))
        i = self.ex(r[2])
        t = e.t[1]
        s = self.size(t)
        if i.t == "int":
            if n is not None and not 0 <= i.a[1] < n:
                raise Bad(at, "%d is outside: 0 to %d" % (i.a[1], n - 1))
            return E("m", t, (self.add(e, i.a[1] * s, e.t),), at)
        if i.t not in ("byte", "word"):
            raise Bad(at, "an index is a number, not " + show(i.t))
        if self.u.testing and n is not None:
            i = E("bound", i.t, (i, n), at)
        if i.t == "byte":
            i = E("w", "word", (i,), at)
        if s > 1:
            i = E("*", "word", (i, K(s, "word")), at)
        return E("m", t, (E("+", e.t, (e, i), at),), at)

    def add(self, e, n, t):
        if not n:
            return self.retype(e, t)
        if e.op == "k":
            return K(e.a[1] + n, t, e.a[0])
        if e.op == "+" and e.a[1].op == "k" and not e.a[1].a[0]:
            return E("+", t, (e.a[0], K(e.a[1].a[1] + n & 65535, "word")), e.at)
        return E("+", t, (e, K(n & 65535, "word")), e.at)

    def unary(self, r):
        op, at = r[1], r[-1]
        e = self.ex(r[2])
        if op == "&":
            if e.op == "v":
                e.a[0].mem = True
                return E("addrv", ("ptr", e.t), (e.a[0],), at)
            if e.op == "proc":
                return self.ptr(e)
            if e.op != "m":
                raise Bad(at, "& is for things in memory")
            if isinstance(e.t, tuple) and e.t[0] == "arr":
                return self.ptr(e)
            return self.retype(e.a[0], ("ptr", e.t))
        if op == "*":
            e = self.ptr(e)
            if e.op == "post":
                pass
            if not (isinstance(e.t, tuple) and e.t[0] == "ptr"):
                raise Bad(at, "* is for addresses, not " + show(e.t))
            return E("m", e.t[1], (e,), at)
        if op == "!":
            return E("not", "bool", (self.fit(e, "bool", at),), at)
        if e.t == "int":
            return K(-e.a[1] if op == "-" else ~e.a[1], at=at)
        if e.t not in ("byte", "word"):
            raise Bad(at, "%s is for numbers" % op)
        if op == "-":
            return self.arith("-", K(0, e.t), e, e.t, at)
        return self.arith("^", e, K(255 if e.t == "byte" else 65535, e.t), e.t, at)

    def binary(self, r):
        op, at = r[1], r[-1]
        if op in ("&&", "||"):
            return E("and" if op == "&&" else "or", "bool",
                     (self.fit(self.ex(r[2]), "bool", at), self.fit(self.ex(r[3]), "bool", at)), at)
        a, b = self.ptr(self.ex(r[2])), self.ptr(self.ex(r[3]))
        if a.t == "int" and b.t == "int":
            x, y = a.a[1], b.a[1]
            f = {"+": lambda: x + y, "-": lambda: x - y, "*": lambda: x * y, "/": lambda: x // y, "%": lambda: x % y,
                 "&": lambda: x & y, "|": lambda: x | y, "^": lambda: x ^ y, "<<": lambda: x << y, ">>": lambda: x >> y,
                 "==": lambda: x == y, "!=": lambda: x != y, "<": lambda: x < y, ">": lambda: x > y,
                 "<=": lambda: x <= y, ">=": lambda: x >= y}[op]
            try:
                v = f()
            except ZeroDivisionError:
                raise Bad(at, "divided by 0")
            return K(int(v), "bool" if isinstance(v, bool) else "int", at=at)
        pa = isinstance(a.t, tuple) and a.t[0] == "ptr"
        if op in self.NEGCMP:
            if a.t == "int":
                a = self.fit(a, b.t, at)
            b = self.fit(b, a.t, at, "the right side")
            if not (is8(a.t) or a.t == "word" or pa or a.t == ("proc",)):
                raise Bad(at, "%s cannot be compared" % show(a.t))
            if op in ("<", ">", "<=", ">=") and b.op == "k" and not b.a[0]:
                top = 255 if is8(a.t) else 65535
                n = b.a[1]
                if op == ">" and n < top:
                    op, b = ">=", K(n + 1, b.t)
                elif op == "<=" and n < top:
                    op, b = "<", K(n + 1, b.t)
                if (op, b.a[1]) in ((">=", 1), ("<", 1)):
                    op, b = "!=" if op == ">=" else "==", K(0, b.t)
                if (op, b.a[1]) in ((">=", 0), ("<", 0)) or (op in (">", "<=") and n == top):
                    raise Bad(at, "this is always the same")
            return E("cmp", "bool", (op, a, b), at)
        if pa and op in "+-":
            if op == "-" and b.t == a.t:
                return self.arith("-", self.retype(a, "word"), self.retype(b, "word"), "word", at)
            s = self.size(a.t[1])
            if b.t == "int":
                return self.add(a, b.a[1] * s * (1 if op == "+" else -1), a.t)
            if b.t == "byte":
                b = E("w", "word", (b,), at)
            if b.t != "word":
                raise Bad(at, "an address and %s cannot be added" % show(b.t))
            if s > 1:
                b = E("*", "word", (b, K(s, "word")), at)
            return self.arith(op, a, b, a.t, at)
        if op in ("<<", ">>"):
            a = self.typed(a)
            if b.t != "int" or not 0 <= b.a[1] < 16:
                raise Bad(at, "shift by a number known now, 0 to 15")
            if a.t not in ("byte", "word"):
                raise Bad(at, "%s is for numbers" % op)
            n = b.a[1]
            if a.t == "byte" and n > 7:
                return K(0, "byte")
            return E(op, a.t, (a, n), at) if n else a
        if a.t == "int":
            a = self.fit(a, b.t, at)
        b = self.fit(b, a.t, at, "the right side")
        if a.t not in ("byte", "word"):
            raise Bad(at, "%s is for numbers, not %s" % (op, show(a.t)))
        if op in ("*", "/", "%"):
            if a.op == "k" and not a.a[0]:
                a, b = (b, a) if op == "*" else (a, b)
            if b.op != "k" or b.a[0]:
                raise Bad(at, "%s only with a number known now" % op)
            n = b.a[1]
            if op == "*":
                if n == 0:
                    return K(0, a.t)
                if n & n - 1 == 0:
                    n = n.bit_length() - 1
                    return E("<<", a.t, (a, n), at) if n else a
                return E("*", a.t, (a, b), at)
            if n == 0 or n & n - 1:
                raise Bad(at, "%s only by 2, 4, 8 ...: write a proc for others" % op)
            if op == "%":
                return E("&", a.t, (a, K(n - 1, a.t)), at)
            n = n.bit_length() - 1
            return E(">>", a.t, (a, n), at) if n else a
        return self.arith(op, a, b, a.t, at)

    def arith(self, op, a, b, t, at):
        top = 255 if is8(t) else 65535
        if a.op == "k" and b.op == "k" and (not b.a[0] and op in "+-" or not a.a[0] and not b.a[0]):
            x, y = a.a[1], b.a[1]
            return K({"+": x + y, "-": x - y, "&": x & y, "|": x | y, "^": x ^ y}[op] & (top if not a.a[0] else -1), t, a.a[0])
        if a.op == "k" and op in ("+", "&", "|", "^") and (b.op != "k" or b.a[0]):       # (a number to the right)
            a, b = b, a
        if b.op == "k" and not b.a[0]:
            n = b.a[1]
            if op == "-":
                op, n = "+", -n & top
            if op == "+" and a.op == "+" and a.a[1].op == "k" and not a.a[1].a[0]:
                n = n + a.a[1].a[1] & top
                a = a.a[0]
            if n == 0 and op in "+|^":
                return self.retype(a, t)
            if n == top and op == "&":
                return a
            if n == 0 and op == "&" and not self.effects(a):
                return K(0, t)
            b = K(n, t)
        return E(op, t, (a, b), at)

    def call(self, r):
        at = r[-1]
        f = r[1]
        n = f[1] if f[0] == "name" else None
        if n in ("word", "lo", "hi", "byte", "copy", "fill", "abs"):
            a = [self.ptr(self.ex(x)) for x in r[2]]
            return self.builtin(n, a, at)
        p = self.ex(f)
        if p.op == "proc":
            p = p.a[0]
            if len(r[2]) != len(p.params):
                raise Bad(at, "%s takes %d values, not %d" % (p.name, len(p.params), len(r[2])))
            args = []
            for x, q in zip(r[2], p.params):
                args.append(self.fit(self.ptr(self.ex(x)), self.resolve(q[1], at), at, q[0]))
            self.cur.calls.add(p)
            return E("call", p.ret if isinstance(p.ret, str) else self.resolve(p.ret, at), (p, args), at)
        if p.t != ("proc",):
            raise Bad(at, "%s is no proc" % show(p.t))
        self.cur.calls.add("*")
        return E("call", "void", (p, []), at)

    def builtin(self, n, a, at):
        want = {"copy": 3, "fill": 3}.get(n, 1)
        if len(a) != want:
            raise Bad(at, "%s takes %d values" % (n, want))
        if n == "word":
            if a[0].t == "int":
                return self.fit(a[0], "word", at)
            if a[0].op == "k":
                return K(a[0].a[1], "word", a[0].a[0])
            if is8(a[0].t):
                return E("w", "word", (a[0],), at)
            return self.retype(a[0], "word")
        if n in ("lo", "hi"):
            e = self.fit(a[0], "word", at) if a[0].t == "int" else self.retype(a[0], "word") if a[0].t != "byte" else a[0]
            if e.t != "word":
                raise Bad(at, "%s is for words" % n)
            if e.op == "k" and not e.a[0]:
                return K(e.a[1] & 255 if n == "lo" else e.a[1] >> 8, "byte")
            if e.op == "w":
                return e.a[0] if n == "lo" else K(0, "byte") if not self.effects(e) else self.arith("&", e.a[0], K(0, "byte"), "byte", at)
            return E(n, "byte", (e,), at)
        if n == "byte":
            if a[0].t == "int":
                return self.fit(a[0], "byte", at)
            if a[0].t != "bool":
                raise Bad(at, "byte is for bools; lo or hi for words")
            return self.retype(self.asval(a[0]), "byte")
        for e in a[:1] + (a[1:2] if n == "copy" else []):
            if not (isinstance(e.t, tuple) and e.t[0] == "ptr"):
                raise Bad(at, "%s wants an address" % n)
        c = self.fit(a[2], "word", at)
        if n == "fill":
            v = self.fit(a[1], "byte", at)
            if c.op != "k" or c.a[0] or c.a[1] < 2:
                raise Bad(at, "fill: a number known now, 2 at least")
            return E("fill", "void", (a[0], v, c), at)
        if c.op == "k" and not c.a[0] and c.a[1] == 0:
            raise Bad(at, "copies nothing")
        return E("copy", "void", (a[0], a[1], c), at)

    def asval(self, e):
        return e

    def string(self, v):
        v = bytes(v)
        if v not in self.u.strings:
            self.u.strings[v] = "HZS%d" % (len(self.u.strings) + 1)
        return self.u.strings[v]

    # --- steps: ("set", V, e) ("store", addr, e) ("do", call) ("br", cond, label,
    # sense) ("jmp", label) ("lab", label, loop) ("ret", e) ("djnz", V, label)
    def lab(self):
        self.label += 1
        return "HZL%d" % self.label

    def temp(self, t, name="t"):
        v = V("%s%d" % (name, len(self.cur.locals)), t)
        self.cur.locals.append(v)
        return v

    def step(self, *s):
        self.cur.steps.append((s, self.at))

    def effects(self, e):
        if not isinstance(e, E):
            return any(self.effects(x) for x in e) if isinstance(e, (list, tuple)) else False
        return e.op in ("call", "post", "copy", "fill", "and", "or", "not", "cmp", "bound") or any(self.effects(x) for x in e.a)

    def pure(self, e, top=False):
        """e without calls and changes inside; those become steps before it"""
        if e.op in ("k", "v"):
            if e.op == "v" and e.a[0].mem:
                return E("m", e.t, (E("addrv", ("ptr", e.t), (e.a[0],)),), e.at)
            return e
        if e.op == "addrv" or not self.effects(e):
            n = iter(self.shallow([self.pure(x) for x in e.a if isinstance(x, E)], e.op))
            return E(e.op, e.t, [next(n) if isinstance(x, E) else x for x in e.a], e.at)
        if e.op in ("and", "or", "not", "cmp"):
            v = self.temp("bool")
            t, f, z = self.lab(), self.lab(), self.lab()
            self.cond(e, t, f, True)
            self.step("lab", t)
            self.step("set", v, K(1, "bool"))
            self.step("jmp", z)
            self.step("lab", f)
            self.step("set", v, K(0, "bool"))
            self.step("lab", z)
            return E("v", e.t, (v,), e.at)
        if e.op == "bound":
            i = self.pure(e.a[0])
            v = self.temp(i.t)
            self.step("set", v, i)
            ok, x = self.lab(), E("v", i.t, (v,))
            if not (i.t == "byte" and e.a[1] > 255):
                self.step("br", E("cmp", "bool", ("<", x, K(e.a[1], i.t))), ok, True)
                self.step("do", E("call", "void", (self.u.fail, [K(e.at[1], "word")])))
                self.cur.calls.add(self.u.fail)
                self.step("lab", ok)
            return x
        if e.op == "post":
            lv, n = e.a
            lv = self.pure(lv)
            if lv.op == "m":
                lv = self.steady(lv)
            v = self.temp(e.t)
            self.step("set", v, lv)
            self.assign(lv, self.arith("+", lv, K(n & (255 if is8(e.t) else 65535), "word"), e.t, e.at))
            return E("v", e.t, (v,), e.at)
        if e.op == "call":
            p, args = e.a
            if isinstance(p, E):
                p = self.pure(p)
            args = self.pures(args)
            c = E("call", e.t, (p, args), e.at)
            if top:
                return c
            v = self.temp(e.t)
            self.step("set", v, c)
            return E("v", e.t, (v,), e.at)
        if e.op in ("copy", "fill"):
            return E(e.op, e.t, self.pures(e.a), e.at)
        n = [x for x in e.a if isinstance(x, E)]
        p = iter(self.shallow(self.pures(n), e.op))
        return E(e.op, e.t, [next(p) if isinstance(x, E) else x for x in e.a], e.at)

    def deep(self, e):
        if e.op in ("k", "v", "addrv") or e.op == "m" and e.a[0].op == "k":
            return 0
        return 1 + max([self.deep(x) for x in e.a if isinstance(x, E)] or [0])

    def shallow(self, es, op=None):
        """two operands that both need work: the second is put in a local first"""
        if len(es) == 2 and self.deep(es[1]) > 1 and self.deep(es[0]) > 1 or len(es) == 2 and self.deep(es[1]) > 3:
            v = self.temp(es[1].t)
            self.step("set", v, es[1])
            return [es[0], E("v", es[1].t, (v,), es[1].at)]
        if op in ("w", "*", "<<", ">>", "lo", "hi") and self.deep(es[0]) > 1:
            v = self.temp(es[0].t)
            self.step("set", v, es[0])
            return [E("v", es[0].t, (v,), es[0].at)] + es[1:]
        return es

    def pures(self, es):
        """in order: what a later one could change is put away first"""
        out = []
        for i, e in enumerate(es):
            p = self.pure(e)
            if p.op != "k" and any(self.effects(x) for x in es[i + 1:]):
                v = self.temp(p.t)
                self.step("set", v, p)
                p = E("v", p.t, (v,), p.at)
            out.append(p)
        return out

    def steady(self, lv):
        """a place in memory whose address is not worked out twice"""
        a = lv.a[0]
        if a.op in ("k", "v", "addrv") or (a.op == "+" and a.a[0].op in ("v",) and a.a[1].op == "k"):
            return lv
        v = self.temp(a.t)
        self.step("set", v, a)
        return E("m", lv.t, (E("v", a.t, (v,)),), lv.at)

    def assign(self, lv, e):
        if lv.op == "v":
            self.step("set", lv.a[0], e)
        else:
            self.step("store", lv.a[0], e)

    def cond(self, e, yes, no, after):
        """jumps to yes or no; after: which of them comes next in the code"""
        if e.op == "not":
            return self.cond(e.a[0], no, yes, not after)
        if e.op in ("and", "or"):
            m = self.lab()
            if e.op == "and":
                self.cond(e.a[0], m, no, True)
            else:
                self.cond(e.a[0], yes, m, False)
            self.step("lab", m)
            return self.cond(e.a[1], yes, no, after)
        if e.op == "k":
            if bool(e.a[1]) != after:
                self.step("jmp", yes if e.a[1] else no)
            return
        if e.op == "cmp":
            a, b = self.pures(e.a[1:])
            e = E("cmp", "bool", (e.a[0], a, b), e.at)
        else:
            e = self.pure(e, True)
        self.step("br", e, no if after else yes, not after)

    # statements
    def proc(self, p):
        self.cur, self.loops, self.at = p, [], p.at
        self.scopes = [{}]
        p.ret = self.resolve(p.ret, p.at)
        for q in p.params:
            q[1] = self.resolve(q[1], p.at)
            v = V(q[0], q[1], q[2])
            p.locals.append(v)
            self.declare(q[0], v)
            q.append(v)
        self.block(p.body)
        if p.ret != "void" and self.falls(p):
            err(p.at, "%s can end without a return" % p.name)
        self.step("ret", None)

    def falls(self, p):
        """can it come to its end?"""
        s = [x[0] for x in p.steps]
        at = {x[1]: i for i, x in enumerate(s) if x[0] == "lab"}
        todo, seen = [0], set()
        while todo:
            i = todo.pop()
            if i == len(s):
                return True
            if i in seen:
                continue
            seen.add(i)
            k = s[i][0]
            if k == "jmp":
                todo.append(at.get(s[i][1], len(s)))     # (none: a statement with a mistake, reported already)
            elif k != "ret":
                todo.append(i + 1)
                if k in ("br", "djnz"):
                    todo.append(at.get(s[i][2], len(s)))
        return False

    def declare(self, n, v):
        if n in KEYWORDS:
            raise Bad(self.at, "%s is a word of the language" % n)
        if any(n in s for s in self.scopes):
            raise Bad(self.at, "%s is there already" % n)
        self.scopes[-1][n] = E("v", v.t, (v,)) if not (isinstance(v.t, tuple) and v.t[0] in ("arr", "struct")) else \
            E("m", v.t, (E("addrv", ("ptr", v.t), (v,)),))

    def block(self, b):
        self.scopes.append({})
        for s in b:
            self.at = s[-1]
            try:
                self.stmt(s)
            except Bad as e:
                err(*e.args)
        self.scopes.pop()

    def value(self, raw, t, at, what="this"):
        return self.fit(self.ptr(self.ex(raw)), t, at, what)

    def stmt(self, s):
        k, at = s[0], s[-1]
        if k == "var":
            t = self.resolve(s[2], at) if s[2] else None
            e = None
            if s[3] is not None:
                e = self.ptr(self.ex(s[3]))
                e = self.fit(e, t, at) if t else self.typed(e)
                t = t or e.t
                if t == "void":
                    raise Bad(at, "no value")
                e = self.pure(e, True)
            if t is None:
                raise Bad(at, "%s needs a type or a value" % s[1])
            v = V(s[1], t)
            self.cur.locals.append(v)
            self.declare(s[1], v)
            if e is not None:
                if v.mem:
                    raise Bad(at, "no value for arrays and structs here")
                self.later = v
                self.step("set", v, e)
        elif k in ("set", "upd"):
            lv = self.ex(s[1] if k == "set" else s[2])
            if lv.op not in ("v", "m"):
                raise Bad(at, "this cannot be changed")
            if self.isdata(lv):
                raise Bad(at, "data cannot be changed")
            if k == "set":
                e = self.fit(self.ptr(self.ex(s[2])), lv.t, at)
                if not (is8(lv.t) or self.size(lv.t) == 2 and lv.t[0] not in ("arr", "struct")):
                    raise Bad(at, "use copy for %s" % show(lv.t))
                if self.effects(lv):
                    lv, e = self.pures([lv.a[0], e])
                    lv = E("m", e.t, (lv,))
                else:
                    lv, e = self.pure(lv), self.pure(e, True)
                    if lv.op == "m" and e.op == "call":
                        v = self.temp(e.t)
                        self.step("set", v, e)
                        e = E("v", e.t, (v,))
                self.assign(lv, e)
            else:
                lv = self.pure(lv)
                if lv.op == "m":
                    lv = self.steady(lv)
                self.hold = lv
                old, self.ex = self.ex, lambda r, o=self.ex: lv if r is s[2] else o(r)
                try:
                    e = self.ex(("bin", s[1], s[2], s[3], at))
                finally:
                    del self.ex
                self.assign(lv, self.pure(self.fit(e, lv.t, at)))
        elif k == "do":
            e = self.ex(s[1])
            if e.op == "post":
                lv, n = e.a
                lv = self.pure(lv)
                if lv.op == "m":
                    lv = self.steady(lv)
                self.assign(lv, self.arith("+", lv, K(n & (255 if is8(e.t) else 65535), "word"), e.t, at))
            else:
                self.step("do", self.pure(e, True))
        elif k == "if":
            c = self.fit(self.ex(s[1]), "bool", at)
            if c.op == "k":                     # known now: the other half is not there at all
                return self.block(s[2] if c.a[1] else s[3] or [])
            a, b, z = self.lab(), self.lab(), self.lab()
            self.cond(c, a, b, True)
            self.step("lab", a)
            self.block(s[2])
            if s[3]:
                self.step("jmp", z)
            self.step("lab", b)
            if s[3]:
                self.block(s[3])
                self.step("lab", z)
        elif k == "while":
            c = K(1, "bool") if s[1][0] == "num" else None
            top, body, out = self.lab(), self.lab(), self.lab()
            if c is None:
                self.step("jmp", top)
                self.step("lab", body, True)
                self.loops.append((out, top))
                self.block(s[2])
                self.loops.pop()
                self.step("lab", top)
                self.at = at
                self.cond(self.fit(self.ex(s[1]), "bool", at), body, out, False)
            else:
                self.step("lab", body, True)
                self.loops.append((out, body))
                self.block(s[2])
                self.loops.pop()
                self.step("jmp", body)
            self.step("lab", out)
        elif k == "repeat":
            n = self.typed(self.ex(s[1]))
            if n.t not in ("byte", "word"):
                raise Bad(at, "repeat wants a number")
            v = self.temp(n.t, "n")
            body, more, out = self.lab(), self.lab(), self.lab()
            self.step("set", v, self.pure(n, True))
            if n.op != "k" or n.a == ("", 0):
                self.step("br", E("cmp", "bool", ("==", E("v", n.t, (v,)), K(0, n.t))), out, True)
            self.step("lab", body, True)
            self.loops.append((out, more))
            self.block(s[2])
            self.loops.pop()
            self.step("lab", more)
            self.at = at
            self.step("djnz", v, body)
            self.step("lab", out)
        elif k == "for":
            a, z = self.ex(s[2]), self.ex(s[3])
            t = z.t if a.t == "int" else a.t
            if t == "int":
                t = "byte" if z.a[1] <= 255 else "word"
            a, z = self.fit(a, t, at), self.fit(z, t, at)
            if t not in ("byte", "word"):
                raise Bad(at, "for wants numbers")
            self.scopes.append({})
            v = V(s[1], t)
            self.cur.locals.append(v)
            self.declare(s[1], v)
            i = E("v", t, (v,))
            self.step("set", v, self.pure(a))
            z = self.pure(z)
            if z.op != "k":
                w = self.temp(t, "z")
                self.step("set", w, z)
                z = E("v", t, (w,))
            body, more, test, out = self.lab(), self.lab(), self.lab(), self.lab()
            sure = a.op == "k" and z.op == "k" and not a.a[0] and not z.a[0] and a.a[1] < z.a[1]
            if not sure:
                self.step("jmp", test)
            self.step("lab", body, True)
            self.loops.append((out, more))
            self.block(s[4])
            self.loops.pop()
            self.step("lab", more)
            self.at = at
            self.step("set", v, E("+", t, (i, K(1, t))))
            self.step("lab", test)
            self.step("br", E("cmp", "bool", ("!=" if sure else "<", i, z)), body, True)
            self.step("lab", out)
            self.scopes.pop()
        elif k == "switch":
            e = self.typed(self.ex(s[1]))
            if not (is8(e.t) or e.t == "word"):
                raise Bad(at, "switch wants a number")
            e = self.pure(e, True)
            if e.op != "v":
                v = self.temp(e.t)
                self.step("set", v, e)
                e = E("v", e.t, (v,))
            out, todo, seen = self.lab(), [], set()
            for ks, b in s[2]:
                l = self.lab()
                todo.append((l, b))
                for x in ks:
                    x = self.fit(self.ex(x), e.t, at)
                    if x.op != "k" or x.a in seen:
                        raise Bad(at, "a case is a number, and once")
                    seen.add(x.a)
                    self.step("br", E("cmp", "bool", ("==", e, x)), l, True)
            if s[3] is not None:
                self.block(s[3])
            self.step("jmp", out)
            for l, b in todo:
                self.step("lab", l)
                self.block(b)
                self.step("jmp", out)
            self.step("lab", out)
        elif k == "return":
            r = self.cur.ret
            if (s[1] is None) != (r == "void"):
                raise Bad(at, "%s returns %s" % (self.cur.name, "nothing" if r == "void" else show(r)))
            if s[1] is None:
                self.step("ret", None)
                return
            e = self.value(s[1], r, at)
            if r == "bool" and e.op in ("and", "or", "not", "cmp") and self.cur.retreg in (None, "C", "NC"):
                t, f = self.lab(), self.lab()
                if e.op == "cmp" and e.a[0] in ("<", ">", "<=", ">="):
                    a, b = self.pures(e.a[1:])
                    self.step("ret", E("cmp", "bool", (e.a[0], a, b), at))
                    return
                self.cond(e, t, f, True)
                self.step("lab", t)
                self.step("ret", K(1, "bool"))
                self.step("lab", f)
                self.step("ret", K(0, "bool"))
                return
            self.step("ret", self.pure(e, True))
        elif k in ("break", "continue"):
            if not self.loops:
                raise Bad(at, "%s outside a loop" % k)
            self.step("jmp", self.loops[-1][k == "continue"])
        elif k == "check":
            ok, no = self.lab(), self.lab()
            self.cond(self.fit(self.ex(s[1]), "bool", at), ok, no, False)
            self.step("lab", no)
            self.step("do", E("call", "void", (self.u.fail, [K(at[1], "word")])))
            self.cur.calls.add(self.u.fail)
            self.step("lab", ok)
        else:
            raise AssertionError(k)

    def isdata(self, lv):
        a = lv.a[0] if lv.op == "m" else None
        while a is not None and a.op == "+":
            a = a.a[0]
        if a is None or a.op != "k" or not a.a[0]:
            return False
        return any(n.upper() == a.a[0] and g[1] == "data" for n, g in self.u.globals.items())

    # data
    def data(self, t, init, at, out):
        """DB and DW lines"""
        if isinstance(t, tuple) and t[0] == "arr":
            if init[0] == "str":
                v = list(init[1]) + [0]
                if t[2] is not None and len(v) - 1 > t[2]:
                    raise Bad(at, "the text is longer than %d" % t[2])
                v = v[:t[2]] + [0] * (t[2] - len(v))
                for i in range(0, len(v), 16):
                    out.append("DB    " + ",".join(map(str, v[i:i + 16])))
                return
            if init[0] != "list" or len(init[1]) > t[2]:
                raise Bad(at, "expected { } with %d values at most" % t[2])
            for x in init[1]:
                self.data(t[1], x, at, out)
            n = t[2] - len(init[1])
            if n:
                out.append("DB    %d DUP (0)" % (n * self.size(t[1])) if False else "DB    " + ",".join(["0"] * (n * self.size(t[1]))))
            return
        if isinstance(t, tuple) and t[0] == "struct":
            f = self.struct(t)[0]
            if init[0] != "list" or len(init[1]) != len(f):
                raise Bad(init[-1], "expected { } with %d values" % len(f))
            for (o, ft), x in zip(f.values(), init[1]):
                self.data(ft, x, x[-1], out)
            return
        e = self.fit(self.ptr(self.ex(init)), t, at)
        if e.op != "k":
            raise Bad(at, "this must be known now")
        out.append(("DB    " if self.size(t) == 1 else "DW    ") + hzmgen.const(e))


FAILER = """
        LD    DE,HZFM
        LD    C,9
        PUSH  HL
        CALL  5
        POP   HL
HZFA1:  LD    DE,10
        LD    C,0FFh
HZFA2:  INC   C
        OR    A
        SBC   HL,DE
        JR    NC,HZFA2
        ADD   HL,DE
        LD    A,L
        PUSH  AF
        LD    H,0
        LD    L,C
        LD    A,C
        OR    A
        JR    Z,HZFA3
        LD    A,(HZFN)
        INC   A
        LD    (HZFN),A
        JR    HZFA1
HZFA3:  POP   AF
        ADD   A,'0'
        LD    E,A
        LD    C,2
        CALL  5
        LD    A,(HZFN)
        DEC   A
        LD    (HZFN),A
        JP    P,HZFA3
        JP    0
HZFN:   DB    0
HZFM:   DB    "failed at line $"
"""


def load(path, dirs, testing=False):
    u = Unit([os.path.dirname(os.path.abspath(path))] + dirs)
    u.testing = testing
    Parser(u, words(path)).top()
    f = Proc("hz_fail", (0, 0))
    f.kind, f.raw = "asm", FAILER
    f.params = [["line", "word", "HL"]]
    u.fail = f
    c = Checker(u)
    c.scopes = []
    for n in list(u.globals):
        try:
            g = u.globals[n]
            if isinstance(g[0], tuple) and g[0][0] == "arr":
                c.gtype(n)
            g[0] = c.resolve(g[0], g[3])
        except Bad as e:
            err(*e.args)
    for n in list(u.consts):
        try:
            c.lookup(n, (0, 0))
        except Bad as e:
            err(*e.args)
    own = [p for p in u.order if p.kind == "own"]
    if testing:
        own = [p for p in own if p.name != "main"] + u.tests
        u.order = [p for p in u.order if p.name != "main"] + [f] + u.tests
        u.procs.pop("main", None)
    elif "main" not in u.procs:
        err((0, 1), "no proc main")
    elif u.driver and [p[1] for p in u.procs["main"].params] != [("ptr", "word")]:
        err((0, 1), "a driver's main takes one *word")
    for p in own:
        c.proc(p)
    u.checker = c
    u.dataout = []
    for n in u.vars:
        t, kind, init, at, align = u.globals[n]
        if init is None:
            continue
        out = []
        try:
            c.data(t, init, at, out)
        except Bad as e:
            err(*e.args)
        u.dataout.append((n.upper(), out))
    return u


def stop():
    if ERRORS:
        for e in sorted(set(ERRORS), key=ERRORS.index):
            print(e, file=sys.stderr)
        sys.exit(1)


def main(argv):
    out, dirs, mode, files = None, [], None, []
    i = 0
    while i < len(argv):
        a = argv[i]
        if a in ("-o", "-I"):
            i += 1
            if a == "-o":
                out = argv[i]
            else:
                dirs.append(argv[i])
        elif a.startswith("--"):
            mode = a
        else:
            files.append(a)
        i += 1
    if not files or (not out and mode != "--check"):
        print(__doc__, file=sys.stderr)
        return 2
    if mode == "--check":
        return check(*files)
    try:
        u = load(files[0], dirs, mode == "--test")
    except Bad as e:
        err(*e.args)
        stop()
    stop()
    text = hzmgen.program(u, FILES)
    with open(out, "w") as f:
        f.write(text)
    return 0


def check(z80, com, lst):
    """after asl: promises, constants, the stack, the size"""
    text = open(z80, encoding="latin1").read()
    u = json.loads(text[text.rindex(";@ ") + 3:])
    data = open(com, "rb").read()
    im = z80flow.Image(data, 0x100, lst)
    ok = True

    def bad(msg):
        nonlocal ok
        ok = False
        print(msg, file=sys.stderr)
    known = {5: z80flow.Summary("", "C", 8), 0: z80flow.Summary("", "", 0, False)}
    procs = []
    for name, label, kind, given, keeps, trusted, taken in u["procs"]:
        a = im.syms.get(label)
        if a is None:
            bad("%s is declared, but is not in the program" % name)
        elif trusted:
            known[a] = z80flow.Summary(keeps, given, 16)
        else:
            procs.append((name, a, kind, given, keeps, taken))
    fl = z80flow.Flow(im, known)
    if "HZCALL" in im.syms:
        # what it may call: first those that call nothing through it, then the rest
        known[im.syms["HZCALL"]] = z80flow.Summary("", "HL", 0)
        for _ in range(3):
            fl = z80flow.Flow(im, known)
            t = [fl.summary(a).depth for _, a, _, _, _, taken in procs if taken]
            known[im.syms["HZCALL"]] = z80flow.Summary("", "HL", max(t or [0]))
        fl = z80flow.Flow(im, known)
    for name, a, kind, given, keeps, taken in procs:
        s = fl.summary(a)
        for at, m in s.faults:
            if "address in HL" in m and "HZCALL" in im.syms:
                continue
            bad("%s: %s\n    at %s" % (name, m, im.where(at)))
        for r in sorted(set(keeps) - s.keeps):
            c = s.culprit.get(r, 0)
            bad("%s: %s is not kept\n    %s" % (name, r, "it ends with what was in " + c[1:] if isinstance(c, str) else "changed at " + im.where(c)))
        for r in sorted(s.needs - set(given) - {"F"}):
            bad("%s: uses %s, which no value is given in" % (name, r))
    for label, v, name in u["consts"]:
        if label in im.syms and im.syms[label] & 0xFFFF != v & 0xFFFF:
            bad("%s is %d, in the assembler source %d" % (name, v, im.syms[label]))
    if not u["testing"]:
        d = fl.summary(im.syms["MAIN"]).depth + 2
        if d > u["stack"]:
            bad("the stack: %d bytes are needed, stack %d" % (d, u["stack"]))
        print("%s: %d bytes%s, stack %d of %d" % (u["name"], len(data), " of %d" % u["limit"] if u["limit"] else "", d, u["stack"]))
        if u["limit"] and len(data) > u["limit"]:
            bad("%d bytes are over the limit" % (len(data) - u["limit"]))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
