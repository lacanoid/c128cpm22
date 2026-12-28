# C on the C128: BDS C and C.COM

The user, 2026-12-27: "start on c compiler (we can use a 3rd party
compiler)"; "c compiler probably needs to go on its own disk"; an IDE "like
turbo pascal (for users familiar with it), with a menu", with vi as its
editor.

## The compiler

**BDS C 1.60**, Leor Zolman, in the public domain since 20 September 2002
(refs/bdsc, README.txt there has his words; www.bdsoft.com, bdsc-all.zip,
pinned in tools/fetch-refs.sh). It needs 40K of CP/M, compiles in memory, and
writes its errors to a file for an editor. K&R C, a subset: no long, float,
static, initializers, typedef.

The others looked at: HI-TECH C 3.09 (free, nearly ANSI, bigger and slower;
the second choice), MESCC (GPL; no struct), Aztec C (no clear licence).

## The disks: build/bdsc.d81 and build/cpm3/bdsc.d81

1581 disks, in images/ as bdsc.d81 and bdsc-cpm3.d81. One starts CP/M 2.2, the
other CP/M 3, so one drive is enough; the C files are the same. On them: the compiler, VI,
C.COM and a few utilities in user 0, the library's source in 1, the author's
examples in 2 (tools/mkbdsc.py unpacks them with his LBREXT.COM on the host).
About 320K are free on the CP/M 2.2 disk, 220K on the CP/M 3 one. src/help/readmec.txt is its README.TXT.

CC.COM and CLINK.COM have three of their ten configuration bytes changed
(what CCONFIG does): the library is looked for in user area 0 too, the
console is not polled (keys typed ahead stay), PROGERRS.$$$ is always written.

CC stops a SUBMIT after an error only with -X.

## C.COM (src/test/cpm/cide.z80, cide.inc)

The menu and vi.z80 in one program (`IFDEF CIDE` in vi.z80; VI.COM is
byte-identical without it), 10.5K, about 43K for the text. E edit, W work
file, C compile, R run, P parameters, S save, D directory, H help, Q quit.
In the editor ZZ and :q go to the menu, `:cn` to the next mistake, `:h` shows
C.HLP (its own help, a file of its own: the user). The editor opened from
the menu shows how to leave and get help in its last line (the user).

The compiler needs the whole memory, so C.COM ends and comes back. **CP/M 2.2**: through
$$$.SUB, as TWDESK does (A:, user 0: our CCP reads it there; ZCPR would not
from another user area):

    R:  CC HELLO.C / C HELLO.C *1 line args
        CLINK HELLO / HELLO args / C HELLO.C *3 line args

**CP/M 3** ("Make it work", the user, 2026-12-27; BDOS 12 says 30h or more): the
same commands as one line for the CCP (BDOS 47, cpm3.inc C3CHN), `CC HELLO.C!C
HELLO.C *1 line args`, ZCCP's separator `;`. The line has 128 bytes, so the
parameters may have 34 characters. BDS C itself needed no change.

- *1 (or *4, compile only) looks at PROGERRS.$$$ and HELLO.CRL. Mistakes: the
  editor at the first one's line. Lines put in or taken out since then are
  counted in; a message about an included file only shows.
- Not changed since the last run: R runs HELLO.COM at once.
- The compiler must be on the current drive (user 0 or the current area);
  the work file may be on another (B:HELLO.C).

- W forgets the parameters: they were the other program's.

Not there: programs of more than one file (CLINK's other names); a clock-faster way
through CLINK -D without writing the .COM.

## The examples (src/c; the user: "make a few c example programs as well")

HELLO GUESS WC SIEVE LIFE SNAKE MANDEL, and OOPS with its two mistakes. What
came out of them:

- `end` and `begin` are BDS C's other names for } and {: no function `end()`.
- The keyboard and screen of a game go through BDOS 6 (`bdos(6, ...)`):
  function 2 looks for ^S and swallows keys.
- About 1400 cycles for a call of `bdos()`; global variables and pointers are
  faster than local ones; CC's -O makes it 15% faster. LIFE takes 1.3 s a
  generation in 40 columns, MANDEL about 3 minutes (counted on z80run, not
  timed on the C128).

Tests: tests/test_cide.py runs the menu, the editor and the real compiler on
the host, as CP/M 2.2 and 3, and compiles the examples; `make shots` (bdsctest, on both systems) compiles, links and runs HELLO and SIEVE in
VICE. C.COM seen in VICE by keys, 80 columns.
