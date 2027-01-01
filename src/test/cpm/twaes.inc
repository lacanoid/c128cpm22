;=====================================================================
; twaes.inc - TWIN's AES: windows, menus, alerts (docs/TWIN.md), shared
; by TWDEMO and TWDESK. INCLUDE it with TWSEC = the section wanted.
; The program has:
;   NWIN, WINS (8 bytes a window: row, column, height, width, open,
;   colour, title), ZORD (the order, back to front), UMARK (NWIN bytes)
;   WDRAW   draw window A (with FDRAW: its frame, by its kind)
;   DESKR   the desktop at row D, column E, B rows, C columns
;   FRINF, FRTP, FRTS   FDRAW: the info line's text; the vertical
;           thumb's first cell and its cells
;   MTAB, MTLEN, MTITS   its 4 menus; MMARK the items' check marks
;   MAIN    its event loop (DRAG goes back there)
;=====================================================================

        IF    TWSEC = 1
; DRAG - move window IX with the pointer until the button is up: an
; outline moves (what is under it saved and put back), the window is
; drawn where it ends
DRAG:   LD    A,H               ; where it was taken
        SUB   (IX+1)
        LD    (GRABX),A
        LD    D,(IX+0)
        LD    E,(IX+1)
        LD    (OUTP),DE
        CALL  OUTON
        LD    E,S_SWSH
        CALL  TWSND
DG1:    CALL  TWEVNT
        CP    EVUP
        JR    Z,DG3
        CP    EVMOVE
        JR    NZ,DG1
        LD    A,(GRABX)
        LD    B,A
        LD    A,H
        SUB   B
        LD    E,A
        LD    D,L
        LD    A,(HITW)
        CALL  WADDR
        CALL  WCLAMP
        LD    A,(TWKPT)         ; by keys: the pointer stays on the title
        OR    A
        JR    Z,DG2
        LD    A,(GRABX)
        ADD   A,E
        LD    H,A
        LD    L,D
        LD    (EVPOS),HL
DG2:    LD    HL,(OUTP)
        OR    A
        SBC   HL,DE
        JR    Z,DG1
        PUSH  DE
        CALL  OUTOFF
        POP   DE
        LD    (OUTP),DE
        CALL  OUTON
        JR    DG1
DG3:    CALL  OUTOFF
        LD    A,(HITW)
        CALL  WADDR
        LD    DE,(OUTP)
        CALL  WSET
        LD    E,S_CLICK         ; dropped: a thud (the swish took it)
        CALL  TWSND
        JP    MAIN

; OUTON - window IX's outline at OUTP; OUTOFF - away again
OUTON:  CALL  TWBEG
        LD    DE,(OUTP)
        LD    B,(IX+2)
        LD    C,(IX+3)
        CALL  VSAVE
        LD    A,0Fh
        LD    (TWAT),A
        CALL  VFRAME
        JP    TWEND
OUTOFF: CALL  TWBEG
        CALL  VREST
        JP    TWEND
        ENDIF

        IF    TWSEC = 2
;---------------------------------------------------------------------
; windows: records of 8 bytes (WINS): +0 row, +1 column, +2 height,
; +3 width, +4 open, +5 colour, +6 the title; ZORD the order, back to
; front
;---------------------------------------------------------------------
WADDR:  PUSH  DE                ; IX = window A's record
        ADD   A,A
        ADD   A,A
        ADD   A,A
        LD    E,A
        LD    D,0
        LD    IX,WINS
        ADD   IX,DE
        POP   DE
        RET

; GETTOP - A = the front window, FFh none; keeps all else
GETTOP: PUSH  BC
        PUSH  HL
        PUSH  IX
        LD    HL,ZORD+NWIN-1
        LD    B,NWIN
GT1:    LD    A,(HL)
        CALL  WADDR
        LD    A,(IX+4)
        OR    A
        JR    NZ,GT2
        DEC   HL
        DJNZ  GT1
        LD    A,0FFh
        JR    GT3
GT2:    LD    A,(HL)
GT3:    POP   IX
        POP   HL
        POP   BC
        RET

; RAISE - window A to the front. Only it and the one that was in front
; are drawn again (the user): nothing covers the front window, and
; the old one's frame turns single. Less drawing, less flicker.
RAISE:  LD    B,A
        CALL  GETTOP
        LD    (OLDTOP),A
        LD    A,B
        CALL  TOFRONT
; RAISED - OLDTOP, then the front window
; (the user: no clear-then-draw blink): the old one's frame only (its
; insides stay), the raised one drawn off the screen, then copied
RAISED: CALL  TWBEG
        CALL  GETTOP
        LD    B,A
        LD    A,(OLDTOP)
        CP    B
        JR    Z,RD1
        CP    0FFh
        JR    Z,RD1
        PUSH  BC
        LD    C,A
        LD    A,1
        LD    (WFONLY),A
        LD    A,C
        CALL  WDRAW
        XOR   A
        LD    (WFONLY),A
        POP   BC
RD1:    LD    A,B
        CP    0FFh
        JP    Z,TWEND
        LD    (RTOP),A
        CALL  TWOFF
        SBC   A,A               ; FFh: on the screen after all
        LD    (ROFF),A
        LD    A,(RTOP)
        CALL  WDRAW
        LD    A,(ROFF)
        OR    A
        JP    NZ,TWEND
        LD    A,(RTOP)
        CALL  WADDR
        LD    D,(IX+0)
        LD    E,(IX+1)
        LD    B,(IX+2)
        LD    C,(IX+3)
        CALL  TWBLIT
        JP    TWEND

