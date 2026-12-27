;=====================================================================
; lores.inc - CKTERM's low-res page (docs/CONSOLE.md "Low-res")
;
; 160 x 100 pixels, 16 colours: first bands printed with the escape
; codes, then a picture by CONMODE 13, the text again and back, and
; sprites moving over the picture: the boat by 13 alone (put back, read,
; draw see-through), the others put together in memory, so they don't
; flicker, while stars twinkle by printing. About 20 s, a key ends it.
;=====================================================================

LRES:   CALL  CMFIND
        RET   NZ
        LD    C,0
        CALL  CMCALL
        CP    13                ; version 13: low-res
        RET   C
        LD    C,11              ; a 64K VDC?
        CALL  CMCALL
        INC   A
        LD    HL,LRNOT
        JP    Z,LRTXT
        LD    HL,LRSC1          ; on, cleared; bands by '0' to '?'
        CALL  SCRIPT
        LD    D,4
LRE1:   LD    E,0
LRE2:   LD    A,E
        ADD   A,D
        RRCA
        RRCA
        RRCA
        AND   0Fh
        OR    30h
        PUSH  DE
        CALL  PUTC
        POP   DE
        INC   E
        LD    A,E
        CP    160
        JR    NZ,LRE2
        DEC   D
        JR    NZ,LRE1
        LD    B,16              ; and by the colour codes, spaced out
LRE3:   PUSH  BC
        LD    A,30h
        SUB   B
        LD    (LRCO+3),A
        LD    HL,LRCO
        CALL  SCRIPT
        POP   BC
        DJNZ  LRE3
        CALL  WAIT1
        LD    HL,LRPICT         ; unpack the picture (tools/mkpic.py)
        LD    DE,LRPIC
LRE5:   LD    A,(HL)
        INC   HL
        LD    B,0
        BIT   7,A
        JR    NZ,LRE6
        OR    A
        JR    Z,LRE7
        LD    B,A               ; a run
        LD    A,(HL)
        INC   HL
LRE5A:  LD    (DE),A
        INC   DE
        DJNZ  LRE5A
        JR    LRE5
LRE6:   AND   7Fh               ; as they are
        LD    C,A
        LDIR
        JR    LRE5
LRE7:   LD    HL,LRPICH         ; and all of it in one call
        LD    (HL),80
        INC   HL
        LD    (HL),100
        DEC   HL
        LD    DE,0
        LD    BC,13             ; B = 0: as it is
        CALL  CMCALL
        CALL  WAIT1
        LD    HL,LRSC2          ; the text is still there
        CALL  SCRIPT
        CALL  WAIT1
        LD    HL,LRSC3          ; and the picture
        CALL  SCRIPT
        CALL  LRANIM
        LD    HL,LRSC4
        JP    SCRIPT
LRTXT:  CALL  SCRIPT
WAIT1:  LD    B,15              ; about 1.5 s, or to a key
        JP    WT1

; LRANIM - the sprites and the stars, 200 frames or to a key
LRANIM: LD    HL,LROBJS         ; save what is under each
        LD    B,LRNOBJ
LRA1:   PUSH  BC
        CALL  LRLOAD
        CALL  LRSAVE            ; (the boat's; the others' is not used)
        CALL  LRDRAW
        CALL  LRNEXT
        POP   BC
        DJNZ  LRA1
        XOR   A
        LD    (LRFRM),A
LRA2:   LD    HL,LROBJS
        LD    B,LRNOBJ
