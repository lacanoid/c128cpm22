;=====================================================================
; scrprt.inc - SCREEN PRINT and SCREEN PLOT (screen.z80; docs/SCREENS.md):
; a picture on the printer, as text or dot by dot
;
; The picture is in BUF as C= P left it in the VDC: characters (or low-res,
; two pixels a byte), attributes at BUF+800h, glyphs of 16 bytes at BUF+2000h;
; HDR says what it is.
;
; Dots, for a printer of Commodore's (MODE PRT 4: MPS-801, 803): 480 across
; and 7 a line, so 640 x 200 goes sideways. For an Epson (MODE PRT 4 ASCII):
; 640 across (ESC * 4) and 8 a line. A row of the screen is two dots high, as
; the VDC's pixels are. Low-res: three dots by three a pixel (Commodore) or four by four,
; the grey by how many of them are black: white paper, so a dark colour is
; black.
;=====================================================================
PRTADR  EQU   2201h             ; bank 0: device, secondary address, 1 as it is
GLTMP   EQU   9000h             ; a file's glyphs, unpacked

PRINT:  XOR   A
        JR    PRT0
PLOT:   LD    A,1
PRT0:   LD    (PLOTF),A
        LD    A,(FCB+17)
        CP    ' '
        JR    NZ,PRT1
        CALL  GETPIC            ; what C= P took
        LD    A,(HDR+1)
        OR    A
        JR    Z,PRT2
        LD    A,160             ; low-res: the width in pixels, as in a file (it was NCOLS)
        LD    (HDR+3),A
        JR    PRT2
PRT1:   LD    HL,FCB+16
        LD    DE,FCB
        LD    BC,12
        LDIR
        LD    HL,FCB+9
        CALL  DEFTYP
        CALL  LOADF
        CALL  UNFILE
PRT2:   LD    HL,PRTADR         ; the printer's settings
        LD    DE,PRTOPT
        LD    BC,3*256+8
        CALL  CMCALL
        LD    A,(PRTOPT)
        OR    A
        LD    DE,MNOPRT
        JP    Z,QUIT
        INC   A
        JP    Z,QUIT
        LD    A,(HDR+1)         ; low-res is dots only
        LD    HL,PLOTF
        OR    (HL)
        JP    NZ,PLOTIT

;---------------------------------------------------------------------
; as text: spaces at a row's end and rows at the picture's end go
;---------------------------------------------------------------------
        LD    A,25
PT0:    LD    (ROWS),A
        DEC   A
        CALL  ROWLEN
        JR    NZ,PT1
        LD    A,(ROWS)
        DEC   A
        JR    NZ,PT0
        JP    0
PT1:    XOR   A
PT2:    LD    (ROW),A
        CALL  STOPQ
        LD    A,(ROW)
        CALL  ROWLEN            ; B = characters, HL = the row
        JR    Z,PT4
PT3:    CALL  CELCH
        CALL  LST
        INC   HL
        DJNZ  PT3
PT4:    LD    A,0Dh
        CALL  LST
        LD    A,0Ah
        CALL  LST
        LD    A,(ROW)
        INC   A
        LD    HL,ROWS
        CP    (HL)
        JR    NZ,PT2
        JP    0
; ROWLEN - row A: HL = its first cell, B = its length without the spaces
; at its end, Z: 0
ROWLEN: LD    HL,BUF
        LD    DE,(HDR+3)        ; NCOLS
        LD    D,0
        OR    A
        JR    Z,RW2
        LD    B,A
RW1:    ADD   HL,DE
        DJNZ  RW1
RW2:    PUSH  HL
        ADD   HL,DE
        LD    B,E
RW3:    DEC   HL
        CALL  CELCH
        CP    ' '
        JR    NZ,RW4
        DJNZ  RW3
RW4:    POP   HL
        INC   B
        DEC   B
        RET
