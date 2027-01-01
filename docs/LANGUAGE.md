# HZ/M, a small language for our programs

Zocky's suggestion, 2026-12-28, built the same day. The name (the user's) is
**HZ/M**, after CP/M: Hardly Zilog Mnemonics; files are `.hz`. The first program in it is TWWW
(`src/test/cpm/twww.hz`). It was in assembler for a day; "Result" below compares the two.

    tools/hzm.py PROG.hz -o PROG.z80            source for asl
    tools/hzm.py --check PROG.z80 PROG.com PROG.lst     after asl: promises, stack, size
    tools/hzm.py --test PROG.hz -o TEST.z80     only the tests in the source

`tools/hzm.py` reads and checks the source, `tools/hzmgen.py` chooses registers and
writes instructions, `tools/z80flow.py` checks what asl made. `make build/twww.com`
shows the steps; the made `.z80` has each line of the source as a comment.

HZ/M is for our programs in the TPA (TWWW was the first; TWDESK is still in assembler) and for drivers that programs load ("Drivers", below). The BIOS stays in
assembler: room is counted in bytes there. A compiler in Python (`tools/hzm.py`,
standard library only, as our other tools) turns a `.hz` file into source for `asl`.

## What it is for

TWWW is 1800 instructions and data lines, about 3.3K of code of its own. A third of
the lines are `LD`; another 127 are `PUSH` and `POP`. They only move things to where
the next routine wants them, and that is where the faults are:

| Fault, 2026-12-28 | In HZ/M |
| --- | --- |
| TWWW never finished drawing: `VLINE` overwrote D, the row counter | cannot happen: the compiler keeps what is still needed |
| TWWW's fields held one letter: `STMSG` overwrote the field's place | the same |
| TWCLOCK stood still: `TODRUN` had lost its last line and ran into the next routine | cannot happen: no routine runs into the next |
| CONFIG BOOT hung now and then (v0.4 to v0.6): the CCP's 8-word stack was too small | the compiler knows the deepest stack and says so |
| TWWW could not go back past the kept screens: it asked for too few | **not** found: a mistake in the thinking, found by a test |

So the aims, in this order:

1. A routine can be read and changed by itself. What goes in, what comes out and what
   it changes is in its first line, and the compiler checks it.
2. Nothing is hidden: no runtime library, no heap, no surprise calls. The listing
   shows each line with its instructions, bytes and cycles.
3. All we have goes on working: `twin.z80`, `wic64.inc` and the rest are called as
   they are, with their own registers.
4. Tests are part of the source and run on the host (`tests/z80run.c`).

Who writes it is mostly Claude. That asks for one way to write each thing, no rules
that must be remembered from another file, and error messages that say file, line,
what was expected and what was found, all of them in one run.

## How it looks

```
program twww
stack 160                       // an error if the program can need more

const PROWS = 23
const NONE  = 0xFF

struct Hist {                   // 11 bytes, no gaps
    name:   byte[8]
    screen: word
    place:  byte
}

var hist:  Hist[16]
var histn: byte
var sel:   byte = NONE

/// This page goes on the list of pages to go back to; the oldest goes when it is full.
proc hpush() {
    if pageid[0] == 0 { return }
    if histn == len(hist) {
        copy(&hist[0], &hist[1], size(hist) - size(Hist))
        histn -= 1
    }
    var h = &hist[histn]
    copy(&h.name, &pageid, 8)
    h.screen = cur
    h.place = sel
    histn += 1
}

/// Screen n, nothing chosen in it.
proc goto_screen(n: word) -> bool {
    sel = NONE
    return show(n)
}
```

The last one must come out as it is by hand, and the listing says so:

```
SCRGO:  LD    A,0FFh            ; sel = NONE            5 bytes
        LD    (SEL),A
        JP    SHOW              ; return show(n)        3 bytes
```

### Types

- `byte` and `word`, without sign; `bool`; `*T`, the address of a T; `T[n]`; `struct`.
- No silent changes: a `byte` becomes a `word` with `word(x)`, a `word` a `byte` with
  `lo(x)` or `hi(x)`. A constant that does not fit is an error.
