"""zsys2asl.py - turn Z-System sources (refs/zsystem) into asl sources.

    zsys2asl.py zsdos SRC.Z80 LIB OUT.ASM ORG     ZSDOS 1.1 (ZMAC syntax)
    zsys2asl.py zcpr  SRC.ASM OUT.ASM ORG          ZCPR 1.0 (DRI MAC syntax)

The sources in refs/ stay as they are (they are not ours); the build
assembles the converted copy in build/. What changes, line by line:

  - CR LF to LF; the assembler's own directives that asl does not have
    (.Z80, NAME, TITLE, PAGE, CSEG/DSEG/COMMON, MACLIB: the library is
    put in its place) are dropped
  - ZSDOS: not the relocatable build: ZRL off, so BIOS = ZSDOS + 0E00h,
    which is this CP/M's map (BDOS + 0E00h = BIOS); ORG at the BDOS
  - operators in operands: NOT AND OR XOR SHL SHR MOD GT LT GE LE EQ NE
    to asl's ~ & | ! << >> # > < >= <= = <> (only in the operand field:
    AND, OR, XOR are also instructions)
  - TRUE / FALSE (asl's own) to ZTRUE / ZFALSE; DEFS to DS; a string of
    more than one character in single quotes to double quotes
  - ZSDOS's flag byte (FLGBITS) without the relaxed path, bit 6 (PIP to
    another drive goes wrong with it: see below)
  - ZSDOS's close looks in the current user area too (PIP X=X[G1]: see
    CLOSU below); 9 bytes of the 10 that ZSDOS has free
  - a "*** ... TOO BIG ***" line (meant to stop the assembler) to ERROR

Only the Python standard library is used.
"""

import re
import sys

OPS = [("NOT", "~"), ("AND", "&"), ("OR", "|"), ("XOR", "!"), ("SHL", "<<"),
       ("SHR", ">>"), ("MOD", "#"), ("GT", ">"), ("LT", "<"), ("GE", ">="),
       ("LE", "<="), ("EQ", "="), ("NE", "<>")]
DROP = {".Z80", "NAME", "TITLE", ".TITLE", "PAGE", "CSEG", "DSEG", "COMMON",
        "*INCLUDE", "EJECT", ".LIST", ".XLIST", "MACLIB"}


def split(line):
    """label, opcode, operands, comment (quotes respected)."""
    code, comment, q = line, "", None
    for i, c in enumerate(line):
        if q:
            if c == q:
                q = None
        elif c in "'\"":
            q = c
        elif c == ";":
            code, comment = line[:i], line[i:]
            break
    m = re.match(r"^([A-Za-z_$?@.][\w$?@.]*:{0,2})?(\s*)(\S*)(\s*)(.*)$", code)
    label, sp1, op, sp2, rest = m.groups()
    if label is None:
        label = ""
    if label and not sp1 and not label.endswith(":") and op == "" and rest == "":
        pass
    return label, sp1, op, sp2, rest.rstrip(), comment


def operands(text):
    """Operators in an operand field (strings left alone)."""
    out, i, q = [], 0, None
    parts = re.split(r"('[^']*'|\"[^\"]*\")", text)
    for k, p in enumerate(parts):
        if k % 2:                                   # a string
            if p.startswith("'") and len(p) > 3:
                p = '"' + p[1:-1] + '"'
            out.append(p)
            continue
        for w, s in OPS:
            p = re.sub(r"(?i)(?<![\w$?@.])%s(?![\w$?@.])" % w, " %s " % s, p)
        p = re.sub(r"(?i)(?<![\w$?@.])TRUE(?![\w$?@.])", "ZTRUE", p)
        p = re.sub(r"(?i)(?<![\w$?@.])FALSE(?![\w$?@.])", "ZFALSE", p)
        out.append(p)
    return "".join(out)


# ZCPR's Z80 macros over 8080 mnemonics: the Z80 instruction each one makes
ZMAC = {"JR": "JR\t{}", "JRC": "JR\tC,{}", "JRNC": "JR\tNC,{}",
        "JRZ": "JR\tZ,{}", "JRNZ": "JR\tNZ,{}", "DJNZ": "DJNZ\t{}",
        "LDIR": "LDIR", "LDED": "LD\tDE,({})", "LBCD": "LD\tBC,({})",
        "SDED": "LD\t({}),DE", "SBCD": "LD\t({}),BC"}


# PIP copies byte S1 of the source's FCB into the destination's before it
# closes it. ZSDOS keeps the file's user number there, so PIP X=X[G1] had
# X.$$$ closed in user 1: "CANNOT CLOSE DESTINATION FILE". A close that does
# not find the file looks again in the current user area. The block maps are
# compared as ever, so another file of that name is not harmed.
CLOSU = """; (C128: tools/zsys2asl.py) not found in the FCB's user area: the current one
CLOSU:\tLD\tA,(USER)
\tCALL\tRESUSR""".split("\n")