; CELCH - A = cell HL as a printer's ASCII. Keeps BC, HL
CELCH:  PUSH  HL
        LD    E,(HL)
        LD    A,(HDR+2)         ; attributes: which set
        RRA
        JR    NC,CC1
        PUSH  DE
        LD    DE,800h
        ADD   HL,DE
        POP   DE
        LD    A,(HL)
        RLA
        JR    C,CC3
        LD    A,E               ; 80-FF there: the user's font, no ASCII
        OR    A
        JP    M,CCNO
CC1:    LD    A,E               ; (monochrome: 80-FF reverse)
        AND   7Fh
        CP    7Fh
        JR    Z,CCNO
        CP    20h
        JR    NC,CC9
        CP    1                 ; the line glyphs
        LD    E,'-'
        JR    Z,CCE
        CP    2
        LD    E,'|'
        JR    Z,CCE
        CP    12
        JR    NC,CCNO
        OR    A
        JR    Z,CCNO
CCPLU:  LD    E,'+'
CCE:    LD    A,E
CC9:    POP   HL
        RET
CC3:    LD    A,E               ; the second set: code page 437's frames
        CP    0B0h
        JR    C,CCNO
        CP    0E0h
        JR    NC,CCNO
        LD    E,'#'             ; shades and blocks
        CP    0B3h
        JR    C,CCE
        CP    0DBh
        JR    NC,CCE
        LD    E,'|'
        CP    0B3h
        JR    Z,CCE
        CP    0BAh
        JR    Z,CCE
        LD    E,'-'
        CP    0C4h
        JR    Z,CCE
        CP    0CDh
        JR    Z,CCE
        JR    CCPLU
CCNO:   LD    A,' '
        JR    CC9

; LST - A to the printer. Keeps BC, DE, HL
LST:    PUSH  BC
        PUSH  DE
        PUSH  HL
        LD    E,A
        LD    C,5
        CALL  BDOS
        POP   HL
        POP   DE
        POP   BC
        RET
