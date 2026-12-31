;=====================================================================
; twshell.inc - TWDESK's file part (until v0.8 TWFILES used it too): reading a directory,
; "Reading ..." boxes, the viewer, running a program and coming back.
; INCLUDE it with TWSEC = the section wanted. The program has the
; variables (twdesk.z80, at its end), and:
;   CMD2, CMD2N   the command that starts it again, and where its
;                 arguments go; HFCB its own file
;   UNBUSY, BOING, DRAWALL
;   LDUSR defined: LOAD reads all user areas' entries, and LDUSRC
;                 says (Z) which are USR's
;=====================================================================

        IF    TWSEC = 1
;---------------------------------------------------------------------
; LOAD - the files of DRV, USR into FTAB (sorted), their sizes, the
; free space. One pass over the directory, every entry of every file:
; its extent and record count give the size up to there, the largest is
; the file's (a BDOS 35 a file reads the directory again each time)
;---------------------------------------------------------------------
LOAD:   LD    HL,0
        LD    (NFILE),HL
        LD    (SEL),HL
        LD    (TOTK),HL
        XOR   A
        LD    (TOPR),A
        LD    A,(USR)
        LD    E,A
        LD    C,32
        CALL  BDOS
        LD    A,(DRV)           ; the drive selected (the BDOS logs it
        LD    E,A               ; in)
        LD    C,14
        CALL  BDOS
        LD    DE,DBUF
        LD    C,26
        CALL  BDOS
        LD    HL,FCB            ; "????????.???", all extents (EX, S1,
        IFDEF LDUSR             ; S2 too); TWDESK: of all user areas
        LD    (HL),'?'
        ELSEIF
        LD    (HL),0
        ENDIF
        INC   HL
        LD    B,14
LD1:    LD    (HL),'?'
        INC   HL
        DJNZ  LD1
        LD    B,21
LD2:    LD    (HL),0
        INC   HL
        DJNZ  LD2
        LD    C,17
        LD    DE,FCB
        CALL  BDOS
LD3:    CP    0FFh
        JR    Z,LD7
        ADD   A,A               ; the entry: DBUF + A * 32
        ADD   A,A
        ADD   A,A
        ADD   A,A
        ADD   A,A
        LD    L,A
        LD    H,0
        LD    DE,DBUF
        ADD   HL,DE
        PUSH  HL
        POP   IX
        IFDEF LDUSR
        CALL  LDUSRC            ; another user area's
        JR    NZ,LD6
        ENDIF
        LD    A,(SHSYS)         ; a system file, not shown?
        OR    A
        JR    NZ,LD4
        BIT   7,(IX+10)
        JR    NZ,LD6
LD4:    CALL  FADD
LD6:    LD    C,18
        LD    DE,FCB
        CALL  BDOS
        JR    LD3
LD7:    LD    BC,(NFILE)        ; all of them: TOTK
        LD    IX,FTAB
LD8:    LD    A,B
        OR    C
        JR    Z,LD10
        LD    HL,(TOTK)
        LD    E,(IX+12)
        LD    D,(IX+13)
        ADD   HL,DE
        LD    (TOTK),HL
        LD    DE,ESIZE
        ADD   IX,DE
        DEC   BC
        JR    LD8
LD10:   ; the free space: zero bits of the allocation vector, blocks
        ; 0..DSM, times the block size
        LD    C,31
        CALL  BDOS
        INC   HL
        INC   HL
        LD    A,(HL)            ; BSH
        LD    (BSH),A
        LD    A,(CMV3)
        OR    A
        JR    Z,LD10A
        LD    A,(DRV)
        LD    E,A
        CALL  C3FREE
        LD    (FREEK),HL
        LD    DE,DBUF
        LD    C,26
        JP    BDOS
LD10A:  INC   HL
        INC   HL
        INC   HL
        LD    E,(HL)            ; DSM
        INC   HL
        LD    D,(HL)
        INC   DE                ; blocks
        PUSH  DE
        LD    C,27
        CALL  BDOS
        POP   DE
        LD    BC,0              ; BC = free blocks
LD11:   LD    A,(HL)
        INC   HL
        PUSH  HL
        LD    L,8
LD12:   RLA
        JR    C,LD13
        INC   BC
LD13:   DEC   DE
        LD    H,A
        LD    A,D
        OR    E
        LD    A,H
        JR    Z,LD14
        DEC   L
        JR    NZ,LD12
        POP   HL
        JR    LD11
LD14:   POP   HL
        LD    H,B               ; K = blocks << (BSH - 3)
        LD    L,C
        LD    A,(BSH)
        SUB   3
        JR    Z,LD16
        LD    B,A
LD15:   ADD   HL,HL
        DJNZ  LD15
LD16:   LD    (FREEK),HL
        RET

; FADDR - HL = file HL's record (FTAB + HL * 16)
FADDR:  ADD   HL,HL
        ADD   HL,HL
        ADD   HL,HL
        ADD   HL,HL
        LD    DE,FTAB
        ADD   HL,DE
        RET

; FADD - the directory entry at IX into FTAB, kept sorted by name: the
; file's first entry a new record, a later one its size if larger
FADD:   LD    HL,NREC           ; the record: name, flags, K, records
        PUSH  IX
        POP   DE
        INC   DE
        LD    B,11
FA1:    LD    A,(DE)
        AND   7Fh
        LD    (HL),A
        INC   HL
        INC   DE
        DJNZ  FA1
        LD    C,0
        BIT   7,(IX+9)
        JR    Z,FA2
        SET   0,C               ; read-only
FA2:    BIT   7,(IX+10)
        JR    Z,FA3
        SET   1,C               ; system
FA3:    BIT   7,(IX+11)
        JR    Z,FA4
        SET   2,C               ; archived
FA4:    LD    (HL),C
        LD    A,(IX+14)         ; the extent: S2 * 32 + EX
        AND   3Fh
        LD    H,A
        LD    L,0
        SRL   H
        RR    L
        SRL   H
        RR    L
        SRL   H
        RR    L
        LD    A,(IX+12)
        AND   1Fh
        OR    L
        LD    L,A
        ADD   HL,HL             ; * 16 = K before it, * 128 = records
        ADD   HL,HL
        ADD   HL,HL
        ADD   HL,HL
        LD    A,(IX+15)         ; + the records in it
        LD    C,A
        ADD   A,7
        RRA
        RRA
        RRA
        AND   1Fh
        LD    E,A
        LD    D,0
        PUSH  HL
        ADD   HL,DE
        LD    (NREC+12),HL
        POP   HL
        ADD   HL,HL
        ADD   HL,HL
        ADD   HL,HL
        LD    B,0
        ADD   HL,BC
        LD    (NREC+14),HL
        LD    HL,0              ; where: LO..HI, halved (FALO, C)
        LD    (FALO),HL
        LD    BC,(NFILE)
