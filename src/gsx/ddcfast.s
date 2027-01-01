; ddcfast.s - the GSX driver's 8502 part: slanted lines, filled boxes and letters at 2 MHz, straight into the VDC (docs/GRAPHICS.md).
; It lives at 0800-09FF, 0B00-0BFF and 0D00-0FFF in bank 0 (ddcfast.cfg), which BASIC and the KERNAL would use, and which the Z80
; can neither write nor read (its ROM is there). ddc128.hz loads it higher up, where COPYIN, started by BIOS8502's
; command 14, brings it here; ddcdraw.hz calls it by command 13.
;
; The mailbox: 0 what: 0 are you there? (A5h comes back), 1 a line (+ 16 times the writing mode), 2 a box, 4 one with a pattern
;              1 cell across  2 row   11 colours: paper high, ink low
;   line       3 x, its low bits  4 5 points of this cell that wait: for the ink, for the paper
;              6 7 steps the long way  8 9 the other way  10 1 to the right, 2 down, 4 more across than down
;              12 13 the style, bit 15 the next point. All of it comes back as it is at the line's end
;   box        3 rows  4 points of the cell to the left of it, 5 to the right  6 whole cells
;              7-10 the pattern: rows 0-3 of each 4, 1 the ink, 0 the paper
;   80h        8 9 the routine that does it, in bank 0: ddcdraw.hz SPANS, which uses `flush`, `many` and so on of here
;   letters    (TEXTS calls it)  6 how many (31 at most)  8 9 where they are, in bank 0
;
; Assembled twice: with MONO = 1 for two colours (the VDC's own, no colours for cells): the points of colour 0 are off, all others
; on. That one's bytes, where they differ, are patches in the driver's file (tools/mkprl.py); ddc128.hz puts them in for workstation 2.
; So what ddcdraw.hz calls must be at the same places in both.
; With TALL = 1 too it is DDC400's, 640 x 400 points, interlaced: `row` has 9 bits, the ninth is bit 7 of `col`; the bitmap is two halves
; of 16000 bytes, the rows 0, 2, 4 ... and 1, 3, 5 ..., HALF from one to the other: the VDC goes on with the second field one row of
; cells later than the first one ends (docs/VDCMODES.md "Interlaced")
HALF    = (50+1)*4*80
FIRST   = $4000-3*80            ; ... and shows a field from its fourth line on
        .setcpu "6502"
P       = $FD09
VR      = $D600
VD      = $D601
z       = $50                   ; BASIC's zero page: BASIC is not running
what    = z
col     = z+1
row     = z+2
cur     = z+3
n       = cur                   ; a box's rows
on      = z+4
off     = z+5
maj     = z+6
min     = z+8
dir     = z+10
ink     = z+11
dash    = z+12
N       = 14
err     = z+14
cnt     = z+16
at      = z+18                  ; where in the bitmap (4000h, 80 bytes a row)
ca      = z+20                  ; in the colours (8000h, 80 bytes for two rows)
old     = z+22
paper   = z+23
inkhi   = z+24
paphi   = z+25
bb      = z+26
fg      = z+27
flag    = z+28

        .segment "CODE"          ; 0D00
        ldx     #N-1
cpin:   lda     P,x
        sta     z,x
        dex
        bpl     cpin
        lda     what
        bne     work
        .if MONO
        jmp     two
        .res    3, $EA
        .else
        lda     #$A5
        sta     P
        rts
        .endif
        .if MONO
work:   lda     ink             ; FFh, or 0 for the background's
        and     #$0F
        beq     w1
        lda     #$FF
w1:     sta     ink
        sta     inkhi
        lda     #0
        sta     paper
        sta     paphi
        .res    6, $EA
        .else
work:   lda     ink             ; both colours, both ways
        and     #$F0
        sta     paphi
        lsr
        lsr
        lsr
        lsr
        sta     paper
        lda     ink
        and     #$0F
        sta     ink
        asl
        asl
        asl
        asl
        sta     inkhi
        .endif
        jsr     addr
        lda     what
        bmi     ext
        lsr
        bcs     line
        jmp     box
ext:    jmp     (min)

; ------------------------------------------------------------- a line
line:   lda     cur             ; the point in its cell
        and     #7
        tax
        lda     #$80
m1:     dex
        bmi     m2
        lsr
        bne     m1
m2:     sta     cur
        lda     dir             ; the two steps: all four begin in one page
        ldx     #<left
        lsr
        bcc     d1
        ldx     #<right
d1:     stx     s1+1
        ldx     #<up
        lsr
        bcc     d2
        ldx     #<down
d2:     stx     s2+1
        lsr
        bcs     d3              ; mostly across: s1 is the long way
        .if !TALL
        lda     min
        ora     min+1
        bne     d4
        lda     what
        cmp     #$30
        bcs     d4
        lda     dash
        and     dash+1
        cmp     #$FF
        bne     d4
        jsr     flush           ; upright and solid: as a box's edge, which looks at a cell's colours once for two rows
        lda     cur
        sta     on
        lda     row             ; where it ends: the next line begins there
        clc
        adc     maj
        pha
        lda     dir
        and     #2
        bne     d5
        pla
        lda     row
        sec
        sbc     maj
        sta     row
        pha
d5:     ldx     maj
        inx
        stx     n
        jsr     edge
        pla
        sta     row
        jsr     f0
        beq     cpout
        .endif
d4:     lda     s1+1
        stx     s1+1
        sta     s2+1
d3:     lda     maj+1           ; err = maj / 2 - maj, cnt = -maj
        lsr
        sta     err+1
        lda     maj
        ror
        sec
        sbc     maj
        sta     err
        lda     err+1
        sbc     maj+1
        sta     err+1
        sec
        lda     #0
        sbc     maj
        sta     cnt
        lda     #0
        sbc     maj+1
        sta     cnt+1
loop:   clc
        lda     err
        adc     min
        sta     err
        lda     err+1
        adc     min+1
        sta     err+1
        bcc     s1
s2:     jsr     right           ; (or another)
        sec
        lda     err
        sbc     maj
        sta     err
        lda     err+1
        sbc     maj+1
        sta     err+1
s1:     jsr     right           ; (or another)
        ldx     #off-on         ; which of the two
        asl     dash
        rol     dash+1
        bcc     pap
        inc     dash
        ldx     #0
pap:    lda     on,x
        ora     cur
        sta     on,x
        inc     cnt
        bne     loop
        inc     cnt+1
        bne     loop
cpout:  ldx     #N-1
cpo1:  lda     z,x
        sta     P,x
        dex
        bpl     cpo1
        rts

        .if TALL
        .res    44              ; (the next page)
        .endif
        .assert >right = >left && >right = >up && >right = >down, error, "the steps are in two pages"
right:  lsr     cur
        bcc     ret
        ror     cur
        jsr     flush
        inc     col
aside:  inc     at              ; the next cell
        bne     r1
        inc     at+1
r1:     inc     ca
        bne     ret
        inc     ca+1
ret:    rts
left:   asl     cur
        bcc     ret
        rol     cur
        jsr     flush
        lda     at
        bne     l1
        dec     at+1
l1:     dec     at
        lda     ca
        bne     l2
        dec     ca+1
l2:     dec     ca
        dec     col
        rts
        .if TALL
up:     jsr     flush
        lda     row
        dec     row
        lsr
        bcs     up1
        tax
        bne     up2
        jsr     ninth           ; (row 256 to 255: X = 0 for row 0 of 256)
up2:    lda     #<(HALF-80)
        ldx     #>(HALF-80)
        bne     step
up1:    lda     #<(-HALF)
        ldx     #>(-HALF)
        bne     step
down:   jsr     flush
next:   lda     row             ; (C = 1 when it comes back: the second of two rows)
        inc     row
        lsr
        bcs     dn1
        lda     #<HALF
        ldx     #>HALF
        jsr     step
        sec
        rts
dn1:    lda     row
        bne     dn2
        jsr     ninth
dn2:    lda     #<(80-HALF)
        ldx     #>(80-HALF)
        jsr     step
        clc
        rts
step:   clc
        adc     at
        sta     at
        txa
        adc     at+1
        sta     at+1
        rts
ninth:  lda     col
        eor     #$80
        sta     col
less80: rts                     ; (not called)
        .else
up:     jsr     flush
        ldx     #at-z
        jsr     less80
        lda     row
        dec     row
        lsr
        bcs     ret             ; from the lower of two to the upper: the same colours
        ldx     #ca-z
less80: sec
        lda     z,x
        sbc     #80
        sta     z,x
        bcs     ret
        dec     z+1,x
        rts
down:   jsr     flush
next:   ldx     #at-z           ; (C = 1 when it comes back: the second of two rows)
        jsr     more80
        inc     row
        lda     row
        lsr
        bcs     ret
        ldx     #ca-z
more80: clc
        lda     z,x
        adc     #80
        sta     z,x
        bcc     ret2
        inc     z+1,x
        clc
ret2:   rts
        .endif

; at, ca from row, col: row / 2 * 80, and twice that
        .if TALL
addr:   lda     col
        asl
        lda     row
        ror
        php                     ; C: an odd row
        sta     ca
        lda     #0
        sta     ca+1
        lda     ca
        asl                     ; * 5 (199 * 5 = 995)
        rol     ca+1
        asl
        rol     ca+1
        adc     ca
        bcc     a1
        inc     ca+1
a1:     ldx     #4              ; * 16
a3:     asl
        rol     ca+1
        dex
        bne     a3
        sta     at
        lda     col
        and     #$7F
        clc
        adc     at
        sta     at
        lda     ca+1
        adc     #$40
        sta     at+1
        plp
        bcc     a2
        lda     #<HALF
        ldx     #>HALF
        jsr     step
a2:     rts
        .else
addr:   lda     #0
        sta     ca+1
        lda     row
        lsr
        sta     ca
        asl                     ; * 5 (99 * 5 = 495)
        asl
        rol     ca+1
        adc     ca
        bcc     a1
        inc     ca+1
a1:     ldx     #4              ; * 16
a3:     asl
        rol     ca+1
        dex
        bne     a3
        sta     ca
        asl
        sta     at
        lda     ca+1
        rol
        sta     at+1
        lda     row
        lsr
        lda     col
        bcc     a2
        adc     #79
a2:     clc
        adc     at
        sta     at
        lda     at+1
        adc     #$40
        sta     at+1
        clc
        lda     ca
        adc     col
        sta     ca
        lda     ca+1
        adc     #$80
        sta     ca+1
        rts

        .endif
tomode: jmp     modes
; the VDC's address = that at z + Y, register 31 chosen. A changed
pnt:    lda     #18
        sta     VR
p1:     bit     VR
        bpl     p1
        lda     z+1,y
        sta     VD
pntl:   lda     #19
        sta     VR
p2:     bit     VR
        bpl     p2
        lda     z,y
        sta     VD
        lda     #31
        sta     VR
p3:     bit     VR
        bpl     p3
pret:   rts

; the points that wait: on in the ink, off in the paper
flush:  lda     on
        ora     off
        beq     pret
        lda     what
        cmp     #$20
        bcs     tomode
        .if MONO
repl:   ldy     #at-z
        jsr     pnt
        lda     on
        ora     off
        eor     #$FF
        beq     f1              ; all of the byte is new
        and     VD
f1:     sta     fg
        lda     on
        and     ink
        ora     fg
        sta     fg
        .else
repl:   ldy     #ca-z
        jsr     pnt
        lda     VD
        sta     old
        and     #$F0
        cmp     inkhi           ; the 0s of the other row are ink: they have to stay it
        beq     f1
        lda     what            ; a line, letters' first row or last (+ 1 ...), a mode that leaves gaps: the other row is not to change
        cmp     #$10
        bne     f1
        lda     off             ; all of the cell's row: its colours are set anew, for the other one too, which is drawn as well
        beq     f1
        cmp     #$FF
        beq     fpap
        ora     on
        cmp     #$FF
        beq     fall
f1:        ldy     #at-z
        jsr     pnt
        lda     VD
        ldx     on
        beq     f2
        sta     fg
        lda     old             ; in a cell all in the ink so far (a box) the paper is the second colour
        and     #$F0
        cmp     inkhi
        beq     f4
f3:     stx     bb
        lda     off             ; those of the paper are the cell's first colour
        eor     #$FF
        and     fg
        sta     fg
        lda     old
        and     #$F0
        cmp     inkhi
        beq     same
        ora     ink
        jmp     other
f2:     sta     fg
        lda     off
        sta     bb
        lda     old
        and     #$F0
        cmp     paphi
        beq     same
        ora     paper
other:  cmp     old             ; they are the cell's second colour from here on
        php
        sta     old
        lda     fg
        ora     bb
        sta     fg
        plp
        bne     put
        beq     putb
same:   lda     bb
        eor     #$FF
        and     fg
        sta     fg
        .endif
putb:   ldy     #at-z
        jsr     pnt
        lda     fg
        sta     VD
f0:     lda     #0
        sta     on
        sta     off
        rts
        .if MONO
; are you there? Yes; and the VDC shows two colours, white on black: its R25 without bit 6, its R26
two:    lda     #25
        sta     VR
t1:     bit     VR
        bpl     t1
        lda     VD
        and     #$BF
        sta     VD
        lda     #26
        sta     VR
t2:     bit     VR
        bpl     t2
        lda     #$F0
        sta     VD
        .if TALL
        lda     #9              ; low-res is on: the screen gets 50 rows of cells of 8 lines, two halves one behind the other
        jsr     vdcr
        and     #31
        cmp     #1
        bne     t3
        lda     #7
        sta     VD
        lda     #6
        jsr     vdcr
        lda     #50
        sta     VD
        lda     #4              ; (it counted cells of 2 lines, 4 for 1 of text; this is 2 for 1)
        jsr     vdcr
        lsr
        sta     VD
        lda     #7
        jsr     vdcr
        lsr
        sta     VD
        lda     #8
        jsr     vdcr
        lda     #3
        sta     VD
        lda     #12
        jsr     vdcr
        lda     #>FIRST
        sta     VD
        lda     #13
        jsr     vdcr
        lda     #<FIRST
        sta     VD
t3:     lda     #$A5
        sta     P
        rts
vdcr:   sta     VR
t4:     bit     VR
        bpl     t4
        lda     VD
        rts
        .else
        lda     #$A5
        sta     P
        rts
        .res    108, $EA
        .endif
        .else
fpap:   lda     old
        and     #$0F
        ora     paphi
        ldx     #0
        beq     fput
fall:   lda     paphi
        ora     ink
        ldx     on
fput:   sta     old
        stx     fg
put:    ldy     #ca-z
        jsr     pnt
        lda     old
        sta     VD
        jmp     putb

f4:     lda     off
        beq     f3
        lda     on
        eor     #$FF
        tax
        and     off             ; (a point in both, where two lines meet: the ink)
        sta     off
        txa
        and     fg
        jmp     f2

        .endif
; ------------------------------------------------------------- a box
; First the points left and right of its whole cells, then these, two rows at a time: no points, and the ink
; as their first colour. It begins with an even row, and ends with an odd one: the Z80 does what is over.
        .segment "BOX"           ; 0B00
wide    = maj
pat     = maj+1
box:    lda     on
        beq     b1
        dec     col
        jsr     edge
        inc     col
b1:     lda     off
        beq     b2
        sta     on
        lda     col
        pha
        clc
        adc     wide
        sta     col
        jsr     edge
        pla
        sta     col
b2:     lda     wide
        beq     bret
        jsr     addr
        lda     what
        and     #4              ; (A = 0: not a pattern)
        beq     b3
        jmp     pbox
        .if MONO
b3:     lda     ink
        ldy     #at-z
        jsr     many
        jsr     next
        lda     ink
        ldy     #at-z
        jsr     many
        .else
b3:     lda     #0
        ldy     #at-z
        jsr     many
        jsr     next
        lda     #0
        ldy     #at-z
        jsr     many
        lda     inkhi
        ora     #15
        ldy     #ca-z
        jsr     many
        .endif
        dec     n
        jsr     next
        dec     n
        bne     b3
bret:   rts

; the same with a pattern: every row's points, the ink as the cells' second colour
        .segment "CODE"
pbox:   jsr     patrow
        .if MONO
        and     ink
        ldy     #at-z
        jsr     many
        jmp     pb4
        .res    9, $EA
        .else
        ldy     #at-z
        jsr     many
        lda     row             ; the colours: once for two rows
        lsr
        bcs     pb4
        lda     paphi
        ora     ink
        ldy     #ca-z
        jsr     many
        .endif
pb4:    jsr     next
        dec     n
        bne     pbox
        rts
; A in all of the box's cells from z + Y on: the VDC repeats a byte itself
many:   pha
        jsr     pnt
        pla
        sta     VD
        ldx     wide
        dex
        beq     mret
        lda     #30
        sta     VR
q1:     bit     VR
        bpl     q1
        stx     VD
mret:   rts

        .segment "BOX"

; the points `on` of cell col, n rows from row on: a cell's colours are looked at once for its two rows. With a pattern
; the points it leaves out get the paper; a box, or an upright line, has none
edge:
        .if TALL
        lda     col             ; (its bit 7)
        pha
        .endif
        lda     row
        pha
        lda     n
        pha
        jsr     addr
        .if MONO
e1:     ldx     #0
        lda     ink
        bne     e4
        dex                     ; the background's: all of them off, whatever the pattern
        lda     #2
        sta     what
        .else
e1:     ldy     #ca-z
        jsr     pnt
        lda     VD
        sta     old
        ldx     #$FF            ; its first colour is the ink: the ink's points become 0s
        and     #$F0
        cmp     inkhi
        beq     e2
        inx
        ora     ink             ; else the ink is the second one
        jmp     e3
e2:     lda     what
        and     #4
        beq     e4
        lda     inkhi
        ora     paper
e3:     cmp     old
        beq     e4
        sta     old
        jsr     pnt
        lda     old
        sta     VD
        .endif
e4:     stx     flag
e5:     lda     what            ; a row's points
        and     #4
        beq     e7
        jsr     patrow
        jmp     e8
e7:     lda     #$FF
e8:     eor     flag
        and     on
        sta     fg
        ldy     #at-z
        jsr     pnt
        lda     on
        eor     #$FF
        and     VD
        ora     fg
        sta     fg
        ldx     at              ; the same address again; its high half too if it went on to the next page
        inx
        beq     e9
        jsr     pntl
        bmi     e10
e9:     jsr     pnt
e10:    lda     fg
        sta     VD
        jsr     next
        dec     n
        beq     e6
        lda     row
        lsr
        bcs     e5
        bcc     e1
e6:     pla
        sta     n
        pla
        sta     row
        .if TALL
        pla
        sta     col
        .endif
        rts
patrow: lda     row             ; the pattern in this row
        and     #3
        tax
        lda     pat,x
        rts

; the other writing modes, A = what: 2x transparent, 3x XOR, 4x erase
modes:  ldx     #0
        cmp     #$30
        bcs     mo1
        stx     off             ; transparent: only the ink
        lda     on
        beq     moret
mo0:    jmp     repl
mo1:    cmp     #$40
        lda     on
        stx     on
        sta     off             ; erase: the ink's points, in the paper
        beq     moret
        bcs     mo0
        jmp     mo2
moret:  rts

; ------------------------------------------------------------- letters
; Upright ones on cells, all their points drawn. First their rows of points out of the VDC's own font (2000h, 16 bytes a
; letter), so that each row can then go out in one piece: ROWS has the first rows of all, 32 bytes further the second ...
; When the first row is an odd one, it and the last share their cells with a row that is not ours: these go cell by cell.
        .segment "TEXT"         ; 0800