- Sums wrap.
- `x++` and `x--` give the old value (`*p++` reads and moves on).
- `*` only with a number known at compile time, `/` and `%` only by 2, 4, 8 ...:
  they become shifts and additions. Others are a routine that is called by its name.
- `x as T` calls the same bits another type (`p as *word`).
- An array's `align 256` puts it at the start of a page; indexed by a byte, that is
  only `LD H,page / LD L,i`. The gap in front of it is filled with other variables (2027-01-01: it was up to 255 bytes of nothing).
- `free_memory` is the first address behind the program.

### Statements

`if`/`else`, `while`, `loop` (until `break` or `return`), `repeat n`,
`for i in 0..n`, `return`, assignment, a call. A block is always in braces. No `goto`.
`switch x { 3, 4 { ... } 5 { ... } else { ... } }`: a case never runs on into the next.
`copy(to, from, n)` and `fill(to, value, n)` are LDIR.

### Data

```
data keys: Key[] = {            // struct Key { code: byte; act: proc() }
    { TAB,  next_place },
    { ' ',  next_screen },
}
data title: byte[] = "TWWW"     // ends in 0
data usage: byte[] = "one line\r\n" +        // a long one, in parts
    "and the next\r\n$"
```

`uses "x.hzi"` reads declarations, `uses "shell.hz"` whole routines that several programs share, `include "x.z80"` puts assembler source in. What has no value given is not in the .COM and is
set to 0 at the start.

## Registers

**Our routines.** The compiler chooses: the first parameters go in registers, a
result comes back in A, HL or the carry (`bool`). Locals stay in registers as long as
nothing needs those, else in memory at a fixed address. Routines that are never active
at the same time share these addresses. So nothing may call itself, directly or in a
circle: an error.

**On the stack** (since 2026-12-30). A local in a register that waits while others need its register is
pushed for that stretch and popped after it, as one does by hand: `PUSH BC` at the top of an outer loop, `POP BC` at its end.
The compiler tries each stretch where a local is not used: nothing may jump into it, and stretches lie in each other
or apart. A `break`, `continue` or `return` from inside takes off the stack what is there. A push and a pop are 2
bytes; to put the same in memory and fetch it is 6 to 8. In inner loops a value that is only read may
still stay in memory: fetching it is faster than a push and a pop. `--check` follows the stack on every path, as before.

**Assembler routines** are declared once, in a file next to them (`twin.hzi`):

```
extern proc VCELL(ch: byte in A, row: byte in D, col: byte in E) keeps BC, DE, HL
extern proc VPOS(row: byte in D, col: byte in E) -> word in HL    keeps BC, DE
extern proc FETCH() -> bool in NC                                 // keeps nothing: no "keeps"
```

What is not in `keeps` counts as lost. In the assembler sources such promises are
comments (`; keeps BC, DE, HL`), and nothing checked them. `hzm.py --check` does: it follows
each path through the assembler routine, knows what every instruction changes, and
names the line that breaks the promise, or uses a register no value is given in.
`trusted` is for what cannot be followed (patched jumps). **This part is useful
without the rest**, for the BIOS too.

**Our own in assembler**, for loops where each cycle counts, says the same and is
checked the same way:

```
asm proc vdc_write(to: word in HL, p: *byte in DE, n: byte in A) {
VWR1:   IN    A,(C)
        ...
}
```

## Looking after room and speed

- `--check` says the program's size and the deepest stack it can need; more than
  `stack` or `limit` in the source is an error.
- Which local lives where is found by trying: each proc is made again and again with
  one local moved or parked on the stack, as long as bytes and cycles (loops count more) get fewer; from several
  starts, as one alone often ends too early. Up to eight procs are made at a time, each in a process
  of its own (`HZM_JOBS=1`: one by one, with the same result). TWDEMO, the longest, takes 11 seconds.
- What it must do well, as these are most of what we write by hand: a tail call as
  `JP`, `RET cc`, `DJNZ`, `INC (HL)`, comparing with 0, walking through a struct with
  `INC HL`, `JR` where it reaches.
- What it will not do: move code about, or merge routines. The output stays in the
  order of the source.

- Two ways that end in the same instructions do share them.

## Tests in the source

