; jiffytest.s - a trial of src/boot/jiffy.s in BASIC's memory (docs/SD2IEC.md): RUN"JT" from drive 8, an 80-column screen. It reads
; 20 sectors of track 10 through the KERNAL and through jiffy.s, compares them, writes one sector to track 60 (!) and reads it back.
; `make jiffytest` runs it in VICE. A drive without JiffyDOS: KNOWS=00, and it waits for ever.
        .setcpu "6502"
JZ=$60
JWAIT=6
SETLFS=$FFBA
SETNAM=$FFBD
SETBNK=$FF68
OPEN=$FFC0
CHKIN=$FFC6
CHKOUT=$FFC9
CLRCHN=$FFCC
CHRIN=$FFCF
CHROUT=$FFD2
p=$FB
        .segment "CODE"
        .word @n
        .word 10
        .byte $9E,"7181",0
@n:     .word 0
        jmp main
        .include "jiffy.s"
jabort: jmp     jabort          ; (a drive that does not answer any more)
.macro say s
        .local t,e
        jsr pr
        .byte s,0
.endmacro
pr:     pla
        sta p
        pla
        sta p+1
        ldy #1
@1:     lda (p),y
        beq @2
        jsr CHROUT
        iny
        bne @1
@2:     tya
        clc
        adc p
        tax
        lda p+1
        adc #0
        pha
        txa
        pha
        rts
hex:    pha
        lsr
        lsr
        lsr
        lsr
        jsr @d
        pla
        and #15
@d:     cmp #10
        bcc @e
        adc #6
@e:     adc #48
        jmp CHROUT
main:   lda #0
        sta $D030
        tax
        jsr SETBNK
        lda #15
        ldx #8
        tay
        jsr SETLFS
        lda #0
        jsr SETNAM
        jsr OPEN
        lda #2
        ldx #8
        tay
        jsr SETLFS
        lda #1
        ldx #<hash
        ldy #>hash
        jsr SETNAM
        jsr OPEN
        say "OPEN"
        ; by the KERNAL
        lda #10
        sta trk
        jsr tim0
        lda #0
        sta secn
@k:     jsr kread
        inc secn
        lda secn
        cmp #20
        bne @k
        jsr tim1
        say 13
        say "KERNAL 20 SECTORS, 65536 US: "
        jsr ptim
        ; ours
        lda $D011
        and #$EF
        sta $D011
        ldx #0
@w:     ldy #0
@w1:    dey
        bne @w1
        dex
        bne @w
        sei
        ldx #8
        lda #$6F
        jsr jlisten
        lda jknows
        sta jknowsk
        php
        jsr junlisten
        plp
        lda #0
        adc #0
        pha
        cli
        say 13
        say "JIFFY LISTEN C="
        pla
        jsr hex
        say " KNOWS="
        lda jknowsk
        jsr hex
        sei
        jsr jfirst
        cli
        say 13
        say "STATUS "
        ldx #0
@h:     lda buf2,x
        jsr hex
        inx
        cpx #24
        bne @h
        say " "
        ldx #0
@s:     lda buf2,x
        cmp #13
        beq @s1
        jsr CHROUT
        inx
        cpx #30
        bne @s
@s1:    lda #0
        sta bad
        sta secn
        jsr tim0
        sei
@j:     jsr jread
        inc secn
        lda secn
        cmp #20
        bne @j
        cli
        jsr tim1
        say 13
        say "JIFFY 20 SECTORS: "
        jsr ptim
        lda #0
        sta secn
@c:     jsr kread
        sei
        jsr jread
        cli
        ldy #0
@c1:    lda buf1,y
        cmp buf2,y
        beq @c2
        inc bad
@c2:    iny
        bne @c1
        inc secn
        lda secn
        cmp #20
        bne @c
        say 13
        ldx #0
@h2:    lda buf1,x
        jsr hex
        inx
        cpx #24
        bne @h2
        say 13
        ldx #0
