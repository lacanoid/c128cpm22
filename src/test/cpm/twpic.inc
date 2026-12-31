; twpic.inc - VSUM: DE = the sum of a desktop's picture in the VDC's memory from HL
; on, PSUML bytes; the VDC's address is behind them (twstart.z80, twdesk.z80 SAVPIC)
VSUM:   CALL  VADR
        LD    BC,VDCA
        LD    A,31
        OUT   (C),A
        LD    HL,0
        LD    DE,(PSUML&0FFh)+((PSUML+0FFh)&0FF00h)
VSM1:   IN    A,(C)
        RLA
        JR    NC,VSM1
        INC   C
        IN    A,(C)
        DEC   C
        ADD   HL,HL
        JR    NC,VSM2
        INC   HL
VSM2:   ADD   A,L
        LD    L,A
        JR    NC,VSM3
        INC   H
VSM3:   DEC   E
        JR    NZ,VSM1
        DEC   D
        JR    NZ,VSM1
        EX    DE,HL
        RET
