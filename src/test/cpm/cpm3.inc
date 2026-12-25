;=====================================================================
; cpm3.inc - CP/M 3 calls for our programs (INCLUDE it after c128.inc;
; use them only if CMV3 = 1, or BDOS 12 says 30h or more)
;=====================================================================

; C3SCB - the byte A to offset E of the System Control Block (13h the
; CCP's drive, 14h its user area)
C3SCB:  LD    (C3PB+2),A
        LD    A,E
        LD    (C3PB),A
        LD    DE,C3PB
        LD    C,49
        JP    5
C3PB:   DB    0,0FFh,0,0        ; set a byte

; C3CHN - end this program; the CCP goes on with the command line at HL
; (0-terminated, commands separated by !), from the current drive and
; user area. No return.
C3CHN:  PUSH  HL
        LD    DE,0080h
        LD    C,26
        CALL  5
        POP   HL
        LD    DE,0080h
        LD    BC,128
        LDIR
        LD    E,0FFh
        LD    C,47
        CALL  5
        JP    0

; C3FREE - HL = free K on drive E (0 = A:); the DMA address is then
; 0080h. The allocation vector is in bank 0, so BDOS 27 is no use.
C3FREE: PUSH  DE
        LD    DE,0080h
        LD    C,26
        CALL  5
        POP   DE
        LD    C,46
        CALL  5
        LD    HL,(0080h)        ; free records, 3 bytes: / 8
        LD    A,(0082h)
        LD    B,3
C3F1:   SRL   A
        RR    H
        RR    L
        DJNZ  C3F1
        RET
