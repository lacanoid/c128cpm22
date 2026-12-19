; ===========================================================================
; cpmprg.s - CPM: start CP/M 2.2 from BASIC (ca65, 8502)
;
; The same as the boot sector (loader.s), as a program: LOAD "CPM",8
; and RUN (or RUN "CPM"), from any drive the system files are on, also
; one that can't boot (an SD2IEC, a disk without the boot sector).
; A BASIC line "10 SYS7181" at $1C01 runs `start`, which copies BIOS8502
; (carried in this file, as the boot sector's extra sectors carry it)
; to B85ORG in bank 0, then loads CPM22.SYS and starts the Z80
; (startcpm.inc). If CPM22.SYS can't be loaded it prints a message and
; returns to BASIC. -D from the Makefile: B85ORG, INITORG.
; ===========================================================================

        .setcpu "6502"

        .segment "CODE"

        .word   @next           ; $1C01: 10 SYS7181
        .word   10
        .byte   $9E, "7181", 0
@next:  .word   0

start:  .assert start = 7181, error, "SYS address"
        lda     #0              ; bank 0, I/O, KERNAL: BIOS8502 below
        sta     $FF00           ; $4000 is RAM in any case
        ldx     #0              ; copy BIOS8502 to B85ORG, whole pages
@cp:    lda     b85img,x
@dst:   sta     B85ORG,x
        inx
        bne     @cp
        inc     @cp+2
        inc     @dst+2
        lda     @cp+2
        cmp     #>(b85img + b85len + 255)
        bne     @cp
        jmp     ldcpm

        .include "startcpm.inc"

b85img: .incbin "bios8502.bin"
b85len = * - b85img
        .assert b85img + b85len <= B85ORG, error, "CPM overlaps BIOS8502's place"