FA5:    LD    HL,(FALO)
        OR    A
        SBC   HL,BC
        JR    Z,FA9             ; not there: before BC
        ADD   HL,BC
        ADD   HL,BC
        SRL   H
        RR    L
        PUSH  HL
        CALL  FADDR             ; HL = the middle one
        LD    DE,NREC
        PUSH  BC
        LD    B,11
FA6:    LD    A,(DE)
        CP    (HL)
        JR    NZ,FA7
        INC   HL
        INC   DE
        DJNZ  FA6
FA7:    POP   BC
        POP   DE
        JR    Z,FA11            ; the same name
        JR    C,FA8
        INC   DE                ; after it
        LD    (FALO),DE
        JR    FA5
FA8:    LD    B,D               ; before it
        LD    C,E
        JR    FA5
FA9:    LD    HL,(NFILE)        ; room?
        LD    DE,MAXF
        OR    A
        SBC   HL,DE
        RET   NC
        LD    HL,(NFILE)        ; the ones from BC on a place up
        PUSH  HL
        INC   HL
        LD    (NFILE),HL
        POP   HL
        PUSH  HL
        OR    A
        SBC   HL,BC             ; how many
        ADD   HL,HL
        ADD   HL,HL
        ADD   HL,HL
        ADD   HL,HL
        EX    (SP),HL
        CALL  FADDR             ; HL = past the last
        POP   BC                ; BC = bytes to move
        LD    A,B
        OR    C
        JR    Z,FA10
        DEC   HL
        LD    D,H
        LD    E,L
        PUSH  HL
        LD    HL,ESIZE
        ADD   HL,DE
        EX    DE,HL
        POP   HL
        LDDR
        INC   HL
FA10:   EX    DE,HL
        LD    HL,NREC
        LD    BC,ESIZE
        LDIR
        RET
FA11:   INC   HL                ; (HL at its flags) K, records: the
        LD    E,(HL)            ; larger
        INC   HL
        LD    D,(HL)
        DEC   HL
        EX    DE,HL
        LD    BC,(NREC+12)
        OR    A
        SBC   HL,BC
        RET   NC
        LD    HL,NREC+12
        LD    BC,4
        LDIR
        RET
        ENDIF

        IF    TWSEC = 2
; HGON - the hourglass pointer, the old shape kept; HGOFF - that back
HGON:   LD    A,(HGF)
        OR    A
        RET   NZ
        INC   A
        LD    (HGF),A
        LD    C,10
        LD    E,2Fh
        CALL  TWCM
        CP    6
        JR    C,HG1
        XOR   A
HG1:    LD    (OLDSH),A
        LD    E,25h
HG2:    LD    C,10
        JP    TWCM
HGOFF:  LD    A,(HGF)
        OR    A
        RET   Z
        XOR   A
        LD    (HGF),A
        LD    A,(OLDSH)
        OR    20h
        LD    E,A
        JR    HG2
        ENDIF

        IF    TWSEC = 3
; BUSYF1 - HL ("Starting ") [OPPRG] the file VREC "..." in a box in the
; middle, with the hourglass, before anything slow. The text stays in
; BMSG (LEAVE prints it on the cleared screen). BUSYTX: the text only; BUSYDR: the box for it
BUSYF1: CALL  BUSYTX
        JR    BUSYDR
BUSYTX: LD    DE,BMSG
        CALL  BMSTR
        LD    HL,OPPRG
        LD    A,(HL)
        OR    A
        JR    Z,BF1
        CALL  BMSTR
        LD    A,' '
        LD    (DE),A
        INC   DE
BF1:    LD    HL,(VREC)
        LD    B,8
        CALL  RN1
        CALL  RUTYP
        LD    HL,MDOTS
        JP    BMSTR
BUSYDR: LD    HL,BMSG           ; its length: the box 6 wider
        EX    DE,HL
        OR    A
        SBC   HL,DE
        LD    A,L
        ADD   A,6
        LD    C,A
        CALL  TWBEG
        LD    A,0Fh
        LD    (TWAT),A
        CALL  BUSYSZ
        PUSH  DE
        CALL  VBOX
        POP   DE
        INC   D
        INC   E
        INC   E
        CALL  BUSYHG
        LD    HL,BMSG
        CALL  VTEXT
        CALL  TWEND
        JP    HGON