```
test "the oldest page goes" {
    histn = 16
    hist[1].place = 5
    pageid[0] = 'A'
    hpush()
    check histn == 16
    check hist[0].place == 5
}
```

`hzm.py --test` makes a .COM with only these, for the host (`tests/z80run.c`). In such a build
each index is checked against its array's length, and a fault stops with the line in
the `.hz` file. The .COM for the disk has none of it.

## Why not an existing one

- **SDCC** (C) is the serious other choice: a grown-up compiler, for nothing. Against
  it: our routines take values in their own registers, so each needs a wrapper; stack
  frames through IX are slow and long; what a routine destroys is not in the language;
  and it would be a large tool that all who build this must install.
- **BDS C**, which is on our own disk, makes 8080 code with a runtime library.
- **Forth** is small, but hides more, and is hard to read back.
- **Macros for `asl`** give nicer loops but cannot check anything.

## Result (2026-12-28)

| | The aim | By hand | HZ/M |
| --- | --- | --- | --- |
| Size of TWWW.COM | at most 8.5K | 6832 | 7699 (1.13 times) |
| Drawing a screen, in cycles | at most 1.3 times | 729,826 | 811,404 (1.11 times) |
| The next link, in cycles | | 17,825 | 10,899 (0.61 times) |
| Lines of source, without comments | half or less | 1811 | 973 (54%) |

Lines are just over the aim. TWIN and wic64.inc, 3.5K of both, are the same assembler
source in both. `tests/test_twww.py` passed with both; in VICE the same on CP/M 2.2 (80
and 40 columns, a faked mouse) and CP/M 3. Not tried on a real C128, as TWWW itself.

`PUSH` and `POP` are gone but for one pair in an assembler part, and none of the faults in the table above
came back. The one fault the first version had was of the thinking kind: a buffer in
the wrong order in memory.

The compiler's own tests (`tests/test_hzm.py`): random programs, with the locals put
anywhere, against what Python says they print. That found seven faults in the compiler
that the first small programs had not shown.

The user chose the HZ/M version (2026-12-28); the assembler one is gone.

Programs that work are not rewritten for its own sake; new ones, and parts that must
change anyway, may be.

## MODE, CONFIG and SETUP (2026-12-29)

The user's choice as the next ones, as they change with each new setting. `setmode.hz` has the settings, for MODE and CONFIG
alike (CONFIG was MODE's source with parts left out), `words.hz` the reading of words and tables of words, for SETUP
too, `twin.hzi` the change to TWIN's screen and back, for SETUP and TWWW.

| | By hand | HZ/M |
| --- | --- | --- |
| MODE.COM, bytes | 10981 | 10866 |
| CONFIG.COM | 8250 | 8548 |
| SETUP.COM | 8272 | 9426 |
| CONFIG BOOT with the disk's CONFIG.INI, cycles | 581,948 | 773,470 (0.1 s more at a cold boot) |
| SETUP, whole runs, cycles | | 1.13 times |
| Lines of source, without comments | 5496 | 2676, 296 of them used by OPEN, COMPILE, SET too |

CONFIG first took 1.83 times as long: the loops that go through a text character by character counted in memory.
Walking with a pointer, and not copying each line, helped more than any register choice would.

Old and new were run side by side on the host: `z80run -m` has a model of our BIOS's CONMODE and notes each call. 636 chosen
command lines, 696 files, 5000 random lines and files for MODE and CONFIG, 3000 random files with random keys for SETUP: the
same text, the same calls, the same memory in bank 0, the same files. What differed at first were a few faults of the
new ones, all of the thinking kind (two steps in the wrong order, a word checked too early). `tests/test_mode.py` keeps the old programs'
answers to 909 of these, `tests/test_setup.py` has SETUP's.

## HELP, FONT, SOUND, SCREEN and TWCLOCK (2026-12-30)

The user's choice again. Shared: `shell.hz` (names, the system's data files, numbers), `words.hz`, `scr.hz` (.SCR files, the VDC), `scrprt.hz` (printing).

| | By hand, bytes | HZ/M | Cycles, HZ/M to by hand |
| --- | ---: | ---: | --- |
| HELP.COM | 628 | 695 | 0.80 |
| FONT.COM | 2355 | 2456 | about the same |
| SOUND.COM | 2123 | 2457 | 1.9 (a short program: not to be noticed) |
| SCREEN.COM | 3722 | 4892 | saving and showing 0.9, printing 0.09 to 0.18 (another way of doing it) |
| TWCLOCK.COM | 8756 | 9696 | 1.05 |