; STOPQ - ^C or ESC ends it (the printer's settings as they were)
STOPQ:  CALL  KEY1
        CP    3
        JR    Z,STQ1
        CP    ESC
        RET   NZ
STQ1:   CALL  PRTBAK
        JP    0

;---------------------------------------------------------------------
; the file in FILE to BUF and HDR, as GETPIC has a picture
;---------------------------------------------------------------------
UNFILE: LD    HL,(FILE+SC_COL)
        LD    (HDR+5),HL
        LD    A,(FILE+SC_KND)
        LD    (HDR+1),A
        LD    A,(FILE+SC_FLG)
        AND   1
        LD    (HDR+2),A
        LD    A,(FILE+SC_W)
        LD    (HDR+3),A
        LD    A,(FILE+SC_H)
        LD    (HIGH_),A
        LD    A,(HDR+1)
        OR    A
        JR    NZ,UF1            ; low-res: 160 x 100 at most
        LD    A,(HDR+3)         ; text: 80 or 40
        CP    80
        JR    Z,UF1
        CP    40
        JP    NZ,SFBAD
UF1:    LD    HL,FILE+SC_LEN
        LD    DE,BUF
        CALL  UNPK
        LD    A,(HDR+1)
        OR    A
        RET   NZ
        LD    A,(HDR+2)
        RRA
        LD    DE,BUF+800h
        CALL  C,UNPK
        LD    A,(FILE+SC_FLG)
        AND   2
        RET   Z
        LD    DE,GLTMP
        CALL  UNPK
        LD    HL,GLTMP+64       ; each to its place
        LD    (GLPTR),HL
        LD    DE,0
UF2:    PUSH  DE
        PUSH  DE
        CALL  GLBIT
        LD    HL,GLTMP
        ADD   HL,DE
        AND   (HL)
        POP   HL
        JR    Z,UF3
        CALL  GLADR
        EX    DE,HL
        LD    HL,(GLPTR)
        LD    BC,8
        LDIR
        LD    (GLPTR),HL
UF3:    POP   DE
        INC   DE
        LD    A,D
        CP    2
        JR    NZ,UF2
        RET
; GLADR - HL = glyph HL's place in BUF
GLADR:  ADD   HL,HL
        ADD   HL,HL
        ADD   HL,HL
        ADD   HL,HL
        LD    DE,BUF+2000h
        ADD   HL,DE
        RET

;---------------------------------------------------------------------
; dot by dot
;---------------------------------------------------------------------
; A picture is asked for by paper dots: DOT with (PX), (PY). First, text is
; made a bitmap at BMAP, 80 bytes a row, 200 rows; low-res stays as it is.
BMAP    EQU   FILE              ; 16000 bytes (a file is unpacked by then)
PLOTIT: LD    HL,BMAP+16000     ; is there room?
        LD    DE,(6)
        OR    A
        SBC   HL,DE
        LD    DE,MBIG
        JP    NC,QUIT
        LD    A,(HDR+1)
        OR    A
        CALL  Z,TOBITS
        LD    A,1               ; all bytes as they are, for now
        CALL  PRTMOD
        LD    A,(PRTOPT+2)
        OR    A
        JP    NZ,EPSON

; Commodore: 7 dots a line
        LD    A,(HDR+1)         ; low-res: 3 dots a pixel, upright
        OR    A
        JR    Z,CB0
        LD    HL,480
        LD    (CBWID),HL
        LD    HL,300
        LD    (CBHI),HL
CB0:    LD    A,8               ; bit image
        CALL  LST
        LD    HL,0
        LD    (PY),HL
CB1:    CALL  STOPQ
        LD    HL,0
        LD    (PX),HL
CB2:    LD    B,7               ; the seven dots, the top one bit 0
        LD    C,0
        LD    DE,(PY)
CB3:    PUSH  BC
        PUSH  DE
        CALL  CDOT
        POP   DE
        POP   BC
        RR    C                 ; (the carry in at the top)
        INC   DE
        DJNZ  CB3
        LD    A,C               ; seven shifts: bits 1-7
        SRL   A
        OR    80h
        CALL  LST
        LD    HL,(PX)
        INC   HL
        LD    (PX),HL
        LD    DE,(CBWID)
        OR    A
        SBC   HL,DE
        JR    NZ,CB2
        LD    A,0Dh
        CALL  LST
        LD    HL,(PY)
        LD    DE,7
        ADD   HL,DE
        LD    (PY),HL
        LD    DE,(CBHI)
        OR    A
        SBC   HL,DE
        JP    C,CB1
        LD    A,15              ; characters again
        CALL  LST
PLDONE: LD    A,0Dh
        CALL  LST
        CALL  PRTBAK
        JP    0
CBWID:  DW    400
CBHI:   DW    640
; CDOT - carry: paper dot (PX), DE is black. Text goes sideways: down the
; paper is along the row, from right to left the rows; 400 x 640
CDOT:   LD    HL,(PX)
        LD    A,(HDR+1)
        OR    A
        JR    NZ,CDLR
        EX    DE,HL             ; HL = x on the screen
        LD    A,H               ; past the picture's end
        CP    2
        JR    C,CDT1
        LD    A,L
        CP    80h
        CCF
        JR    NC,CDT1
        OR    A
        RET
CDT1:   PUSH  HL
        LD    HL,399
        OR    A
        SBC   HL,DE
        SRL   H
        RR    L
        LD    A,L               ; the row
        POP   HL
        JP    BIT_
CDLR:   LD    C,3               ; low-res: 3 x 3 dots a pixel
        JP    SHADE

; Epson: 640 dots, 8 a line, the top one bit 7
EPSON:  LD    HL,EPINI
        CALL  LSTS
        LD    HL,0
        LD    (PY),HL
EP1:    CALL  STOPQ
        LD    HL,EPLIN
        CALL  LSTS
        LD    HL,0
        LD    (PX),HL
EP2:    LD    B,8
        LD    C,0
        LD    DE,(PY)
EP3:    PUSH  BC
        PUSH  DE
        CALL  EDOT
        POP   DE
        POP   BC
        RL    C
        INC   DE
        DJNZ  EP3
        LD    A,C
        CALL  LST
        LD    HL,(PX)
        INC   HL
        LD    (PX),HL
        LD    A,H
        CP    2
        JR    NZ,EP2
        LD    A,L
        CP    80h
        JR    NZ,EP2
        LD    A,0Dh
        CALL  LST
        LD    A,0Ah
        CALL  LST
        LD    HL,(PY)
        LD    DE,8
        ADD   HL,DE
        LD    (PY),HL
        LD    DE,400
        OR    A
        SBC   HL,DE
        JP    C,EP1
        LD    HL,EPEND
        CALL  LSTS
        JP    PLDONE
EDOT:   LD    HL,(PX)
        LD    A,(HDR+1)
        OR    A
        LD    C,4               ; low-res: 4 x 4 dots a pixel
        JR    NZ,SHADE
        SRL   D                 ; two dots a row
        RR    E
        LD    A,E
        JP    BIT_
; LSTS - to the printer: a count, then so many bytes at HL
LSTS:   LD    B,(HL)
LS1:    INC   HL
        LD    A,(HL)
        CALL  LST
        DJNZ  LS1
        RET
EPINI:  DB    3,ESC,'A',8       ; lines of 8/72 inch
EPLIN:  DB    5,ESC,'*',4,80h,2 ; 640 dots, 80 an inch
EPEND:  DB    2,ESC,'2'         ; 1/6 inch again

; SHADE - carry: dot HL across, DE down is black; C x C dots a low-res
; pixel. White paper: a bright colour leaves it white
SHADE:  LD    A,C
        CALL  DIVA              ; HL = the pixel, A = the dot in it
        LD    (SHX),A
        LD    A,(HDR+3)         ; (NCOLS: the width)
        LD    B,A
        LD    A,H
        OR    A
        RET   NZ
        LD    A,L
        CP    B
        RET   NC
        EX    DE,HL             ; E = x
        LD    A,C
        CALL  DIVA
        LD    (SHY),A
        LD    A,H
        OR    A
        RET   NZ
        LD    A,(HIGH_)
        LD    B,A
        LD    A,L
        CP    B
        RET   NC
        PUSH  BC
        PUSH  DE
        LD    A,(HDR+3)         ; row L: L * width/2
        SRL   A
        LD    B,L
        LD    E,A
        LD    D,0
        LD    HL,BUF
        INC   B
        JR    SH_2
SH_1:   ADD   HL,DE
SH_2:   DJNZ  SH_1
        POP   DE
        LD    A,E
        SRL   E
        LD    D,0
        ADD   HL,DE
        RRA
        LD    A,(HL)
        JR    NC,SH_3
        RRCA                    ; the left one in the low half
        RRCA
        RRCA
        RRCA
SH_3:   AND   15
        LD    E,A
        LD    D,0
        LD    HL,GREYS
        ADD   HL,DE
        LD    D,(HL)            ; 0 black ... 16 white
        LD    A,(SHY)           ; the dot's threshold, 0-15
        AND   3
        ADD   A,A
        ADD   A,A
        LD    E,A
        LD    A,(SHX)
        ADD   A,E
        LD    E,A
        LD    B,D
        LD    D,0
        LD    HL,ORDER
        ADD   HL,DE
        LD    D,B
        POP   BC
        LD    A,(HL)            ; black where that is not below the
        CP    D                 ; brightness
        CCF
        RET
; DIVA - HL / A: HL, the rest in A. Keeps BC, DE
DIVA:   PUSH  BC
        PUSH  DE
        LD    E,A
        LD    D,0
        LD    BC,0FFFFh
        OR    A
DVA1:   INC   BC
        SBC   HL,DE
        JR    NC,DVA1
        ADD   HL,DE
        LD    A,L
        LD    H,B
        LD    L,C
        POP   DE
        POP   BC
        RET
; BIT_ - carry: pixel HL of row A of the bitmap is set
BIT_:   PUSH  HL
        LD    L,A               ; * 80
        LD    H,0
        ADD   HL,HL
        ADD   HL,HL
        ADD   HL,HL
        ADD   HL,HL
        LD    D,H
        LD    E,L
        ADD   HL,HL
        ADD   HL,HL
        ADD   HL,DE
        LD    DE,BMAP
        ADD   HL,DE
        POP   DE
        LD    A,E
        AND   7
        LD    B,A
        SRL   D
        RR    E
        SRL   D
        RR    E
        SRL   E
        ADD   HL,DE
        LD    A,(HL)
        INC   B
BT1:    RLA
        DJNZ  BT1
        RET

; TOBITS - the text as a bitmap, black on white: what is lit is black, but
; reverse stays reverse; 40 columns: each dot twice
TOBITS: LD    IX,BUF            ; the cell
        LD    HL,BMAP
        LD    A,25
TB1:    LD    (ROW),A
        PUSH  HL
        LD    A,(HDR+3)
        LD    B,A
TB2:    PUSH  BC
        PUSH  HL
        LD    L,(IX+0)
        LD    H,0
        LD    C,0               ; XOR with this
        LD    A,(HDR+2)
        RRA
        JR    NC,TB4
        PUSH  IX
        LD    DE,800h
        ADD   IX,DE
        LD    A,(IX+0)
        POP   IX
        RLA
        RL    H                 ; the second set
        BIT   7,A               ; reverse (bit 6, moved)
        JR    Z,TB4
        DEC   C
TB4:    CALL  GLADR
        EX    DE,HL             ; DE = the glyph
        POP   HL
        PUSH  HL
        LD    B,8
TB5:    PUSH  BC
        LD    A,(DE)
        INC   DE
        XOR   C
        PUSH  DE
        PUSH  HL
        LD    E,A
        LD    A,(HDR+3)
        CP    80
        JR    Z,TB7
        LD    B,4               ; twice as wide
TB6:    RL    E
        CALL  TWICE
        DJNZ  TB6
        LD    (HL),A
        INC   HL
        LD    B,4
TB6A:   RL    E
        CALL  TWICE
        DJNZ  TB6A
        LD    (HL),A
        JR    TB8
TB7:    LD    (HL),E
TB8:    POP   HL
        LD    DE,80
        ADD   HL,DE
        POP   DE
        POP   BC
        DJNZ  TB5
        POP   HL
        INC   HL
        LD    A,(HDR+3)
        CP    80
        JR    Z,TB9
        INC   HL
TB9:    INC   IX
        POP   BC
        DJNZ  TB2
        POP   HL
        LD    DE,640
        ADD   HL,DE
        LD    A,(ROW)
        DEC   A
        JR    NZ,TB1
        RET
TWICE:  PUSH  AF                ; the carry into A twice (D holds A)
        LD    A,D
        RLA
        LD    D,A
        POP   AF
        LD    A,D
        RLA
        LD    D,A
        RET

; PRTMOD - A: 1 all as it is, 0 made PETSCII; PRTBAK - as it was
PRTMOD: LD    (PRTNEW),A
        LD    HL,PRTNEW
PRM1:   LD    DE,PRTADR+2
        LD    BC,1*256+7
        JP    CMCALL
PRTBAK: LD    HL,PRTOPT+2
        JR    PRM1

; how bright the RGBI colours are, in 16ths: 0 black, 16 white
GREYS:  DB    0,4,3,6,6,10,8,12,5,9,7,10,9,14,12,16
ORDER:  DB    0,8,2,10,12,4,14,6,3,11,1,9,15,7,13,5
MNOPRT: DB    "SCREEN: no printer (MODE PRT 4).$"
PLOTF:  DS    1
PRTOPT: DS    3
PRTNEW: DS    1
HIGH_:  DB    100
ROWS:   DS    1
ROW:    DS    1
PX:     DS    2
PY:     DS    2
SHX:    DS    1
SHY:    DS    1
