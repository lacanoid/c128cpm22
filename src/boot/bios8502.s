; ===========================================================================
; bios8502.s - the 8502 half of the BIOS (ca65), in RAM bank 0 at B85ORG
;
; Loaded by the KERNAL with the boot sector (src/boot/loader.s, as its
; extra sectors). Runs each time the Z80 calls B85CALL (src/bios/b85.z80):
; return_z80 (FFDC) jumps here with CR = $3E (bank 0 + I/O), interrupts
; off, and the MMU's page 0 and 1 in bank 0. It does the command in
; the mailbox and hands the bus back through enable_z80 (FFD0).
;
; Mailbox (common area; must match src/bios/b85.z80):
;   B85CMD  $FD08  command
;   B85DAT  $FD09  data, 15 bytes
; Commands:
;   0  nothing
;   1  B85DAT = processor port $01 (CAPS LOCK: bit 6, 0 = down)
;   2  read  a 256-byte DOS sector to the common buffer at $FE00
;   3  write a 256-byte DOS sector from $FE00
;      in:  B85DAT+0 device, +1 DOS track, +2 DOS sector
;      out: B85DAT+3 = 0 OK, 1 error
;
; Disk I/O goes through the KERNAL, with the DOS's block commands on two
; channels kept open between calls: 15 (commands, error channel) and 2
; (a buffer, "#"): "U1 2 0 t s" reads a sector into the buffer, which is
; then read byte by byte; "B-P 2 0" + 256 bytes + "U2 2 0 t s" writes.
; Any drive the KERNAL can talk to works (1541, 1571, 1581, SD2IEC);
; the C128 KERNAL uses fast serial by itself where the drive has it.
;
; While the KERNAL runs (CR = $00), FC00-FFFF reads as KERNAL ROM, not
; the common RAM: the mailbox and FE00 are read before the KERNAL is
; switched in (writes go through to the RAM).
; While the KERNAL runs: ROMs mapped (CR = $00), CIA1's timer B
; interrupt (the Z80's keyboard tick) masked, so the KERNAL's IRQ
; handler, should it CLI, finds no source. The KERNAL's serial code may
; use timer B, so it is set up again on the way out (KTICK, as kbd.z80).
; ===========================================================================

        .setcpu "6502"

B85CMD  = $FD08
B85DEV  = $FD09                 ; B85DAT+0
B85TRK  = $FD0A
B85SEC  = $FD0B
B85RES  = $FD0C
B85DAT  = B85DEV
HSTBUF  = $FE00                 ; common buffer
ENAZ80  = $FFD0                 ; enable_z80
MMUCR   = $FF00
CIA1    = $DC00
KTICK   = 16667                 ; must match src/bios/kbd.z80

SETMSG  = $FF90
READST  = $FFB7
SETLFS  = $FFBA
SETNAM  = $FFBD
OPEN    = $FFC0
CLOSE   = $FFC3
CHKIN   = $FFC6
CHKOUT  = $FFC9
CLRCHN  = $FFCC
CHRIN   = $FFCF
CHROUT  = $FFD2
SETBNK  = $FF68

        .segment "CODE"

entry:  ldx     #$FF            ; a fresh stack each call
        txs
        lda     B85CMD
        cmp     #NCMD
        bcs     done            ; unknown: nothing
        asl
        tax
        lda     cmds,x
        sta     vec
        lda     cmds+1,x
        sta     vec+1
        jsr     call
done:   sei
        lda     #$3E            ; RAM at FFD0 again
        sta     MMUCR
        jmp     ENAZ80

call:   jmp     (vec)

cmds:   .word   c_nop           ; 0
        .word   c_port          ; 1
        .word   c_read          ; 2
        .word   c_write         ; 3
NCMD    = (* - cmds) / 2

c_nop:  rts

c_port: lda     $01
        sta     B85DAT
        rts

; --- read a sector -----------------------------------------------------
c_read: jsr     getarg
        jsr     kon
        jsr     dopen
        bcs     derr
        lda     #'1'
        jsr     ucmd            ; U1 2 0 t s
        jsr     dstat
        bcs     derr
        ldx     #2
        jsr     CHKIN
        bcs     derr
        ldy     #0
@r:     jsr     CHRIN
        sta     HSTBUF,y        ; (writes reach the RAM under the ROM)
        iny
        bne     @r
        jsr     READST
        and     #$83            ; device absent / timeout
        bne     derr
        jsr     CLRCHN
        lda     #0
        beq     dexit

; --- write a sector ----------------------------------------------------
c_write:
        jsr     getarg
        ldy     #0              ; ROMs still off: copy the data where
@c:     lda     HSTBUF,y        ; the 8502 can read it with ROMs on
        sta     wbuf,y
        iny
        bne     @c
        jsr     kon
        jsr     dopen
        bcs     derr
        ldx     #15             ; B-P 2 0
        jsr     CHKOUT
        bcs     derr
        lda     #'B'
        jsr     CHROUT
        lda     #'-'
        jsr     CHROUT
        lda     #'P'
        jsr     CHROUT
        jsr     ch20
        jsr     CLRCHN
        ldx     #2
        jsr     CHKOUT
        bcs     derr
        ldy     #0
@w:     lda     wbuf,y
        jsr     CHROUT
        iny
        bne     @w
        jsr     CLRCHN
        lda     #'2'
        jsr     ucmd            ; U2 2 0 t s
        jsr     dstat
        bcs     derr
        lda     #0
        beq     dexit

derr:   jsr     CLRCHN
        jsr     dclose          ; open again next time
        lda     #1
dexit:  sta     B85RES
        ; fall through

; --- KERNAL off: timer B for the Z80 again -----------------------------
koff:   sei
        lda     #<KTICK
        sta     CIA1+6
        lda     #>KTICK
        sta     CIA1+7
        lda     #$11            ; start, load the latch, continuous
        sta     CIA1+15
        lda     #$82            ; timer B interrupt on
        sta     CIA1+13
        rts

; --- the mailbox's device, track, sector, while it can be read ----------
getarg: lda     B85DEV
        sta     adev
        lda     B85TRK
        sta     atrk
        lda     B85SEC
        sta     asec
        rts

; --- KERNAL on ---------------------------------------------------------
kon:    lda     #$02            ; timer B interrupt off
        sta     CIA1+13
        lda     #$00            ; ROMs + I/O
        sta     MMUCR
        lda     #0              ; no KERNAL messages
        jmp     SETMSG

; --- channels 15 and 2 open on B85DEV? C = 1: no -------------------------
dopen:  lda     adev
        cmp     curdev
        beq     @ok
        jsr     dclose
        lda     #0
        tax
        jsr     SETBNK          ; data and file name in bank 0
        lda     #0
        jsr     SETNAM
        lda     #15
        ldx     adev
        ldy     #15
        jsr     SETLFS
        jsr     OPEN
        bcs     @err
        lda     #1
        ldx     #<hash
        ldy     #>hash
        jsr     SETNAM
        lda     #2
        ldx     adev
        ldy     #2
        jsr     SETLFS
        jsr     OPEN
        bcs     @err
        jsr     dstat
        bcs     @err
        lda     adev
        sta     curdev
@ok:    clc
        rts
@err:   jsr     CLRCHN
        jsr     dclose
        sec
        rts

dclose: lda     #2
        jsr     CLOSE
        lda     #15
        jsr     CLOSE
        lda     #0
        sta     curdev
        rts

; --- read the error channel: C = 0 for "00" or "01" ----------------------
dstat:  ldx     #15
        jsr     CHKIN
        bcs     @bad
        jsr     CHRIN
        sta     err1
        jsr     READST
        and     #$83
        bne     @bad
        jsr     CHRIN
        sta     err2
@skip:  jsr     READST          ; the rest of the line
        bne     @end
        jsr     CHRIN
        cmp     #13
        bne     @skip
@end:   jsr     CLRCHN
        lda     err1
        cmp     #'0'
        bne     @no
        lda     err2
        cmp     #'2'            ; "00" OK, "01" files scratched
        rts                     ; C = 1 if >= "02"
@no:    sec
        rts
@bad:   jsr     CLRCHN
        sec
        rts

; --- "U<A> 2 0 t s" to channel 15 ----------------------------------------
ucmd:   pha
        ldx     #15
        jsr     CHKOUT
        lda     #'U'
        jsr     CHROUT
        pla
        jsr     CHROUT
        jsr     ch20
        lda     #' '
        jsr     CHROUT
        lda     atrk
        jsr     decout
        lda     #' '
        jsr     CHROUT
        lda     asec
        jsr     decout
        jmp     CLRCHN          ; (unlisten: the drive runs the command)

ch20:   lda     #' '            ; " 2 0"
        jsr     CHROUT
        lda     #'2'
        jsr     CHROUT
        lda     #' '
        jsr     CHROUT
        lda     #'0'
        jmp     CHROUT

decout: ldx     #0              ; A (< 100) in decimal
@t:     cmp     #10
        bcc     @u
        sbc     #10
        inx
        bne     @t
@u:     pha
        txa
        beq     @n
        ora     #'0'
        jsr     CHROUT
@n:     pla
        ora     #'0'
        jmp     CHROUT

hash:   .byte   "#"
vec:    .word   0
adev:   .byte   0               ; from the mailbox
atrk:   .byte   0
asec:   .byte   0
curdev: .byte   0               ; device the channels are open on, 0: none
err1:   .byte   0
err2:   .byte   0
wbuf:   .res    256