; XOR: in the cell's own colours, so that twice changes nothing. A cell that was never drawn in has none (15): the ink
mo2:    ldy     #at-z
        jsr     pnt
        .if MONO
        lda     VD
        jmp     mo4
        .res    68, $EA
        .else
        lda     VD
        bne     mo4
        lda     at              ; the cell's other row
        sta     bb
        lda     at+1
        sta     bb+1
        ldx     #bb-z
        lda     row
        lsr
        bcs     mo3
        jsr     more80
        bcc     mo5
mo3:    jsr     less80
mo5:    ldy     #bb-z
        jsr     pnt
        lda     VD
        bne     mo6
        ldy     #ca-z
        jsr     pnt
        lda     VD
        tax
        and     #15
        eor     #15
        bne     mo6
        txa
        and     #$F0
        ldx     off
        cmp     inkhi           ; all in the ink: they become the paper's
        bne     mo7
        ora     paper
        jmp     fput
mo7:    ora     ink
        jmp     fput
mo6:    lda     #0
        .endif
mo4:    eor     off
        sta     fg
        jmp     putb

ROWS    = $0900
many_l  = maj
from    = min
i       = cnt
fetch:  lda     #0              ; the letters' rows of points to ROWS
        sta     i
tx1:    ldy     i
        lda     (from),y
        pha
        asl
        asl
        asl
        asl
        sta     err
        pla
        lsr
        lsr
        lsr
        lsr
        ora     #$20
        sta     err+1
        ldy     #err-z
        jsr     pnt
        ldy     i
