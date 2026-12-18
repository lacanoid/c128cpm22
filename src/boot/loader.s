; ===========================================================================
; loader.s - the CP/M 2.2 boot sector (ca65, 8502)
;
; The KERNAL's BOOT_CALL reads this sector to $0B00, loads the extra
; sectors (BIOS8502, src/boot/bios8502.s) to B85ORG in bank 0, prints
; "BOOTING CP/M 2.2..." and JSRs to `start`, which:
;
;   1. loads CPM22.SYS from the boot drive into RAM bank 1 with the
;      KERNAL's LOAD (secondary address 1: at the file's own address,
;      INITORG). It holds the BIOS's cold-boot part, CCP, BDOS and the
;      resident BIOS as one range (src/bios/bios.z80, Makefile).
;   2. sets up the MMU as CP/M 3 does (cxequ.lib MMU$tbl$M), except for
;      the common area: only the top 1 KB, FC00-FFFF, is shared
;      (RCR = $08), since CP/M owns bank 1 up to FBFF.
;        PCRA-D  $3F $7F $3E $7E  bank 0 RAM, bank 1 RAM, bank 0 + I/O,
;                                 bank 1 + I/O (LCRs at FF01-FF04)
;   3. writes the CPU switch routines to FFD0-FFFF (in the common area,
;      as CP/M 3's): `common`, below.
;   4. jumps to enable_z80. The Z80 goes on at return_6502 (FFEE), which
;      for this first start maps bank 1 and jumps to the cold-boot code.
;      The 8502 stops there and from then on only runs BIOS8502, each
;      time the Z80 hands it the bus (return_z80, FFDC).
;
; If the load fails it prints a message and returns to BASIC.
; -D from the Makefile: B85ORG, INITORG.
; ===========================================================================

        .setcpu "6502"

SETBNK  = $FF68                 ; A = data bank, X = file name bank
SETLFS  = $FFBA
SETNAM  = $FFBD
LOAD    = $FFD5
BSOUT   = $FFD2
FA      = $BA                   ; current device (the boot drive)
MMUCR   = $FF00
PCRA    = $D501                 ; .. PCRD = $D504
RCR     = $D506

        .segment "CODE"

hdr:    .byte   "CBM"
        .word   B85ORG          ; extra sectors (BIOS8502) to here
        .byte   0               ; bank 0
        .byte   0               ; extra-sector count (patched by mkd64.py)
        .byte   "CP/M 2.2", 0   ; "BOOTING CP/M 2.2..."
        .byte   0               ; no file for the KERNAL to load

start:  lda     #1              ; data to bank 1, file name in bank 0
        ldx     #0
        jsr     SETBNK
        ldx     FA
        bne     @dev
        ldx     #8
@dev:   lda     #1
        ldy     #1              ; secondary address 1: the file's address
        jsr     SETLFS
        lda     #namelen
        ldx     #<name
        ldy     #>name
        jsr     SETNAM
        lda     #0              ; load, not verify
        jsr     LOAD
        bcs     fail

        sei
        lda     #$3E            ; RAM bank 0 + I/O: RAM at FFD0
        sta     MMUCR
        ldx     #3
@pcr:   lda     pcrs,x
        sta     PCRA,x
        dex
        bpl     @pcr
        lda     #$08            ; top 1 KB common, VIC in bank 0
        sta     RCR
        ldx     #common_len-1
@cp:    lda     common,x
        sta     $FFD0,x
        dex
        bpl     @cp
        jmp     $FFD0           ; enable_z80

fail:   ldy     #0
@f:     lda     failmsg,y
        beq     @fd
        jsr     BSOUT
        iny
        bne     @f
@fd:    rts

pcrs:   .byte   $3F, $7F, $3E, $7E

name:   .byte   "CPM22.SYS"
namelen = * - name

failmsg: .byte  13, "CPM22.SYS NOT LOADED", 13, 0

; FFD0-FFFF, as CP/M 3's (cxequ.lib: enable$z80 FFD0, return$z80 FFDC,
; enable$6502 FFE0, return$6502 FFEE). The Z80 bytes are hand-assembled.
common:
        ; enable_z80 (8502): start the Z80, stop here
        .byte   $78             ; FFD0 SEI
        .byte   $A9, $3E        ; FFD1 LDA #$3E    bank 0 + I/O
        .byte   $8D, $00, $FF   ; FFD3 STA $FF00
        .byte   $A9, $B0        ; FFD6 LDA #$B0    (enable_z80+6)
        .byte   $8D, $05, $D5   ; FFD8 STA $D505   Z80 on
        .byte   $EA             ; FFDB NOP         the 8502 resumes here
        ; return_z80 (8502): the Z80 called B85CALL
        .byte   $4C             ; FFDC JMP B85ORG  BIOS8502's command loop
        .word   B85ORG
        .byte   $EA             ; FFDF
        ; enable_6502 (Z80): B85CALL enters at +6
        .byte   $F3             ; FFE0 DI
        .byte   $3E, $3E        ; FFE1 LD A,3Eh
        .byte   $32, $00, $FF   ; FFE3 LD (0FF00h),A
        .byte   $01, $05, $D5   ; FFE6 LD BC,0D505h
        .byte   $3E, $B1        ; FFE9 LD A,0B1h
        .byte   $ED, $79        ; FFEB OUT (C),A   8502 on
        .byte   $00             ; FFED NOP         the Z80 resumes here
        ; return_6502 (Z80): first start only; the BIOS's B85INIT then
        ; puts RET at FFEE
        .byte   $32, $02, $FF   ; FFEE LD (0FF02h),A  CR = PCRB: bank 1 RAM
        .byte   $C3             ; FFF1 JP INITORG     the cold-boot code
        .word   INITORG
        .byte   0, 0, 0, 0, 0   ; FFF4
        .byte   $40             ; FFF9 RTI
        .word   $FFF9           ; FFFA NMI   (RAM vectors: no ROM mapped
        .word   $FFF9           ; FFFC RESET  while BIOS8502 runs)
        .word   $FFF9           ; FFFE IRQ
common_len = * - common
        .assert common_len = $30, error, "common block is not FFD0-FFFF"
