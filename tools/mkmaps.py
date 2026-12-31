#!/usr/bin/env python3
"""Draws the memory maps in docs/pictures (map-*.svg). Change the lists below when the memory changes, then run

  python3 tools/mkmaps.py

A map is some columns side by side, each a list of (first address, last, kind, text, small text), from the top. Heights are not
to scale: small pieces must stay readable. A piece whose text begins with * goes across all columns."""
import os
from html import escape

KINDS = {                       # fill, text
    "prog": ("#cfe8ff", "#10314f"),     # programs'
    "sys": ("#ffd9a8", "#4f2f08"),      # CP/M's: Z80 code
    "8502": ("#e6ccff", "#3a1259"),     # code for the 8502
    "disk": ("#c9efd0", "#0f3d1b"),     # the disk cache
    "data": ("#fff2b3", "#4a3d00"),     # the system's data
    "both": ("#ffc7c7", "#5a1010"),     # seen in both banks
    "none": ("#e4e4e4", "#555555"),     # ROM, the KERNAL's, free
}
NAMES = {"prog": "programs", "sys": "CP/M, Z80 code", "8502": "8502 code", "disk": "disk cache", "data": "data", "both": "in both banks",
         "none": "KERNAL's, or free"}

COMMON = (0xFC00, 0xFFFF, "both", "*Common memory", "the interrupts' table, the 8502's mailbox, a disk buffer, bank switching")
MAPS = {
    "cpm22": ("CP/M 2.2", [("Bank 0", [
        COMMON,
        (0xF600, 0xFBFF, "sys", "Low-res graphics", "and a stack"),
        (0xE000, 0xF5FF, "data", "Copy of CCP and BDOS", "for warm boots"),
        (0xDC00, 0xDFFF, "data", "Sounds", ""),
        (0xD500, 0xDBFF, "data", "Clipboard", ""),
        (0xD000, 0xD4FF, "data", "Copy of the font", ""),
        (0xCF00, 0xCFFF, "data", "Function keys", ""),
        (0xA800, 0xCEFF, "disk", "Disk cache, last 10K", "lent to the GSX driver while it draws"),
        (0x3000, 0xA7FF, "disk", "Disk cache", "159 sectors of 256 bytes in all"),
        (0x2600, 0x2FFF, "8502", "BIOS8502", "disks, and what the Z80 cannot do"),
        (0x2200, 0x25FF, "8502", "Drive lights, 1581 code", "and a write buffer"),
        (0x1F20, 0x21FF, "disk", "The cache's tables", "and BIOS8502's variables"),
        (0x1C00, 0x1F1F, "sys", "Copy and paste", ""),
        (0x1300, 0x1BFF, "sys", "The BIOS's bank 0 part", "keyboard, mouse, fonts, smooth scrolling"),
        (0x1000, 0x12FF, "none", "The KERNAL's", ""),
        (0x0800, 0x0FFF, "8502", "GSX driver's 8502 part", "three pieces; else free (RS-232: 0C00)"),
        (0x0400, 0x07FF, "8502", "BIOS8502, low part", "CBM files, printer, RS-232"),
        (0x0000, 0x03FF, "none", "The KERNAL's", "the Z80 sees its ROM in 0000-0FFF"),
    ]), ("Bank 1", [
        COMMON,
        (0xE800, 0xFBFF, "sys", "BIOS", "5K"),
        (0xDA00, 0xE7FF, "sys", "BDOS", "3.5K"),
        (0xD200, 0xD9FF, "sys", "CCP", "2K"),
        (0x0100, 0xD1FF, "prog", "Programs (TPA)", "52.25K"),
        (0x0000, 0x00FF, "data", "Page zero", "JP WBOOT, JP BDOS, FCB, the command line"),
    ])]),
    "cpm3": ("CP/M 3 and ZPM3", [("Bank 0", [
        COMMON,
        (0xF700, 0xFBFF, "both", "*Resident BIOS", "and GENCPM's data buffer"),
        (0xF100, 0xF6FF, "both", "*Resident BDOS and SCB", ""),
        (0xE000, 0xF0FF, "both", "(bank 1's)", "E000 up is common"),
        (0x8800, 0xDFFF, "sys", "Banked BDOS and BIOS", "22K"),
        (0x8700, 0x87FF, "data", "Function keys", ""),
        (0x6000, 0x86FF, "disk", "Disk cache, last 10K", "lent to the GSX driver while it draws"),
        (0x3800, 0x5FFF, "disk", "Disk cache", "79 sectors of 256 bytes in all"),
        (0x3000, 0x37FF, "data", "Copy of the font; sounds", ""),
        (0x2600, 0x2FFF, "8502", "BIOS8502", ""),
        (0x2200, 0x25FF, "8502", "Drive lights, 1581 code", "and a write buffer"),
        (0x1F20, 0x21FF, "disk", "The cache's tables", "and BIOS8502's variables"),
        (0x1C00, 0x1F1F, "sys", "Copy and paste", ""),
        (0x1300, 0x1BFF, "data", "The BDOS's directory buffers", ""),
        (0x1000, 0x12FF, "data", "MouseText; clipboard", ""),
        (0x0800, 0x0FFF, "8502", "GSX driver's 8502 part", "three pieces; else free (RS-232: 0C00)"),
        (0x0400, 0x07FF, "8502", "BIOS8502, low part", ""),
        (0x0000, 0x03FF, "none", "The KERNAL's", "the Z80 sees its ROM in 0000-0FFF"),
    ]), ("Bank 1", [
        COMMON,
        (0xF700, 0xFBFF, "both", "*Resident BIOS", ""),
        (0xF100, 0xF6FF, "both", "*Resident BDOS and SCB", ""),
        (0x0100, 0xF0FF, "prog", "Programs (TPA)", "60K. Behind E000-EFFF: a copy of the CCP"),
        (0x0000, 0x00FF, "data", "Page zero", "JP WBOOT, JP BDOS, FCB, the command line"),
    ])]),
    "common": ("Common memory, FC00-FFFF", [("Both processors, both banks", [
        (0xFFD0, 0xFFFF, "both", "The switch between the processors", "enable_z80, return_z80, enable_6502, return_6502"),
        (0xFFA0, 0xFFCF, "none", "", ""),
        (0xFF9F, 0xFF9F, "data", "C= P and the clipboard's keys", "a request, done by the next CONST"),
        (0xFF90, 0xFF9E, "data", "A sound's row", ""),
        (0xFF10, 0xFF8F, "data", "Transfer buffer, 128 bytes", "REU, bank to bank; the GSX driver's bank switch"),
        (0xFF05, 0xFF0F, "none", "", ""),
        (0xFF00, 0xFF04, "none", "The MMU's registers", "always there"),
        (0xFE00, 0xFEFF, "disk", "Disk buffer, 256 bytes", ""),
        (0xFDFD, 0xFDFF, "sys", "JP KINT", "the timer's interrupt: keys, cursor, mouse, sound"),
        (0xFD20, 0xFDFC, "sys", "B85CALL, B0CALL", "calls to the 8502 and to bank 0; their stack"),
        (0xFD08, 0xFD1F, "8502", "Mailbox", "the command and 15 bytes; stack pointer, flags"),
        (0xFD01, 0xFD07, "data", "Mouse, cursor, key light", ""),
        (0xFC00, 0xFD00, "sys", "Interrupt table (IM 2)", "257 times FDh"),
    ])]),
    "vdc": ("The video chip's own memory (64K)", [("Text", [
        (0xC000, 0xFFFF, "data", "Picture of the screen", "C= P, until SCREEN SAVE"),
        (0xA000, 0xBFFF, "data", "TWDESK's desktop", "while a program runs"),
        (0x4000, 0x9FFF, "none", "", ""),
        (0x3000, 0x3FFF, "sys", "Second font", "MouseText, frames, icons"),
        (0x2000, 0x2FFF, "sys", "First font", "ASCII; 80-FF for 8-bit sets"),
        (0x1000, 0x1FFF, "none", "Spare", "TWIN draws here before it shows"),
        (0x0800, 0x0FFF, "prog", "Attributes", "colour, blink, underline, which font"),
        (0x0000, 0x07FF, "prog", "Characters", "80 x 25, and a row of drive lights"),
    ]), ("GSX: 640 x 200", [
        (0xC000, 0xFFFF, "data", "Spare", "what dialogs cover; block copies"),
        (0xA000, 0xBFFF, "data", "TWDESK's desktop", "while a program runs"),
        (0x9F40, 0x9FFF, "none", "", ""),
        (0x8000, 0x9F3F, "prog", "Colours, 8000 bytes", "two for each 8 x 2 points"),
        (0x7E80, 0x7FFF, "none", "", ""),
        (0x4000, 0x7E7F, "prog", "Points, 16000 bytes", "80 a row"),
        (0x0000, 0x3FFF, "none", "The text, kept", "back when the program ends"),
    ]), ("Low-res: 160 x 100", [
        (0xC000, 0xFFFF, "data", "Picture of the screen", ""),
        (0xA000, 0xBFFF, "data", "TWDESK's desktop", "while a program runs"),
        (0x9F40, 0x9FFF, "none", "", ""),
        (0x8000, 0x9F3F, "prog", "Colours, 8000 bytes", "two points of any colour each"),
        (0x7E80, 0x7FFF, "none", "", ""),
        (0x4000, 0x7E7F, "sys", "F0h all over", "left half, right half"),
        (0x0000, 0x3FFF, "none", "The text, kept", ""),
    ])]),
}
W, GAP, LEFT = 330, 74, 60
FONT = "font-family='Helvetica,Arial,sans-serif'"


