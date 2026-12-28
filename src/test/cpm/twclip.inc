;=====================================================================
; twclip.inc - the clipboard, for TWIN programs (needs TWCM, CMV3)
;
; One text for all: what the mouse copies on the console (clip.z80), and what
; programs put here. It is in bank 0, "CLP", the text, 0, and stays there
; from program to program, until the power is off or a cold boot. A CR
; ends a line. The keys are ^K copy, ^V paste, ^Y cut (C= C, C= V, C= X with
; MODE MOUSE ON).
;=====================================================================
CLP22   EQU   0D500h            ; CP/M 2.2, 3 (clip.z80 CLH22, CLH30)
CLPM22  EQU   1788
CLP30   EQU   1100h
CLPM30  EQU   508

; CLPADR - HL = its place in bank 0, BC = at most the room there is
CLPADR: LD    A,(CMV3)
        OR    A
        LD    DE,CLP22
        LD    HL,CLPM22
        JR    Z,CLA1
        LD    DE,CLP30
        LD    HL,CLPM30
CLA1:   SBC   HL,BC             ; (no carry)
        EX    DE,HL
        RET   NC
        EX    DE,HL
        ADD   HL,BC
        LD    B,H
        LD    C,L
        EX    DE,HL
        RET

; CLPPUT - BC characters from HL to the clipboard (what does not fit is
; left out)
CLPPUT: PUSH  HL
        CALL  CLPADR
        EX    DE,HL
        PUSH  BC
        LD    HL,CLPSGN
        LD    BC,3*256+7
        CALL  CLPBLK
        POP   BC
        POP   HL
        LD    A,7
        CALL  CLPMOV
        LD    HL,CLPSGN+3       ; the 0
        LD    BC,1*256+7
        JR    CLPBLK

; CLPGET - at most BC characters of the clipboard to DE, and a 0; BC = how
; many, Z: none
CLPGET: PUSH  DE
        PUSH  BC
        CALL  CLPADR
        POP   DE                ; (BC, but not over the room)
        LD    DE,CLPTMP
        PUSH  BC
        LD    BC,3*256+8
        CALL  CLPBLK
        POP   BC
        POP   DE
        PUSH  HL
        LD    HL,(CLPTMP)
        LD    A,L
        CP    'C'
        JR    NZ,CLG2
        LD    A,H
        CP    'L'
        JR    NZ,CLG2
        LD    A,(CLPTMP+2)
        CP    'P'
CLG2:   POP   HL
        JR    Z,CLG3
        LD    BC,0              ; never used
CLG3:   PUSH  DE
        LD    A,8
        CALL  CLPMOV
        XOR   A
        LD    (DE),A
        POP   HL
        LD    BC,0
CLG4:   LD    A,(HL)
        OR    A
        JR    Z,CLG5
        INC   HL
        INC   BC
        JR    CLG4
CLG5:   LD    A,B
        OR    C
        RET

; CLPMOV - BC bytes from HL to DE, A = 7 to bank 0, 8 from there; DE, HL
; past them
CLPMOV: LD    (CLPFN),A
CLM2:   LD    A,B
        OR    C
        RET   Z
        PUSH  BC
        LD    A,B
        OR    A
        LD    A,128
        JR    NZ,CLM3
        CP    C
        JR    C,CLM3
        LD    A,C
CLM3:   LD    B,A
        LD    A,(CLPFN)
        LD    C,A
        LD    A,B
        CALL  CLPBLK
        POP   BC
        LD    L,A               ; BC - A
        LD    A,C
        SUB   L
        LD    C,A
        JR    NC,CLM4
        DEC   B
CLM4:   LD    HL,(CLPHL)
        JR    CLM2
; CLPBLK - B bytes by CONMODE C; HL, DE past them (HL in CLPHL too), A = B
CLPBLK: PUSH  BC
        PUSH  DE
        PUSH  HL
        CALL  TWCM
        POP   HL
        POP   DE
        POP   BC
        LD    C,B
        LD    B,0
        ADD   HL,BC
        LD    (CLPHL),HL
        EX    DE,HL
        ADD   HL,BC
        EX    DE,HL
        LD    A,C
        RET
CLPSGN: DB    "CLP",0
CLPFN:  DB    0
CLPHL:  DW    0
CLPTMP: DS    3
