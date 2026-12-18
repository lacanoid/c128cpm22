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
; ===========================================================================

        .setcpu "6502"

B85CMD  = $FD08
B85DAT  = $FD09
ENAZ80  = $FFD0                 ; enable_z80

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
done:   jmp     ENAZ80

call:   jmp     (vec)

cmds:   .word   c_nop           ; 0
        .word   c_port          ; 1
NCMD    = (* - cmds) / 2

c_nop:  rts

c_port: lda     $01
        sta     B85DAT
        rts

vec:    .word   0