def text(x, y, s, size=13, fill="#222", more=""):
    return "<text x='%d' y='%d' font-size='%d' fill='%s' %s>%s</text>" % (x, y, size, fill, more, escape(s))


def height(piece, columns):
    if columns == 1:
        return 40 if piece[3] else 18
    n = piece[1] - piece[0] + 1
    if piece[3].startswith("*"):
        return 38                       # the same in every column
    return max(18 if not piece[3] else 38 if piece[4] else 24, min(150, n // 260))


def draw(title, columns):
    n = len(columns)
    # all columns: the same total; what goes across is at the same place in each
    lists = [[(p, height(p, n)) for p in c[1]] for c in columns]
    total = max(sum(h for _, h in l) for l in lists)
    out, kinds = [], []
    for k, l in enumerate(lists):
        spare = total - sum(h for _, h in l)
        big = max(range(len(l)), key=lambda i: l[i][0][1] - l[i][0][0])         # the largest piece takes what is left
        x, y = LEFT + k * (W + GAP), 70
        out.append(text(x + W // 2, 58, columns[k][0], 15, "#111", "text-anchor='middle' font-weight='bold'"))
        for i, (p, h) in enumerate(l):
            h += spare * (i == big)
            across = p[3].startswith("*")
            fill, ink = KINDS[p[2]]
            if p[2] not in kinds:
                kinds.append(p[2])
            if across and k:
                y += h
                continue
            out.append(text(x - 6, y + 12, "%04X" % p[1] if h >= 30 else "", 11, "#666", "text-anchor='end' font-family='Menlo,Consolas,monospace'"))
            out.append(text(x - 6, y + h - 4, "%04X" % p[0], 11, "#666", "text-anchor='end' font-family='Menlo,Consolas,monospace'"))
            w = W if not across else n * W + (n - 1) * GAP
            out.append("<rect x='%d' y='%d' width='%d' height='%d' fill='%s' stroke='#888'/>" % (x, y, w, h, fill))
            if p[3]:
                mid = y + h // 2 + (5 if not p[4] else -2)
                out.append(text(x + w // 2, mid, p[3].lstrip("*"), 14, ink, "text-anchor='middle'"))
                if p[4]:
                    out.append(text(x + w // 2, mid + 15, p[4], 11, ink, "text-anchor='middle'"))
            y += h
    wide, high = LEFT + n * W + (n - 1) * GAP + 24, 70 + total + 44
    x = LEFT
    if n == 2:
        for q in kinds:
            out.append("<rect x='%d' y='%d' width='13' height='13' fill='%s' stroke='#888'/>" % (x, high - 29, KINDS[q][0]))
            out.append(text(x + 18, high - 18, NAMES[q], 12))
            x += 34 + 7 * len(NAMES[q])
    head = ["<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 %d %d' width='%d' height='%d' %s>" % (wide, high, wide, high, FONT),
            "<rect width='100%' height='100%' fill='#ffffff'/>", text(LEFT, 28, title, 19, "#111", "font-weight='bold'")]
    return "\n".join(head + out + ["</svg>"]) + "\n"


# How a GSX call gets on the screen: boxes from the top, arrows between them
STEPS = [("prog", "A GSX program", "bank 1: DR Graph, GSXDRAW", "CALL 5, C = 115"),
         ("sys", "GSX.SYS, 1.2K", "bank 1: turns 0-32767 into points", "CALL"),
         ("sys", "DDC128.PRL, 3K", "bank 1: keys, mouse, escapes", "switch at FF10"),
         ("disk", "ddcdraw.hz, 9.7K", "bank 0, in the disk cache's last 10K: Z80 code", "mailbox, command 13"),
         ("8502", "ddcfast.s, and ddcdraw.hz's own 6502 code", "bank 0: lines, areas, boxes, text, copies", "D600, D601"),
         ("data", "The video chip's memory", "64K: points, colours", "")]


def flow():
    out, y = [], 60
    for kind, a, b, arrow in STEPS:
        fill, ink = KINDS[kind]
        out += ["<rect x='30' y='%d' width='400' height='50' rx='6' fill='%s' stroke='#888'/>" % (y, fill),
                text(230, y + 21, a, 15, ink, "text-anchor='middle'"), text(230, y + 39, b, 12, ink, "text-anchor='middle'")]
        y += 50
        if arrow:
            out += ["<path d='M230 %d V%d' stroke='#444' stroke-width='2'/><path d='M224 %d L230 %d L236 %d Z' fill='#444'/>" % (y, y + 22, y + 20, y + 30, y + 20),
                    text(248, y + 20, arrow, 12, "#444")]
            y += 32
    return "\n".join(["<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 460 %d' width='460' height='%d' %s>" % (y + 20, y + 20, FONT),
                      "<rect width='100%' height='100%' fill='#ffffff'/>", text(30, 34, "A GSX call's way to the screen", 18, "#111", "font-weight='bold'")]
                     + out + ["</svg>"]) + "\n"


def check():
    """each column without holes or overlaps"""
    for name, (_, columns) in MAPS.items():
        for c, l in columns:
            for a, b in zip(l, l[1:]):
                assert b[1] + 1 == a[0], (name, c, "%04X" % b[1], "%04X" % a[0])


if __name__ == "__main__":
    check()
    to = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "docs", "pictures", "")
    for name, m in MAPS.items():
        with open(to + "map-%s.svg" % name, "w") as f:
            f.write(draw(*m))
    with open(to + "map-gsx.svg", "w") as f:
        f.write(flow())