Old and new were compared on the host as before: 199 command lines for HELP, 103 for FONT, 188 for SOUND, 96 runs of SCREEN, 117 of TWCLOCK with random times, dates
and keys: the same text, files, screen, printer's bytes. TWCLOCK's inner loops (a pixel, a sprite, a box, the landscape) stayed assembler: 335
lines of 1304, where all by hand were 2153. It ran right the first time but for two labels.

**Why SCREEN grew by 1170 bytes** (the user asked): about 1000 of them are code, the rest messages and tables. Nearly all routines grew, none much more
than the others: making the bitmap, the grey dots and the printers' lines 264, saving 216, showing 117, reading the command 99, packing 97.
SCREEN has many loops with four to eight values alive at once (from, to, count, the run's head ...), more than the Z80's three register
pairs. By hand they went on the stack or into a register freed for a moment, a byte an instruction (124 PUSH and POP; 70 now); the compiler keeps
what does not fit at a fixed address, and reading or writing it takes 3 or 4 bytes: 243 such instructions, 749 bytes. The table of
command words is six names of 11 letters, compared by one routine. Printing also does more than before: it takes a line of points at once,
which made it 5 to 11 times as fast. Not made smaller: the file takes 6K on the disk either way unless 800 bytes went, and
there is room in memory.

**After that the compiler learned to use the stack** (the user's wish, the same day; "Registers" above). All 28 programs became smaller,
none slower to speak of: 1880 bytes of 152347 in all.

| | Before | With the stack | |
| --- | ---: | ---: | --- |
| SCREEN | 4892 | 4753 | saves in 0.99 of the time |
| GSXDRAW | 14665 | 14440 | |
| DDC128's bank 0 part | 7922 | 7709 | 0.993 to 0.998 of the time |
| TWDEMO | 15663 | 15456 | |
| CKHIRES | 5392 | 5290 | |
| MODE | 10876 | 10834 | |
| TWCLOCK | 9696 | 9616 | 0.998 of the time |

It is less than the 749 bytes SCREEN has in such instructions let one hope. Many of them are in inner loops, where the
compiler prefers the faster way; and some routines (`pack`) have seven values that take turns, so that no order on the stack suits all.
A local still has one register for the whole proc: one that could change it half way would be the next step.

**A fault found on 2026-12-31**, with the .GEM translator: after a comparison of two words the compiler could take a register for unchanged that
was not. All programs were compiled again and compared: no released one had wrong code. And `if` with a condition that is known when compiling
leaves nothing of the other half now, not even a trace in how registers are given out: DDC128 and DDC400 share their sources that way.

## Numbers with a point

`uses "float.hz"` (2026-12-31, for GPLOT): four bytes a number, seven digits, up to 1.7E38; the four operations and comparing are assembler (`float.inc`), the
rest HZ/M: root, exp, ln, sine and its family, powers, reading and writing numbers. A call works on its first number: `FADD(&a, &b)` is a += b.
What cannot be (a number / 0) is not an error but is told by `fault()`. `+ - * /` and the root are right to the last bit but one, the others to six digits or
more (tests/test_float.py, against Python). It uses the Z80's second registers, which our BIOS leaves alone. `expr.hz` compiles formulas to a short code and works
them out: 5K of code for both. BBC BASIC has the same in its own way.

## Drivers

`driver` after `program name` makes a program that another one calls at its first byte, as GSX calls its drivers:
`main` takes one `*word`, what DE held. It runs on its own stack and returns to the caller; its variables stay from call to call. The
origin is the assembler symbol `HZORG`, so that it can be assembled for two pages and made relocatable (tools/mkprl.py; the
Makefile's `ddc128.prl`). `asm head { ... }` is assembler text that comes before everything, for a fixed layout (src/gsx/gsx.hz);
`HZNEXT` is the page behind the program.

## Open

- Whether the compiler becomes a project of its own (the C64 Ultimate browser would
  need a 6502 output; nothing here is planned for that).
