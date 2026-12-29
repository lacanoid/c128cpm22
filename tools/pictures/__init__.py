"""The pictures of each release (docs/SCREENS.md "A picture for each release"): a file a
release, with the scene of CKTERM's low-res page, beach(), TWCLOCK's place through
the year, clock(season), and where what moves goes, BEACH and CLOCK. Files stay when
a new release gets new pictures; `make PICTURES=v0.8` builds with the old ones."""
import importlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def releases():
    f = [x[:-3] for x in os.listdir(HERE) if x[0] == "v" and x.endswith(".py")]
    return sorted((x.replace("_", ".") for x in f), key=lambda v: [int(n) for n in v[1:].split(".")])


def get(release=None):
    """the pictures of a release; without one the newest"""
    release = release or releases()[-1]
    if release not in releases():
        raise SystemExit(f"no pictures for {release}: {', '.join(releases())}")
    if os.path.dirname(HERE) not in sys.path:
        sys.path.insert(0, os.path.dirname(HERE))
    return importlib.import_module("pictures." + release.replace(".", "_"))


def choose(args):
    """-p RELEASE out of a command line: the pictures, and the other arguments"""
    release = None
    if args[:1] == ["-p"]:
        release, args = args[1], args[2:]
    return get(release), args
