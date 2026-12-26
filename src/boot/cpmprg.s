; ===========================================================================
; cpmprg.s - CPM: start CP/M 2.2 from BASIC (ca65, 8502)
;
; The same as the boot sector (loader.s), as a program: LOAD "CPM",8
; and RUN (or RUN "CPM"), from any drive the system files are on, also
; one that can't boot (an SD2IEC, a disk without the boot sector).
; A BASIC line "10 SYS7181" at $1C01 runs ldcpm (startcpm.inc): it loads
; BIOS8502 and CPM22.SYS and starts the Z80. If one can't be loaded it
; prints a message and returns to BASIC. -D from the Makefile: B85ORG,
; INITORG.
; ===========================================================================

        .setcpu "6502"

        .segment "CODE"

        .word   @next           ; $1C01: 10 SYS7181
        .word   10
        .byte   $9E, "7181", 0
@next:  .word   0

        .assert * = 7181, error, "SYS address"
        .include "startcpm.inc"
