; float.inc - numbers with a point, for programs in HZ/M (float.hz; docs/LANGUAGE.md)
;
; Four bytes: the mantissa's low, middle and high byte, whose top bit is the sign (the mantissa's own, always 1, is
; left out); then the exponent + 128, 0: the number is 0. So the value is 0.1xxx (binary) * 2^(exponent - 128): seven
; digits, from 3E-39 to 1.7E38. The first number of each call takes the result.
; What cannot be (a number / 0, one too large) sets FERR and gives the largest number.
; Uses the second registers; our BIOS leaves them alone, also in its interrupts.
FERR:   DB    0
FPTR:   DW    0                 ; where the result goes
FEX:    DW    0                 ; its exponent, with room to run over
FSG:    DB    0                 ; its sign, 80h or 0
FA0:    DS    3                 ; the two numbers: mantissa
FAE:    DB    0                 ; exponent
FAS:    DB    0                 ; sign
FB0:    DS    3
FBE:    DB    0
FBS:    DB    0

; FTAKE - the number at HL to DE (mantissa with its top bit, exponent, sign)
FTAKE:  LDI
        LDI
        LD    A,(HL)
        INC   HL
        LD    C,A
        OR    80h
        LD    (DE),A
        INC   DE
        LD    A,(HL)
        LD    (DE),A
        INC   DE
        LD    A,C
        AND   80h
        LD    (DE),A
        RET
; FBOTH - HL and DE: the two numbers, taken; HL's place gets the result
FBOTH:  LD    (FPTR),HL
        PUSH  DE
        LD    DE,FA0
        CALL  FTAKE
        POP   HL
        LD    DE,FB0
        JR    FTAKE

; FNORM - the mantissa HL and HL' (32 bits; HL is the high half), FEX, FSG: made to begin with a 1, rounded, stored
FNORM:  LD    A,H
        OR    L
        JR    NZ,FNM1
        EXX                     ; the high half is 0: the low one goes there
        LD    A,H
        OR    L
        JR    Z,FZERO
        PUSH  HL
        LD    HL,0
        EXX
        POP   HL
        LD    DE,(FEX)
        PUSH  HL
        LD    HL,-16
        ADD   HL,DE
        LD    (FEX),HL
        POP   HL
FNM1:   LD    BC,(FEX)
FNM2:   BIT   7,H
        JR    NZ,FNM3
        EXX
        ADD   HL,HL
        EXX
        ADC   HL,HL
        DEC   BC
        JR    FNM2
FNM3:   EXX                     ; to 24 bits
        LD    DE,0080h
        ADD   HL,DE
        EXX
        JR    NC,FNM4
        INC   HL
        LD    A,H
        OR    L
        JR    NZ,FNM4
        LD    H,80h
        INC   BC
FNM4:   LD    A,B               ; the exponent: 1 to 255?
        OR    A
        JP    M,FZERO
        JR    NZ,FOVER
        LD    A,C
        OR    A
        JR    Z,FZERO
        EX    DE,HL             ; D, E, and H' for the lowest
        LD    HL,(FPTR)
        EXX
        LD    A,H
        EXX
        LD    (HL),A
        INC   HL
        LD    (HL),E
        INC   HL
        LD    A,(FSG)
        RES   7,D
        OR    D
        LD    (HL),A
        INC   HL
        LD    (HL),C
        RET
FZERO:  LD    HL,(FPTR)
        XOR   A
        LD    (HL),A
        INC   HL
        LD    (HL),A
        INC   HL
        LD    (HL),A
        INC   HL
        LD    (HL),A
        RET
FOVER:  LD    A,1
        LD    (FERR),A
        LD    HL,(FPTR)
        LD    (HL),0FFh
        INC   HL
        LD    (HL),0FFh
        INC   HL
        LD    A,(FSG)
        OR    7Fh
        LD    (HL),A
        INC   HL
        LD    (HL),0FFh
        RET

; FADD, FSUB - (HL) = (HL) + (DE), (HL) - (DE)
FSUB:   CALL  FBOTH
        LD    A,(FBS)
        XOR   80h
        LD    (FBS),A
        JR    FAD1
FADD:   CALL  FBOTH
FAD1:   LD    A,(FBE)
        OR    A
        RET   Z                 ; + 0: as it is
        LD    C,A
        LD    A,(FAE)
        OR    A
        JR    Z,FAD2
        CP    C
        JR    NC,FAD4
FAD2:   LD    HL,FA0            ; the larger exponent first
        LD    DE,FB0
        LD    B,5