LRA3:   PUSH  BC
        CALL  LRLOAD
        LD    A,(LRFRM)
        LD    B,(IX+3)          ; moves when frame AND this = 0
        AND   B
        CALL  Z,LRMOVE
        CALL  LRNEXT
        POP   BC
        DJNZ  LRA3
        LD    A,(LRFRM)         ; one star
        AND   7
        ADD   A,A
        LD    E,A
        LD    D,0
        LD    HL,LRSTRS
        ADD   HL,DE
        LD    DE,LRSTR+2
        LDI
        LDI
        LD    A,(LRFRM)
        RRCA
        RRCA
        RRCA
        AND   3
        LD    E,A
        LD    D,0
        LD    HL,LRTWNK
        ADD   HL,DE
        LD    A,(HL)
        LD    (LRSTR+4),A
        LD    HL,LRSTR
        CALL  SCRIPT
        LD    BC,1200
        CALL  DLY1
        LD    C,11
        CALL  5
        OR    A
        JP    NZ,WT2
        LD    HL,LRFRM
        INC   (HL)
        LD    A,(HL)
        CP    240
        JP    C,LRA2
        RET

LRLOAD: PUSH  HL                ; IX = the object
        POP   IX
        RET
LRNEXT: PUSH  IX
        POP   HL
        LD    DE,LROBJL
        ADD   HL,DE
        RET
LRMOVE: BIT   2,(IX+4)          ; bit 2: by CONMODE 13 alone
        CALL  NZ,LRBACK         ; what was under it back
        LD    A,(IX+0)
        ADD   A,2
        CP    (IX+2)
        JR    C,LRM1
        XOR   A
LRM1:   LD    E,(IX+0)          ; where it was
        LD    D,(IX+1)
        LD    (LROLD),DE
        LD    (IX+0),A
        BIT   0,(IX+4)          ; bit 0: it bobs
        JR    Z,LRM2
        AND   1Eh
        RRCA
        LD    E,A
        LD    D,0
        LD    HL,LRBOB
        ADD   HL,DE
        LD    A,(HL)
        LD    (IX+1),A
LRM2:   LD    A,(IX+0)          ; bit 1: two shapes, by turns
        BIT   1,(IX+4)
        JR    Z,LRM3
        AND   4
        LD    HL,LRCAT1
        JR    Z,LRM4
        LD    HL,LRCAT2
LRM4:   LD    (IX+5),L
        LD    (IX+6),H
LRM3:   BIT   2,(IX+4)
        JR    Z,LRCOMP
        CALL  LRSAVE
LRDRAW: LD    B,1               ; see-through
        LD    L,(IX+5)
        LD    H,(IX+6)
        JP    LRBLK
; LRCOMP - the picture's part with the old and the new place, a byte and
; a row larger than the shape, the shape over it, and out in one call
LRCOMP: LD    DE,(LROLD)
        LD    A,(IX+0)
        OR    A
        JR    NZ,LRC1
        CALL  LRPART            ; back to column 0: first the old place
        LD    E,0
        LD    D,(IX+1)
        LD    (LROLD),DE
        JR    LRC2
LRC1:   LD    A,(IX+1)          ; the upper row
        CP    D
        JR    NC,LRC2
        LD    D,A
LRC2:   LD    (LROLD),DE
        CALL  LRCUT
        LD    DE,(LROLD)        ; where the shape goes in it
        LD    A,(IX+1)
        SUB   D
        LD    B,A
        LD    A,(IX+0)
        SUB   E
        RRCA
        LD    HL,LRCMP+2
        LD    E,A
        LD    D,0
        ADD   HL,DE
        LD    A,(LRCMP)
        LD    E,A
        LD    A,B
        OR    A
        JR    Z,LRC3
        ADD   HL,DE
LRC3:   EX    DE,HL             ; DE = there, HL = the shape
        LD    L,(IX+5)
        LD    H,(IX+6)
        LD    C,(HL)
        INC   HL
        LD    B,(HL)
        INC   HL
LRC4:   PUSH  BC
        LD    B,C
LRC5:   LD    C,0               ; what stays of the picture: where the
        LD    A,(HL)            ; shape's half is 0
        AND   0Fh
        JR    NZ,LRC6
        LD    C,0Fh
