# GPLOT, a small plotter

The user, 2026-12-31: "can we build gnuplot for CP/M?" No: gnuplot is far too large. "write a small version for us." So GPLOT.COM takes the commands of
[gnuplot](http://www.gnuplot.info/) that one uses most, with the same words, but shares no code with it. It is a program of its own and not a version of
gnuplot. `src/test/cpm/gplot.hz`, with `expr.hz` and `float.hz`: HZ/M (LANGUAGE.md); CP/M 3 disk, user area 2 (the CP/M 2.2 disk is full; it runs there as well).

    USER 2
    GPLOT                    type commands
    GPLOT HILLS              an example, from a file; a key goes on
    GPLOT -- FILE            do not ask what the terminal is

It prints a Tektronix 4010's codes only, and starts `TERM TEK` if there is no such terminal (CONSOLE.md "Tektronix"). So it can also draw on a real one, or a
terminal program that knows them, over RS-232.

| Command | |
| --- | --- |
| `plot [0:10][-1:1] sin(x)/x, x**2 with points title "square"` | up to six; the ranges can be left out |
| `plot "DATA.TXT" using 1:3 with linespoints` | columns by blanks, tabs, commas; `#` remarks; an empty line is a gap |
| `with` | `lines` `points` `linespoints` `dots` `impulses` `boxes` |
| `splot [-3:3][-3:3] exp(-x*x-y*y)` | a surface; one, of x and y |
| `a = 3`, `f(x) = a*x`, `g(x,y) = x-y` | up to 40 names, four functions in each other |
| `print f(2), pi` | |
| `set xrange [a:b]`, `yrange`, `zrange` | `*` or nothing: found out |
| `set title`, `xlabel`, `ylabel "..."` | `unset` takes them away |
| `set grid`, `unset key`, `set samples 200`, `set isosamples 30`, `set view 45,120`, `set style data lines` | |
| `replot`, `clear`, `reset`, `load "FILE.PLT"`, `pause`, `help`, `quit` | |

Words can be shortened as in gnuplot (`p sin(x) w l`), `;` stands between commands, `#` before a remark, `\` at a line's end in a file says it goes on.

`+ - * / % **`, comparisons, `&& || !`, `sin cos tan asin acos atan exp log log10 sqrt abs int floor ceil sgn sinh cosh tanh`, `pi`.

Not as in gnuplot:

- All numbers have a point: `1/2` is 0.5, not 0. Seven digits.
- `? :`, texts as values, `fit`, polar and parametric plots, logarithmic scales, times, colours, histograms, contour lines: not there.
- A surface always hides what is behind it, and the ground is at its lowest point.
- `pause` waits for a key, whatever follows it. gnuplot wants a number there: `pause -1` is right in both, and HILLS.PLT runs in gnuplot too.

**How it works**: expressions become a short code (operands first), done for each point. A curve is cut off at the frame's edge. For surfaces two marks for each
of 512 columns say what is covered so far; lines are drawn from the nearest to the farthest, and only what is above or below the marks is seen.
At real speed (VICE) `splot x*x-y*y` with 20 x 20 lines takes about 25 seconds, with `exp` or `sin` more; dots show how far it is.
What it draws on, `TERM TEK`, was checked with the real gnuplot's output: CONSOLE.md "Tektronix".
Tests: tests/test_gplot.py (50 expressions against Python's answers; a plotted sine compared with where it should be), tests/test_float.py.