FAD3:   LD    A,(DE)
        LD    C,(HL)
        LD    (HL),A
        LD    A,C
        LD    (DE),A
        INC   HL
        INC   DE
        DJNZ  FAD3
FAD4:   LD    A,(FAE)
        LD    L,A
        LD    H,0
        LD    (FEX),HL
        LD    A,(FAS)
        LD    (FSG),A
        EXX                     ; HL HL' the first, DE DE' the second
        LD    A,(FA0)
        LD    H,A
        LD    L,0
        LD    A,(FB0)
        LD    D,A
        LD    E,L
        EXX
        LD    HL,(FA0+1)
        LD    DE,(FB0+1)
        LD    A,(FBE)
        LD    C,A
        OR    A
        JR    Z,FAD9            ; (0 + a number: they changed places)
        LD    A,(FAE)
        SUB   C
        JR    Z,FAD6
        CP    26
        JR    NC,FAD9           ; too small to be seen
        LD    B,A
FAD5:   SRL   D
        RR    E
        EXX
        RR    D
        RR    E
        EXX
        DJNZ  FAD5
FAD6:   LD    A,(FAS)
        LD    C,A
        LD    A,(FBS)
        XOR   C
        JR    NZ,FAD8
        EXX
        ADD   HL,DE
        EXX
        ADC   HL,DE
        JR    NC,FAD9
        RR    H
        RR    L
        EXX
        RR    H
        RR    L
        EXX
        LD    DE,(FEX)
        INC   DE
        LD    (FEX),DE
        JR    FAD9
FAD8:   EXX
        OR    A
        SBC   HL,DE
        EXX
        SBC   HL,DE
        JR    NC,FAD9
        LD    A,(FSG)           ; it was the smaller one
        XOR   80h
        LD    (FSG),A
        EXX
        EX    DE,HL
        LD    HL,0
        OR    A
        SBC   HL,DE
        EXX
        EX    DE,HL
        LD    HL,0
        SBC   HL,DE
FAD9:   JP    FNORM

; FMUL - (HL) = (HL) * (DE)
FMUL:   CALL  FBOTH
        CALL  FSIGN
        LD    A,(FAE)
        LD    L,A
        LD    A,(FBE)
        LD    C,A
        OR    A
        JP    Z,FZERO
        LD    A,L
        OR    A
        JP    Z,FZERO
        LD    H,0
        LD    B,H
        ADD   HL,BC
        LD    BC,-128
        ADD   HL,BC
        LD    (FEX),HL
        LD    A,(FA0)           ; DE B, the one that is added
        LD    B,A
        LD    DE,(FA0+1)
        LD    HL,0              ; HL C, the sum
        LD    C,L
        LD    A,(FB0)
        CALL  FMU1
        LD    A,(FB0+1)
        CALL  FMU1
        LD    A,(FB0+2)
        CALL  FMU1
        LD    A,C               ; 32 bits: HL C and C', what fell out last
        EXX
        LD    H,A
        LD    L,C
        EXX
        JP    FNORM
FMU1:   EXX                     ; eight bits of it
        LD    C,A
        LD    B,8
FMU2:   SRL   C
        EXX
        JR    NC,FMU3
        LD    A,C
        ADD   A,B
        LD    C,A
        ADC   HL,DE
FMU3:   RR    H
        RR    L
        RR    C
        EXX
        JR    NC,FMU4
        SET   7,C
FMU4:   DJNZ  FMU2
        EXX
        RET
FSIGN:  LD    A,(FAS)
        LD    C,A
        LD    A,(FBS)
        XOR   C
        LD    (FSG),A
        RET

; FDIV - (HL) = (HL) / (DE)
FDIV:   CALL  FBOTH
        CALL  FSIGN
        LD    A,(FBE)
        OR    A
        JP    Z,FOVER
        LD    C,A
        LD    A,(FAE)
        OR    A
        JP    Z,FZERO
        LD    L,A
        LD    H,0
        LD    B,H
        SBC   HL,BC
        LD    BC,129
        ADD   HL,BC
        LD    (FEX),HL
        LD    A,(FA0)           ; HL C, what is left; DE B, the divisor
        LD    C,A
        LD    HL,(FA0+1)
        LD    A,(FB0)
        LD    B,A
        LD    DE,(FB0+1)
        XOR   A                 ; A: what is left has a 25th bit: the divisor is in it for sure
        EXX                     ; DE' HL', the quotient's 32 bits
        LD    B,32
