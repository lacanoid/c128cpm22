;=====================================================================
; accwin.inc - a desk accessory's window (INCLUDE it; accapi.inc)
;
; The accessory sets HIGH, WIDE and TCOL (the title's column), has WPOS
; (DW: row high, column low), TITLE, and SHOWW, which calls WBOX, draws the
; inside, then ATWEND. The attributes: "go easy on the color" (the user).
;=====================================================================
A_BOX   EQU   0Eh               ; text: grey
A_WFR   EQU   4Fh               ; the frame: a black line on white (the user)
A_TIT   EQU   4Fh               ; the title: reverse
A_NUM   EQU   0Fh
G_CLOSE EQU   0ADh

UPPER:  CP    'a'
        RET   C
        CP    'z'+1
        RET   NC
        SUB   20h
        RET

; WHIT - a button at H, L: D = the row in the window, E = the column (both
; can be outside: over HIGH, WIDE)
WHIT:   LD    DE,(WPOS)
        LD    A,L
        SUB   D
        LD    D,A
        LD    A,H
        SUB   E
        LD    E,A
        RET

; DRAG - the title bar follows the pointer until the button is up. E = the
; column in the window it was taken at. Only an outline moves (the user:
; "full window is too slow"); the window is drawn where it ends
DRAG:   LD    A,E
        LD    (DRGX),A
        LD    DE,(WPOS)
        LD    (DRGP),DE
        CALL  DROUT
DRG1:   CALL  ATWEVT
        CP    3
        JR    Z,DRG6
        CP    4
        JR    NZ,DRG1
        LD    A,(DRGX)          ; the new place, inside the screen
        LD    E,A
        LD    A,H
        SUB   E
        JR    NC,DRG2
        XOR   A
DRG2:   CP    80-WIDE+1
        JR    C,DRG3
        LD    A,80-WIDE
DRG3:   LD    E,A
        LD    A,L
        OR    A
        JR    NZ,DRG4
        INC   A                 ; (not over the menu bar)
DRG4:   CP    25-HIGH
        JR    C,DRG5
        LD    A,24-HIGH
DRG5:   LD    D,A
        LD    HL,(DRGP)
        OR    A
        SBC   HL,DE
        JR    Z,DRG1
        PUSH  DE
        CALL  DROUT
        POP   DE
        LD    (DRGP),DE
        CALL  DROUT
        JR    DRG1
DRG6:   CALL  DROUT
        LD    DE,(DRGP)
        LD    HL,(WPOS)
        OR    A
        SBC   HL,DE
        RET   Z
        LD    (WPOS),DE
        CALL  ATWBEG
        CALL  AVREST
        CALL  SHOWW
        JP    ATWEND
; DROUT - the outline at DRGP turned round
DROUT:  CALL  ATWBEG
        LD    DE,(DRGP)
        LD    BC,HIGH*256+WIDE
        LD    A,(AOUTL)
        CP    0C3h
        JR    NZ,DRO1
        CALL  AOUTL
        JP    ATWEND
DRO1:   LD    L,D               ; the text screen: HL = the first cell's attribute,
        LD    H,0               ; 0800h + row * 80 + column
        LD    D,H
        LD    B,H
        LD    C,L
        ADD   HL,HL
        ADD   HL,HL
        ADD   HL,BC
        ADD   HL,HL
        ADD   HL,HL
        ADD   HL,HL
        ADD   HL,HL
        ADD   HL,DE
        LD    DE,0800h
        ADD   HL,DE
        LD    B,WIDE            ; the first row
        LD    DE,1
        CALL  DRO2
        LD    DE,80-WIDE        ; the sides
        ADD   HL,DE
        LD    C,HIGH-2
DRO3:   LD    B,2
        LD    DE,WIDE-1
        CALL  DRO2
        LD    DE,80-2*(WIDE-1)
        ADD   HL,DE
        DEC   C
        JR    NZ,DRO3
        LD    B,WIDE            ; the last row
        LD    DE,1
        CALL  DRO2
        JP    ATWEND
DRO2:   PUSH  BC                ; B attributes from HL on, each DE further: reverse or
        CALL  DROAD             ; not any more
        IN    A,(C)
        XOR   40h
        PUSH  AF
        CALL  DROAD
        POP   AF
        OUT   (C),A
        POP   BC
        ADD   HL,DE
        DJNZ  DRO2
        RET
DROAD:  LD    A,18              ; the VDC's memory at HL: BC = its data register
        CALL  DROSL
        OUT   (C),H
        LD    A,19
        CALL  DROSL
        OUT   (C),L
        LD    A,31
DROSL:  LD    BC,0D600h
        OUT   (C),A
DROS1:  IN    A,(C)
        RLA
        JR    NC,DROS1
        INC   C
        RET
DRGP:   DW    0
DRGX:   DB    0

; WCLOSE - what was under the window back
WCLOSE: CALL  ATWBEG
        CALL  AVREST
        JP    ATWEND

; WBOX - the draw lock on, keep what is there, draw the empty window at
; WPOS; C = 1: no room (the lock is off then)
WBOX:   CALL  ATWBEG
        LD    DE,(WPOS)
        LD    BC,HIGH*256+WIDE
        CALL  AVSAVE
        JR    NC,WBX1
        CALL  ATWEND
        SCF
        RET
WBX1:   LD    A,1
        CALL  AFRAME
        LD    A,' '
        CALL  AFILL
        LD    A,A_WFR
        CALL  AATTR
        LD    DE,(WPOS)
        CALL  AVBOX
        LD    A,A_BOX           ; the inside
        CALL  AATTR
        LD    HL,(WPOS)
        LD    DE,101h
        ADD   HL,DE
        EX    DE,HL
        LD    BC,(HIGH-2)*256+WIDE-2
        CALL  AVBAR
        LD    A,A_TIT           ; the title bar
        CALL  AATTR
        LD    DE,(WPOS)
        LD    BC,1*256+WIDE
        CALL  AVBAR
        LD    DE,0*256+TCOL
        LD    HL,TITLE
        CALL  TEXT
        LD    A,A_NUM+80h       ; the close box: the corner, as a TWDESK
        CALL  AATTR             ; window's
        LD    DE,(WPOS)
        LD    A,G_CLOSE
        CALL  AVCELL
        LD    A,A_BOX
        CALL  AATTR
        OR    A
        RET

; TEXT - HL at row D, column E of the window; HL past its 0
TEXT:   PUSH  HL
        LD    HL,(WPOS)
        ADD   HL,DE
        EX    DE,HL
        POP   HL
        PUSH  HL
        CALL  AVTEXT
        POP   HL
TXT1:   LD    A,(HL)
        INC   HL
        OR    A
        JR    NZ,TXT1
        RET

; CELL - character A at row D, column E of the window; keeps BC, DE, HL
CELL:   PUSH  DE
        PUSH  HL
        LD    HL,(WPOS)
        ADD   HL,DE
        EX    DE,HL
        CALL  AVCELL
        POP   HL
        POP   DE
        RET
