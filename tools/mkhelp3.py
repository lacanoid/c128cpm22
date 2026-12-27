"""HELP.HLP for the disks.

    mkhelp3.py [-o NAME]... HELP.HLP OUT            CP/M 2.2
    mkhelp3.py [-o NAME]... HELP.HLP HELP3.HLP OUT  CP/M 3: with its changes

A line {NAME}text belongs to a build option (config.mk SAMARUX: SX, BBCBASIC:
BBC) and is left out without -o NAME; {NAME}@TOPIC: the whole topic.

HELP3.HLP has the same format (an introduction, then "@TOPIC" lines). Its
introduction and topics replace those of the same name or are added at the
end; its line "-TOPIC TOPIC ..." before the introduction names the topics
to leave out.
"""

import re
import sys


def pick(text, on):
    """The text without what belongs to options that are off."""
    out, topic = [], True
    for line in text.splitlines(True):
        m = re.match(r"\{(\w+)\}(.*\n?)", line)
        ok = not m or m[1] in on
        if m:
            line = m[2]
        if line.startswith("@"):
            topic = ok
        if ok and topic:
            out.append(line)
    return "".join(out)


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
    args, on = sys.argv[1:], []
    while args and args[0] == "-o":
        on.append(args[1])
        args = args[2:]
    *sources, target = args
    texts = []
    for name in sources:
        with open(name) as f:
            texts.append(pick(f.read(), on))
    with open(target, "w") as f:
        f.write(texts[0] if len(texts) == 1 else merge(*texts))