FDV1:   EXX
        OR    A
        JR    NZ,FDV2
        LD    A,C
        SUB   B
        LD    C,A
        SBC   HL,DE
        JR    NC,FDV3
        LD    A,C               ; not in it
        ADD   A,B
        LD    C,A
        ADC   HL,DE
        SLA   C
        ADC   HL,HL
        SBC   A,A
        EXX
        OR    A                 ; a 0
        JR    FDV4
FDV2:   LD    A,C
        SUB   B
        LD    C,A
        SBC   HL,DE
FDV3:   SLA   C
        ADC   HL,HL
        SBC   A,A
        EXX
        SCF                     ; a 1
FDV4:   ADC   HL,HL
        EX    DE,HL
        ADC   HL,HL
        EX    DE,HL
        DJNZ  FDV1
FDV9:   PUSH  DE
        EXX
        POP   HL
        JP    FNORM

; FFROM - HL's number, with a sign, to (DE)
FFROM:  LD    (FPTR),DE
        LD    A,H
        AND   80h
        LD    (FSG),A
        JR    Z,FFR1
        EX    DE,HL
        LD    HL,0
        OR    A
        SBC   HL,DE
FFR1:   LD    A,H
        OR    L
        JP    Z,FZERO
        LD    DE,128+16
        LD    (FEX),DE
        EXX
        LD    HL,0
        EXX
        JP    FNORM
; FFLOOR - HL = the largest whole number not above (HL); -32768 and below, 32768 and above: that, FERR
FFLOOR: LD    DE,FA0
        CALL  FTAKE
        LD    HL,0
        LD    A,(FAE)
        OR    A
        RET   Z
        SUB   128
        JR    C,FFL1
        JR    Z,FFL1
        CP    16
        JR    NC,FFL5
        LD    B,A               ; its bits before the point come in from below
        LD    A,(FA0)
        LD    C,A
        LD    DE,(FA0+1)
FFL0:   SLA   C
        RL    E
        RL    D
        ADC   HL,HL
        DJNZ  FFL0
        LD    A,C
        OR    D
        OR    E
        JR    FFL2
FFL1:   LD    A,1               ; below 1
FFL2:   LD    C,A               ; not 0: there is something behind the point
        LD    A,(FAS)
        OR    A
        RET   Z
        LD    A,C
        OR    A
        JR    Z,FFL3
        INC   HL
FFL3:   EX    DE,HL
        LD    HL,0
        OR    A
        SBC   HL,DE
        RET
FFL5:   LD    A,1
        LD    (FERR),A
        LD    HL,32767
        LD    A,(FAS)
        OR    A
        RET   Z
        INC   HL
        RET
; FCMP - (HL) and (DE): A = 0 the same, 1 the first is larger, 0FFh smaller
FCMP:   LD    A,(DE)            ; the bytes alike?
        CP    (HL)
        JR    NZ,FCM1
        PUSH  HL
        PUSH  DE
        INC   HL
        INC   DE
        LD    A,(DE)
        CP    (HL)
        JR    NZ,FCM0
        INC   HL
        INC   DE
        LD    A,(DE)
        CP    (HL)
        JR    NZ,FCM0
        INC   HL
        INC   DE
        LD    A,(DE)
        CP    (HL)
FCM0:   POP   DE
        POP   HL
        LD    A,0
        RET   Z
FCM1:   PUSH  DE
        LD    DE,FA0
        CALL  FTAKE
        POP   HL
        LD    DE,FB0
        CALL  FTAKE
        LD    A,(FAE)           ; a 0's sign is +, and it is below all that are +
        LD    C,A
        LD    A,(FAS)
        LD    B,A
        LD    A,(FBS)
        CP    B
        JR    Z,FCM2
        LD    A,B               ; the one that is + is larger
        OR    A
        LD    A,1
        RET   Z
        LD    A,0FFh
        RET
FCM2:   LD    A,(FBE)           ; the same sign: compare exponent and mantissa
        CP    C
        JR    NZ,FCM3
        LD    A,C               ; (both 0)
        OR    A
        RET   Z
        LD    HL,(FA0+1)
        LD    DE,(FB0+1)
        EX    DE,HL
        OR    A
        SBC   HL,DE
        JR    NZ,FCM3
        LD    A,(FA0)
        LD    C,A
        LD    A,(FB0)
        CP    C
        LD    A,0
        RET   Z
        LD    A,(FB0)
        CP    C
FCM3:   LD    A,B               ; carry: the second is smaller in size
        JR    C,FCM4
        XOR   80h
FCM4:   OR    A
        LD    A,1
        RET   Z
        LD    A,0FFh
        RET