; TOFRONT - window A to the end of ZORD
TOFRONT:
        LD    C,A
        LD    HL,ZORD
        LD    B,NWIN
TF1:    LD    A,(HL)
        CP    C
        JR    Z,TF2
        INC   HL
        DJNZ  TF1
        RET
TF2:    DEC   B
        JR    Z,TF4
TF3:    INC   HL
        LD    A,(HL)
        DEC   HL
        LD    (HL),A
        INC   HL
        DJNZ  TF3
TF4:    LD    (HL),C
        RET

; WOPEN - window A open, at the front; WCLOSE - window A (FFh: none)
; closed
WOPEN:  PUSH  AF
        CALL  GETTOP            ; (RAISED draws it again)
        LD    (OLDTOP),A
        POP   AF
        PUSH  AF
        CALL  WADDR
        LD    A,(IX+4)
        OR    A
        LD    (IX+4),1
        LD    E,S_OPEN
        JR    Z,WO1
        LD    E,S_CLICK
WO1:    CALL  TWSND
        POP   AF
        CALL  TOFRONT
        JP    RAISED
WCLOSE: CP    0FFh
        RET   Z
        CALL  WADDR
        LD    (IX+4),0
        LD    E,S_CLOSE
        CALL  TWSND
        CALL  URSET             ; where it was: uncovered
        JP    UNCOV

; NEXTW - the backmost open window to the front
NEXTW:  CALL  GETTOP
        LD    C,A
        LD    HL,ZORD
        LD    B,NWIN
NW1:    LD    A,(HL)
        CALL  WADDR
        LD    A,(IX+4)
        OR    A
        JR    Z,NW2
        LD    A,(HL)
        CP    C
        RET   Z                 ; only the front one is open
        JR    WOPEN
NW2:    INC   HL
        DJNZ  NW1
        RET

; WSET - window IX to row D, column E (signed: kept on the screen);
; C = 1 if it moved (then all is drawn again). WCLAMP: D, E kept on
; the screen only.
WSET:   CALL  WCLAMP
        LD    A,D
        CP    (IX+0)
        JR    NZ,WS6
        LD    A,E
        CP    (IX+1)
        RET   Z                 ; (C = 0)
WS6:    CALL  URSET             ; where it was: uncovered
        LD    (IX+0),D
        LD    (IX+1),E
        CALL  UNCOV
        SCF
        RET

; URSET - UR = window IX's rectangle (row, column, height, width)
URSET:  PUSH  DE
        PUSH  HL
        PUSH  IX
        POP   HL
        LD    DE,UR
        LDI
        LDI
        LDI
        LDI
        POP   HL
        POP   DE
        RET

; UNCOV - draw again only what UR showed (the user: no whole-screen
; redraw): the desktop there, then in ZORD order the open windows
; over it, the front one (its frame may have turned double), and any
; window over one of those (it would be painted over)
UNCOV:  CALL  TWBEG
        CALL  TWOFF             ; drawn off the screen, copied at the end
        SBC   A,A
        LD    (ROFF),A
        LD    A,(UR)
        LD    D,A
        LD    A,(UR+1)
        LD    E,A
        LD    A,(UR+2)
        LD    B,A
        LD    A,(UR+3)
        LD    C,A
        CALL  DESKR
        CALL  GETTOP
        LD    C,A               ; C = the front one
        LD    HL,ZORD           ; marks: over UR, or the front one
        LD    DE,UMARK
        LD    B,NWIN
UC1:    XOR   A
        LD    (DE),A
        LD    A,(HL)
        CALL  WADDR
        LD    A,(IX+4)
        OR    A
        JR    Z,UC3
        LD    A,(HL)
        CP    C
        JR    Z,UC2
        PUSH  HL
        LD    HL,UR
        CALL  INTSC
        POP   HL
        JR    NC,UC3
UC2:    LD    A,1
        LD    (DE),A
UC3:    INC   HL
        INC   DE
        DJNZ  UC1
        LD    B,0               ; B = i: a marked window marks those
UC4:    LD    HL,UMARK          ; over it that overlap it
        LD    E,B
        LD    D,0
        ADD   HL,DE
        LD    A,(HL)
        OR    A
        JR    Z,UC7
        LD    HL,ZORD
        ADD   HL,DE
        LD    A,(HL)
        CALL  WADDR
        PUSH  IX
        POP   HL                ; HL = its rectangle
        LD    C,B               ; C = j
UC5:    INC   C
        LD    A,C
        CP    NWIN
        JR    NC,UC7
        PUSH  HL
        LD    HL,ZORD
        LD    E,C
        ADD   HL,DE
        LD    A,(HL)
        POP   HL
        CALL  WADDR
        LD    A,(IX+4)
        OR    A
        JR    Z,UC5
        CALL  INTSC
        JR    NC,UC5
        PUSH  HL
        LD    HL,UMARK
        LD    E,C
        ADD   HL,DE
        LD    (HL),1
        POP   HL
        JR    UC5
UC7:    INC   B
        LD    A,B
        CP    NWIN
        JR    C,UC4
        LD    HL,ZORD           ; draw the marked ones, back to front
        LD    DE,UMARK
        LD    B,NWIN
UC8:    LD    A,(DE)
        OR    A
        JR    Z,UC9
        LD    A,(HL)
        PUSH  BC
        PUSH  DE
        PUSH  HL
        CALL  WDRAW
        POP   HL
        POP   DE
        POP   BC
