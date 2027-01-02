; askdrive.s - 8502 code of REPORT.COM (report.hz): a drive says what it is. ca65, for 3C00 in bank 0, which is the
; disk cache's (the program empties the cache first). BIOS8502's command 14 runs it.
;
; The DOS command UI starts the drive's DOS afresh; its error channel then says "73,CBM DOS V10 1581,00,00", or what
; JiffyDOS, an SD2IEC and others say. BIOS8502's own commands give the two digits only.
;   in:   ASKDEV (3C03) the device
;   out:  ASKLEN (3C04) how many characters, 0: no answer; the text at ASKTXT (3C05), 60 at most
; CP/M's channels to that drive must be closed before (command 6 with an empty DOS command does that).

        .setcpu "6502"
MMUCR   = $FF00
CIA1    = $DC00
KTICK   = 16667                 ; as in bios8502.s
SETBNK  = $FF68
SETMSG  = $FF90
READST  = $FFB7
SETLFS  = $FFBA
SETNAM  = $FFBD
OPEN    = $FFC0
CLOSE   = $FFC3
CHKIN   = $FFC6
CLRCHN  = $FFCC
CHRIN   = $FFCF
LFN     = 14
MOST    = 60

        jmp     ask
dev:    .byte   8
len:    .byte   0
text:   .res    MOST+1, 0

ask:    lda     #$02            ; as BIOS8502's kon: the keyboard's timer interrupt off,
        sta     CIA1+13
        lda     #1              ; 2 MHz,
        sta     $D030
        lda     #0              ; the ROMs in
        sta     MMUCR
        sta     len
        jsr     SETMSG
        lda     #0
        tax
        jsr     SETBNK
        lda     #2
        ldx     #<ui
        ldy     #>ui
        jsr     SETNAM
        lda     #LFN
        ldx     dev
        ldy     #15
        jsr     SETLFS
        jsr     OPEN
        bcs     close
        ldx     #LFN
        jsr     CHKIN
        bcs     close
        ldy     #0
next:   sty     len
        jsr     CHRIN
        ldy     len
        cmp     #13
        beq     close
        sta     text,y
        jsr     READST
        and     #$83            ; it does not answer (any more)
        bne     close
        iny
        jsr     READST          ; the last one
        bne     last
        cpy     #MOST
        bne     next
last:   sty     len
close:  jsr     CLRCHN
        lda     #LFN
        jsr     CLOSE
        sei                     ; as BIOS8502's koff
        lda     #0
        sta     $D030
        lda     #<KTICK
        sta     CIA1+6
        lda     #>KTICK
        sta     CIA1+7
        lda     #$11
        sta     CIA1+15
        lda     #$82
        sta     CIA1+13
        rts
ui:     .byte   "UI"
