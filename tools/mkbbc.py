#!/usr/bin/env python3
"""mkbbc.py IN.BAS OUT.BBC - a BBC BASIC (Z80) program from plain text

The text has no line numbers: they are given here, 10, 20, ... (so no GOTO
or GOSUB). Empty lines and the spaces at a line's start are left out: WHEN
and ENDCASE must come first in a line, and LIST indents by itself. The
rules are those of BBC BASIC's LEXAN (refs/bbcbasic, src/MAIN.Z80);
tests/test_mkbbc.py turns its author's programs into text and back.
A line in the file: its length, its number (2 bytes), the text with
keywords as one byte each, CR. 00 FF FF ends it.
"""
import re
import sys

# keyword:token; "_" at the end: not if a letter or digit follows
KEYWORDS = """
    AND:80 ABS:94 ACS:95 ADVAL:96 ASC:97 ASN:98 ATN:99 BGET_:9A BPUT_:D5
    BY_:F COLOUR:FB COLOR:FB CALL:D6 CASE:C8 CHAIN:D7 CHR$:BD CLEAR_:D8
    CLOSE_:D9 CLG_:DA CLS_:DB COS:9B COUNT_:9C CIRCLE:1 DATA:DC DEG:9D
    DEF:DD DIV:81 DIM:DE DRAW:DF ENDPROC_:E1 ENDWHILE_:CE ENDCASE_:CB
    ENDIF_:CD END_:E0 ENVELOPE:E2 ELSE:8B EVAL:A0 ERL_:9E ERROR:85 EOF_:C5
    EOR:82 ERR_:9F EXIT_:10 EXP:A1 EXT_:A2 ELLIPSE:2 FOR:E3 FALSE_:A3 FILL:3
    FN:A4 GOTO:E5 GET$:BE GET:A5 GOSUB:E4 GCOL:E6 HIMEM_:93 INPUT:E8 IF:E7
    INKEY$:BF INKEY:A6 INT:A8 INSTR(:A7 INSTALL:C LINE:86 LOMEM_:92 LOCAL:EA
    LEFT$(:C0 LEN:A9 LET:E9 LOG:AB LN:AA MID$(:C1 MODE:EB MOD:83 MOVE:EC
    MOUSE:4 NEXT:ED NOT:AC ON:EE OFF_:87 OF_:CA ORIGIN:5 OR:84 OPENIN:8E
    OPENOUT:AE OPENUP:AD OSCLI:FF OTHERWISE:CC PRINT:F1 PAGE_:90 PTR_:8F
    PI_:AF PLOT:F0 POINT(:B0 PROC:F2 POS_:B1 PUT:E QUIT_:6 RETURN_:F8
    REPEAT:F5 REPORT_:F6 READ:F3 REM:F4 RUN_:F9 RAD:B2 RESTORE:F7 RIGHT$(:C2
    RND_:B3 RECTANGLE:7 STEP:88 SGN:B4 SIN:B5 SQR:B6 SPC:89 STR$:C3
    STRING$(:C4 SOUND:D4 STOP_:FA SUM:C6 SWAP:8 SYS:9 TAN:B7 TAB(:8A THEN:8C
    TIME_:91 TINT:A TO:B8 TRACE:FC TRUE_:B9 UNTIL:FD USR:BA VDU:EF VAL:BB
    VPOS_:BC WHILE:C7 WHEN:C9 WAIT_:B WIDTH:FE PTR:CF TIME:D1 HIMEM:D3
    LOMEM:D2 PAGE:D0
"""
KW = [(w.split(":")[0], int(w.split(":")[1], 16)) for w in KEYWORDS.split()]
TOK = {}
for _w, _t in KW[::-1]:
    TOK[_w.rstrip("_")] = _t
WORD = re.compile(r"[0-9@A-Z_`a-z]")
LINENO = {TOK[w] for w in ("GOTO", "GOSUB", "RESTORE", "TRACE", "THEN", "ELSE")}
LEFT = {TOK[w] for w in ("THEN", "ELSE", "REPEAT", "ERROR")} | {ord(":")}


def lex(s, i):
    """(token, end) of the keyword at s[i], or None."""
    for w, t in KW:
        k = w.rstrip("_")
        if s.startswith(k, i):
            e = i + len(k)
            if w.endswith("_") and e < len(s) and WORD.match(s[e]):
                continue
            return t, e
    return None


def number(n):
    lo, hi = n & 255, n >> 8
    return bytes([0x8D, ((lo & 0xC0) >> 2 | (hi & 0xC0) >> 4) ^ 0x54, lo & 63 | 64, hi & 63 | 64])


def tokenise(s):
    out = bytearray()
    left, quotes, rest, name, hexa, line = True, False, False, False, False, False
    i = 0
    while i < len(s):
        c = s[i]
        if not WORD.match(c):
            name = hexa = False
        if c in " ,":
            out.append(ord(c))
            i += 1
            continue
        if c >= "G":
            hexa = False
        if c == '"':
            quotes = not quotes
        if line:
            line = False
            m = re.match(r"\d+", s[i:])
            if m and int(m[0]):
                out += number(int(m[0]))
                i += len(m[0])
                line = True
            continue
        if quotes or rest or name or hexa:
            out.append(ord(c))
            i += 1
            continue
        t, e = ord(c), i + 1
        star = left and c == "*"
        k = None if star else lex(s, i)
        if k:
            t, e = k
            if left and 0x8F <= t <= 0x93:
                t += 0x40
        if star or t in (TOK["DATA"], TOK["REM"]) and (left or t == TOK["REM"]):
            rest = True
        left = False
        if t in (TOK["FN"], TOK["PROC"]) or not k and re.match(r"[A-Z_`a-z]", c):
            name = True
        hexa = t == ord("&")
        line = t in LINENO
        left = t in LEFT
        out.append(t)
        i = e
    return bytes(out)


def program(text):
    out = bytearray()
    n = 0
    for s in text.splitlines():
        if not s.strip():
            continue
        n += 10
        b = tokenise(s.strip())
        if len(b) > 250:
            raise SystemExit("mkbbc: line too long: " + s)
        out += bytes([len(b) + 4, n & 255, n >> 8]) + b + b"\r"
    return bytes(out) + b"\0\xff\xff"


def main():
    with open(sys.argv[1], encoding="ascii") as f:
        d = program(f.read())
    with open(sys.argv[2], "wb") as f:
        f.write(d)


if __name__ == "__main__":
    main()