UC9:    INC   HL
        INC   DE
        DJNZ  UC8
        LD    A,(ROFF)
        OR    A
        JP    NZ,TWEND
        LD    DE,0100h          ; rows 1-23 back (unchanged cells too:
        LD    B,23              ; they show no change)
        LD    A,(TWNC)
        LD    C,A
        CALL  TWBLIT
        JP    TWEND

; INTSC - C (flag) = window IX overlaps the rectangle at HL (row,
; column, height, width); keeps all but A and the flags
INTSC:  LD    A,(IX+0)          ; HL row < IX row + height
        ADD   A,(IX+2)
        CP    (HL)
        JR    Z,IN0
        JR    C,IN0
        PUSH  HL
        LD    A,(HL)            ; IX row < HL row + height
        INC   HL
        INC   HL
        ADD   A,(HL)
        DEC   HL                ; HL -> column
        CP    (IX+0)
        JR    Z,IN1
        JR    C,IN1
        LD    A,(IX+1)          ; HL column < IX column + width
        ADD   A,(IX+3)
        CP    (HL)
        JR    Z,IN1
        JR    C,IN1
        LD    A,(HL)            ; IX column < HL column + width
        INC   HL
        INC   HL
        ADD   A,(HL)
        CP    (IX+1)
        JR    Z,IN1
        JR    C,IN1
        POP   HL
        SCF
        RET
IN1:    POP   HL
IN0:    OR    A
        RET
        ENDIF

        IF    TWSEC = 3
WCLAMP: LD    A,D
        BIT   7,A
        JR    Z,WS1
        XOR   A
WS1:    OR    A
        JR    NZ,WS2
        INC   A                 ; row 1 at the least
WS2:    LD    D,A
        LD    A,24              ; 24 - height at the most
        SUB   (IX+2)
        CP    D
        JR    NC,WS3
        LD    D,A
WS3:    LD    A,E
        BIT   7,A
        JR    Z,WS4
        XOR   A
WS4:    LD    E,A
        LD    A,(TWNC)
        SUB   (IX+3)
        CP    E
        RET   NC
        LD    E,A
        RET

; WHIT - the front-most open window under H = column, L = row: C = 0,
; A = it, IX = its record; C = 1 none
WHIT:   LD    DE,ZORD+NWIN-1
        LD    B,NWIN
WH1:    LD    A,(DE)
        CALL  WADDR
        LD    A,(IX+4)
        OR    A
        JR    Z,WH2
        LD    A,L               ; row - top < height?
        SUB   (IX+0)
        JR    C,WH2
        CP    (IX+2)
        JR    NC,WH2
        LD    A,H
        SUB   (IX+1)
        JR    C,WH2
        CP    (IX+3)
        JR    NC,WH2
        LD    A,(DE)
        OR    A
        RET
WH2:    DEC   DE
        DJNZ  WH1
        SCF
        RET
        ENDIF

        IF    TWSEC = 4
;---------------------------------------------------------------------
; DRAWALL - the menu bar, the desktop, the windows, the status line
;---------------------------------------------------------------------
DRAWALL:
        CALL  TWBEG
        CALL  BAR
        LD    DE,0100h          ; the desktop
        LD    BC,23*256+80
        CALL  DESKR
        LD    HL,ZORD
        LD    B,NWIN
DW1:    LD    A,(HL)
        PUSH  BC
        PUSH  HL
        CALL  WDRAW
        POP   HL
        POP   BC
        INC   HL
        DJNZ  DW1
        LD    A,A_STAT          ; the status line
        LD    (TWAT),A
        LD    A,' '
        LD    (TWCH),A
        LD    HL,MSTAT
STLIN:  LD    DE,1800h
        LD    BC,0100h+80
        CALL  VBAR
        CALL  VTEXT
        JP    TWEND

; TBYTE - A = byte A of the table at HL
TBYTE:  ADD   A,L
        LD    L,A
        JR    NC,TB1
        INC   H
TB1:    LD    A,(HL)
        RET

; BAR - the menu bar, all titles plain
BAR:    LD    A,A_BAR
        LD    (TWAT),A
        LD    A,' '
        LD    (TWCH),A
        LD    DE,0
        LD    BC,0100h+80
        CALL  VBAR
        LD    A,0
BR1:    PUSH  AF
        LD    C,A_BAR
        CALL  MTITLE
        POP   AF
        INC   A
        CP    4
        JR    NZ,BR1
        LD    DE,0039h          ; the name and version, the clock
        LD    A,A_BAR
        LD    (TWAT),A
        LD    HL,MNAME
        CALL  VTEXT
        LD    A,(0007h)         ; the memory a program has, in K (the user)
        DEC   A
        RRCA
        RRCA
        AND   3Fh
        LD    HL,MMEMK
        LD    (HL),'0'-1
BRM1:   INC   (HL)
        SUB   10
        JR    NC,BRM1
        ADD   A,'0'+10
        INC   HL
        LD    (HL),A
        DEC   HL
        LD    DE,002Dh
        CALL  VTEXT
        XOR   A
        LD    (LSEC),A
        JP    BARCK1

MMEMK:  DB    "00K free",0

; BARCLK - the clock on the bar, when a second went by
BARCLK: LD    BC,TOD10+1
        IN    A,(C)
        LD    HL,LSEC
        CP    (HL)
        RET   Z
        CALL  TWBEG
        CALL  BARCK1
        JP    TWEND
