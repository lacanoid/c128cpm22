;=====================================================================
; chars.inc - the console's fonts on the screen, for FONT CHARS and
; CKTERM (INCLUDE it; needs c128.inc and BDOS). CALL CHRS: clears the
; screen and draws the tables of the mode as it is; leaves the cursor
; after the note in row 22. Needs CONMODE version 9 (the draw lock).
;=====================================================================
CHRS:   LD    C,0               ; the mode as it is now
        CALL  CMCALL
        LD    A,(HL)
        LD    (CHVA),A
        INC   HL
        LD    A,(HL)
        LD    (CHNC),A
        LD    E,1Ah             ; clear the screen
        CALL  CHPUTC
        LD    BC,0000h          ; font 0 at row 0, column 0
        CALL  CHFONT
        LD    A,(CHNC)
        CP    80
        LD    BC,0120h          ; font 1: beside it (80 columns)
        JR    Z,CH1
        LD    BC,010Bh          ;   or below (40)
CH1:    CALL  CHFONT
        LD    A,(CHVA)          ; monochrome: no second set
        OR    A
        LD    DE,MCHMON
        JR    Z,CHEND
        LD    A,(CHNC)
        CP    80
        JR    Z,CH2
        LD    DE,MCHKEY         ; 40 columns: a key, then 2 and 3
        CALL  CHAT
        CALL  CHPSTR
CHK:    LD    C,6
        LD    E,0FFh
        CALL  BDOS
        OR    A
        JR    Z,CHK
        LD    E,1Ah
        CALL  CHPUTC
        LD    BC,0200h
        CALL  CHFONT
        LD    BC,030Bh
        JR    CH3
CH2:    LD    BC,020Bh          ; 80 columns: 2 and 3 below 0 and 1
        CALL  CHFONT
        LD    BC,032Bh
CH3:    CALL  CHFONT
        LD    DE,MCHNOT
CHEND:  CALL  CHAT
        JP    CHPSTR
CHAT:   PUSH  DE                ; the cursor to row 22, column 0
        LD    BC,1600h
        CALL  CHGOTO
        POP   DE
        RET

