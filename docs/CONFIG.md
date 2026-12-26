# CONFIG.SYS

`CONFIG.SYS` is a text file on A:, user 0, with settings for each cold
boot. `SETUP.COM` edits it with windows and the mouse; any editor will
do too (`VI CONFIG.SYS`).

## The file

One setting a line, in MODE's words; `;` starts a comment. Spaces,
commas and `=` all separate words, so `SCREEN=CO80` and `SCREEN CO80`
are the same. CONFIG and SETUP take at most 4K.

| Line | What |
|---|---|
| `SCREEN CO80` | `MONO`, `CO80`, `BW40` or `CO40` |
| `COLOR WHITE,DBLUE` | text and background |
| `CURSOR LINE BLINK` | `BLOCK` `LINE`; `BLINK` `FAST` `NOBLINK` `OFF` |
| `KBD DELAY=20 RATE=20` | repeat after 20/60 s, 20 a second |
| `SOUND VOL=8`, `BELL 0`, `CLICK OFF` | as MODE's |
| `MOUSE ON SHAPE=ARROW COLOR=RED` | the pointer appears when it first moves; `COPY=OFF` leaves out copy and paste |
| `DRIVE A=8 B=10` | the devices of A: and B: |
| `FONT LATIN1` | a `.FNT` or `.FN1` file on A:, user 0; `.FN1` needs colour mode |
| `START M:` | the first drive; without it, as `REU BOOT` says |
| `OPEN TXT=VI` | TWFILES opens `.TXT` files with VI |

All of MODE's other words work too (`HELP MODE`).

A line with an error is reported with its number, and the others are
used. A program in an `OPEN` line is taken from A: (or the drive it
names, `M:VI`), from the file's user area or user 0. In TWFILES, V
still views a file with the built-in viewer.

## How it works

- The BIOS has no part in it but one line: cold boot (COLD in
  bios.z80) puts `A:CONFIG BOOT` into the CCP's command buffer (CCP+7:
  length, text, 0; the same place in DRI's CCP and ZCPR 1.0) and enters
  the CCP at CCP+0. A `$$$.SUB` runs after it. The copy of the CCP that
  a warm boot reloads is made before, so this happens once.
- CP/M 3: the BIOS loads CONFIG.COM with the tail BOOT before the CCP
  first starts (BOOT in bios3.z80); START goes to the SCB; SETUP's "Use"
  and TWFILES start programs with BDOS 47.
- CONFIG BOOT (CONFIG.COM: config.z80, MODE's source without its help
  and display) reads the file twice: the first pass is quiet and
  collects the settings, which are applied together; the second one
  prints the errors, after a new screen mode has cleared the screen.
  Then the font and START. `CONFIG` does the same by hand, without
  START. No file: CONFIG BOOT says nothing.
- It adds about 2.5 s to a cold boot from a 1581 (measured in VICE; 5 s
  when MODE.COM did it and ended with a warm boot). CONFIG goes back to
  the CCP with a RET; only START ends with a warm boot.
- TWFILES reads the `OPEN` lines when a file is opened.
- SETUP writes only what was changed. Comments and lines it does not
  know stay; a line with words it does not know (`BELL 0 PITCH=500`) is
  kept and the new setting follows it. It writes `CONFIG.$$$` first, then
  renames it. "Use" starts `CONFIG` through the CCP's buffer.

Not here: the size of the REU disk (M: is made before a file can be
read: `REU SIZE`), and the number of disk buffers (fixed).