def convert(lines, lib=None, org=None, kind="zsdos"):
    if kind == "zcpr":
        return zcpr(lines, org)
    out = ["; converted by tools/zsys2asl.py - do not edit", "\tCPU\tZ80"]
    if org:
        out.append("\tORG\t%s" % org)
    prev, inclose, done = "", False, False
    for raw in lines:
        line = raw.rstrip("\r\n").replace("\x1a", "")
        if re.match(r"^\s*\*\*\*", line):          # *** too big ***
            out.append('\tERROR\t"%s"' % line.strip().strip("*").strip())
            continue
        if line.lstrip().startswith(";") or not line.strip():
            out.append(line)
            continue
        label, sp1, op, sp2, rest, comment = split(line)
        if label.upper() in ("TRUE", "FALSE"):
            label = "Z" + label
        u = op.upper()
        if kind == "zsdos" and label == "SRCT15:":
            if not re.match(r"\s*(RET|JP|JR)\s*(;|$|\w+\s*(;|$))", prev):
                raise SystemExit("zsys2asl: the code runs into SRCT15")
            out.extend(CLOSU)
        if kind == "zsdos" and label == "CLOSE:":
            inclose = True
        if inclose and u == "RET" and rest == "Z":
            out.append("\tCALL\tZ,CLOSU")
            inclose = False
            done = True
        prev = line
        if u == "MACLIB" and lib is not None:
            out.extend(convert(lib, kind=kind)[2:])
            continue
        if u in DROP or (u == "END" and lib is None and org is None):
            out.append(";" + line)
            continue
        if u == "DEFS":
            op = "DS"
        if u in ("DEFB", "DEFW", "DB", "DW", "DS", "DEFS", "EQU", "IF", "ORG",
                 "SET", "DEFL", "ASET") or rest:
            if u not in ("AND", "OR", "XOR") or "," in rest:
                rest = operands(rest)
            else:
                rest = operands(rest)
        if kind == "zsdos" and label.upper() == "ZRL" and u == "EQU":
            rest = "ZFALSE"                          # not the ZRL build
        if kind == "zsdos" and label.upper() == "FLGBITS" and u == "EQU":
            # ZSDOS.LIB's flags without bit 6 ("relaxed path": any file
            # not found is looked for on the path, A0:). With it, PIP
            # B:=HELP.HLP finds A:HELP.HLP as its destination and leaves
            # B:HELP.$$$ (found in VICE, 2026-12-19). Only $SYS files go
            # through the path now; ZCPR finds .COM files on A: itself.
            rest = "00101101B"
        out.append(label + sp1 + op + sp2 + rest + ("\t" + comment if comment else ""))
    if kind == "zsdos" and org and not done:
        raise SystemExit("zsys2asl: CLOSE not found")
    return out


def zcpr(lines, org):
    """ZCPR 1.0: 8080 code (CPU 8080, as DRI's CCP); its macro block is
    dropped and each use becomes the Z80 instruction, between CPU Z80
    and CPU 8080, so asl checks the relative jumps itself. CPRLOC (the
    CCP's address) is set to ORG."""
    out = ["; converted by tools/zsys2asl.py - do not edit", "\tCPU\t8080"]
    inmac = False
    for raw in lines:
        line = raw.rstrip("\r\n").replace("\x1a", "")
        if re.match(r"^\$-MACRO", line):
            out.append(";" + line)
            continue
        if line.lstrip().startswith(";") or not line.strip():
            out.append(line)
            continue
        label, sp1, op, sp2, rest, comment = split(line)
        u = op.upper()
        if u == "MACRO":
            inmac = True
        if inmac:
            out.append(";" + line)
            if u == "ENDM":
                inmac = False
            continue
        if label.upper() in ("TRUE", "FALSE"):
            label = "Z" + label
        if u in ("TITLE", "PAGE", "EJECT"):
            out.append(";" + line)
            continue
        rest = operands(rest)
        if label.upper() == "CPRLOC" and u == "EQU" and org:
            rest = org
        if u in ZMAC:
            if label:
                out.append(label if label.endswith(":") else label + ":")
            out.append("\tCPU\tZ80")
            out.append("\t" + ZMAC[u].format(rest.strip()) + ("\t" + comment if comment else ""))
            out.append("\tCPU\t8080")
            continue
        out.append(label + sp1 + op + sp2 + rest + ("\t" + comment if comment else ""))
    return out


def main(argv):
    if len(argv) >= 5 and argv[0] == "zsdos":
        src, lib, dst, org = argv[1:5]
        lines = open(src, encoding="latin-1").readlines()
        libl = open(lib, encoding="latin-1").readlines()
        res = convert(lines, libl, org, "zsdos")
    elif len(argv) >= 4 and argv[0] == "zcpr":
        src, dst, org = argv[1:4]
        res = convert(open(src, encoding="latin-1").readlines(), None, org, "zcpr")
    else:
        print(__doc__)
        return 2
    open(dst, "w", encoding="latin-1").write("\n".join(res) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