; BUSYSZ - the place of a busy box C wide (D, E, B, C as VBOX's): in the middle, 3 rows, but as large
; as the one that is there at least (the user: no smaller one on top of another). BXW = 0: none is
BUSYSZ: LD    A,(BXW)
        OR    A
        JR    NZ,BSZ1
        LD    HL,3*256+11
        LD    (BXTOP),HL
BSZ1:   CP    C
        JR    NC,BSZ2
        LD    A,C
BSZ2:   LD    C,A
        LD    (BXW),A
        LD    A,(TWNC)
        SUB   C
        SRL   A
        LD    E,A
        LD    HL,(BXTOP)
        LD    D,L
        LD    B,H
        RET
BXTOP:  DB    11,3              ; its first row, its rows
BXW:    DB    0                 ; its width
; BUSYHG - MouseText's hourglass at D, E, white in the boxes' colour; E 2 further (the user:
; before the text of what is slow)
BUSYHG: LD    A,8Fh             ; the second set
        LD    (TWAT),A
        LD    A,43h
        CALL  VCELL
        LD    A,0Fh
        LD    (TWAT),A
        INC   E
        INC   E
        RET
; BMSTR - the string HL to DE, 0 after it
BMSTR:  LD    A,(HL)
        LD    (DE),A
        OR    A
        RET   Z
        INC   HL
        INC   DE
        JR    BMSTR
; BUSYBX - a box in the middle of the list: "Reading A0:..."
BUSYBX: CALL  TWBEG
        LD    A,0Fh
        LD    (TWAT),A
        LD    C,22
        CALL  BUSYSZ
        PUSH  DE
        CALL  VBOX
        POP   DE
        INC   D
        INC   E
        INC   E
        CALL  BUSYHG
        LD    HL,MREAD
        CALL  VTEXT
        LD    HL,NBUF
        LD    A,(DRV)
        ADD   A,'A'
        LD    (HL),A
        INC   HL
        LD    A,(USR)
        CALL  DECU
        LD    (HL),':'
        INC   HL
        LD    (HL),'.'
        INC   HL
        LD    (HL),'.'
        INC   HL
        LD    (HL),'.'
        INC   HL
        LD    (HL),0
        LD    HL,NBUF
        CALL  VTEXT
        JP    TWEND
        ENDIF

        IF    TWSEC = 4
; FCOLOR - A = the colour of file IX: system grey, else by type
FCOLOR: BIT   1,(IX+11)
        LD    A,01h
        RET   NZ
        LD    HL,TYPES
FC1:    LD    A,(HL)
        OR    A
        JR    Z,FC3
        LD    A,(IX+8)
        CP    (HL)
        JR    NZ,FC2
        INC   HL
        LD    A,(IX+9)
        CP    (HL)
        DEC   HL
        JR    NZ,FC2
        INC   HL
        INC   HL
        LD    A,(IX+10)
        CP    (HL)
        DEC   HL
        DEC   HL
        JR    NZ,FC2
        INC   HL
        INC   HL
        INC   HL
        LD    A,(HL)
        RET
FC2:    INC   HL
        INC   HL
        INC   HL
        INC   HL
        JR    FC1
FC3:    LD    A,07h
        RET
        ENDIF

        IF    TWSEC = 5
;---------------------------------------------------------------------
; VIEW - the chosen file, read into VBUF (as much as fits), as text or
; in hex, until ESC; then the list again
;---------------------------------------------------------------------
VIEW:   LD    HL,(NFILE)
        LD    A,H
        OR    L
        RET   Z
        LD    HL,(SEL)
        CALL  FADDR
        LD    (VREC),HL
        PUSH  HL
        XOR   A                 ; "Reading NAME.TYP..."
        LD    (OPPRG),A
        LD    HL,MREAD
        CALL  BUSYF1
        POP   HL
        LD    DE,FCB+1          ; open it
        LD    BC,11
        LDIR
        LD    HL,FCB+12
        LD    B,24
VW1:    LD    (HL),0
        INC   HL
        DJNZ  VW1
        XOR   A
        LD    (FCB),A
        LD    C,15
        LD    DE,FCB
        CALL  BDOS
        INC   A
        JP    Z,UNBUSY
        XOR   A                 ; read it: 128 bytes at a time, up to
        LD    (VTRUNC),A        ; the BDOS (the CCP's room too: a warm
        LD    HL,VBUF           ; boot loads it again)
VW2:    PUSH  HL
        LD    DE,128
        ADD   HL,DE
        EX    DE,HL
        LD    A,(0007h)
        CP    D                 ; HL + 128 past the BDOS's page?
        POP   HL
        JR    C,VW3
        JR    Z,VW3
        PUSH  HL
        EX    DE,HL
        LD    C,26
        CALL  BDOS
        LD    C,20
        LD    DE,FCB
        CALL  BDOS
        POP   HL
        OR    A
        JR    NZ,VW4
        LD    DE,128
        ADD   HL,DE
        JR    VW2
VW3:    LD    A,1
        LD    (VTRUNC),A
VW4:    LD    DE,VBUF           ; VLEN: the bytes, TLEN: up to a ^Z
        OR    A
        SBC   HL,DE
        LD    (VLEN),HL
        LD    (TLEN),HL
        LD    B,H
        LD    C,L
        LD    HL,VBUF
        LD    A,B
        OR    C
        JR    Z,VW6
        LD    A,1Ah
        CPIR
        JR    NZ,VW6
        DEC   HL
        LD    DE,VBUF
        OR    A
        SBC   HL,DE
        LD    (TLEN),HL
VW6:    LD    DE,DBUF
        LD    C,26
        CALL  BDOS
        LD    HL,0
        LD    (VOFF),HL
        LD    A,8               ; bytes a hex row
        LD    (VBPR),A
        LD    A,(NCOL)
        CP    4
        JR    NZ,VW7
        LD    A,16
        LD    (VBPR),A
VW7:    CALL  HGOFF
        CALL  VDRAW
VWL:    CALL  TWEVNT
        CP    EVDOWN
        JR    NZ,VWK
        LD    A,B               ; the mouse: right button back, left
        AND   2                 ; a page on (upper half: back)
        JR    NZ,VWX
        LD    A,L
        CP    2                 ; the frame's top has a close box, the last line the keys
        JR    C,VWX
        CP    24
        JR    Z,VWX
        CP    12
        LD    A,'B'
        JR    C,VWK2
        LD    A,' '
        JR    VWK2
VWK:    CP    EVKEY
        JR    NZ,VWL
        LD    A,C
        CALL  UPPER
VWK2:   CP    1Bh
        JR    Z,VWX
        CP    'Q'
        JR    Z,VWX
        CP    03h
        JR    Z,VWX
        LD    B,A
        LD    HL,VKEYS          ; the keys: a table of key, routine
VK1:    LD    A,(HL)
        OR    A
        JR    Z,VWL
        INC   HL
        LD    E,(HL)
        INC   HL
        LD    D,(HL)
        INC   HL
        CP    B
        JR    NZ,VK1
        LD    HL,VWLD           ; it, then drawn again
        PUSH  HL
        EX    DE,HL
        JP    (HL)
VWLD:   CALL  VDRAW
        JR    VWL
VWX:    JP    DRAWALL

VKEYS:  DB    05h
        DW    VUP
        DB    18h
        DW    VDOWN
        DB    13h
        DW    VPGUP
        DB    'B'
        DW    VPGUP
        DB    04h
        DW    VPGDN
        DB    7Fh               ; DEL, as less
        DW    VPGUP
        DB    08h
        DW    VPGUP
        DB    ' '
        DW    VPGDN
        DB    'T'
        DW    VTOP
        DB    'E'
        DW    VEND
        DB    'H'
        DW    VHEXT
        DB    0

; VUP, VDOWN - a line (a hex row); VPGUP, VPGDN - a page; VTOP, VEND
VUP:    LD    HL,(VOFF)
        CALL  VPREV
        LD    (VOFF),HL
        RET
VDOWN:  LD    HL,(VOFF)
        CALL  VNEXT
        RET   C                 ; (the end)
        LD    (VOFF),HL
        RET
VPGUP:  LD    B,LROWS-1
VPU1:   PUSH  BC
        CALL  VUP
        POP   BC
        DJNZ  VPU1
        RET
VPGDN:  LD    B,LROWS-1
VPD1:   PUSH  BC
        CALL  VDOWN
        POP   BC
        DJNZ  VPD1
        RET
VTOP:   LD    HL,0
        LD    (VOFF),HL
        RET
VEND:   CALL  VLIMH             ; the end, then a page back
        LD    A,(VHEX)
        OR    A
        JR    Z,VE1
        LD    A,H               ; hex: the last row's start
        OR    L
        JR    Z,VE1
        DEC   HL
        LD    A,(VBPR)
        DEC   A
        CPL
        AND   L
        LD    L,A
VE1:    LD    (VOFF),HL
        LD    B,LROWS-1
        JR    VPU1

; VHEXT - text <-> hex, at about the same place
VHEXT:  LD    A,(VHEX)
        XOR   1
        LD    (VHEX),A
        LD    HL,(VOFF)
        JR    Z,VH1
        LD    A,(VBPR)          ; to hex: a row's start
        DEC   A
        CPL
        AND   L
        LD    L,A
        LD    (VOFF),HL
        RET
VH1:    LD    DE,(TLEN)         ; to text: a line's start
        OR    A
        SBC   HL,DE
        ADD   HL,DE
        JR    C,VH2
        EX    DE,HL
VH2:    CALL  VLSTRT
        LD    (VOFF),HL
        RET

; VLIMH - HL = what is shown: VLEN (hex) or TLEN (text)
VLIMH:  LD    HL,(VLEN)
        LD    A,(VHEX)
        OR    A
        RET   NZ
        LD    HL,(TLEN)
        RET

; VNEXT - HL = the next line (row) after the one at HL; C = 1 if none
VNEXT:  LD    A,(VHEX)
        OR    A
        JR    Z,VN1
        LD    A,(VBPR)
        LD    E,A
        LD    D,0
        ADD   HL,DE
        JR    VN2
VN1:    CALL  TSKIP             ; text: past the line's LF
VN2:    PUSH  HL
        CALL  VLIMH
        EX    DE,HL
        POP   HL
        OR    A
        SBC   HL,DE
        ADD   HL,DE
        CCF
        RET

; VPREV - HL = the line (row) before the one at HL (0 stays 0)
VPREV:  LD    A,H
        OR    L
        RET   Z
        LD    A,(VHEX)
        OR    A
        JR    Z,VP1
        LD    A,(VBPR)
        LD    E,A
        LD    D,0
        OR    A
        SBC   HL,DE
        RET   NC
        LD    HL,0
        RET
VP1:    DEC   HL                ; text: back over the LF before it,
VLSTRT: LD    A,H               ; then to the start of that line
        OR    L
        RET   Z
        PUSH  HL
        LD    DE,VBUF-1
        ADD   HL,DE
        LD    A,(HL)
        POP   HL
        CP    0Ah
        RET   Z
        DEC   HL
        JR    VLSTRT

; TSKIP - HL = past the LF of the text line at HL (or TLEN)
TSKIP:  LD    DE,(TLEN)
TK1:    OR    A
        SBC   HL,DE
        ADD   HL,DE
        RET   NC
        PUSH  HL
        LD    BC,VBUF
        ADD   HL,BC
        LD    A,(HL)
        POP   HL
        INC   HL
        CP    0Ah
        RET   Z
        JR    TK1

; VDRAW - the viewer's window
VDRAW:  CALL  TWBEG
        LD    A,A_FRM
        LD    (TWAT),A
        LD    DE,0100h
        LD    A,(TWNC)
        LD    C,A
        LD    B,23
        CALL  VBOX
        LD    DE,0100h          ; (a click there: back)
        LD    A,G_CLOSE
        CALL  GCELL
        LD    HL,NBUF           ; the title: " NAME.EXT  text "
        LD    (HL),' '
        INC   HL
        EX    DE,HL
        LD    HL,(VREC)
        CALL  FNAME
        EX    DE,HL
        LD    (HL),' '
        INC   HL
        LD    (HL),0
        LD    A,A_VTXT+40h
        LD    (TWAT),A
        LD    DE,0103h
        LD    HL,NBUF
        CALL  VTEXT
        LD    HL,MTEXT
        LD    A,(VHEX)
        OR    A
        JR    Z,VD1
        LD    HL,MHEX
VD1:    INC   E
        CALL  VTEXT
        LD    A,A_FRM           ; the foot: where, of how much
        LD    (TWAT),A
        LD    DE,1702h
        LD    HL,(VOFF)
        CALL  DEC5T
        CALL  VTEXT
        LD    HL,MOF
        CALL  VTEXT
        CALL  VLIMH
        CALL  DEC5T
        CALL  VTEXT
        LD    HL,MBYTES
        CALL  VTEXT
        LD    A,(VTRUNC)
        OR    A
        JR    Z,VD2
        LD    HL,MTRUNC
        CALL  VTEXT
VD2:    LD    A,A_STAT          ; the keys
        LD    (TWAT),A
        LD    A,' '
        LD    (TWCH),A
        LD    DE,1800h
        LD    A,(TWNC)
        LD    C,A
        LD    B,1
        CALL  VBAR
        LD    HL,MVKEYS
        LD    A,(NCOL)
        CP    4
        JR    Z,VD3
        LD    HL,MVKEY4
VD3:    CALL  VTEXT
        LD    A,A_VTXT             ; the rows
        LD    (TWAT),A
        LD    HL,(VOFF)
        LD    D,LTOP
VD4:    PUSH  DE
        LD    A,(VHEX)
        OR    A
        JR    Z,VD5
        CALL  HROW
        JR    VD6
VD5:    CALL  TROW
VD6:    POP   DE
        LD    E,1
        PUSH  HL
        LD    HL,LBUF
        CALL  VTEXT
        POP   HL
        INC   D
        LD    A,D
        CP    LTOP+LROWS
        JR    NZ,VD4
        JP    TWEND

; FNAME - "NAME.EXT" of the record at HL to DE (no blanks); DE past it
FNAME:  LD    B,8
FN1:    LD    A,(HL)
        INC   HL
        CP    ' '
        JR    Z,FN2
        LD    (DE),A
        INC   DE
FN2:    DJNZ  FN1
        LD    A,'.'
        LD    (DE),A
        INC   DE
        LD    B,3
FN3:    LD    A,(HL)
        INC   HL
        CP    ' '
        JR    Z,FN4
        LD    (DE),A
        INC   DE
FN4:    DJNZ  FN3
        RET

; TROW - the text line at HL into LBUF (TWNC-2 wide: tabs, other
; control characters as dots, bit 7 off); HL = the next line
TROW:   LD    DE,LBUF
        LD    A,(TWNC)
        SUB   2
        LD    C,A               ; C = room left
        LD    B,0               ; B = the column
TR1:    PUSH  DE
        LD    DE,(TLEN)
        OR    A
        SBC   HL,DE
        ADD   HL,DE
        POP   DE
        JR    NC,TR9
        PUSH  HL
        PUSH  BC
        LD    BC,VBUF
        ADD   HL,BC
        LD    A,(HL)
        POP   BC
        POP   HL
        INC   HL
        AND   7Fh
        CP    0Ah
        JR    Z,TR9
        CP    0Dh
        JR    Z,TR1
        CP    09h
        JR    NZ,TR3
TR2:    LD    A,' '             ; a tab: to the next column of 8
        CALL  TRPUT
        LD    A,B
        AND   7
        JR    NZ,TR2
        JR    TR1
TR3:    CP    ' '
        JR    NC,TR4
        LD    A,'.'
TR4:    CP    7Fh
        JR    NZ,TR5
        LD    A,'.'
TR5:    CALL  TRPUT
        JR    TR1
TR9:    LD    A,C               ; blanks to the end
        OR    A
        JR    Z,TR11
        LD    A,' '
TR10:   LD    (DE),A
        INC   DE
        DEC   C
        JR    NZ,TR10
TR11:   XOR   A
        LD    (DE),A
        RET
TRPUT:  INC   B                 ; A at DE if there is room
        INC   C
        DEC   C
        RET   Z
        LD    (DE),A
        INC   DE
        DEC   C
        RET

; HROW - the hex row at HL into LBUF: "OOOO hh hh .. chars"; HL += VBPR
HROW:   LD    DE,LBUF
        LD    A,H
        CALL  HEXDE
        LD    A,L
        CALL  HEXDE
        LD    A,(VBPR)
        LD    B,A
        PUSH  HL
HR1:    LD    A,' '
        LD    (DE),A
        INC   DE
        CALL  VBYTE
        JR    C,HR2
        CALL  HEXDE
        JR    HR3
HR2:    LD    A,' '
        LD    (DE),A
        INC   DE
        LD    (DE),A
        INC   DE
HR3:    INC   HL
        DJNZ  HR1
        POP   HL
        LD    A,' '
        LD    (DE),A
        INC   DE
        LD    (DE),A
        INC   DE
        LD    A,(VBPR)
        LD    B,A
HR4:    CALL  VBYTE
        JR    NC,HR5
        LD    A,' '
HR5:    AND   7Fh
        CP    ' '
        JR    C,HR6
        CP    7Fh
        JR    NZ,HR7
HR6:    LD    A,'.'
HR7:    LD    (DE),A
        INC   DE
        INC   HL
        DJNZ  HR4
        LD    A,(TWNC)          ; blanks to the width (the row before
        SUB   2                 ; may have been text)
        LD    C,A
HR8:    PUSH  HL
        LD    HL,LBUF
        LD    B,0
        ADD   HL,BC
        OR    A
        SBC   HL,DE
        POP   HL
        JR    Z,HR9
        JR    C,HR9
        LD    A,' '
        LD    (DE),A
        INC   DE
        JR    HR8
HR9:    XOR   A
        LD    (DE),A
        RET

; VBYTE - A = byte HL of the file; C = 1 past VLEN
VBYTE:  PUSH  DE
        LD    DE,(VLEN)
        OR    A
        SBC   HL,DE
        ADD   HL,DE
        POP   DE
        CCF
        RET   C
        PUSH  HL
        PUSH  BC
        LD    BC,VBUF
        ADD   HL,BC
        LD    A,(HL)
        POP   BC
        POP   HL
        OR    A
        RET

; HEXDE - A as two hex digits at DE
HEXDE:  PUSH  AF
        RRCA
        RRCA
        RRCA
        RRCA
        CALL  HXD1
        POP   AF
HXD1:   AND   0Fh
        ADD   A,'0'
        CP    '9'+1
        JR    C,HXD2
        ADD   A,7
HXD2:   LD    (DE),A
        INC   DE
        RET

        ENDIF

        IF    TWSEC = 7
;---------------------------------------------------------------------
; numbers
;---------------------------------------------------------------------
; DECU - A (0-15) at HL, one or two digits; DECU0 - into NBUF, a space
; after one digit
DECU:   CP    10
        JR    C,DU1
        LD    (HL),'1'
        INC   HL
        SUB   10
DU1:    ADD   A,'0'
        LD    (HL),A
        INC   HL
        RET
DECU0:  LD    HL,NBUF
        PUSH  AF
        CALL  DECU
        POP   AF
        CP    10
        JR    NC,DU2
        LD    (HL),' '
        INC   HL
DU2:    LD    (HL),0
        RET

; DEC5S - HL as 5 places (leading blanks) in NBUF2; DEC5T - HL without
; the blanks: HL = where its digits start (0 after)
DEC5S:  PUSH  DE
        EX    DE,HL
        LD    HL,NBUF2
        LD    BC,-10000
        CALL  D51
        LD    BC,-1000
        CALL  D51
        LD    BC,-100
        CALL  D51
        LD    BC,-10
        CALL  D51
        LD    A,E
        ADD   A,'0'
        LD    (HL),A
        INC   HL
        LD    (HL),0
        LD    HL,NBUF2          ; leading zeros to blanks
        LD    B,4
D5B:    LD    A,(HL)
        CP    '0'
        JR    NZ,D5C
        LD    (HL),' '
        INC   HL
        DJNZ  D5B
D5C:    POP   DE
        RET
D51:    LD    A,'0'-1
        EX    DE,HL
D52:    INC   A
        ADD   HL,BC
        JR    C,D52
        SBC   HL,BC
        EX    DE,HL
        LD    (HL),A
        INC   HL
        RET
DEC5T:  CALL  DEC5S
        LD    HL,NBUF2
DT1:    LD    A,(HL)
        CP    ' '
        RET   NZ
        INC   HL
        JR    DT1

UPPER:  CP    'a'
        RET   C
        CP    'z'+1
        RET   NC
        SUB   20h
        RET
        ENDIF

        IF    TWSEC = 6
;---------------------------------------------------------------------
; RUNF - run the .COM at VREC, then come back: two commands at the end of
; $$$.SUB on A: (the CCP takes the last record first, so a submit file
; that is running goes on after us), then TWDESK ends with the program's
; drive and user area the current ones. DRI's CCP (ours, patched) reads
; $$$.SUB in user 0, ZCPR in the current user area.
;---------------------------------------------------------------------
; FINDOP - the program for the file VREC: typ=program in [OPEN] of A:'s
; CONFIG.INI (user 14, else 0; docs/CONFIG.md) to OPPRG, 0-terminated; empty if
; there is none. Reads the file into the viewer's buffer.
FINDOP: XOR   A
        LD    (OPPRG),A
        LD    (FOSEC),A
        LD    E,14
        CALL  FORD
        JR    NZ,FO3
        LD    E,0
        CALL  FORD
        JR    Z,FO9
FO3:    CALL  FOWORD            ; a line: [a section]?
        LD    A,(FOW)
        CP    '['
        JR    NZ,FO3A
        LD    DE,MOPENS
        LD    C,6
        CALL  FOCMP
        LD    A,0
        JR    NZ,FO3S
        INC   A
FO3S:   LD    (FOSEC),A         ; 1: it is [OPEN]
        JR    FO5
FO3A:   LD    DE,MOPENW         ; "OPEN" typ=program
        LD    C,4
        CALL  FOCMP
        JR    NZ,FO3B
        CALL  FOWORD
        JR    FO3C
FO3B:   LD    A,(FOSEC)
        OR    A
        JR    Z,FO5
FO3C:   EX    DE,HL
        LD    HL,(VREC)
        LD    BC,8
        ADD   HL,BC
        EX    DE,HL
        LD    C,3
        CALL  FOCMP
        JR    NZ,FO5
        CALL  FOWORD            ; the program
        LD    HL,FOW
        LD    DE,OPPRG
        LD    BC,16
        LDIR
        LD    HL,OPPRG          ; "2:GSXDRAW", "A2:GSXDRAW": in another user
FOU1:   LD    A,(HL)            ; area, OPEN knows how
        INC   HL
        OR    A
        JR    Z,FO9
        CP    ':'
        JR    NZ,FOU1
        DEC   HL
        DEC   HL
        LD    A,(HL)
        CP    '0'
        JR    C,FO9
        CP    '9'+1
        JR    NC,FO9
        LD    HL,MOPENC
        LD    DE,OPPRG
        LD    BC,5
        LDIR
        JR    FO9
FO5:    CALL  FONEXT            ; the next line
        JR    NZ,FO3
FO9:    LD    DE,DBUF
        LD    C,26
        CALL  BDOS
        LD    A,(USR)
        LD    E,A
        LD    C,32
        JP    BDOS
FORD:   LD    C,32
        CALL  BDOS
        LD    DE,CFCB
        JP    RDTXT
FOSEC:  DB    0
MOPENS: DB    "[OPEN]"
MOPENC: DB    "OPEN",0
; FONEXT - HL = the line after FOP; Z: there is none
FONEXT: LD    HL,(FOP)
FON1:   LD    A,(HL)
        CP    1Ah
        RET   Z
        INC   HL
        CP    0Ah
        JR    NZ,FON1
        LD    A,(HL)
        CP    1Ah
        RET
; RDTXT - the text file of FCB DE to VBUF (at most 4K, as CONFIG), 1Ah
; after it: HL = VBUF; Z: no such file
RDTXT:  PUSH  DE
        LD    HL,12
        ADD   HL,DE
        CALL  FZERO
        LD    C,15
        CALL  BDOS
        POP   DE
        INC   A
        RET   Z
        LD    HL,VBUF
        LD    B,32
RDX1:   PUSH  BC
        PUSH  DE
        PUSH  HL
        EX    DE,HL
        LD    C,26
        CALL  BDOS
        POP   HL
        POP   DE
        PUSH  DE
        PUSH  HL
        LD    C,20
        CALL  BDOS
        POP   HL
        POP   DE
        POP   BC
        OR    A
        JR    NZ,RDX2
        PUSH  DE
        LD    DE,128
        ADD   HL,DE
        POP   DE
        DJNZ  RDX1
RDX2:   LD    (HL),1Ah
        LD    HL,VBUF
        OR    1
        RET
; FOCMP - Z: the word FOW is the C characters at DE (spaces at their
; end left out); HL = FOP again
FOCMP:  LD    HL,FOW
FOC1:   LD    A,(DE)
        AND   7Fh
        CP    ' '
        JR    Z,FOC2
        CP    (HL)
        JR    NZ,FOC3
        INC   HL
        INC   DE
        DEC   C
        JR    NZ,FOC1
FOC2:   LD    A,(HL)
        OR    A
FOC3:   LD    HL,(FOP)
        RET
; FOWORD - the next word of the line at HL to FOW, in capitals, 0-
; terminated (at most 15); FOP and HL = after it
FOWORD: LD    DE,FOW
        LD    B,15
FOR1:   LD    A,(HL)            ; between words
        CP    0Dh
        JR    Z,FOR2
        CP    1Ah
        JR    Z,FOR4
        CP    0Ah
        JR    Z,FOR4
        CP    ';'
        JR    Z,FOR4
        CALL  FOSEP
        JR    NZ,FOR3
FOR2:   INC   HL
        JR    FOR1
FOR3:   LD    A,(HL)
        CP    ';'
        JR    Z,FOR4
        CALL  FOSEP
        JR    Z,FOR4
        CP    'a'
        JR    C,FOR3A
        CP    'z'+1
        JR    NC,FOR3A
        SUB   20h
FOR3A:  LD    (DE),A
        INC   HL
        INC   DE
        DJNZ  FOR3
FOR4:   XOR   A
        LD    (DE),A
        LD    (FOP),HL
        RET
FOSEP:  CP    '='               ; Z: a separator (or a control code)
        RET   Z
        CP    ','
        RET   Z
        CP    21h
        RET   NC                ; (NZ: not one)
        CP    A
        RET

RUNF:   CALL  PTROFF            ; (the user: no pointer when a program starts)
        LD    HL,HFCB+12        ; where TWDESK is: the drive it was
        CALL  FZERO             ; started from, user 0 or the program's,
        LD    A,(OLDDRV)        ; else A:
        INC   A
        LD    (HFCB),A
        ADD   A,'A'-1
        LD    (CMD2+1),A
        XOR   A
        LD    (HFUSR),A
        LD    E,A
        CALL  HOPEN
        JR    NZ,RU1
        LD    A,(USR)
        LD    (HFUSR),A
        LD    E,A
        CALL  HOPEN
        JR    NZ,RU1
        XOR   A
        LD    (HFUSR),A
        LD    A,'A'
        LD    (CMD2+1),A
RU1:    LD    DE,CMD1+1         ; "B:NAME", or "A:VI B:NAME.TYP"
        CALL  RUZC              ; CP/M 3's CCP and another user area than
        JR    Z,RU1D            ; 0: "A:TWRUN 03B " first (twrun.z80)
        LD    A,(CMV3)
        OR    A
        JR    Z,RU1D
        LD    A,(USR)
        OR    A
        JR    Z,RU1D
        LD    A,(CMD2+1)
        LD    (DE),A
        INC   DE
        LD    HL,MTWRUN
        LD    BC,7
        LDIR
        LD    A,(USR)
        CALL  RUUSR
        LD    A,(DRV)
        ADD   A,'A'
        LD    (DE),A
        INC   DE
        LD    A,' '
        LD    (DE),A
        INC   DE
RU1D:
        LD    A,(OPPRG)
        OR    A
        JR    Z,RU1B
        LD    HL,OPPRG          ; a drive of its own ("B:VI", "B0:VI")?
RU1F:   LD    A,(HL)
        INC   HL
        CP    ':'
        JR    Z,RU1G
        OR    A
        JR    NZ,RU1F
RU1G:   OR    A
        LD    HL,OPPRG
        JR    NZ,RU1A
        LD    A,'A'
        LD    (DE),A
        INC   DE
        CALL  RUZC              ; ("A0:" for ZCCP)
        JR    NZ,RU1E
        LD    A,'0'
        LD    (DE),A
        INC   DE
RU1E:   LD    A,':'
        LD    (DE),A
        INC   DE
RU1A:   LD    A,(HL)
        LD    (DE),A
        INC   HL
        INC   DE
        OR    A
        JR    NZ,RU1A
        DEC   DE
        LD    A,' '
        LD    (DE),A
        INC   DE
        CALL  RUNAM
        CALL  RUTYP
        JR    RU1H
RU1B:   CALL  RUNAM
RU1H:
        LD    HL,INARG          ; its arguments (ASKARG)
        LD    A,(HL)
        OR    A
        JR    Z,RU1C
        LD    A,' '
        LD    (DE),A
        INC   DE
        CALL  BMSTR
RU1C:
        LD    HL,CMD1
        CALL  CMDEND
        LD    DE,CMD2+CMD2N        ; "A:TWDESK B:NAME.COM RA00-03"
        CALL  RUNAM
        CALL  RUTYP
        LD    HL,MRUNC
        LD    BC,2
        LDIR
        LD    A,(OLDDRV)
        ADD   A,'A'
        LD    (DE),A
        INC   DE
        LD    A,(OLDUSR)
        CALL  RUUSR
        LD    A,(SHSYS)
        OR    A
        LD    A,'-'
        JR    Z,RU3
        LD    A,'S'
RU3:    LD    (DE),A
        INC   DE
        LD    A,(USR)           ; the program's: RETFU
        CALL  RUUSR
        LD    HL,CMD2
        CALL  CMDEND
        LD    A,(CMV3)          ; CP/M 3: both in one command line, from
        OR    A                 ; the program's drive and user area
        JP    Z,RU3A
        LD    A,(DRV)
        LD    E,A
        LD    C,14
        CALL  BDOS
        LD    A,(USR)
        LD    E,A
        LD    C,32
        CALL  BDOS
        LD    HL,CMD1+1
RU3B:   LD    A,(HL)            ; CMD1!CMD2
        INC   HL
        OR    A
        JR    NZ,RU3B
        DEC   HL
        EX    DE,HL
        CALL  RUZC
        LD    HL,CMD2+1
        LD    A,'!'
        JR    NZ,RU3E
        LD    A,';'             ; ZCCP: its separator, and "A0:TWDESK"
        LD    (DE),A
        INC   DE
        LDI
        LD    A,(HFUSR)         ; (unless it is only in this user area)
        OR    A
        JR    NZ,RU3C
        LD    A,'0'
RU3E:   LD    (DE),A
        INC   DE
RU3C:   LD    A,(HL)
        LD    (DE),A
        INC   HL
        INC   DE
        OR    A
        JR    NZ,RU3C
        INC   A
        LD    (LVMSG),A
        CALL  RUZC
        LD    A,(USR)
        LD    B,A
        LD    A,(DRV)
        JP    Z,LEAVE
        INC   B
        DEC   B
        JP    Z,LEAVE
        LD    E,0               ; TWRUN, and TWDESK after it: from user 0
        LD    C,32
        CALL  BDOS
        LD    B,0
        LD    A,(DRV)
        JP    LEAVE
; RUZC - Z: our CCP is ZCCP (ZPM3): it gave us its environment in HL
RUZC:   PUSH  HL
        PUSH  DE
        PUSH  BC
        LD    A,(CMV3)
        OR    A
        JR    Z,RUZ3
        LD    HL,(ZENV)         ; its name is there (ZCCP) or 3 bytes on
        CALL  RUZ4              ; (ZCPR 3.3's)
        JR    Z,RUZ2
        LD    HL,(ZENV)
        INC   HL
        INC   HL
        INC   HL
        CALL  RUZ4
RUZ2:   POP   BC
        POP   DE
        POP   HL
        RET
RUZ3:   INC   A                 ; (NZ)
        JR    RUZ2
RUZ4:   LD    DE,MZ3ENV
        LD    B,5
RUZ1:   LD    A,(DE)
        CP    (HL)
        RET   NZ
        INC   HL
        INC   DE
        DJNZ  RUZ1
        RET
; RETFU - A = the user area of the program we come back from (RUNF's
; last two digits; the current one may be another: TWRUN)
RETFU:  LD    HL,0072h
        LD    A,(HL)
        INC   HL
        SUB   '0'
        CP    2
        LD    A,(OLDUSR)
        RET   NC
        DEC   HL
        LD    A,(HL)
        INC   HL
        AND   1
        JR    Z,RTU1
        LD    A,10
RTU1:   ADD   A,(HL)
        SUB   '0'
        AND   0Fh
        RET
; RUUSR - user area A to DE, two digits
RUUSR:  PUSH  BC
        LD    B,'0'
        CP    10
        JR    C,RUU1
        INC   B
        SUB   10
RUU1:   ADD   A,'0'
        PUSH  AF
        LD    A,B
        LD    (DE),A
        INC   DE
        POP   AF
        LD    (DE),A
        INC   DE
        POP   BC
        RET
MTWRUN: DB    ":TWRUN "
MRUNNL: DB    0Dh,0Ah,"$"
MZ3ENV: DB    "Z3ENV"
ZENV:   DW    0                 ; HL at our start
HFUSR:  DB    0                 ; the user area we are in: 0 or (not 0) USR
RU3A:
        LD    C,48              ; ZSDOS (so ZCPR)? DRI's BDOS says 0
        CALL  BDOS
        LD    A,H
        OR    L
        LD    E,A
        JR    Z,RU4
        LD    A,(USR)
        LD    E,A
RU4:    LD    C,32
        CALL  BDOS
        LD    HL,SFCB+12
        CALL  FZERO
        XOR   A
        LD    (SUBNEW),A
        LD    DE,SFCB
        LD    C,15              ; a submit file running?
        CALL  BDOS
        INC   A
        JR    NZ,RU5
        LD    HL,SFCB+12
        CALL  FZERO
        INC   A                 ; (0 -> 1)
        LD    (SUBNEW),A
        LD    DE,SFCB
        LD    C,22
        CALL  BDOS
        INC   A
        JR    Z,RUERR
RU5:    LD    DE,SFCB           ; its size
        LD    C,35
        CALL  BDOS
        LD    HL,(SFCB+33)
        LD    A,H               ; the CCP reads up to 128 records
        OR    A
        JR    NZ,RUERR
        LD    A,L
        CP    127
        JR    NC,RUERR
        LD    DE,CMD2
        CALL  RUWR
        JR    NZ,RUERR
        LD    HL,(SFCB+33)
        INC   HL
        LD    (SFCB+33),HL
        LD    DE,CMD1
        CALL  RUWR
        JR    NZ,RUERR
        LD    DE,SFCB
        LD    C,16
        CALL  BDOS
        INC   A
        JR    Z,RUERR
        LD    A,1
        LD    (LVMSG),A
        LD    A,(USR)           ; the program's drive and user area
        LD    B,A
        LD    A,(DRV)
        JP    LEAVE
RUERR:  LD    A,(SUBNEW)        ; no room: ours away again
        OR    A
        LD    DE,SFCB
        LD    C,19
        CALL  NZ,BDOS
        LD    DE,DBUF
        LD    C,26
        CALL  BDOS
        LD    A,(USR)
        LD    E,A
        LD    C,32
        CALL  BDOS
        CALL  UNBUSY
        JP    BOING

; RUWR - record DE to $$$.SUB at its random record: Z OK
RUWR:   LD    C,26
        CALL  BDOS
        LD    DE,SFCB
        LD    C,34
        CALL  BDOS
        OR    A
        RET
; HOPEN - NZ: TWDESK.COM is in user E of HFCB's drive
HOPEN:  LD    C,32
        CALL  BDOS
        LD    HL,HFCB+12
        CALL  FZERO
        LD    DE,HFCB
        LD    C,15
        CALL  BDOS
        INC   A
        RET
; FZERO - an FCB from HL (its byte 12) on to 0; A = 0
FZERO:  LD    B,24
        XOR   A
FZ1:    LD    (HL),A
        INC   HL
        DJNZ  FZ1
        RET
; RUNAM - "B:NAME" of the program to DE
RUNAM:  LD    A,(DRV)
        ADD   A,'A'
        LD    (DE),A
        INC   DE
        LD    A,':'
        LD    (DE),A
        INC   DE
        LD    HL,(VREC)
        LD    B,8
RN1:    LD    A,(HL)
        CP    ' '
        RET   Z
        LD    (DE),A
        INC   HL
        INC   DE
        DJNZ  RN1
        RET
; RUTYP - ".TYP" of the file to DE
RUTYP:  LD    HL,(VREC)
        LD    BC,8
        ADD   HL,BC
        LD    A,(HL)
        CP    ' '
        RET   Z
        LD    A,'.'
        LD    (DE),A
        INC   DE
        LD    B,3
        JR    RN1
; CMDEND - the command at HL (its length first) ends before DE
CMDEND: XOR   A
        LD    (DE),A
        EX    DE,HL
        SBC   HL,DE
        DEC   L
        EX    DE,HL
        LD    (HL),E
        RET

;---------------------------------------------------------------------
; the end
;---------------------------------------------------------------------
; PTROFF - the mouse on, its pointer hidden until it moves
PTROFF: LD    C,10
        LD    E,4
        JP    TWCM
QUIT:   LD    A,(OLDUSR)        ; the user area and drive as they were
        LD    B,A
        LD    A,(OLDDRV)
; LEAVE - to the CCP with drive A, user B current
LEAVE:  LD    C,A
        LD    A,B
        ADD   A,A
        ADD   A,A
        ADD   A,A
        ADD   A,A
        OR    C
        LD    (0004h),A
        LD    A,(CMV3)
        OR    A
        JR    Z,LVE0
        LD    A,(0004h)         ; CP/M 3 keeps them in the SCB
        PUSH  AF
        AND   0Fh
        LD    E,13h
        CALL  C3SCB
        POP   AF
        RRCA
        RRCA
        RRCA
        RRCA
        AND   0Fh
        LD    E,14h
        CALL  C3SCB
LVE0:   CALL  HGOFF
        LD    HL,OLDSND         ; the old sounds back
        CALL  TWSOFF
        LD    A,(OLDMS)         ; the mouse off, if it was
        CP    0FFh
        JR    NZ,QU1
        LD    C,10
        LD    E,0
        CALL  TWCM
QU1:    LD    HL,OLDMD          ; the mode
        LD    DE,(MODEP)
        LD    BC,3
        LDIR
        LD    C,1
        CALL  TWCM
        LD    A,(OLDMS)         ; the mouse stays on, but no pointer until it moves
        INC   A
        CALL  NZ,PTROFF
        LD    E,1Ah
        LD    C,2
        CALL  BDOS
        LD    A,(LVMSG)         ; what comes next, while the CCP loads it
        OR    A
        JP    Z,0
        LD    HL,BMSG
LV1:    LD    A,(HL)
        OR    A
        JR    Z,LV2
        PUSH  HL
        LD    E,A
        LD    C,2
        CALL  BDOS
        POP   HL
        INC   HL
        JR    LV1
LV2:    LD    A,(CMV3)
        OR    A
        JP    Z,0
        LD    DE,MRUNNL         ; (CP/M 3's CCP starts no line of its own: what
        LD    C,9               ; the program says has to be below, for TWDESK's
        CALL  BDOS              ; look at the cursor afterwards)
        LD    HL,CMD1+1
        JP    C3CHN
        ENDIF
