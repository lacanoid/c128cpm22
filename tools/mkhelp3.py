"""HELP.HLP for the CP/M 3 disk: help.hlp with help3.hlp's changes.

    mkhelp3.py HELP.HLP HELP3.HLP OUT

HELP3.HLP has the same format (an introduction, then "@TOPIC" lines). Its
introduction and topics replace those of the same name or are added at the
end; its line "-TOPIC TOPIC ..." before the introduction names the topics
to leave out.
"""

import sys


def topics(text):
    """[(name, text)]; the introduction's name is empty."""
    out = [["", ""]]
    for line in text.splitlines(True):
        if line.startswith("@"):
            out.append([line[1:].strip(), ""])
        else:
            out[-1][1] += line
    return out


def merge(base, new):
    first, _, new = new.partition("\n")
    if not first.startswith("-"):
        sys.exit("mkhelp3: the first line must be -TOPIC ...")
    drop = first[1:].split()
    b = topics(base)
    names = [n for n, _ in b]
    for d in drop:
        if d not in names:
            sys.exit(f"mkhelp3: no topic {d}")
    new = topics(new)
    over = dict(new)
    out = [(n, over.pop(n, t)) for n, t in b if n not in drop]
    out += [(n, t) for n, t in new if n in over]
    return "".join((f"@{n}\n" if n else "") + t for n, t in out)


if __name__ == "__main__":
    with open(sys.argv[1]) as f, open(sys.argv[2]) as g:
        text = merge(f.read(), g.read())
    with open(sys.argv[3], "w") as f:
        f.write(text)