tx2:    bit     VR
        bpl     tx2
        lda     VD
        sta     ROWS,y
        tya
        clc
        adc     #32
        tay
        bcc     tx2
        inc     i
        lda     i
        cmp     many_l
        bne     tx1
        rts
letters:
        lda     row             ; and out with them
        and     #1
        sta     flag
        lda     #0
        sta     i               ; the row, * 32
tx3:    ldx     flag
        beq     tx4
        lda     i
        beq     half
        cmp     #7*32
        beq     half
tx4:    ldy     #at-z
        jsr     pnt
        ldy     i
        ldx     many_l
tx5:    bit     VR
        bpl     tx5
        .if MONO
        lda     ROWS,y
        and     ink
        sta     VD
        iny
        dex
        bne     tx5
        .else
        lda     ROWS,y
        sta     VD
        iny
        dex
        bne     tx5
        lda     row             ; the colours: once for two rows
        lsr
        bcs     tx6
        lda     paphi
        ora     ink
        ldy     #ca-z
        jsr     many
        .endif
tx6:    jsr     next
        clc
        lda     i
        adc     #32
        sta     i
        bne     tx3
        rts
half:   sta     err
        lda     many_l
        sta     err+1
tx7:    ldy     err
        lda     ROWS,y
        sta     on
        eor     #$FF
        sta     off
        jsr     flush
        jsr     aside
        inc     err
        dec     err+1
        bne     tx7
        jsr     addr            ; back to the first cell
        jmp     tx6

        .assert * <= ROWS, error, "the code at 0800 is in the way of ROWS"

; COPYIN - these six pages from page P+2 on to where they belong. It runs up there: no address of its own
        .segment "COPYIN"
        lda     P+2
        sta     z+1
        ldy     #0
        sty     z
        sty     z+2
        lda     #$08
        sta     z+3
        ldx     #6
c1:     lda     (z),y
        sta     (z+2),y
        iny
        bne     c1
        inc     z+1
c2:     inc     z+3
        lda     z+3
        cmp     #$0A            ; not 0A00, the KERNAL's, and 0C00
        beq     c2
        cmp     #$0C
        beq     c2
        dex
        bne     c1
        rts