@h3:    lda buf2,x
        jsr hex
        inx
        cpx #24
        bne @h3
        say 13
        say "DIFFERENT: "
        lda bad
        jsr hex
        say " COUNT "
        lda cnt
        jsr hex
        ; writing: a pattern to track 60, sector 5, back by the KERNAL
        lda #60
        sta trk
        lda #5
        sta secn
        ldy #0
@p:     tya
        eor #$5A
        sta buf2,y
        iny
        bne @p
        jsr tim0
        sei
        jsr jwrite
        cli
        jsr tim1
        say 13
        say "WRITE: "
        jsr ptim
        ldx #0
@ss:    lda st,x
        cmp #13
        beq @s2
        jsr CHROUT
        inx
        cpx #30
        bne @ss
@s2:    jsr kread
        ldy #0
        sty bad
@q:     tya
        eor #$5A
        cmp buf1,y
        beq @q1
        inc bad
@q1:    iny
        bne @q
        say 13
        say "DIFFERENT: "
        lda bad
        jsr hex
        say 13
        say "END"
hang:   jmp hang
hash:   .byte "#"
tim0:   lda #$7F
        sta $DD0D
        lda #0
        sta $DD0E
        sta $DD0F
        lda #255
        sta $DD04
        sta $DD05
        sta $DD06
        sta $DD07
        lda #$51
        sta $DD0F
        lda #$11
        sta $DD0E
        rts
tim1:   lda #0
        sta $DD0E
        lda $DD07
        eor #255
        sta tv+1
        lda $DD06
        eor #255
        sta tv
        lda $DD05
        eor #255
        sta tv+2
        rts
ptim:   lda tv+1
        jsr hex
        lda tv
        jsr hex
        lda #'.'
        jsr CHROUT
        lda tv+2
        jmp hex
mkcmd:  sta cmd+1
        lda trk
        ldx #7
        jsr dec2
        lda secn
        ldx #10
dec2:   ldy #$30
@1:     cmp #10
        bcc @2
        sbc #10
        iny
        bne @1
@2:     ora #$30
        sta cmd+1,x
        tya
        sta cmd,x
        rts
cmd:    .byte "U1 2 0 00 00"
CL = * - cmd
kread:  lda #'1'
        jsr mkcmd
        ldx #15
        jsr CHKOUT
        ldx #0
@1:     lda cmd,x
        jsr CHROUT
        inx
        cpx #CL
        bne @1
        jsr CLRCHN
        ldx #2
        jsr CHKIN
        ldy #0
@2:     jsr CHRIN
        sta buf1,y
        iny
        bne @2
        jmp CLRCHN
jcmd:   jsr mkcmd
        ldx #8
        lda #$6F
        jsr jlisten
        lda jknows
        sta jknowsk
        ldx #0
@1:     lda cmd,x
        cpx #(CL-1)
        jsr jsend
        inx
        cpx #CL
        bne @1
        jmp junlisten
jread:  lda #'1'
        jsr jcmd
        ldx #8
        lda #$62
        jsr jtalk
        ldy #0
@2:     jsr jrecv
        sta buf2,y
        iny
        bne @2
        sty cnt
        jmp juntalk
jstat:  ldx #8
        lda #$6F
        jsr jtalk
        ldy #0
@3:     jsr jrecv
        sta st,y
        iny
        bcc @3
        jmp juntalk
jfirst: jsr jstat
        ldx #39
@1:     lda st,x
        sta buf2,x
        dex
        bpl @1
        rts
jwrite: ldx #8
        lda #$6F
        jsr jlisten
        ldx #0
@b:     lda bp,x
        cpx #6
        jsr jsend
        inx
        cpx #7
        bne @b
        jsr junlisten
        ldx #8
        lda #$62
        jsr jlisten
        ldy #0
@1:     lda buf2,y
        cpy #255
        jsr jsend
        iny
        bne @1
        jsr junlisten
        lda #'2'
        jsr jcmd
        jmp jstat
bp:     .byte "B-P 2 0"
jknowsk:.byte 0
trk:    .byte 0
secn:    .byte 0
bad:    .byte 0
cnt:    .byte 0
tv:     .byte 0,0,0
st:     .res 40
        .align 256
buf1:   .res 256
buf2:   .res 256