LRC6:   LD    A,(HL)
        AND   0F0h
        JR    NZ,LRC7
        LD    A,C
        OR    0F0h
        LD    C,A
LRC7:   LD    A,(DE)
        AND   C
        OR    (HL)
        LD    (DE),A
        INC   HL
        INC   DE
        DJNZ  LRC5
        POP   BC
        INC   DE                ; (it is a byte wider)
        DJNZ  LRC4
        JR    LRPUTC
LRPART: LD    (LROLD),DE        ; the picture alone at DE
        CALL  LRCUT
LRPUTC: LD    HL,LRCMP
        LD    DE,(LROLD)
        LD    BC,13
        JR    LRBK4
; LRCUT - LRCMP = the picture at column E, row D, a byte and a row larger
; than the shape
LRCUT:  LD    L,D
        LD    H,0
        ADD   HL,HL             ; row * 80
        ADD   HL,HL
        ADD   HL,HL
        ADD   HL,HL
        LD    B,H
        LD    C,L
        ADD   HL,HL
        ADD   HL,HL
        ADD   HL,BC
        LD    A,E
        RRCA
        LD    C,A
        LD    B,0
        ADD   HL,BC
        LD    BC,LRPIC
        ADD   HL,BC
        LD    E,(IX+5)
        LD    D,(IX+6)
        LD    A,(DE)
        INC   A
        LD    (LRCMP),A
        LD    C,A
        INC   DE
        LD    A,(DE)
        INC   A
        LD    (LRCMP+1),A
        LD    DE,LRCMP+2
LRCT1:  PUSH  AF
        PUSH  BC
        PUSH  HL
        LD    B,0
        LDIR
        POP   HL
        LD    C,80
        ADD   HL,BC
        POP   BC
        POP   AF
        DEC   A
        JR    NZ,LRCT1
        RET

LRSAVE: LD    L,(IX+5)          ; the same size
        LD    H,(IX+6)
        LD    E,(IX+7)
        LD    D,(IX+8)
        LDI
        LDI
        LD    B,2
        JR    LRBK2
LRBACK: LD    B,0
LRBK2:  LD    L,(IX+7)
        LD    H,(IX+8)
LRBLK:  LD    D,(IX+1)
        LD    E,(IX+0)
        LD    C,13
LRBK4:  PUSH  IX
        CALL  CMCALL
        POP   IX
        RET

; the sprites: column, row, the column to start again at, the frames it
; moves in, flags, the shape, the place for what is under it
LROBJS: DB    20,24,134,0,1
        DW    LRUFO,LRSV+130
        DB    4,61,140,7,4
        DW    LRBOAT,LRSV
        DB    0,87,136,1,2
        DW    LRCAT1,LRSV+130
        DB    60,87,136,1,2
        DW    LRCAT2,LRSV+130
LROBJL  EQU   9
LRNOBJ  EQU   ($-LROBJS)/LROBJL
LRBOB:  DB    24,24,25,25,26,26,27,27,27,27,26,26,25,25,24,24
LRSTRS: DB    20h+3,20h+92, 20h+8,20h+104, 20h+2,20h+117, 20h+10,20h+126
        DB    20h+4,20h+135, 20h+9,20h+147, 20h+2,20h+154, 20h+14,20h+88
LRTWNK: DB    "?72;"            ; white, cyan, the sky, purple
LRSTR:  DB    ESC,"=  ?",0
LRCO:   COLR  0
        DB    "    ",0
LRSC1:  DB    ESC,"V1",0
LRSC2:  DB    ESC,"V0",0Dh,0Ah
        DB    " The text is still here: low-res has its own memory.",0
LRSC3:  DB    ESC,"V2",0
LRSC4:  DB    ESC,"V0",0
LRNOT:  DB    0Dh,0Ah," No low-res: a VDC with 16K, or a system built without it.",0
LRFRM:  DB    0
LROLD:  DW    0                 ; column, row
