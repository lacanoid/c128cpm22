#!/usr/bin/env python3
"""ccppatch.py - the DRI CP/M 2.2 CCP with our changes, for asl.

    ccppatch.py refs/cpm22/ccp.asm build/ccp.asm

The source in refs/ stays as DRI's (as reformatted by refs/cpm22). This
writes the copy that is assembled:

- `.cpu 8080` becomes `cpu 8080` (this asl takes no dotted form).
- The serial-number check is left out (`noserial`, `noserialize`, the
  source's own switches): our CCP and BDOS always come together.
- User 0 fallback: a command NAME not found as NAME.COM in the current
  user area is looked for in user 0 of the same drive, as CP/M 3 finds
  system files there. The CCP switches to user 0 to load it and back
  before the program runs, so the program runs in the user area it was
  called from. After an error the next prompt goes back (rsuser).
- $$$.SUB is looked for, read and deleted in user 0 (where SUBMIT
  made it in user 0), so a USER command in a submit file, and the
  programs after it, no longer end it.

Each change must find its place exactly once, or this fails.
"""
import re
import sys


def patch(src):
    s = re.sub(r'(?m)^[ \t]*\.cpu[ \t]', '\tcpu\t', src)

    def rep(old, new):
        nonlocal s
        if s.count(old) != 1:
            sys.exit('ccppatch.py: %d places for %r' % (s.count(old), old[:50]))
        s = s.replace(old, new)

    # no serial-number check: the check, its call and its 6 bytes
    rep('\tifndef\tnoserial\nserialize:',
        'noserial\tequ\t1\t;ours: no serial-number check\n'
        'noserialize\tequ\t1\n'
        '\tifndef\tnoserial\nserialize:')
    rep('serial:\tdb\t0\t\t; OEM number, low byte\n',
        '\tifndef\tnoserial\nserial:\tdb\t0\t\t; OEM number, low byte\n')
    rep('\tdb\t0,0,0\t\t; serial number, big-endian\n',
        '\tdb\t0,0,0\t\t; serial number, big-endian\n\tendif\n')
    # each command: back to the caller's user area if something left it
    # in user 0 (an error while loading from there, or a warm boot then)
    rep('\tlxi\tsp,stack\n\tcall\tcrlf\t\t;print d> prompt',
        '\tlxi\tsp,stack\n\tcall\trsuser\t\t;ours\n'
        '\tcall\tcrlf\t\t;print d> prompt')
    # $$$.SUB is in user 0: look for it there at each start (the BDOS's
    # reset reports a $ file of the current user area only) ...
    rep('        call\tinitialize\t;0ffh in accum if $ file present\n'
        '        sta\tsubmit\t\t;submit flag set if $ file present\n',
        '\tcall\ttouser0\t\t;ours: in user 0\n'
        '\tcall\tinitialize\t;0ffh in accum if $ file present\n'
        '\tsta\tsubmit\t\t;submit flag set if $ file present\n'
        '\tcall\trsuser\t\t;ours\n')
    # ... and read it there, so USER in a submit file works
    rep('\t;have to open again in case xsub present\n',
        '\tcall\ttouser0\t\t;ours: $$$.SUB in user 0\n'
        '\t;have to open again in case xsub present\n')
    rep('nosub:\t;no submit file\n\tcall\tdel_sub\n',
        'nosub:\t;no submit file\n\tcall\tdel_sub\n'
        '\tcall\trsuser\t\t;ours: (deleted in user 0)\n')
    rep('noread:\t;enter here from submit file\n',
        'noread:\t;enter here from submit file\n'
        '\tcall\trsuser\t\t;ours: (^C deleted it in user 0)\n')
    # a command not in this user area: from user 0
    rep('\tcall\topenc\n\tjz\tuserer\n'
        '\t;file opened properly, read it into memory\n',
        '\tcall\topenc\n\tjnz\tuseok\t;ours: else in user 0\n'
        '\tcall\ttouser0\n\tcall\topenc\n\tjz\tuserer\n'
        'useok:\n'
        '\t;file opened properly, read it into memory\n')
    rep('load1:\tpop\th\t\t;end file is 1\n\tdcr\ta\n\tjnz\tloaderr\n',
        'load1:\tpop\th\t\t;end file is 1\n\tdcr\ta\n\tjnz\tloaderr\n'
        '\tcall\trsuser\t\t;ours: the program runs in its user area\n')
    rep('comtype:\n',
        ';ours: touser0 - to user 0, the current user area kept in ouser;\n'
        ';rsuser - back to it (ouser 0: nothing to do)\n'
        'touser0:\n\tcall\tgetuser\n\tsta\touser\n\tmvi\te,0\n'
        '\tjmp\tsetuser\n'
        'rsuser:\tlxi\th,ouser\n\txra\ta\n\tmov\te,m\n\tmov\tm,a\n'
        '\tora\te\n\trz\n\tjmp\tsetuser\n'
        'ouser:\tdb\t0\t\t;the user area to go back to\n'
        'comtype:\n')
    return s


def main():
    src, out = sys.argv[1], sys.argv[2]
    with open(src) as f:
        s = patch(f.read())
    with open(out, 'w') as f:
        f.write(s)


if __name__ == '__main__':
    main()
