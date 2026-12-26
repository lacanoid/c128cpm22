; ===========================================================================
; loader.s - the CP/M 2.2 boot sector (ca65, 8502)
;
; The KERNAL's BOOT_CALL reads this sector to $0B00, loads the extra
; sectors (BIOS8502, src/boot/bios8502.s) to B85ORG in bank 0, prints
; "BOOTING CP/M 2.2..." and JSRs to `start`, which loads CPM22.SYS and
; starts the Z80 (startcpm.inc). If the load fails it prints a message
; and returns to BASIC. The same, as a program to load and RUN, is
; cpmprg.s. -D from the Makefile: B85ORG, INITORG.
; ===========================================================================

        .setcpu "6502"

        .segment "CODE"

hdr:    .byte   "CBM"
        .word   B85ORG          ; extra sectors (BIOS8502) to here
        .byte   0               ; bank 0
        .byte   0               ; extra-sector count (patched by mkd64.py)
.ifdef CPM3
.if ZPM3
        .byte   "ZPM3", 0       ; "BOOTING ZPM3..."
.else
        .byte   "CP/M 3", 0     ; "BOOTING CP/M 3..."
.endif
.elseif ZSYS                    ; (the Makefile: the Z80 build)
        .byte   "ZSDOS 1.1", 0  ; "BOOTING ZSDOS 1.1..."
.else
        .byte   "CP/M 2.2", 0   ; "BOOTING CP/M 2.2..."
.endif
        .byte   0               ; no file for the KERNAL to load

start:
        .include "startcpm.inc"
