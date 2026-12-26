; ===========================================================================
; drv1581.s - our code in the 1581 (ca65): sectors of a track, each in one
; go instead of a handshake per byte (the ROM's burst: ~170 us a byte, this
; ~56: the drive's serial port at the ROM's own rate)
;
; BIOS8502 (bios8502.s) puts it into the drive's buffer 6 with M-W and
; starts it with "M-E" + DRVORG + track, sector (0-39), count. Then, for
; each sector: the computer changes CLK (first to low); the drive sends a
; status byte (0, 1: OK, else the job's error, and it stops), the 256 bytes
; and their exclusive or, one right after the other. ATN between sectors stops it.
;
; Job $AA reads the side with the logical sector into the drive's track
; cache ($0C00-$1FFF: 20 sectors of 256 bytes), if it is not there. The
; ROM's own jobs, through its jump table ($FF54), so that it knows what is
; in the cache and writes out what a write left there.
; ===========================================================================
        .setcpu "6502"
DTRK    = $0205                 ; the command's bytes
DSEC    = $0206
DCNT    = $0207
clk     = $0208                 ; (more of the command buffer)
side    = $0209
sum     = $020A
PRB     = $4001                 ; 0 DATA in, 2 CLK in, 5 serial port out,
SDR     = $400C                 ;   7 ATN in
ICR     = $400D
CRA     = $400E
TALO    = $4004                 ; timer A: the serial port's clock
.ifndef LATCH
LATCH   = 6                     ; a bit takes LATCH + 1 us (6: the ROM's)
.endif
.ifndef AHEAD
AHEAD   = 1                     ; read the next track before it is asked for
.endif
CHANGED = $25                   ; <> 0: a new disk, not yet looked at
        .segment "CODE"
        sei
        lda     PRB             ; the serial port sends
        ora     #$20
        sta     PRB
.if LATCH <> 6
        lda     #LATCH
.endif
        jsr     flip
        lda     #$04
        sta     clk
        sta     side            ; none yet
sector: lda     PRB             ; wait for CLK
        cmp     PRB
        bne     sector
        tax
        bpl     @a
        jmp     atn
@a:     eor     clk
        and     #$04
        bne     sector
        lda     clk
        eor     #$04
        sta     clk
        lda     CHANGED
        bne     newdsk
        tax                     ; (0) the side
        lda     DSEC
        cmp     #20
        bcc     @s0
        inx
        sbc     #20
@s0:    clc
        adc     #$0C
        sta     page+2
        cpx     side
        beq     ready
        stx     side
        lda     DTRK
        ldx     DSEC
        jsr     job
        sei
        .byte   $2C             ; (skips two bytes)
newdsk: lda     #$0B
        .byte   $2C
ready:  lda     #0
        bit     ICR
        sta     SDR             ; the status
        cmp     #2
        bcs     err
        ldy     #0
        sty     sum
page:   lda     $FF00,y         ; the next byte waits in SDR while one
        sta     SDR             ;   goes out
        eor     sum
        sta     sum
        jsr     sent
        iny
        bne     page
        lda     sum
        sta     SDR
        jsr     sent
        jsr     sent
        inc     DSEC
        dec     DCNT
        beq     last
        jmp     sector
.if AHEAD
last:   jsr     exit
        lda     DSEC            ; up to the end of the track: a file read
        cmp     #40             ;   through. While CP/M works on it, the
        bne     done            ;   next track's first side (not 40: the
        ldx     DTRK            ;   CBM directory; docs/STORAGE.md)
        inx
        cpx     #40
        bne     @n
        inx
@n:     cpx     #81
        bcs     done
        txa
        ldx     #0
; job: read the side with sector X of track A into the track cache (in
; queue place 0): A = 0, 1: OK
job:    sta     $0B
        stx     $0C
        lda     #$AA
        ldx     #0
        jmp     $FF54
done:   rts
.else
last:   jmp     exit
job:    sta     $0B
        stx     $0C
        lda     #$AA
        ldx     #0
        jmp     $FF54
.endif
err:    jsr     sent
exit:                           ; the serial port listens again
.if LATCH <> 6
        lda     #6
.endif
        jsr     flip
        lda     PRB
        and     #$DF
        sta     PRB
        cli
        rts
; flip: the serial port from in to out or back, three times, as the ROM
; does it
flip:
.if LATCH <> 6
        sta     TALO
.endif
        lda     CRA
        eor     #$40
        sta     CRA
        eor     #$40
        sta     CRA
        eor     #$40
        sta     CRA
        rts
; sent: wait until a byte has gone out
sent:   lda     #$08
@w:     bit     ICR
        beq     @w
        rts
; ATN: the computer has given up. Reading ICR may have taken the ATN
; interrupt away, so as the ROM does it: to its ATN routine, which resets
; the stack and the serial port
atn:    bit     ICR
.if LATCH <> 6
        lda     #6
        sta     TALO
.endif
        jmp     $FF30
