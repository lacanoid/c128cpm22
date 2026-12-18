; ===========================================================================
; kbdboot.s - C128 boot sector for the keyboard test (ca65, 8502)
;
; As smoke.s: the KERNAL loads the extra sectors (src/test/kbdtest.z80)
; to $3000 in bank 0 and JSRs to `start`, which starts the Z80 there.
; The Z80 never comes back for good: each time it hands the bus over
; (its CAPSRD, for the CAPS LOCK key), this code copies the processor
; port $01 (bit 6 = 0: CAPS LOCK down) to MAIL and starts the Z80 again.
; Both CPUs resume right after their own write to $D505.
; ===========================================================================

        .setcpu "6502"

MMUCR   = $FF00                 ; MMU configuration register
MCR     = $D505                 ; mode configuration: bit 0 = 8502
Z80ORG  = $3000                 ; where the extra sectors are loaded
MAIL    = $3FF1                 ; $01 for the Z80 (kbdtest.z80 MAIL)

        .segment "CODE"

hdr:    .byte   "CBM"
        .word   Z80ORG          ; extra sectors' load address
        .byte   0               ; bank 0
        .byte   0               ; extra-sector count (patched by mkd64.py)
        .byte   "CP/M 2.2 KEYBOARD TEST", 0
        .byte   0               ; no file to load

start:  sei
        lda     #$3E            ; RAM bank 0 + I/O (no ROMs)
        sta     MMUCR
        lda     #$C3            ; JP Z80ORG where the Z80 starts
        sta     $FFEE
        lda     #<Z80ORG
        sta     $FFEF
        lda     #>Z80ORG
        sta     $FFF0
serve:  lda     $01             ; CAPS LOCK and the other port bits
        sta     MAIL
        lda     #$B0            ; Z80 on
        sta     MCR
        nop                     ; (the 8502 resumes here)
        jmp     serve