; CHFONT - font B, its table at row C (0 or 11) and column 0 or 40
; (C bit 5 set: column 40; C's low bits: the row)
CHFONT: LD    A,C
        AND   20h
        ADD   A,A               ; 40h -> column 40 (28h)
        JR    Z,CF0
        LD    A,40
CF0:    LD    (CHCOL),A
        LD    A,C
        AND   1Fh
        LD    (CHROW),A
        LD    A,B
        LD    (CHFNT),A
        LD    A,(CHROW)         ; "Font n"
        LD    B,A
        LD    A,(CHCOL)
        LD    C,A
        CALL  CHGOTO
        LD    DE,MCHF
        CALL  CHPSTR
        LD    A,(CHFNT)
        ADD   A,'0'
        LD    E,A
        CALL  CHPUTC
        LD    A,(CHFNT)         ; and what it is
        ADD   A,A
        LD    L,A
        LD    H,0
        LD    DE,MCHFN
        ADD   HL,DE
        LD    E,(HL)
        INC   HL
        LD    D,(HL)
        CALL  CHPSTR
        LD    A,(CHROW)         ; the column numbers
        INC   A
        LD    B,A
        LD    A,(CHCOL)
        LD    C,A
        CALL  CHGOTO
        LD    DE,MCHHD
        CALL  CHPSTR
        LD    D,0               ; the row labels
CF1:    PUSH  DE
        LD    A,(CHROW)
        ADD   A,2
        ADD   A,D
        LD    B,A
        LD    A,(CHCOL)
        LD    C,A
        CALL  CHGOTO
        POP   DE
        PUSH  DE
        LD    A,(CHFNT)         ; fonts 1 and 3: 80-F0
        RRCA
        AND   80h
        LD    E,A
        LD    A,D
        RLCA
        RLCA
        RLCA
        RLCA
        OR    E
        CALL  CHHEX2
        POP   DE
        INC   D
        LD    A,D
        CP    8
        JR    NZ,CF1
        LD    C,10              ; the glyphs, straight to the VDC
        LD    E,2               ; (the draw lock)
        CALL  CMCALL
        LD    D,0               ; D = row 0-7, E = column 0-15
CF2:    LD    E,0
CF3:    PUSH  DE
        LD    A,(CHROW)         ; the cell: row + 2 + D, column + 4
        ADD   A,2               ; + 2 E
        ADD   A,D
        LD    L,A
        LD    H,0
        LD    A,(CHNC)          ; HL = row * columns
        LD    B,A
        PUSH  DE
        LD    D,H
        LD    E,L
        LD    HL,0
CF4:    ADD   HL,DE
        DJNZ  CF4
        POP   DE
        LD    A,(CHCOL)
        ADD   A,4
        ADD   A,E
        ADD   A,E
        LD    C,A
        LD    B,0
        ADD   HL,BC
        LD    A,(CHFNT)         ; the code: D * 16 + E, + 80h for 1, 3
        RRCA
        AND   80h
        LD    C,A
        LD    A,D
        RLCA
        RLCA
        RLCA
        RLCA
        OR    E
        OR    C
        PUSH  HL
        CALL  VDPUT
        POP   HL
        LD    A,(CHVA)          ; its attribute (colour mode): white,
        OR    A                 ; + 80h for fonts 2, 3
        JR    Z,CF5
        LD    DE,0800h
        ADD   HL,DE
        LD    A,(CHFNT)
        AND   2
        RRCA
        RRCA
        OR    0Fh
        CALL  VDPUT
CF5:    POP   DE
        INC   E
        LD    A,E
        CP    16
        JR    NZ,CF3
        INC   D
        LD    A,D
        CP    8
        JR    NZ,CF2
        LD    C,10              ; the lock off
        LD    E,3
        JP    CMCALL

; VDPUT - A to VDC address HL
VDPUT:  PUSH  AF
        LD    A,18
        LD    D,H
        CALL  VDREG
        LD    A,19
        LD    D,L
        CALL  VDREG
        POP   AF
        LD    D,A
        LD    A,31
VDREG:  LD    BC,0D600h         ; register A = D
        OUT   (C),A
VDR1:   IN    A,(C)
        RLA
        JR    NC,VDR1
        INC   C
        OUT   (C),D
        RET

; CHGOTO - the cursor to row B, column C (ESC = row+20h column+20h)
CHGOTO:  PUSH  BC
        LD    E,1Bh
        CALL  CHPUTC
        LD    E,'='
        CALL  CHPUTC
        POP   BC
        PUSH  BC
        LD    A,B
        ADD   A,20h
        LD    E,A
        CALL  CHPUTC
        POP   BC
        LD    A,C
        ADD   A,20h
        LD    E,A
        JP    CHPUTC

; CHHEX2 - A as two hex digits
CHHEX2: PUSH  AF
        RRCA
        RRCA
        RRCA
        RRCA
        CALL  PHX1
        POP   AF
PHX1:   AND   0Fh
        ADD   A,'0'
        CP    '9'+1
        JR    C,PHX2
        ADD   A,7
PHX2:   LD    E,A
        JP    CHPUTC

CHROW:  DB    0
CHCOL:  DB    0
CHFNT:  DB    0
CHVA:   DB    0                 ; the mode it shows: colour, columns
CHNC:   DB    80

MCHF:   DB    "Font $"
MCHFN:  DW    MCHF0,MCHF1,MCHF2,MCHF3
MCHF0:  DB    ": 00-7F$"
MCHF1:  DB    ": 80-FF, yours$"
MCHF2:  DB    ": second set 00-7F$"
MCHF3:  DB    ": second set 80-FF$"
MCHHD:  DB    "    0 1 2 3 4 5 6 7 8 9 A B C D E F$"
MCHKEY: DB    "A key: fonts 2 and 3$"
MCHMON: DB    "Monochrome: font 1 is the reverse glyphs, no fonts 2, 3$"
MCHNOT: DB    "MouseText 40-5F; TWIN's glyphs A7-DF (after a TWIN program)$"

CHPSTR: LD    C,9
        JP    BDOS
CHPUTC: LD    C,2
        JP    BDOS
