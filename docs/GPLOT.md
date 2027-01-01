# GPLOT, a small plotter

There are two: **GPLOT** prints a Tektronix's codes, **GSXPLOT** has menus and colours (below). The user, 2026-12-31: "can we build gnuplot for CP/M?" No: gnuplot is far too large. "write a small version for us." So GPLOT.COM takes the commands of
[gnuplot](http://www.gnuplot.info/) that one uses most, with the same words, but shares no code with it. It is a program of its own and not a version of
gnuplot. `src/test/cpm/gplot.hz`, with `plotter.hz` (all but the drawing, GSXPLOT's too), `expr.hz` and `float.hz`: HZ/M (LANGUAGE.md); CP/M 3 disk, user area 2 (the CP/M 2.2 disk is full; it runs there as well).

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
| `set grid`, `unset key`, `set samples 200`, `set isosamples 30`, `set view 45,120`, `set style data lines`, `set style function boxes` | |
| `replot`, `clear`, `reset`, `load "FILE.PLT"`, `save "FILE.PLT"`, `pause`, `help`, `quit` | |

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

## GSXPLOT, with menus and colours

The user, 2027-01-01: "solitaire and GPLOT as a window program are both in, for v0.11". GSXPLOT.COM draws on the hi-res screen through GSX (GRAPHICS.md), six curves in
six colours; user area 2 of the CP/M 3 and the desktop disk, 36K. On the desktop a `.PLT` file opens with it.

    GSXPLOT                  P asks for a function, S for a surface, D for a file of data
    GSXPLOT HILLS            the example; a key or a click goes on

The desktop disk has eight more in Pictures (user area 7; src/gplot): a double click opens them. `set samples` takes 250 at most.

| Menu | |
| --- | --- |
| File | Open and Save commands (`.PLT`), Save picture (`.GEM`), Open in GSXDRAW, Plot a data file, Quit |
| Plot | Plot (functions), Surface, Command, Settings (titles, ranges, points) |
| Style | lines, points, both, dots, impulses, boxes |
| View | grid, names, monochrome, 640 x 400; the cursor keys turn a surface |

640 x 400 needs the driver DDC400.PRL, which is not on the CP/M 3 disk: copy it there from cpm22.d81, user area 0.

Every menu makes a command as above and runs it, so what is saved is a script for GPLOT, and for gnuplot too. "Command" takes any of them; `print` answers in a box.

**The names offered** (the user, 2027-01-01): Save begins with the plot's own name (the file it was opened from or saved as; PLOT if it has none), a picture with the first
that is not there yet: HILLS.GEM, HILLS2.GEM. Typing another name takes its place at once.

**Save picture** (V) writes the plot as a `.GEM` file, **Open in GSXDRAW** (I) goes on there with it, to add words and arrows (the user, 2027-01-01). GSX
gets another driver meanwhile, META.PRL, which draws into the file (GRAPHICS.md "A picture in a file"); then the screen's again: some ten seconds on a 1581.

The points of a plot, and the places of a surface, stay in memory: saving, Grid, Names, Monochrome and 640 x 400 only draw again (plotter.hz `redraw`). A curve of sines
takes some ten seconds to work out (BEATS has three of 250 points each); a dot is 16 points. Until 2027-01-01 nothing was said meanwhile, and it looked stuck.
CP/M 2.2 has just room for six curves of 100 points: a byte more in the program is one less there (test_styles).

The program is `src/test/cpm/gsxplot.hz` over plotter.hz: what draws gives new_page, move, to, text, pen and a few more. The marks for hidden lines share memory
with the file dialog's list of names, so a surface is never drawn while that is open. tests/test_gsxplot.py looks where a sine lies in the picture, saves and opens
again, tries the styles, 640 x 400, monochrome, data and mistakes.
