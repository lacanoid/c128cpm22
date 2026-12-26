;=====================================================================
; reboot.inc - DOREBT: the C128 starts again, as with its reset button:
; the KERNAL's reset, which boots the disk in drive 8 (INCLUDE it; needs
; c128.inc, and CMFIND called: our BIOS). Does not come back.
;
; What a disk still waits for is written first: CP/M 2.2's BIOS holds a
; changed sector until the next login (BDOS 13 + 14), CP/M 3's BDOS its
; buffers (48). Then RSTUB goes over BIOS8502's entry in bank 0 and is
; called as a command: only the 8502 can start the KERNAL. The boot
; loads BIOS8502 again. The REU, and so M:, keeps its contents.
;=====================================================================
RB85EN  EQU   2600h             ; bank 0: BIOS8502's entry (config.mk B85_ORG)
RB85CL  EQU   0FD20h            ; B85CALL (src/bios/b85.z80)

DOREBT: LD    A,(CMV3)
        OR    A
        JR    Z,RBT1
        LD    C,48              ; CP/M 3: flush the buffers
        LD    E,0
        CALL  5
        JR    RBT2
RBT1:   LD    C,13
        CALL  5
        LD    C,14
        LD    E,0
        CALL  5
RBT2:   LD    HL,RSTUB
        LD    DE,RB85EN
        LD    BC,(RSTUBE-RSTUB)*256+7
        CALL  CMCALL            ; CONMODE 7: to bank 0
        XOR   A
        JP    RB85CL

RSTUB:  DB    78h               ; SEI
        DB    0A2h,0FFh,9Ah     ; LDX #$FF, TXS
        DB    0A9h,00h          ; LDA #0
        DB    8Dh,30h,0D0h      ; STA $D030: 1 MHz
        DB    8Dh,00h,0FFh      ; STA $FF00: the ROMs, bank 0
        DB    6Ch,0FCh,0FFh     ; JMP ($FFFC)
RSTUBE:
