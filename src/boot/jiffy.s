; ===========================================================================
; jiffy.s - the serial bus by JiffyDOS's protocol, for a drive without burst that knows it: an SD2IEC (docs/SD2IEC.md).
; ca65, 8502, included. Written from the description in Open ROMs (doc/Protocol-JiffyDOS.md) and the times in the
; SD2IEC's firmware (fastloader-ll.c, iec.c): none of JiffyDOS's own code was looked at.
;
; Two bits at a time on CLK and DATA, in step only with the clocks, so: 1 MHz, interrupts off, the VIC blank.
; The program has before it: JZ, nine bytes of zero page; JWAIT (4 is enough for a 1581, 2 is not).
;
;       jtalk    X = the device, A = the secondary address (60h + channel): it talks
;       jlisten  the same: it listens
;                C = 1: nobody there; `jknows` = 0: it does not know JiffyDOS (then jrecv, jsend would wait for ever)
;       jrecv    a byte of it: A; C = 1: the last one. X, Y kept
;       jsend    A to it; C = 1: it is the last one. X, Y kept
;       juntalk, junlisten
; A drive that does not answer for 8 s: JMP jabort, the program's (it puts its stack pointer back)
; ===========================================================================
PORT    = $DD00                 ; 3 ATN, 4 CLK, 5 DATA out: 1 pulls it down; 6 CLK, 7 DATA in: 1 = nobody does
ATN     = $08
CLK     = $10
DATA    = $20

jbase   = JZ                    ; PORT with the three let go
jfix    = JZ+1                  ; what its other bits do to a byte
jbits   = JZ+2                  ; 5 bytes: a byte's pairs, and what comes after them
jbyte   = JZ+7
jknows  = JZ+8                  ; the drive has answered as JiffyDOS does

; The drive puts the pairs on the lines 10, 20, 31, 41 us after DATA goes up, how it ends at 52. 1 cycle = 1 us within 2.3%; no branch is
; taken and no page crossed where it counts
jrecv:  bit     PORT            ; it lets go of CLK when it is ready
        bvs     @now
        lda     #$40
        jsr     jup
@now:   txa                     ; a 1581 does not look at DATA at once
        ldx     #JWAIT
@late:  dex
        bne     @late
        tax
        lda     jbase
        sta     PORT            ; 0: go
        pha
        pla
        nop
        nop
        lda     PORT            ; 15: bits 0, 1
        lsr
        lsr
        nop
        eor     PORT            ; 25: 2, 3
        lsr
        lsr
        bit     JZ
        eor     PORT            ; 36: 4, 5
        lsr
        lsr
        nop
        eor     PORT            ; 46: 6, 7
        eor     jfix
        sta     jbyte
        bit     PORT            ; 56: CLK up, DATA down: that was the last one
        lda     jbase
        ora     #DATA
        sta     PORT            ; got it
        lda     jbyte
        clc
        bvc     @more
        sec
@more:  rts
jrecvz:

; The drive looks 17, 30, 41, 54 us after CLK goes up, and at 67 whether that was all
jsend:  sta     jbyte
        stx     jbits+1
        ldx     jbase
        bcs     @last
        txa
        ora     #CLK
        tax
@last:  stx     jbits+4
        lda     jbyte
        and     #$30
        ora     jbase
        sta     jbits
        ldx     jbits+1
        txa
        pha
        lda     jbyte
        and     #$0F
        tax
        lda     jlow3,x
        ora     jbase
        sta     jbits+3
        lda     jlow2,x
        ora     jbase
        sta     jbits+2
        pla
        tax
        lda     jbyte
        lsr
        lsr
        and     #$30
        ora     jbase
        sta     jbits+1
        bit     PORT            ; it lets go of DATA when it is ready
        bmi     @now
        lda     #$80
        jsr     jup
@now:
        lda     jbase
        sta     PORT            ; 0: go
        lda     jbits
        bit     JZ
        nop
        sta     PORT            ; 12
        lda     jbits+1
        nop
        nop
        nop
        sta     PORT            ; 25
        lda     jbits+2
        bit     JZ
        nop
        sta     PORT            ; 37
        lda     jbits+3
        bit     JZ
        nop
        sta     PORT            ; 49
        lda     jbits+4
        bit     JZ
        nop
        sta     PORT            ; 61
