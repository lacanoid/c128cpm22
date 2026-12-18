; ===========================================================================
; smoke.s - C128 boot sector for the toolchain smoke test (ca65, 8502)
;
; The KERNAL's BOOT_CALL reads this sector to $0B00, loads the extra
; sectors (the Z80 test, src/test/z80hello.z80) to $3000 in bank 0, and
; JSRs to `start`. mkd64.py patches the extra-sector count (byte 6).
;
; Switching to the Z80 (C128 rules, see docs/DESIGN.md):
;   * the Z80 resumes at $FFEE of the RAM it sees, so a JP goes there
;   * $FF00 must map RAM at $FFEE first ($3E: RAM bank 0 + I/O); with the
;     KERNAL ROM mapped the Z80 would execute ROM bytes there
;   * $D505 = $B0 starts the Z80; the 8502 stops after the STA and goes on
;     (after the NOP) when the Z80 writes $B1
;   * the three bytes at $FFEE are put back (normally RST 08h, $CF)
; ===========================================================================

        .setcpu "6502"

BSOUT   = $FFD2                 ; KERNAL: print a character
MMUCR   = $FF00                 ; MMU configuration register
MCR     = $D505                 ; mode configuration: bit 0 = 8502
Z80ORG  = $3000                 ; where the extra sectors are loaded
MARK    = $3FF0                 ; the Z80 writes 'Z' here

        .segment "CODE"

hdr:    .byte   "CBM"
        .word   Z80ORG          ; extra sectors' load address
        .byte   0               ; bank 0
        .byte   0               ; extra-sector count (patched by mkd64.py)
        .byte   "CP/M 2.2 SMOKE TEST", 0
        .byte   0               ; no file to load

start:  sei
        lda     #$3E            ; RAM bank 0 + I/O (no ROMs)
        sta     MMUCR
        ldx     #2              ; keep what is at $FFEE
@sv:    lda     $FFEE,x
        sta     save,x
        dex
        bpl     @sv
        lda     #$C3            ; JP Z80ORG
        sta     $FFEE
        lda     #<Z80ORG
        sta     $FFEF
        lda     #>Z80ORG
        sta     $FFF0
        lda     #0
        sta     MARK
        lda     #$B0            ; Z80 on
        sta     MCR
        nop                     ; (the 8502 resumes here)
        ldx     #2
@rs:    lda     save,x
        sta     $FFEE,x
        dex
        bpl     @rs
        lda     #$00            ; ROMs and I/O back
        sta     MMUCR
        cli

        lda     MARK
        cmp     #'Z'
        bne     fail
        ldy     #0
@ok:    lda     okmsg,y
        beq     @done
        jsr     BSOUT
        iny
        bne     @ok
@done:  rts

fail:   ldy     #0
@f:     lda     failmsg,y
        beq     @fd
        jsr     BSOUT
        iny
        bne     @f
@fd:    rts

save:   .res    3
okmsg:  .byte   13, "Z80 RAN AND CAME BACK: OK", 13, 0
failmsg:.byte   13, "Z80 DID NOT RUN: FAIL", 13, 0
