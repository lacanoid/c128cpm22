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
; column in the window it was taken at
DRAG:   LD    A,E
        LD    (DRGX),A
DRG1:   CALL  ATWEVT
        CP    3
        RET   Z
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
        LD    HL,(WPOS)
        OR    A
        SBC   HL,DE
        JR    Z,DRG1
        LD    (WPOS),DE
        CALL  ATWBEG
        CALL  AVREST
        CALL  SHOWW
        CALL  ATWEND
        JR    DRG1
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
