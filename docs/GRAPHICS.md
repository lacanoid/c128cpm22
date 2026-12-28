# Hi-res graphics: useful modes, and GSX

The user, 2026-12-28: a GSX driver for our system, with better graphics than
low-res, and first a list of useful modes. Every mode of ours has to work in VICE.
**CKHIRES.COM** (the test disk; `src/test/cpm/ckhires.hz`) shows them all; the
driver is not built.

## What VICE 3.10 shows (2026-12-28)

| Mode | In VICE |
| --- | --- |
| 640 x 200: two colours; colours by cells 8, 4 and 2 lines high | **exact** |
| 320 x 200: two colours; colours by cells 8 and 2 lines high | **exact** |
| 640 x 400 and 320 x 400 interlaced | **not right** |

"Exact": each point of the test picture was compared with a screenshot. Going into a mode and
back to the text works on CP/M 2.2 and CP/M 3, and the text comes back as it was.

**Interlaced**: the bitmap is not read line by line but as two halves, first the lines 0, 2,
4 ..., then 1, 3, 5 ... Stored so, both fields appear, but VICE begins them some lines too late: the
first at line 6, the second at 15. With cells 4 lines high it goes wrong altogether. Whether a real
VDC does the same is not known, so nothing was shifted to suit VICE. For later; a try on a real C128
(CKHIRES, modes 8-11) would tell.

CKHIRES has three pictures, chosen with 1, 2 and 3: points and lines, and two test cards like
television's (the user's idea), which show if circles are round. The round card took between 8 and
16 seconds at real speed: circles and patterns are drawn point by point. A driver needs faster lines and fills.

## The VDC's modes

Memory: a picture takes width / 8 x height bytes. Attributes (a foreground and a
background colour for each cell) take one byte a cell. Without them there are two
colours for the whole screen.

| Mode | Picture | Attributes, by cell height | 16K VDC | 64K VDC | Good for |
| --- | --- | --- | --- | --- | --- |
| 320 x 200, two colours | 8000 | - | yes | yes | charts, games; square pixels, nearly |
| 320 x 200, colour | 8000 | 8: 1000, 2: 4000 | yes, both | yes | pictures, games |
| 640 x 200, two colours | 16000 | - | yes, 384 bytes left | yes | line graphics, text in it |
| 640 x 176, colour | 14080 | 8: 1760 | yes, 544 bytes left | yes | as above with colours |
| 640 x 200, colour | 16000 | 8: 2000, 2: 8000 | **no**: 18000 | yes | the everyday mode of a 64K VDC |
| 640 x 400 interlaced, two colours | 32000 | - | no | yes | drawings, printing previews |
| 640 x 400 interlaced, colour | 32000 | 8: 4000, 2: 16000 | no | yes | pictures |
| 160 x 100, 16 colours (we have it) | - | 2: 16000 with its characters | no | yes | low-res, ESC V |

- On a 16K VDC a picture of 640 x 200 or 640 x 176 also leaves no place for the text
  screen and the fonts: they must be made again afterwards. On 64K all stay.
- Interlaced pictures flicker on most monitors, single lines most of all.
- More than 80 cells across works on many monitors, but VICE does not draw it
  right, so no.
- VDC Mode Mania (the user's hint) shows many more, such as changes of colour within
  the picture by timing. Those need the processor all the time: for demos.

For a start: 640 x 200 and 320 x 200, in colour on a 64K VDC. A 16K VDC (two colours, or 640 x
176) was not tried: CKHIRES switches low-res on first, which needs 64K.

## GSX

Digital Research's Graphics System eXtension, about 1982: programs draw through BDOS
function 115 with coordinates from 0 to 32767, and a driver, loaded from the disk, does
it for one screen, printer or plotter. DR Graph and DR Draw use it; GEM's VDI
came out of it. (From memory: DRI's manuals come first, and what is free to use.)

- Ours: the driver for the screen, in the modes above. DRI's own GSX.SYS or a small
  one of ours in its place: to decide after reading.
- It can be written in HZ/M (docs/LANGUAGE.md), its line and fill loops in assembler.
- CKHIRES has a pen (`move_to`, `line_to`), circles, patterned fills and clipped bands in
  HZ/M: a first draft of the driver's drawing.
- Next: DRI's GSX manuals (what a driver must do), then what of GSX may be passed on.
