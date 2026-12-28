# Hi-res graphics: useful modes, and GSX (an idea)

The user, 2026-12-28: a GSX driver for our system, with better graphics than
low-res, and first a list of useful modes. Nothing is built. The sizes are worked
out; "VICE" is what must be found out first, as every mode of ours has to work there.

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

To find out in VICE, with a small test program: each bitmap mode with and without
attributes, cells 2 lines high, interlace, and going back to text without a flash.

My proposal for a start: 640 x 200 (in colour on 64K) and 320 x 200 in colour, then
640 x 400.

## GSX

Digital Research's Graphics System eXtension, about 1982: programs draw through BDOS
function 115 with coordinates from 0 to 32767, and a driver, loaded from the disk, does
it for one screen, printer or plotter. DR Graph and DR Draw use it; GEM's VDI
came out of it. (From memory: DRI's manuals come first, and what is free to use.)

- Ours: the driver for the screen, in the modes above. DRI's own GSX.SYS or a small
  one of ours in its place: to decide after reading.
- It can be written in HZ/M (docs/LANGUAGE.md), its line and fill loops in assembler.
- After HZ/M and TWWW.
