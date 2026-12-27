CP/M for the Commodore 128, fifth release: 1581 disks read about a third faster, drive lights on the screen, smooth scrolling, a more capable desktop, and BBC BASIC.

**Disk images** (1581, .d81; boot them in a C128 with a 1581 as drive 8, or in VICE's x128; 80-column screen)

| File | What it is |
| --- | --- |
| `cpm22.d81` | CP/M 2.2, the main system disk |
| `zsdos.d81` | the same with ZSDOS 1.1 and ZCPR 1.0 |
| `cpm3.d81` | CP/M 3 with our own BIOS |

`readme.txt` and `readme-cpm3.txt` say what is on them. `free-src.zip`, `fonts-src.zip` and `samarux-3.01.zip` are the sources of the free programs and fonts on the disks.

### Faster 1581 reads
- A 200K file reads in 29 s on CP/M 2.2 (was 42) and in 32 s on CP/M 3 (was 45), measured in VICE. Our own code in the drive does it; it works with JiffyDOS too.
- If a sector arrives damaged, the drive's own routine reads it again.

### Screen
- **Drive lights:** while a drive works, its name shows on a row below the screen, green for reading and red for writing. In monochrome it says Read or Write. The RAM disk M: has one too. `MODE LIGHTS OFF` turns them off.
- **Smooth scrolling**, like a VT220's: `MODE SMOOTH ON`, or 1, 2 or 4 pixel rows a frame. It is off by default, because it slows down long listings.
- Both can also be set in CONFIG.INI or with SETUP. `CKTERM` shows smooth scrolling at each speed.
- The sign-on ends with a build number, so you can tell which version a disk has. These are build 69.

### RAM disk M:
- `REU SIZE n` makes M: larger or smaller and keeps its files when that is possible. If it isn't, it says why and asks before erasing.

### TWDESK 0.2 (still a prototype)
- Select several files at once, then copy or delete them together.
- Rename files and change their read-only and system attributes, in Info.
- Put up to 8 files and programs on the desktop.
- Drop a file on a program to open it with that program.
- Give user areas names, shown on their folders.

### New programs
- **REBOOT** restarts the C128, like its reset button, and boots the disk in drive 8. `REU SIZE` offers to do it for you.
- **BBC BASIC** (Z80) 5.00 by R. T. Russell: type `BASIC`, in user area 1 on CP/M 2.2 and ZSDOS, user area 0 on CP/M 3.
- **CPMTRIS** by Russell Marks, falling blocks: user area 3, CP/M 2.2 and ZSDOS only.

### If you come from v0.4
- **Settings moved:** CONFIG.INI and DESKTOP.INI are in user area 14 now. If you copy your own over, put them there: the ones already on the new disk are used first.
- **The trash moved** from user area 15 to 13. Files you deleted with v0.4's TWDESK are still in 15.
- **Fonts and sounds** are in user area 4. FONT, SOUND and SETUP find them from any user area.
- **System files:** a disk needs the file `BIOS8502` to start CP/M now, besides `CPM22.SYS` (`CPM3.SYS` on CP/M 3) and, for `RUN"CPM"`, `CPM`.

### Building it yourself
- `make config` is a menu of the build's options (screen, RAM disk size, how a 1581 is read), and `make` alone lists what can be made.

### Known gaps
- Smooth scrolling, the drive lights and CP/M 3 have only been tried in VICE, not on a real C128. If the lights upset your monitor, use `MODE LIGHTS OFF`. Keep copies of your files.
- With smooth scrolling on, the drive lights only flash while text scrolls.
- BBC BASIC: text pasted with the mouse loses characters, and one of its own file tests fails, in the original program too (`EOF#` while writing backwards).
- CP/M 3: no printer or AUX devices.
- ZSDOS: PIP can't copy a file onto itself (`PIP X=X[G1]`).
- Over 512K, M: has our own format, which Commodore's CP/M 3 can't read.

The full list of changes is in CHANGELOG.md.
