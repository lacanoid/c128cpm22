; ddcfast.s - the GSX driver's 8502 part: slanted lines and filled boxes at 2 MHz, straight into the VDC (docs/GRAPHICS.md).
; It lives at 0D00-0FFF and 0B00-0BFF in bank 0 (ddcfast.cfg), which BASIC and the KERNAL would use, and which the Z80
; can neither write nor read (its ROM is there). ddc128.hz loads it higher up, where COPYIN, started by BIOS8502's
; command 14, brings it here; ddcdraw.hz calls it by command 13.
;
; The mailbox: 0 what: 0 are you there? (A5h comes back), 1 a line, 2 a box, 4 one with a pattern
;              1 cell across  2 row   11 colours: paper high, ink low
;   line       3 x, its low bits  4 5 points of this cell that wait: for the ink, for the paper
;              6 7 steps the long way  8 9 the other way  10 1 to the right, 2 down, 4 more across than down
;              12 13 the style, bit 15 the next point. All of it comes back as it is at the line's end
;   box        3 rows  4 points of the cell to the left of it, 5 to the right  6 whole cells
;              7-10 the pattern: rows 0-3 of each 4, 1 the ink, 0 the paper
        .setcpu "6502"
P       = $FD09
VR      = $D600
VD      = $D601
z       = $50                   ; BASIC's zero page: BASIC is not running
what    = z
col     = z+1
row     = z+2
cur     = z+3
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
        lda     #$A5
        sta     P
        rts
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
        jsr     addr
        lda     what
        lsr
        bcs     line
        jmp     box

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
        lda     dir             ; the two steps
        ldx     #<left
        ldy     #>left
        lsr
        bcc     d1
        ldx     #<right
        ldy     #>right
d1:     stx     s1+1
        sty     s1+2
        ldx     #<up
        ldy     #>up
        lsr
        bcc     d2
        ldx     #<down
        ldy     #>down
d2:     stx     s2+1
        sty     s2+2
        lsr
        bcs     d3              ; mostly across: s1 is the long way
        lda     s1+1
        stx     s1+1
        sta     s2+1
        lda     s1+2
        sty     s1+2
        sta     s2+2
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
s2:     jsr     loop
        sec
        lda     err
        sbc     maj
        sta     err
        lda     err+1
        sbc     maj+1
        sta     err+1
s1:     jsr     loop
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
        ldx     #N-1
cpout:  lda     z,x
        sta     P,x
        dex
        bpl     cpout
        rts

right:  lsr     cur
        bcc     ret
        ror     cur
        jsr     flush
        inc     col
        inc     at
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

; at, ca from row, col: row / 2 * 80, and twice that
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

; the VDC's address = that at z + Y, register 31 chosen. A changed
pnt:    lda     #18
        sta     VR
p1:     bit     VR
        bpl     p1
        lda     z+1,y
        sta     VD
        lda     #19
        sta     VR
p2:     bit     VR
        bpl     p2
        lda     z,y
        sta     VD
        lda     #31
        sta     VR
p3:     bit     VR
        bpl     p3
        rts

; the points that wait: on in the ink, off in the paper
flush:  lda     on
        ora     off
        beq     f0
        ldy     #ca-z
        lda     off
        beq     f1
        cmp     #$FF
        beq     fpap
        ora     on
        cmp     #$FF
        beq     fall
f1:     jsr     pnt
        lda     VD
        sta     old
        ldy     #at-z
        jsr     pnt
        lda     VD
        ldx     on
        beq     f2
        stx     bb
        sta     fg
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
putb:   ldy     #at-z
        jsr     pnt
        lda     fg
        sta     VD
f0:     lda     #0
        sta     on
        sta     off
        rts
fpap:   jsr     pnt
        lda     VD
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

; ------------------------------------------------------------- a box
; First the points left and right of its whole cells, then these, two rows at a time: no points, and the ink
; as their first colour. It begins with an even row, and ends with an odd one: the Z80 does what is over.
        .segment "BOX"           ; 0B00
wide    = maj
n       = cur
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
        dec     n
        jsr     next
        dec     n
        bne     b3
bret:   rts

; the same with a pattern: every row's points, the ink as the cells' second colour
        .segment "CODE"
pbox:   lda     row
        and     #3
        tax
        lda     pat,x
        ldy     #at-z
        jsr     many
        lda     row             ; the colours: once for two rows
        lsr
        bcs     pb4
        lda     paphi
        ora     ink
        ldy     #ca-z
        jsr     many
pb4:    jsr     next
        dec     n
        bne     pbox
        rts
; its edges: `flush` puts the points there, as a line's
pedge:  lda     off             ; (the other edge)
        pha
        lda     on
        sta     flag
pe1:    lda     row
        and     #3
        tax
        lda     pat,x
        and     flag
        sta     on
        eor     flag
        sta     off
        jsr     flush
        jsr     next
        dec     n
        bne     pe1
        pla
        sta     off
        jmp     e6
        .segment "BOX"

; A in all of the box's cells from z + Y on: the VDC repeats a byte itself
many:   pha
        jsr     pnt
        pla
        sta     VD
        ldx     wide
        dex
        beq     bret
        lda     #30
        sta     VR
q1:     bit     VR
        bpl     q1
        stx     VD
        rts

; the points `on` of cell col, n rows from row on: a cell's colours are looked at once for its two rows
edge:   lda     row
        pha
        lda     n
        pha
        jsr     addr
        lda     what
        and     #4
        beq     e1
        jmp     pedge
e1:     ldy     #ca-z
        jsr     pnt
        lda     VD
        sta     old
        and     #$F0
        ldx     #$FF            ; its first colour: they become 0s
        cmp     inkhi
        beq     e2
        inx
        ora     ink
        cmp     old
        beq     e2
        sta     old
        jsr     pnt
        lda     old
        sta     VD
e2:     stx     flag
e3:     ldy     #at-z
        jsr     pnt
        lda     VD
        ora     on
        bit     flag
        bpl     e4
        eor     on
e4:     sta     fg
        jsr     pnt
        lda     fg
        sta     VD
        jsr     next
        php
        dec     n
        beq     e5
        plp
        lda     row
        lsr
        bcs     e3
        bcc     e1
e5:     plp
e6:     pla
        sta     n
        pla
        sta     row
        rts

; COPYIN - these four pages from page P+2 on to where they belong. It runs up there: no address of its own
        .segment "COPYIN"
        lda     P+2
        sta     z+1
        ldy     #0
        sty     z
        sty     z+2
        lda     #$0B
        sta     z+3
        ldx     #4
c1:     lda     (z),y
        sta     (z+2),y
        iny
        bne     c1
        inc     z+1
        inc     z+3
        lda     z+3
        cmp     #$0C
        bne     c2
        inc     z+3             ; not 0C00
c2:     dex
        bne     c1
        rts
