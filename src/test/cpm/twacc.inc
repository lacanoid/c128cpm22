;=====================================================================
; twacc.inc - run a desk accessory from a TWIN program (accapi.inc)
;
; ACCRUN: HL = its name, 8+3. Looks on ACCDRV (1 = A:) in the current user area, 4 and
; 0 (sysopen.inc). A = 0: it ran; 1: not there; 2: not an accessory, too
; long, or no room for it here. The memory from ACCTAB to ACCEND must be
; free at that moment, and nothing in VSAVE.
; Needs FCB, BDOS, sysopen.inc, twin.z80, twshell.inc's hourglass, UNFOC.
;=====================================================================
        INCLUDE "accapi.inc"
ACCDRV: DB    1
ACCRUN: PUSH  HL
        LD    HL,(6)            ; the memory is there?
        LD    DE,ACCEND
        OR    A
        SBC   HL,DE
        POP   HL
        LD    A,2
        RET   C
        LD    DE,FCB
        LD    A,(ACCDRV)
        LD    (DE),A
        INC   DE
        LD    BC,11
        LDIR
        CALL  HGON
        CALL  SYSOPN
        JR    NZ,ACR0
        CALL  HGOFF
        LD    A,1
        RET
ACR0:
        LD    HL,ACCORG
ACR1:   PUSH  HL
        EX    DE,HL
        LD    C,26
        CALL  BDOS
        LD    DE,FCB
        LD    C,20
        CALL  BDOS
        POP   HL
        OR    A
        JR    NZ,ACR2
        LD    DE,128
        ADD   HL,DE
        LD    A,H
        CP    ACCEND/256
        JR    C,ACR1
        LD    HL,ACCORG         ; too long
        LD    (HL),H
ACR2:   LD    A,(SOUSR)         ; the user area as it was
        LD    E,A
        LD    C,32
        CALL  BDOS
        LD    A,(ACCORG)
        CP    0C3h
        JR    NZ,ACR9
        LD    HL,ACCORG+3
        LD    DE,ACCSIG
        LD    B,5
ACR3:   LD    A,(DE)
        CP    (HL)
        JR    NZ,ACR9
        INC   HL
        INC   DE
        DJNZ  ACR3
        LD    HL,ACCJPS
        LD    DE,ACCTAB
        LD    BC,ACCJPE-ACCJPS
        LDIR
        CALL  HGOFF             ; (the program put the hourglass on)
        LD    A,(TWFRM)         ; the program's, as they were
        PUSH  AF
        LD    HL,(TWCH)         ; (TWAT too)
        PUSH  HL
        PUSH  IX
        PUSH  IY
        CALL  UNFOC             ; the program's own window: not in front
        CALL  ACCORG
        POP   IY
        POP   IX
        POP   HL
        LD    (TWCH),HL
        POP   AF
        LD    (TWFRM),A
        XOR   A
        RET
ACR9:   CALL  HGOFF
        LD    A,2
        RET
ACCSIG: DB    "TWAC",ACCVER
ACCJPS: JP    TWBEG
        JP    TWEND
        JP    VBAR
        JP    VBOX
        JP    VTEXT
        JP    VCELL
        JP    VSAVE
        JP    VREST
        JP    TWEVNT
        JP    TWDLY
        JP    TWSND
        JP    ACCSAT
        JP    ACCSCH
        JP    ACCSFR
ACCJPE:
ACCSAT: LD    (TWAT),A
        RET
ACCSCH: LD    (TWCH),A
        RET
ACCSFR: LD    (TWFRM),A
        RET
