BDS C 1.60 on CP/M for the Commodore 128
========================================

This disk starts CP/M (a C128 with a 1581 as drive 8, 80 columns) and has
the C compiler with it. There are two of them, with the same C: bdsc.d81
starts CP/M 2.2, bdsc-cpm3.d81 CP/M 3 (more room for programs). Each works
as drive B: with the other system too.

C, THE MENU
-----------
  C HELLO

is a menu as Turbo Pascal's: E edits HELLO.C (in vi), R compiles and runs
it. In the editor ESC and then ZZ saves and goes back to the menu; :h (in
the menu H) is the help. When the compiler finds a mistake, the editor
opens at its line; :cn goes to the next one (try C OOPS, then R).

Examples, the easy ones first: HELLO, GUESS (a guessing game), WC (counts the
words of files; P gives it their names), SIEVE (primes), LIFE (Conway's
Life), SNAKE (a game: the cursor keys), MANDEL (a picture in low-res
graphics; needs a VDC with 64K, 3 minutes).

Stay on this disk's drive when you use it; a program on another drive is
B:NAME.

WITHOUT THE MENU
----------------
  SUBMIT C HELLO        compile HELLO.C, link it, run it (from drive A:)

or step by step:

  VI HELLO.C            edit
  CC HELLO              HELLO.C to HELLO.CRL; the mistakes with their lines
  CLINK HELLO           HELLO.CRL and the library to HELLO.COM
  HELLO

CC also writes the mistakes to PROGERRS.$$$. With -X (as in C.SUB) they
stop a SUBMIT (CP/M 2.2).

THE LANGUAGE
------------
It is K&R C of 1979-1988, and a subset: int, char, unsigned, pointers,
arrays, struct and union; no long, no float, no static, no initializers,
no typedef; functions as  f(a, b) int a, b; { }. The words begin and end
mean { and }: no names for functions or variables.

With a REU everything is much faster: REU INSTALL copies this disk to M:.

User area 0   CP/M, the menu (C.COM, C.HLP), the compiler (CC, CC2, CLINK,
              CLIB, C.CCC, DEFF.CRL, DEFF2.CRL, STDIO.H), C.SUB, our
              examples
User area 1   the library's source, CCC.ASM, CASM, L2, CCONFIG
User area 2   the author's examples

CC and CLINK are the author's, with three of their settings changed
(what CCONFIG asks): the error file is always written, the library is
looked for in user area 0 too, and the keyboard is not read while they
work, so you can type ahead.

BDS C is by Leor Zolman, who put it into the public domain on 20 September
2002. The User's Guide: www.bdsoft.com/resources/bdsc.html