BARCK1: LD    A,(TWTIME)        ; (no clock wanted)
        OR    A
        RET   Z
        LD    BC,TOD10+3        ; hours (they hold the rest), minutes,
        IN    A,(C)             ; seconds, tenths; BCD
        JP    P,BCK1
        AND   7Fh               ; PM: + 12, but 12 is noon
        CP    12h
        JR    Z,BCK2
        ADD   A,12h
        DAA
        JR    BCK2
BCK1:   CP    12h
        JR    NZ,BCK2
        XOR   A
BCK2:   LD    HL,NBUF
        CALL  BCD2
        LD    (HL),':'
        INC   HL
        DEC   C
        IN    A,(C)
        CALL  BCD2
        LD    (HL),':'
        INC   HL
        DEC   C
        IN    A,(C)
        LD    (LSEC),A
        CALL  BCD2
        LD    (HL),0
        DEC   C
        IN    A,(C)
        LD    A,A_BAR
        LD    (TWAT),A
        LD    DE,0047h
        LD    HL,NBUF
        JP    VTEXT
        ENDIF

        IF    TWSEC = 5
; STRLEN - A = the length of the string at HL
STRLEN: PUSH  HL
        PUSH  BC
        LD    B,0
SL1:    LD    A,(HL)
        OR    A
        JR    Z,SL2
        INC   HL
        INC   B
        JR    SL1
SL2:    LD    A,B
        POP   BC
        POP   HL
        RET
        ENDIF

        IF    TWSEC = 6
;---------------------------------------------------------------------
; menus: MTAB records of 5 bytes: bar column, items, width, the items'
; strings (0 each; "-" a line)
;---------------------------------------------------------------------
MREC:   LD    HL,MTAB           ; HL = menu A's record
        LD    B,A
        ADD   A,A
        ADD   A,A
        ADD   A,B
        LD    B,0
        LD    C,A
        ADD   HL,BC
        RET

; MTITLE - menu A's title on the bar in attribute C
MTITLE: PUSH  AF
        LD    A,C
        LD    (TWAT),A
        POP   AF
        PUSH  AF
        CALL  MREC
        LD    E,(HL)
        LD    D,0
        POP   AF
        LD    HL,MTITS
        OR    A
        JR    Z,MT2
        LD    B,A
MT1:    CALL  SKIPS
        DJNZ  MT1
MT2:    JP    VTEXT

; SKIPS - HL past the string there
SKIPS:  LD    A,(HL)
        INC   HL
        OR    A
        JR    NZ,SKIPS
        RET

; BARHIT - the menu under column H: A, C = 0; C = 1 none
BARHIT: LD    D,H
        LD    C,0
BH1:    LD    A,C
        PUSH  BC
        CALL  MREC
        POP   BC
        LD    A,D
        SUB   (HL)
        JR    C,BH2
        PUSH  AF
        LD    A,C
        LD    HL,MTLEN
        CALL  TBYTE
        LD    B,A
        POP   AF
        CP    B
        JR    NC,BH2
        LD    A,C
        OR    A
        RET
BH2:    INC   C
        LD    A,C
        CP    4
        JR    NZ,BH1
        SCF
        RET

; MOPEN - menu MCUR down (its title lit, what is under it kept)
MOPEN:  CALL  TWBEG
        LD    A,(MCUR)
        LD    C,A_HIL
        CALL  MTITLE
        CALL  MGEO
        CALL  VSAVE
        LD    A,A_BAR
        LD    (TWAT),A
        CALL  VBOX
        CALL  MITEMS
        JP    TWEND

; MGEO - D, E, B, C = menu MCUR's box; MITW = its width, MITN items,
; MITS its strings
MGEO:   LD    A,(MCUR)
        CALL  MREC
        LD    E,(HL)
        INC   HL
        LD    A,(HL)
        LD    (MITN),A
        ADD   A,2
        LD    B,A
        INC   HL
        LD    A,(HL)
        LD    (MITW),A
        ADD   A,2
        LD    C,A
        INC   HL
        LD    A,(HL)
        INC   HL
        LD    H,(HL)
        LD    L,A
        LD    (MITS),HL
        LD    D,1
        RET

; MITEMS - menu MCUR's items, MSEL lit
MITEMS: CALL  MGEO
        LD    HL,(MITS)
        LD    D,2
        LD    C,0               ; the item
MI1:    PUSH  BC
        LD    A,(MFLT)          ; only MOLD and MSEL (MNTWO)?
        OR    A
        JR    Z,MI1B
        LD    A,(MOLD)
        CP    C
        JR    Z,MI1B
        LD    A,(MSEL)
        CP    C
        JR    Z,MI1B
        CALL  SKIPS
        JP    MI5
MI1B:   LD    A,(HL)
        CP    '-'
        JR    NZ,MI2
        INC   HL                ; a line: |- --- -|
        INC   HL
        PUSH  HL
        LD    A,A_BAR
        LD    (TWAT),A
        CALL  VPOS
        LD    A,(MITW)
        ADD   A,2
        LD    C,A
        PUSH  HL
        LD    HL,0B01h
        LD    A,0Ah
        CALL  VSETR
        POP   HL
        CALL  VROW
        POP   HL
        JR    MI5
MI2:    LD    A,(MSEL)
        CP    C
        LD    A,A_BAR
        JR    NZ,MI3
        LD    A,A_HIL
MI3:    LD    (TWAT),A
        LD    A,(MFLT)          ; only the selection moved: its
        OR    A                 ; attributes, the characters stay
        JR    NZ,MIA
        PUSH  DE
        INC   E
        LD    A,' '
        LD    (TWCH),A
        LD    A,(MITW)
        LD    C,A
        LD    B,1
        CALL  VBAR
        POP   DE
        POP   BC
        PUSH  BC
        PUSH  DE
        LD    A,C               ; a check mark?
        CALL  MMARK
        JR    NZ,MI4
        INC   E
        LD    A,(TWAT)
        PUSH  AF
        OR    80h
        LD    (TWAT),A
        LD    A,44h
        CALL  VCELL
        POP   AF
        LD    (TWAT),A
        DEC   E
MI4:    INC   E
        INC   E
        CALL  VTEXT
        POP   DE
        JR    MI5
MIA:    PUSH  DE                ; (the user: the inverse flag only)
        INC   E
        PUSH  HL
        CALL  VPOS
        CALL  VATR
        LD    A,(MITW)
        LD    B,A
        LD    A,(TWAT)
        CALL  VFILL
        LD    A,C               ; a check mark: font 3 there
        CALL  MMARK
        JR    NZ,MIA1
        LD    A,(TWAT)          ; (the mark is the first cell)
        OR    80h
        LD    B,1
        CALL  VFILL
MIA1:   POP   HL
        POP   DE
        CALL  SKIPS
MI5:    POP   BC
        INC   D
        INC   C
        LD    A,(MITN)
        CP    C
        JP    NZ,MI1
        RET

; MNTWO - MSEL = A, the old one in MOLD; MITEMS draws only those two
MNTWO:  LD    B,A
        LD    A,(MSEL)
        LD    (MOLD),A
        LD    A,B
        LD    (MSEL),A
        LD    A,1
        LD    (MFLT),A
        RET
        ENDIF

        IF    TWSEC = 7
; MCLOSE - menu MCUR up again
MCLOSE: LD    A,(MSEL)          ; the item lit: lit again at the next
        CP    0FFh              ; open from the keyboard (the user)
        JR    Z,MCL1
        LD    B,A
        LD    A,(MCUR)
        LD    HL,MLAST
        ADD   A,L
        LD    L,A
        JR    NC,MCL0
        INC   H
MCL0:   LD    (HL),B
MCL1:   CALL  TWBEG
        CALL  VREST
        LD    A,(MCUR)
        LD    C,A_BAR
        CALL  MTITLE
        JP    TWEND

; MITEM - the item string C of menu MCUR: HL; Z if it is a line
MITEM:  LD    HL,(MITS)
        LD    A,C
        OR    A
        JR    Z,MIT2
        LD    B,A
MIT1:   CALL  SKIPS
        DJNZ  MIT1
MIT2:   LD    A,(HL)
        CP    '-'
        RET

; MENU - menu A, until an item is chosen: A = the menu, C = the item;
; C = FFh none. MKBD <> 0: opened from the keyboard (the first item
; lit, or the one lit when it was last closed)
MENU:   LD    (MCUR),A
        LD    A,0FFh
        LD    (MSEL),A
        LD    A,(MKBD)
        OR    A
        CALL  NZ,MLSEL
MN0:    CALL  MOPEN
        LD    E,S_TICK
        CALL  TWSND
MNL:    CALL  TWEVNT
        LD    (LASTEV),A
        CP    EVKEY
        JP    Z,MNKEY
        CP    EVTIME
        JR    Z,MNL
        LD    A,L               ; the pointer: in the items?
        SUB   2
        JR    C,MNOUT
        LD    C,A
        LD    A,(MITN)
        DEC   A
        CP    C
        JR    C,MNOUT
        PUSH  BC                ; (MGEO changes HL: the pointer)
        PUSH  HL
        CALL  MGEO
        POP   HL
        POP   BC
        LD    A,H
        SUB   E
        JR    C,MNOUT
        DEC   A
        JR    Z,MNOUT
        LD    B,A
        LD    A,(MITW)
        CP    B
        JR    C,MNOUT
        JR    Z,MNOUT
        PUSH  BC
        PUSH  HL
        CALL  MITEM
        POP   HL
        POP   BC
        JR    Z,MNOUT
        LD    A,(LASTEV)        ; on item C: a button chooses it
        CP    EVMOVE
        JR    Z,MN1
        JP    MNCH
MN1:    LD    A,(MSEL)
        CP    C
        JR    Z,MNL
        LD    A,C
        CALL  MNSEL
        JR    MNL
MNOUT:  LD    A,L                ; not on an item
        OR    A
        JR    NZ,MNO2
        CALL  BARHIT            ; on the bar: another menu?
        JR    C,MNO2
        LD    C,A
        LD    A,(MCUR)
        CP    C
        JR    Z,MNO1
        PUSH  BC
        CALL  MCLOSE
        POP   BC
        LD    A,C
        LD    (MCUR),A
        LD    A,0FFh
        LD    (MSEL),A
        JR    MN0
MNO1:   LD    A,(LASTEV)        ; its own title: a press closes it
        CP    EVDOWN
        JR    Z,MNNONE
        JR    MNL
MNO2:   LD    A,(LASTEV)
        CP    EVDOWN
        JR    Z,MNNONE
        LD    A,(MSEL)          ; nothing lit
        CP    0FFh
        JP    Z,MNL
        LD    A,0FFh
        CALL  MNSEL
        JP    MNL
MNNONE: CALL  MCLOSE
        LD    E,S_CLOSE         ; closed, nothing chosen
        CALL  TWSND
        LD    C,0FFh
        RET

MNKEY:  LD    A,C
        CP    1Bh
        JR    Z,MNNONE
        CP    ' '               ; SPACE as RETURN
        JR    Z,MK0
        CP    09h               ; TAB: the next menu, as right
        JR    NZ,MK0B
        LD    A,04h
MK0B:   CP    0Dh
        JR    NZ,MK1
MK0:
        LD    A,(MSEL)
        LD    C,A
        CP    0FFh
        JP    NZ,MNCH
        JP    MNL
MK1:    CP    05h               ; up
        JR    NZ,MK3
        LD    A,(MSEL)
        CP    0FFh
        JR    NZ,MK2
        XOR   A
MK2:    OR    A
        JR    NZ,MK2B
        LD    A,(MITN)
MK2B:   DEC   A
        LD    C,A
        CALL  MITEM
        LD    A,C
        JR    Z,MK2
        CALL  MNSEL
        JP    MNL
MK3:    CP    18h               ; down
        JR    NZ,MK5
        LD    A,(MSEL)
MK4:    INC   A
        LD    HL,MITN
        CP    (HL)
        JR    C,MK4B
        XOR   A
MK4B:   LD    C,A
        CALL  MITEM
        LD    A,C
        JR    Z,MK4
        CALL  MNSEL
        JP    MNL
MK5:    LD    B,1               ; right, left: the next menu
        CP    04h
        JR    Z,MK6
        LD    B,3
        CP    13h
        JR    NZ,MK7
MK6:    PUSH  BC
        CALL  MCLOSE
        POP   BC
        LD    A,(MCUR)
        ADD   A,B
        AND   3
        LD    (MCUR),A
        CALL  MLSEL
        JP    MN0

; MLSEL - MSEL = the item of menu MCUR lit when it was last closed
MLSEL:  LD    A,(MCUR)
        LD    HL,MLAST
        CALL  TBYTE
        LD    (MSEL),A
        RET
MK7:    CALL  UPPER             ; a letter: the item it starts
        LD    E,A
        LD    C,0
MK8:    PUSH  BC
        PUSH  DE
        CALL  MITEM
        POP   DE
        POP   BC
        JR    Z,MK9
        LD    A,(HL)
        CALL  UPPER
        CP    E
        JR    Z,MNCH
MK9:    INC   C
        LD    A,(MITN)
        CP    C
        JR    NZ,MK8
        LD    E,S_BOING         ; no item starts with it
        CALL  TWSND
        JP    MNL

MNCH:   LD    A,C               ; item C chosen
        CALL  MNTWO
        CALL  TWBEG
        CALL  MITEMS
        CALL  TWEND
        XOR   A
        LD    (MFLT),A
        LD    E,S_CLICK
        CALL  TWSND
        LD    A,1
        CALL  TWDLY
        CALL  MCLOSE
        LD    A,(MSEL)
        LD    C,A
        LD    A,(MCUR)
        RET

; MNSEL - item A lit (FFh none), with a tick; only the item that was
; lit and this one drawn again (the pointer is off while TWIN draws)
MNSEL:  CALL  MNTWO
        CALL  TWBEG
        CALL  MITEMS
        CALL  TWEND
        XOR   A
        LD    (MFLT),A
        LD    E,S_TICK
        JP    TWSND
        ENDIF

        IF    TWSEC = 8
; FDRAW - a window's frame from its kind A, the Atari ST's way (GEM's
; window parts; docs/TWIN.md "Window kinds"): bit 0 title, 1 close, 2
; full, 3 move, 4 info line, 5 size, 6 vertical, 7 horizontal scroll
; bar. Title HL (0: none), row D, column E, B rows, C columns, TWAT's
; colour, the edge frame (TWFRM 3); FRACT <> 0: the front window. As GEM, a window
; not in front shows its frame, title and info line only. Close and
; full are the top corners, size the bottom right one, the front
; one's title bar a 1/8 halftone (G_MOVE), white and inverted, its title
; black on white; the others' white on black, no halftone;
; the others' plain bars,
; the scroll bars in the right column and the bottom row (from the
; left corner): boxed arrows, a shaded track, a solid
; thumb. (For the AES's window manager; vertical needs B >= 6,
; horizontal C >= 8.)
FDRAW:  LD    (FRK),A
        LD    (FRT),HL
        LD    A,D
        LD    (FRR),A
        LD    A,E
        LD    (FRC),A
        LD    A,B
        LD    (FRH),A
        LD    A,C
        LD    (FRW),A
        LD    A,3               ; GEM's frames: thin, at the edges
        LD    (TWFRM),A
        LD    A,(WFONLY)        ; (the frame only: the insides stay)
        OR    A
        JR    NZ,FDF
        CALL  VBOX
        JR    FDG
FDF:    CALL  VFRAME
FDG:
        LD    A,(FRK)           ; a title bar (title or move): lines top
        AND   09h               ; and bottom, the front one's lined to
        JR    Z,FD0             ; the corners (close and full go there)
        LD    A,(TWAT)
        PUSH  AF
        OR    80h
        LD    (TWAT),A
        LD    A,8Fh             ; the others': white lines on black
        LD    (TWAT),A          ; (the user)
        LD    HL,G_BARL*256+G_BAR
        LD    A,G_BARR
        LD    B,A
        LD    A,(FRACT)
        OR    A
        LD    A,B
        JR    Z,FD0B
        LD    HL,G_MOVL*256+G_MOVE
        LD    A,0CFh            ; the front one's: white, inverted (the
        LD    (TWAT),A          ; user; not its close and full boxes)
        LD    A,G_MOVR
FD0B:   CALL  VSETR
        CALL  FRTOP
        CALL  VPOS
        LD    A,(FRW)
        LD    C,A
        CALL  VROW
        POP   AF
        LD    (TWAT),A
FD0:    LD    HL,(FRT)          ; the title, in the middle, plain
        LD    A,H
        OR    L
        JR    Z,FD1
        CALL  STRLEN
        LD    B,A
        LD    A,(FRW)
        SUB   B
        SRL   A
        LD    B,A
        CALL  FRTOP
        LD    A,E
        ADD   A,B
        LD    E,A
        LD    A,(TWAT)          ; the front one's inverted too
        PUSH  AF
        LD    C,A
        LD    A,(FRACT)
        OR    A
        LD    A,0Fh             ; white on black, the front one's
        JR    Z,FD0T            ; black on white (the user)
        LD    A,4Fh
FD0T:   LD    (TWAT),A
        CALL  VTEXT
        POP   AF
        LD    (TWAT),A
FD1:    LD    A,(FRK)           ; the info line: the first inside row
        BIT   4,A
        JR    Z,FD2
        CALL  FRTOP
        INC   D
        INC   E
        INC   E
        LD    HL,(FRINF)
        CALL  VTEXT
FD2:    LD    A,(FRACT)         ; the rest: the front one only
        OR    A
        RET   Z
        LD    A,(FRK)           ; close: the top left corner
        BIT   1,A
        JR    Z,FD3
        CALL  FRTOP
        LD    A,G_CLOSE
        CALL  GCELL
FD3:    LD    A,(FRK)           ; full: the top right corner
        BIT   2,A
        JR    Z,FD4
        CALL  FRTOP
        LD    A,(FRW)
        ADD   A,E
        DEC   A
        LD    E,A
        LD    A,G_FULL
        CALL  GCELL
FD4:    LD    A,(FRK)           ; vertical: the right column, below
        BIT   6,A               ; the title (beside the info line: the user)
        JR    Z,FD5
        CALL  FRTOP
        LD    A,(FRW)
        ADD   A,E
        DEC   A
        LD    E,A
        INC   D
        LD    A,(FRH)
        SUB   4
        LD    B,A
FD4A:   LD    A,(FRK)           ; no size box, no horizontal bar: down
        AND   0A0h              ; to the bottom corner
        JR    NZ,FD4B
        INC   B
FD4B:   LD    A,G_AUP
        CALL  GCELL
        LD    C,0
FD4L:   INC   D
        LD    HL,(FRTP)         ; the thumb: FRTS cells from FRTP
        LD    A,C
        SUB   L
        CP    H
        LD    A,G_BLK
        JR    C,FD4T
        LD    A,G_SH2
FD4T:   CALL  GCELL
        INC   C
        DJNZ  FD4L
        INC   D
        LD    A,G_ADN
        CALL  GCELL
FD5:    LD    A,(FRK)           ; horizontal: the bottom row
        BIT   7,A
        JR    Z,FD6
        CALL  FRTOP             ; (from the left corner: the user)
        LD    A,(FRH)
        ADD   A,D
        DEC   A
        LD    D,A
        LD    A,G_ALF
        CALL  GCELL
        LD    A,(FRK)           ; no size box, no vertical bar: to the
        AND   60h               ; right corner
        LD    A,(FRW)
        JR    NZ,FD5A
        INC   A
FD5A:   SUB   3
        LD    B,A
        LD    C,0
FD5L:   INC   E
        LD    A,C               ; the thumb: the first four cells
        CP    4
        LD    A,G_BLK
        JR    C,FD5T
        LD    A,G_SH2
FD5T:   CALL  GCELL
        INC   C
        DJNZ  FD5L
        INC   E
        LD    A,G_ART
        CALL  GCELL
FD6:    LD    A,(FRK)           ; size: the bottom right corner
        BIT   5,A
        RET   Z
        CALL  FRTOP
        LD    A,(FRH)
        ADD   A,D
        DEC   A
        LD    D,A
        LD    A,(FRW)
        ADD   A,E
        DEC   A
        LD    E,A
        LD    A,G_SIZE
        JP    GCELL
FRTOP:  LD    A,(FRR)
        LD    D,A
        LD    A,(FRC)
        LD    E,A
        RET
; GCELL - glyph A (font 3) at D, E in TWAT's colour; keeps BC, DE, HL
GCELL:  PUSH  HL
        LD    H,A
        LD    A,(TWAT)
        PUSH  AF
        OR    80h
        LD    (TWAT),A
        LD    A,H
        CALL  VCELL
        POP   AF
        LD    (TWAT),A
        POP   HL
        RET
        ENDIF

        IF    TWSEC = 9
; ALBTN - the alert's buttons at ALROW, ALCOL, ALSEL lit
ALBTN:  LD    A,(ALROW)
        LD    D,A
        LD    A,(ALCOL)
        LD    E,A
        LD    A,(ALSEL)
        OR    A
        LD    A,A_HIL
        JR    Z,ALB1
        LD    A,A_BAR
ALB1:   LD    (TWAT),A
        LD    HL,BOK
        CALL  VTEXT
        LD    A,(ALBUT)
        DEC   A
        RET   Z
        INC   E
        INC   E
        LD    A,(ALSEL)
        OR    A
        LD    A,A_BAR
        JR    Z,ALB2
        LD    A,A_HIL
ALB2:   LD    (TWAT),A
        LD    HL,BCANC
        JP    VTEXT
        ENDIF

        IF    TWSEC = 10
;---------------------------------------------------------------------
; ALERT - a box in the middle with the lines at HL (an empty one ends
; them) and A buttons (1: OK, 2: OK and Cancel); A = 0 OK, 1 Cancel.
; ALTMO <> 0: it goes by itself after that many tenths.
;---------------------------------------------------------------------
ALERT:  LD    (ALBUT),A
        LD    (ALTXT),HL
        LD    BC,0              ; B = lines, C = the longest
AL1:    LD    A,(HL)
        OR    A
        JR    Z,AL2
        CALL  STRLEN
        CP    C
        JR    C,AL1B
        LD    C,A
AL1B:   CALL  SKIPS
        INC   B
        JR    AL1
AL2:    LD    A,C               ; width: the longest + 6, 24 at least
        ADD   A,6
        CP    24
        JR    NC,AL3
        LD    A,24
AL3:    LD    C,A
        LD    A,B               ; height: lines + 4
        ADD   A,4
        LD    B,A
        LD    A,25
        SUB   B
        SRL   A
        LD    D,A
        LD    A,(TWNC)
        SUB   C
        SRL   A
        LD    E,A
        LD    (ALBOX),DE
        LD    (ALBOX+2),BC
        CALL  TWBEG
        CALL  VSAVE
        LD    A,A_ALRT
        LD    (TWAT),A
        CALL  VBOX
        LD    HL,(ALTXT)        ; the lines, in the middle
AL4:    INC   D
        LD    A,(HL)
        OR    A
        JR    Z,AL5
        CALL  STRLEN
        LD    B,A
        LD    A,(ALBOX+2)
        SUB   B
        SRL   A
        ADD   A,E
        PUSH  DE
        LD    E,A
        CALL  VTEXT
        POP   DE
        JR    AL4
AL5:    INC   D                 ; the buttons' row
        LD    A,D
        LD    (ALROW),A
        LD    A,(ALBUT)
        LD    B,8
        DEC   A
        JR    Z,AL6
        LD    B,18
AL6:    LD    A,(ALBOX+2)
        SUB   B
        SRL   A
        ADD   A,E
        LD    (ALCOL),A
        XOR   A                 ; OK lit
        LD    (ALSEL),A
        CALL  ALBTN
AL7:    CALL  TWEND
        LD    A,(ALBUT)         ; more than one button: a question
        DEC   A
        LD    E,S_ALERT
        JR    Z,AL7S
        LD    E,23
AL7S:   CALL  TWSND
        LD    A,(ALTMO)
        OR    A
        JR    Z,AL8
        CALL  TWDLY
        XOR   A
        JP    ALX
AL8:    CALL  TWEVNT
        CP    EVKEY
        JR    NZ,AL10
        LD    A,C
        CALL  UPPER
        CP    0Dh               ; RETURN, SPACE: the lit button
        JR    Z,ALLIT
        CP    ' '
        JR    Z,ALLIT
        CP    09h               ; TAB, left, right: the other one
        JR    Z,ALSW
        CP    13h
        JR    Z,ALSW
        CP    04h
        JR    Z,ALSW
        CP    'O'
        JR    Z,ALOK
        CP    'Y'
        JR    Z,ALOK
        CP    1Bh
        JR    Z,ALCAN
        CP    'C'
        JR    Z,ALCAN
        CP    'N'
        JR    Z,ALCAN
        JR    AL8
AL10:   CP    EVUP              ; a button let go on a button
        JR    NZ,AL8
        LD    A,(ALROW)
        CP    L
        JR    NZ,AL8
        LD    A,(ALCOL)
        LD    B,A
        LD    A,H
        SUB   B
        JR    C,AL8
        CP    8
        JR    C,ALOK
        SUB   10
        JR    C,AL8
        CP    8
        JR    NC,AL8
        LD    A,(ALBUT)
        DEC   A
        JR    Z,AL8
ALLIT:  LD    A,(ALSEL)
        OR    A
        JR    Z,ALOK
        JR    ALCAN
ALSW:   LD    A,(ALBUT)         ; two buttons: the other lit
        DEC   A
        JP    Z,AL8
        LD    A,(ALSEL)
        XOR   1
        LD    (ALSEL),A
        CALL  TWBEG
        CALL  ALBTN
        CALL  TWEND
        LD    E,S_TICK
        CALL  TWSND
        JP    AL8
ALCAN:  LD    A,(ALBUT)         ; (one button: Cancel is OK)
        DEC   A
        JR    ALX
ALOK:   XOR   A
ALX:    PUSH  AF
        CALL  TWBEG
        LD    DE,(ALBOX)
        LD    BC,(ALBOX+2)
        CALL  VREST
        CALL  TWEND
        LD    E,S_CLICK
        CALL  TWSND
        POP   AF
        RET
        ENDIF

        IF    TWSEC = 11
BCD2:   PUSH  AF                ; A in BCD at HL, two digits
        RRCA
        RRCA
        RRCA
        RRCA
        AND   0Fh
        ADD   A,'0'
        LD    (HL),A
        INC   HL
        POP   AF
        AND   0Fh
        ADD   A,'0'
        LD    (HL),A
        INC   HL
        RET
        ENDIF
