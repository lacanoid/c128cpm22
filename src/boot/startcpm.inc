; ===========================================================================
; startcpm.inc - load CPM22.SYS and start the Z80 (ca65, 8502)
;
; Shared by the boot sector (loader.s) and the CPM program (cpmprg.s).
; ldcpm:
;   0. loads BIOS8502 (bios8502.s) to bank 0.
;   1. loads CPM22.SYS from the current drive into RAM bank 1 with the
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
;      The 8502 stops there and from then on only runs BIOS8502 (which
;      must be at B85ORG by then), each time the Z80 hands it the bus
;      (return_z80, FFDC).
; If the load fails it prints a message and returns.
; Needs B85ORG, INITORG (-D from the Makefile).
; ===========================================================================

SETBNK  = $FF68                 ; A = data bank, X = file name bank
SETLFS  = $FFBA
SETNAM  = $FFBD
LOAD    = $FFD5
BSOUT   = $FFD2
LISTEN  = $FFB1
SECOND  = $FF93
CIOUT   = $FFA8
UNLSN   = $FFAE
STATUS  = $90
FA      = $BA                   ; current device
STARTDEV = $FFF4                ; for the BIOS: the drive CP/M was started from (0: 8)
MMUCR   = $FF00
PCRA    = $D501                 ; .. PCRD = $D504
RCR     = $D506

; ldcpm: load CPM22.SYS from device FA (8 if 0) into bank 1 and start
; CP/M; returns (with a message printed) only if the load fails.
ldcpm:
.ifdef ONEFILE                  ; the program may be on any disk: if there is a
        lda     FA              ; drive 8, CP/M's disk is in that
        cmp     #9
        bcc     @dev8
        lda     #0
        sta     STATUS
        lda     #8
        jsr     LISTEN
        lda     #$6F
        jsr     SECOND
        lda     #13             ; an empty command: only a character that
        jsr     CIOUT           ; nobody takes shows it, as all drives
        jsr     UNLSN           ; answer to LISTEN
        bit     STATUS
        bmi     @dev8           ; nobody there
        lda     #8
        sta     FA
@dev8:
.endif
.ifndef ONEFILE                 ; (onefile.s has both in it)
        lda     #0              ; BIOS8502: to bank 0
        ldx     #<b85nam
        ldy     #b85nln
        jsr     ldfile
        bcs     fail
.ifdef CPM3
        lda     #0              ; CPM3.SYS: to bank 0 (the common area is)
.else
        lda     #1              ; data to bank 1
.endif
        ldx     #<name
        ldy     #namelen
        jsr     ldfile
        bcs     fail
.endif
        jsr     B85ORG+3        ; BIOS8502's vicmsg: a note on the
        sei                     ; 40-column screen, its low part to 0400
        lda     $D011           ; the VIC blank from now on: CP/M uses
        and     #$EF            ; the VDC only, and BIOS8502's 2 MHz
        sta     $D011           ; would show garbage on it
        lda     #0              ; black border: the 40-column monitor
        sta     $D020           ; looks off
        lda     #0              ; 1 MHz (BASIC's FAST would leave 2 MHz)
        sta     $D030
        lda     #$3E            ; RAM bank 0 + I/O: RAM at FFD0
        sta     MMUCR
        ldx     #3
@pcr:   lda     pcrs,x
        sta     PCRA,x
        dex
        bpl     @pcr
.ifdef CPM3
        lda     #$0A            ; CP/M 3: the top 8 KB
.else
        lda     #$08            ; top 1 KB common, VIC in bank 0
.endif
        sta     RCR
        lda     #0              ; VDCBSY (vdc.z80)
        sta     $FD04
        ldx     #common_len-1
@cp:    lda     common,x
        sta     $FFD0,x
        dex
        bpl     @cp
        lda     FA              ; the drive this came from: A: (bios.z80 COLD)
        sta     STARTDEV
        jmp     $FFD0           ; enable_z80

.ifndef ONEFILE
; ldfile: load the file named at (page of name) X, Y bytes, to bank A at
; its own address. C = 1: an error
ldfile: stx     @n+1
        sty     @l+1
        ldx     #0              ; the name is in bank 0
        jsr     SETBNK
        ldx     FA
        bne     @dev
        ldx     #8
@dev:   lda     #1
        ldy     #1              ; secondary address 1: the file's address
        jsr     SETLFS
@l:     lda     #0
@n:     ldx     #0
        ldy     #>name
        jsr     SETNAM
        lda     #0              ; load, not verify
        jmp     LOAD

fail:   ldy     #0
@f:     lda     failmsg,y
        beq     @fd
        jsr     BSOUT
        iny
        bne     @f
@fd:    rts
.endif

pcrs:   .byte   $3F, $7F, $3E, $7E

.ifndef ONEFILE
.ifdef CPM3
.define SYSFILE "CPM3.SYS"
.else
.define SYSFILE "CPM22.SYS"
.endif
name:   .byte   SYSFILE
namelen = * - name
b85nam: .byte   "BIOS8502"
b85nln  = * - b85nam
        .assert >b85nam = >name, error, "the names are in two pages"

failmsg: .byte  13, "CP/M NOT LOADED", 13, 0
.endif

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
        .byte   0, 0, 0, 0, 0   ; FFF4 STARTDEV
        .byte   $40             ; FFF9 RTI
        .word   $FFF9           ; FFFA NMI   (RAM vectors: no ROM mapped
        .word   $FFF9           ; FFFC RESET  while BIOS8502 runs)
        .word   $FFF9           ; FFFE IRQ
common_len = * - common
        .assert common_len = $30, error, "common block is not FFD0-FFFF"
