; ===========================================================================
; onefile.s - CP/M as one BASIC program (ca65, 8502): cpm22.prg, cpm3.prg
;
; LOAD"CPM22.PRG",8 and RUN, from anything that can load a program. The
; system disk's CPM (cpmprg.s) loads BIOS8502 and CPM22.SYS; this one has
; them in it. No diskette is needed at all if the REU has the files: with
; REU BOOT ON (REU INSTALL does it) the RAM disk is drive A: (bios.z80
; COLD, docs/DESIGN.md "CP/M as one program").
;
; In memory after LOAD (bank 0, 1C01 on): this code, BIOS8502 where it
; runs (B85LOAD), then CPM22.SYS, which goes to bank 1, INITORG on. -D from
; the Makefile: B85ORG, B85LOAD, INITORG; the files by --bin-include-dir.
;
; CP/M 3 (-D CPM3): the system file (tools/cpm3sys.py) goes up in bank 0, to
; its own address (8B00-FAFF now), from its last page down: they overlap.
; ===========================================================================

        .setcpu "6502"
ONEFILE = 1

SRC     = $FB                   ; free zero page, common to both banks
DST     = $FD
MOVER   = $0140                 ; the bottom of the stack: common, 1K is

        .segment "CODE"
        .word   $1C01           ; the file's load address
        .org    $1C01

        .word   @next           ; 10 SYS7181
        .word   10
        .byte   $9E, "7181", 0
@next:  .word   0

        .assert * = 7181, error, "SYS address"
        sei
.ifdef CPM3
        lda     #$3F            ; all RAM, bank 0
        sta     MMUCR
        lda     #<sys
        sta     SRC
        lda     #>sys + >syslen - 1
        sta     SRC+1
        lda     syshdr
        sta     DST
        lda     syshdr+1
        clc
        adc     #>syslen - 1
        sta     DST+1
        ldx     #>syslen
        ldy     #0
@c:     lda     (SRC),y
        sta     (DST),y
        iny
        bne     @c
        dec     SRC+1
        dec     DST+1
        dex
        bne     @c
        lda     #$FF            ; bios3.z80 PRGFLG
        sta     INITORG+104
        lda     #0              ; the KERNAL again
        sta     MMUCR
        cli
        jmp     ldcpm
.else
        lda     #$FF            ; bios.z80 PRGFLG
        sta     sys+2
        ldx     #movlen-1
@m:     lda     mover,x
        sta     MOVER,x
        dex
        bpl     @m
        lda     #<sys
        sta     SRC
        lda     #>sys
        sta     SRC+1
        lda     #<INITORG
        sta     DST
        lda     #>INITORG
        sta     DST+1
        ldx     #>(syslen+255)
        ldy     #0
        jsr     MOVER
        cli
        jmp     ldcpm

; X pages from SRC in bank 0 to DST in bank 1 (Y = 0)
mover:  lda     #$3F            ; all RAM, bank 0
        sta     MMUCR
        lda     (SRC),y
        pha
        lda     #$7F            ; bank 1
        sta     MMUCR
        pla
        sta     (DST),y
        iny
        bne     mover
        inc     SRC+1
        inc     DST+1
        dex
        bne     mover
        lda     #0              ; the KERNAL again
        sta     MMUCR
        rts
movlen  = * - mover
        .assert movlen <= 64, error, "mover"
.endif

        .include "startcpm.inc"

        .assert * <= B85LOAD, error, "the code runs into BIOS8502"
        .res    B85LOAD - *, 0
        .incbin "bios8502.bin"
.ifdef CPM3
syshdr: .incbin "cpm3.prg", 0, 2
sys:    .incbin "cpm3.prg", 2
syslen  = * - sys
        .assert <syslen = 0, error, "the system is not whole pages"
.else
sys:    .incbin "cpm22.sys"
syslen  = * - sys
        ; (whole pages are copied, INITORG is one: up to FBFF)
        .assert <INITORG = 0 && INITORG + syslen <= $FC00, error, "the system runs into the common area"
.endif