jsendz: lda     #$80
; jdown, jup - wait for PORT's bit A to go down, up. X, Y kept
jdown:  sta     jmask1
        lda     #0
        beq     jfor
jup:    sta     jmask1
jfor:   sta     jwant
        lda     #0
        sta     jtime
        sta     jtime+1
        lda     #$F8            ; about 8 s
        sta     jtime+2
@w:     lda     PORT
        and     jmask1
        cmp     jwant
        beq     @x
        inc     jtime
        bne     @w
        inc     jtime+1
        bne     @w
        inc     jtime+2
        bne     @w
        jmp     jabort
@x:     rts
jmask1: .byte   0
jwant:  .byte   0
jtime:  .byte   0, 0, 0
jlow2:  .byte   $00,$00,$20,$20,$00,$00,$20,$20,$10,$10,$30,$30,$10,$10,$30,$30   ; bit 3 on CLK, 1 on DATA
jlow3:  .byte   $00,$20,$00,$20,$10,$30,$10,$30,$00,$20,$00,$20,$10,$30,$10,$30   ;     2         0

jtalk:  pha
        txa
        ora     #$40
        jsr     jcall
        pla
        bcs     jnone
        jsr     jatn
        lda     jbase           ; the lines change hands: DATA is ours, CLK is the drive's
        ora     #DATA|CLK
        sta     PORT
        lda     jbase
        ora     #DATA
        sta     PORT
        lda     #$40
        jsr     jdown
        clc
        rts
jlisten:
        pha
        txa
        ora     #$20
        jsr     jcall
        pla
        bcs     jnone
        jsr     jatn
        lda     jbase           ; CLK stays down until jsend
        ora     #CLK
        sta     PORT
        clc
jnone:  rts
juntalk:
        lda     #$5F
        .byte   $2C
junlisten:
        lda     #$3F
        jsr     jcall
        lda     jbase
        ora     #CLK
        sta     PORT
        ldx     #12
        jsr     jwait
        lda     jbase
        sta     PORT
        rts

; ATN, and its first byte, A. C = 1: nobody there
jcall:  pha
        lda     PORT
        and     #$07
        sta     jbase
        lsr
        lsr
        eor     jbase
        sta     jfix            ; (PORT's bits 0-5 as they get into the last pairs: c, c >> 2, c >> 4)
        lda     #0
        sta     jknows
        lda     jbase
        ora     #ATN|CLK
        sta     PORT
        ldx     #200            ; 1 ms
        jsr     jwait
        pla
        bit     PORT            ; (they pull DATA all at once)
        sec
        bmi     jnone
; a byte with ATN, as ever, but the last bit waits for a drive that says it knows JiffyDOS
jatn:   sta     jbyte
        ldx     #8
        lda     jbase
        ora     #ATN
        sta     PORT
        lda     #$80
        jsr     jup
        txa
        ldx     #8
        jsr     jwait           ; 40 us: not the last byte
        tax
@bit:   lda     jbase
        ora     #ATN|CLK
        sta     PORT
        cpx     #1
        bne     @set
        ldy     #60             ; about 600 us
@ask:   bit     PORT
        bpl     @yes
        dey
        bne     @ask
        beq     @set
@yes:   inc     jknows
        lda     #$80
        jsr     jup
@set:   lda     jbase
        ora     #ATN|CLK
        lsr     jbyte
        bcs     @one
        ora     #DATA
@one:   sta     PORT
        pha
        txa
        ldx     #8
        jsr     jwait
        tax
        pla
        and     #255-CLK        ; it takes the bit
        sta     PORT
        txa
        ldx     #8
        jsr     jwait
        tax
        dex
        bne     @bit
        lda     jbase
        ora     #ATN|CLK
        sta     PORT
        lda     #$80
        jsr     jdown
        ldx     #20
        clc                     ; (jdown's CMP)
jwait:  dex                     ; 5 us each
        bne     jwait
        rts
jend:
