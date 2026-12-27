;=====================================================================
; cide.inc - C.COM's menu, and the way through CC, CLINK and back
;
; The compiler needs all of the memory, so C.COM ends and comes back: it
; writes $$$.SUB (A:, user 0: our CCP reads it there) and starts itself
; with a mark after the name:
;
;   R:  CC NAME.C / C NAME.C *1 line args       CC is done: a mistake?
;       CLINK NAME / NAME args / C NAME.C *3 line args      it has run
;   C:  CC NAME.C / C NAME.C *4 ... / CLINK NAME / C NAME.C *2 ...
;
; On CP/M 3 the same commands go to the CCP as one line, CC ...!C ... (;
; between them for ZCCP), from where we are: no file. The line has room for
; MAXARG characters of parameters.
;
; CC writes its messages to PROGERRS.$$$ ("NAME.C: line: text"): the first
; one's line is shown in the editor, :cn goes to the next.
;=====================================================================
ERRSZ   EQU   1024
MAXARG  EQU   34

CSTART: LD    C,12              ; CP/M 3?
        CALL  BDOS
        CP    30h
        JR    C,CS0
        LD    A,'!'
        LD    (C3SEP),A
        LD    HL,(ZENV)         ; ZCCP: its name there, or 3 bytes on
        CALL  ISZENV
        JR    Z,CS0A
        LD    HL,(ZENV)
        INC   HL
        INC   HL
        INC   HL
        CALL  ISZENV
        JR    NZ,CS0
CS0A:   LD    A,';'
        LD    (C3SEP),A
CS0:    LD    HL,LBUF           ; "*n line args"?
        LD    B,0
CS1:    LD    A,(HL)
        OR    A
        JR    Z,CS2
        CP    '*'
        JR    Z,CS3
        INC   HL
        JR    CS1
CS3:    LD    (HL),0
        INC   HL
        LD    B,(HL)
        INC   HL
        PUSH  BC
        CALL  SKIPSP
        CALL  GETNUM
        LD    (CLINE1),BC
        CALL  SKIPSP
        LD    DE,PARGS
        LD    B,MAXARG
CS3A:   LD    A,(HL)
        LD    (DE),A
        OR    A
        JR    Z,CS3B
        INC   HL
        INC   DE
        DJNZ  CS3A
        XOR   A
        LD    (DE),A
CS3B:   POP   BC
CS2:    LD    A,B
        LD    (STAGE),A
        OR    A                 ; the first time: the menu at once
        JR    NZ,CS4
        LD    A,1Ah
        CALL  OUT
CS4:    LD    HL,LBUF
        CALL  SKIPSP
        OR    A
        JP    Z,CMENU
        CALL  CNAME
        LD    HL,MBADN
        CALL  C,SAYB
        JP    C,CMENU
        CALL  EDIT
        LD    BC,(CLINE1)
        LD    A,B
        OR    C
        CALL  NZ,EXGO
        LD    A,(STAGE)
        CP    '1'
        JP    Z,CCDONE
        CP    '4'
        JP    Z,CCDONE
        CP    '2'
        JR    Z,CS5
        CP    '3'
        JP    NZ,CMENU
        LD    HL,TCOM           ; it has run
        CALL  THERE
        JR    Z,CS6
        LD    A,1
        LD    (COMOK),A
CS6:    LD    HL,MBACK2
        CALL  PRT
        CALL  RAWIN
        CALL  NOMSG
        JP    CMENU
CS5:    LD    HL,TCOM           ; CLINK is done
        CALL  THERE
        LD    HL,MNOCOM
        JR    Z,CS6A
        LD    A,1
        LD    (COMOK),A
        LD    HL,MCOMP
        CALL  SAY
        JR    CMENU
CS6A:   CALL  SAYB
        LD    HL,MBACK2
        CALL  PRT
        CALL  RAWIN

;---------------------------------------------------------------------
; the menu
;---------------------------------------------------------------------
CMENU:  LD    SP,STACK
        LD    HL,MMENU1
        CALL  PRT
        LD    HL,FNAME
        LD    A,(FHAS)
        OR    A
        CALL  NZ,PRNAM
        LD    HL,MMENU2
        CALL  PRT
        LD    HL,PARGS
        CALL  PRT
        LD    HL,MMENU3
        CALL  PRT
        LD    HL,TEXT           ; lines, characters, free
        LD    DE,(TEND)
        CALL  CNTLF
        CALL  PRNUM
        LD    HL,MLINES
        CALL  PRT
        LD    HL,MCOMMA
        CALL  PRT
        LD    HL,(TEND)
        LD    DE,TEXT
        OR    A
        SBC   HL,DE
        CALL  PRNUM
        LD    HL,MCHARS
        CALL  PRT
        LD    A,(MOD)
        OR    A
        LD    HL,MMOD
        CALL  NZ,PRT
        LD    HL,MFREE
        CALL  PRT
        LD    HL,(LIM)
        LD    DE,(TEND)
        OR    A
        SBC   HL,DE
        LD    DE,SPARE
        SBC   HL,DE
        JR    NC,CMU1
        LD    HL,0
CMU1:    CALL  PRNUM
        LD    HL,MMENU4
        CALL  PRT
        LD    HL,MBUF           ; what the last command said
        CALL  PRT
        CALL  NOMSG
        LD    HL,MPROMP
        CALL  PRT
CMU2:    CALL  RAWIN
        CP    'a'
        JR    C,CMU3
        CP    'z'+1
        JR    NC,CMU3
        SUB   20h
CMU3:    LD    HL,MENTAB
        CALL  FIND
        JR    C,CMU4
        LD    DE,CMENU
        PUSH  DE
        JP    (HL)
CMU4:    CP    ' '
        JP    Z,CMENU
        CALL  BEEP
        JR    CMU2
MENTAB: DB    'E'
        DW    CEDIT
        DB    'W'
        DW    CWORK
        DB    'R'
        DW    CRUN
        DB    'C'
        DW    CCOMP
        DB    'S'
        DW    CSAVE
        DB    'P'
        DW    CPARM
        DB    'D'
        DW    CDIR
        DB    'H'
        DW    CHELP
        DB    'Q'
        DW    CQUIT
        DB    0

CEDIT:  CALL  NEEDNM
        RET   C
        CALL  NOMSG
        LD    HL,MHINT          ; how to leave, how to get help (the user)
        LD    A,(COLS)
        CP    80
        JR    NC,CED1
        LD    HL,MHINT4
CED1:   CALL  SAY
CEDIT1: CALL  CREDR
        JP    MAIN

; XHELP - :h in the editor; CHELP - C.HLP a page at a time
XHELP:  CALL  CHELP
        JP    CREDR
CHELP:  LD    HL,HLPNAM         ; here, or in user 0
        LD    DE,HLPNAM+9
        CALL  THERE1
        LD    A,0FFh
        JR    NZ,CHL1
        CALL  USER0
        LD    HL,HLPNAM
        LD    DE,HLPNAM+9
        CALL  THERE1
        LD    A,0
        JR    NZ,CHL1
        CALL  USERX
        LD    HL,MNOHLP
        JP    SAYB
CHL1:   LD    (HLPU),A
        LD    A,1Ah
        CALL  OUT
        LD    B,ROWS-1          ; B = lines left on this page
CHL2:   PUSH  BC
        LD    DE,FCB
        LD    C,20
        CALL  BDOS
        POP   BC
        OR    A
        JR    NZ,CHL5
        LD    HL,DMA
CHL3:   LD    A,(HL)
        CP    1Ah
        JR    Z,CHL5
        CALL  OUT
        LD    A,(HL)
        CP    LF
        JR    NZ,CHL4
        DJNZ  CHL4
        PUSH  HL
        LD    HL,MMORE
        CALL  PRT
        CALL  RAWIN
        POP   HL
        CP    ESC
        JR    Z,CHL6
        LD    A,1Ah
        CALL  OUT
        LD    B,ROWS-1
CHL4:   INC   L
        JR    NZ,CHL3
        JR    CHL2
CHL5:   LD    HL,MKEY3
        CALL  PRT
        CALL  RAWIN
CHL6:   LD    A,(HLPU)
        OR    A
        CALL  Z,USERX
        RET

CSAVE:  CALL  NEEDNM
        RET   C
        JP    WRITE

CQUIT:  CALL  ASKSAV
        RET   C
        LD    A,1Ah
        CALL  OUT
        JP    0

; NEEDNM - a work file is needed: ask for it (C: none given)
NEEDNM: LD    A,(FHAS)
        OR    A
        RET   NZ
CWORK:  CALL  ASKSAV
        RET   C
        LD    HL,MASKNM
        CALL  ASKLIN
        RET   C
        LD    HL,LBUF
        CALL  SKIPSP
        OR    A
        SCF
        RET   Z
        CALL  CNAME
        LD    HL,MBADN
        JP    C,WRERR           ; (says it, C)
        XOR   A                 ; the parameters were the other one's
        LD    (PARGS),A
        LD    A,1Ah
        CALL  OUT
        CALL  EDIT
        LD    A,(FHAS)          ; (too big: none again)
        OR    A
        RET   NZ
        SCF
        RET

CPARM:  LD    HL,MASKPA
        CALL  ASKLIN
        RET   C
        LD    HL,LBUF
        LD    DE,PARGS
        LD    BC,MAXARG
        LDIR
        XOR   A
        LD    (DE),A
        RET

; CNAME - FNAME = the name at HL, type .C if it has none (C: bad)
CNAME:  LD    DE,TFCB
        CALL  PARSE
        RET   C
        LD    HL,TFCB+9
        LD    A,(HL)
        CP    ' '
        JR    NZ,CNM1
        LD    (HL),'C'
CNM1:   CALL  SETNAM
        OR    A
        RET

; ASKLIN - a line after the text HL, in LBUF (C: cancelled)
ASKLIN: PUSH  HL
        LD    BC,ROWS*256
        CALL  GOTO
        LD    A,'T'
        CALL  ESCC
        POP   HL
        CALL  PRT
        XOR   A
        LD    (PLAY),A
        LD    (RECN),A
        JP    CDIN

; ASKSAV - the text has changed: save it? C: no answer, or not saved
ASKSAV: LD    A,(MOD)
        OR    A
        RET   Z
        LD    BC,ROWS*256
        CALL  GOTO
        LD    A,'T'
        CALL  ESCC
        LD    HL,MASKSV
        CALL  PRT
AS1:    CALL  RAWIN
        CP    ESC
        SCF
        RET   Z
        AND   5Fh
        CP    'Y'
        JR    Z,AS2
        CP    'N'
        JR    NZ,AS1
        XOR   A
        LD    (MOD),A
        RET
AS2:    LD    A,(FHAS)
        OR    A
        JP    NZ,WRITE
        LD    HL,MNONAM
        JP    WRERR

; CQED - :q in the editor: the menu; after :q! the file as it is on disk
CQED:   LD    A,(MOD)
        OR    A
        JP    Z,CMENU
        LD    A,(FHAS)
        OR    A
        PUSH  AF
        CALL  NZ,EDIT
        POP   AF
        CALL  Z,NEWTXT
        CALL  NOMSG
        JP    CMENU

; CDIR - the .C and .H files on the work file's drive
CDIR:   LD    HL,MDIR
        CALL  PRT
        LD    A,'C'
        CALL  CDIR1
        LD    A,'H'
        CALL  CDIR1
        LD    HL,MKEY2
        CALL  PRT
        JP    RAWIN
CDIR1:  LD    (DIRFCB+9),A
        LD    DE,DMA
        LD    C,26
        CALL  BDOS
        LD    HL,DIRFCB
        CALL  FCBCPY
        LD    A,(FNAME)
        LD    (FCB),A
        LD    A,(COLS)          ; names in a row: 13 columns each
        LD    B,0
CD21:   INC   B
        SUB   13
        JR    NC,CD21
        DEC   B
        LD    A,B
        LD    (DIRN),A
        LD    (DIRC),A
        LD    C,17
CD22:   LD    DE,FCB
        CALL  BDOS
        CP    0FFh
        JR    Z,CD24
        RRCA
        RRCA
        RRCA
        ADD   A,80h
        LD    L,A
        LD    H,0
        LD    (HL),0
        LD    B,9
CD23:   INC   L                 ; the attribute bits away
        RES   7,(HL)
        DJNZ  CD23
        LD    A,L
        SUB   9
        LD    L,A
        CALL  PRNAM
        LD    HL,DIRC
        DEC   (HL)
        JR    NZ,CD25
        LD    A,(DIRN)
        LD    (HL),A
        LD    HL,MCRLF
        CALL  PRT
        JR    CD26
CD25:   LD    A,' '             ; up to the next column
        CALL  OUT
        LD    A,E
        INC   E
        CP    (NBUF2+12)&0FFh
        JR    C,CD25
CD26:   LD    C,18
        JR    CD22
CD24:   LD    A,(DIRC)
        LD    HL,DIRN
        CP    (HL)
        LD    HL,MCRLF
        JP    NZ,PRT
        RET

;---------------------------------------------------------------------
; compile and run
;---------------------------------------------------------------------
CCOMP:  LD    A,'4'
        JR    CRN1
CRUN:   LD    A,'1'
CRN1:   LD    (STAGE),A
        CALL  NEEDNM
        RET   C
        LD    A,(MOD)
        OR    A
        CALL  NZ,WRITE
        RET   C
        LD    HL,FNAME          ; on the disk?
        LD    DE,FNAME+9
        CALL  THERE1
        LD    HL,MNOFIL
        JP    Z,SAYB
        LD    A,(COMOK)
        OR    A
        JR    Z,CRN2
        LD    A,(STAGE)         ; it is compiled already
        CP    '1'
        LD    HL,MCOMP
        JP    NZ,SAY
        LD    A,1Ah
        CALL  OUT
        CALL  SUBNEW
        LD    A,'3'
        CALL  CBACK
        CALL  CPROG
        JP    SUBGO
CRN2:   LD    HL,CCNAME         ; the compiler is here?
        LD    DE,CCNAME+9
        CALL  THERE1
        JR    NZ,CRN3
        CALL  USER0
        LD    HL,CCNAME
        LD    DE,CCNAME+9
        CALL  THERE1
        PUSH  AF
        CALL  USERX
        POP   AF
        LD    HL,MNOCC
        JP    Z,SAYB
CRN3:   LD    HL,ERRNAM         ; the last time's results away
        CALL  KILL
        LD    HL,TCRL
        CALL  KILLT
        LD    HL,TCOM
        CALL  KILLT
        LD    A,1Ah
        CALL  OUT
        LD    HL,MCING
        CALL  PRT
        LD    HL,FNAME
        CALL  PRNAM
        LD    HL,MCRLF
        CALL  PRT
        CALL  SUBNEW
        LD    A,(STAGE)
        CALL  CBACK
        LD    HL,MCC
        CALL  CBEG
        CALL  CADDN
        CALL  SUBADD
        JP    SUBGO

; CCDONE - CC has run: into the editor at the first mistake, or on
CCDONE: CALL  NOMSG
        CALL  LOADER
        JR    C,CCD1
        LD    HL,MCRLF
        CALL  PRT
        CALL  XCN
        JP    CEDIT1
CCD1:   LD    HL,TCRL
        CALL  THERE
        JR    NZ,CCD2
        LD    HL,MNOCRL         ; no mistakes, but no .CRL: stopped, disk
        CALL  SAY               ; full ...
        LD    HL,MBACK2
        CALL  PRT
        CALL  RAWIN
        JP    CMENU
CCD2:   LD    HL,MCRLF
        CALL  PRT
        CALL  SUBNEW
        LD    A,(STAGE)
        CP    '1'
        LD    A,'2'
        JR    NZ,CCD3
        LD    A,'3'
        CALL  CBACK
        CALL  CPROG
        JR    CCD4
CCD3:   CALL  CBACK
CCD4:   LD    HL,MCLINK
        CALL  CBEG
        CALL  CADDB
        CALL  SUBADD
        JP    SUBGO

; LOADER - PROGERRS.$$$ to ERRB (C: there is none)
LOADER: LD    HL,ERRNAM
        CALL  FCBCPY
        LD    HL,ERRB
        LD    DE,ERRB+ERRSZ+SPARE
        CALL  LOADF
        JR    NC,LDE1
        OR    A
        SCF
        RET   NZ
LDE1:   LD    HL,(LPTR)
        LD    (HL),0
        LD    HL,ERRB
        LD    (ERRP),HL
        LD    A,(HL)
        OR    A
        SCF
        RET   Z
        LD    HL,TEXT
        LD    DE,(TEND)
        CALL  CNTLF
        LD    (ERRTOT),HL
        OR    A
        RET

; XCN - :cn, the next mistake: its line, and what it is
XCN:    LD    HL,(ERRP)
        LD    A,H
        OR    L
        JR    NZ,XCN0
        LD    HL,MNOERR
        JP    SAYB
XCN0:   LD    A,(HL)
        OR    A
        JR    NZ,XCN1
        LD    HL,ERRB           ; after the last one: the first again
XCN1:   LD    (ERRL),HL
        LD    BC,0
XCN2:   LD    A,(HL)            ; its end: a 0 there for SAY
        CP    LF
        JR    Z,XCN3
        OR    A
        JR    Z,XCN4
        INC   HL
        JR    XCN2
XCN3:   LD    (HL),0
        INC   HL
XCN4:   PUSH  HL
        CALL  XCNSH
        POP   HL
        LD    (ERRP),HL
        DEC   HL                ; the LF again
        LD    (HL),LF
        RET
XCNSH:  LD    HL,(ERRL)         ; "NAME.C: line: text"
        CALL  AFTCOL
        JR    C,XCN6
        CALL  GETNUM
        LD    A,B
        OR    C
        JR    Z,XCN6
        LD    A,(HL)
        CP    ':'
        JR    NZ,XCN6
        PUSH  HL
        PUSH  BC
        CALL  ISWORK            ; in the work file, not one it includes
        POP   BC
        POP   HL
        JR    NZ,XCN6
        INC   HL
        PUSH  HL
        LD    HL,TEXT           ; lines added or gone since then
        LD    DE,(TEND)
        PUSH  BC
        CALL  CNTLF
        LD    DE,(ERRTOT)
        OR    A
        SBC   HL,DE
        POP   BC
        ADD   HL,BC
        LD    B,H
        LD    C,L
        LD    A,B
        OR    A
        JP    M,XCN5
        OR    C
        CALL  NZ,EXGO
XCN5:   POP   HL
        CALL  SKIPSP
        CALL  SAYB
        LD    HL,MCNH
        JP    MADD
XCN6:   LD    HL,(ERRL)
        JP    SAYB
; AFTCOL - HL past the next ": " (C: none)
AFTCOL: LD    A,(HL)
        OR    A
        SCF
        RET   Z
        INC   HL
        CP    ':'
        JR    NZ,AFTCOL
        LD    A,(HL)
        CP    ' '
        JR    NZ,AFTCOL
        INC   HL
        OR    A
        RET
; ISWORK - Z: the line at ERRL is about FNAME
ISWORK: LD    HL,FNAME
        CALL  NAMSTR
        LD    DE,NBUF2
        LD    HL,(ERRL)
        LD    A,(FNAME)         ; (a drive only if both have one)
        OR    A
        JR    Z,ISW1
        INC   HL
        LD    A,(HL)
        DEC   HL
        CP    ':'
        JR    Z,ISW1
        INC   DE
        INC   DE
ISW1:   LD    A,(DE)
        OR    A
        JR    Z,ISW2
        CP    (HL)
        RET   NZ
        INC   HL
        INC   DE
        JR    ISW1
ISW2:   LD    A,(HL)
        CP    ':'
        RET

; GETNUM - BC = the number at HL, HL after it
GETNUM: LD    BC,0
GN1:    LD    A,(HL)
        SUB   '0'
        RET   C
        CP    10
        RET   NC
        INC   HL
        PUSH  HL
        LD    H,B
        LD    L,C
        ADD   HL,HL
        ADD   HL,HL
        ADD   HL,BC
        ADD   HL,HL
        LD    C,A
        LD    B,0
        ADD   HL,BC
        LD    B,H
        LD    C,L
        POP   HL
        JR    GN1

;---------------------------------------------------------------------
; $$$.SUB: the last command first
;---------------------------------------------------------------------
SUBNEW: LD    A,(C3SEP)
        OR    A
        JR    Z,SBN1
        LD    HL,C3END          ; CP/M 3: a line, from its end on
        LD    (HL),0
        LD    (C3P),HL
        RET
SBN1:   CALL  USER0
        LD    HL,SUBNAM
        CALL  KILL
        LD    HL,SUBNAM
        CALL  FCBCPY
        LD    DE,FCB
        LD    C,22
        CALL  BDOS
        INC   A
        RET   NZ
SUBBAD: CALL  USERX
        LD    HL,MNOSUB
        CALL  SAYB
        JP    CMENU
; CBEG - a command starts with the text HL; CADD - and HL
CBEG:   LD    DE,CBUF+1
        LD    (CBP),DE
CADD:   LD    DE,(CBP)
CA1:    LD    A,(HL)
        LD    (DE),A
        INC   HL
        OR    A
        JR    Z,CA2
        INC   DE
        JR    CA1
CA2:    LD    (CBP),DE
        RET
CADDN:  LD    HL,FNAME          ; the work file
        CALL  NAMSTR
        LD    HL,NBUF2
        JR    CADD
CADDB:  LD    HL,FNAME          ; without its type
        CALL  NAMSTR
        LD    HL,NBUF2
CAB1:   LD    A,(HL)
        OR    A
        JR    Z,CAB2
        CP    '.'
        JR    Z,CAB2
        INC   HL
        JR    CAB1
CAB2:   LD    (HL),0
        LD    HL,NBUF2
        JR    CADD
; CPROG - the command "NAME args"
CPROG:  LD    HL,MCRLF+2        ; (empty)
        CALL  CBEG
        CALL  CADDB
        LD    A,(PARGS)
        OR    A
        JR    Z,SUBADD
        LD    HL,MSPC
        CALL  CADD
        LD    HL,PARGS
        CALL  CADD
        JR    SUBADD
; CBACK - the command "C NAME.C *A line args"
CBACK:  PUSH  AF
        LD    HL,MCSELF
        CALL  CBEG
        CALL  CADDN
        LD    HL,MSTAR
        CALL  CADD
        POP   AF
        LD    HL,(CBP)
        LD    (HL),A
        INC   HL
        LD    (HL),' '
        INC   HL
        LD    (CBP),HL
        LD    HL,(CUR)          ; the cursor's line
        CALL  LSTART
        EX    DE,HL
        LD    HL,TEXT
        CALL  CNTLF
        INC   HL
        LD    DE,NBUF2
        CALL  DEC16
        XOR   A
        LD    (DE),A
        LD    HL,NBUF2
        CALL  CADD
        LD    HL,MSPC
        CALL  CADD
        LD    HL,PARGS
        CALL  CADD
; SUBADD - CBUF to $$$.SUB; CP/M 3: before the commands we have
SUBADD: LD    A,(C3SEP)
        OR    A
        JR    Z,SBA1
        LD    HL,(CBP)
        LD    DE,CBUF+1
        OR    A
        SBC   HL,DE
        LD    B,H
        LD    C,L
        LD    HL,(C3P)
        LD    D,(HL)            ; (0: the first one)
        DEC   HL
        INC   D
        DEC   D
        JR    Z,SBA2
        LD    (HL),A
        DEC   HL
SBA2:   EX    DE,HL
        LD    HL,(CBP)
        DEC   HL
        LDDR
        INC   DE
        LD    (C3P),DE
        RET
SBA1:   LD    HL,(CBP)
        LD    DE,CBUF+1
        OR    A
        SBC   HL,DE
        LD    A,L
        LD    (CBUF),A
        LD    DE,CBUF
        LD    C,26
        CALL  BDOS
        LD    DE,FCB
        LD    C,21
        CALL  BDOS
        OR    A
        RET   Z
        LD    HL,SUBNAM         ; no room
        CALL  KILL
        JP    SUBBAD
SUBGO:  LD    A,(C3SEP)
        OR    A
        LD    HL,(C3P)
        JP    NZ,C3CHN
        LD    DE,FCB
        LD    C,16
        CALL  BDOS
        CALL  USERX
        JP    0

; ISZENV - Z: "Z3ENV" is at HL
ISZENV: LD    DE,MZENV
        LD    B,5
ISZ1:   LD    A,(DE)
        CP    (HL)
        RET   NZ
        INC   HL
        INC   DE
        DJNZ  ISZ1
        RET
MZENV:  DB    "Z3ENV"

USER0:  LD    E,0FFh
        LD    C,32
        CALL  BDOS
        LD    (USRX),A
        LD    E,0
        JR    USR1
USERX:  LD    A,(USRX)
        LD    E,A
USR1:   LD    C,32
        JP    BDOS

; THERE - NZ: the work file with the type HL is there; THERE1 - the name HL,
; type DE; KILL, KILLT - away with it
THERE:  EX    DE,HL
        LD    HL,FNAME
THERE1: CALL  FCBT
        LD    C,15
        CALL  BDOS
        INC   A
        RET
KILLT:  EX    DE,HL
        LD    HL,FNAME
        JR    KIL1
KILL:   LD    D,H
        LD    E,L
        LD    BC,9
        EX    DE,HL
        ADD   HL,BC
        EX    DE,HL
KIL1:   CALL  FCBT
        LD    C,19
        JP    BDOS
FCBT:   PUSH  DE
        CALL  FCBCPY
        POP   HL
        LD    DE,FCB+9
        LD    BC,3
        LDIR
        LD    DE,DMA
        LD    C,26
        CALL  BDOS
        LD    DE,FCB
        RET

;---------------------------------------------------------------------
; printing: PRT - the text HL; ^ changes bright and half bright
;---------------------------------------------------------------------
PRT:    LD    A,(HL)
        OR    A
        RET   Z
        INC   HL
        CP    '^'
        JR    NZ,PRT1
        LD    A,(PRHI)
        XOR   1
        LD    (PRHI),A
        LD    A,'('             ; bright
        JR    NZ,PRT2
        LD    A,')'
PRT2:   CALL  ESCC
        JR    PRT
PRT1:   CALL  OUT
        JR    PRT
PRNUM:  LD    DE,NBUF2
        CALL  DEC16
        XOR   A
        LD    (DE),A
PRN2:   LD    HL,NBUF2
        JR    PRT
PRNAM:  CALL  NAMSTR
        PUSH  DE
        CALL  PRN2
        POP   DE
        RET
; NAMSTR - NBUF2 = the name HL as text; DE = its end
NAMSTR: LD    DE,NBUF2
        LD    A,(HL)
        INC   HL
        OR    A
        JR    Z,NMS1
        ADD   A,'A'-1
        LD    (DE),A
        INC   DE
        LD    A,':'
        LD    (DE),A
        INC   DE
NMS1:   LD    B,8
        CALL  MMPART
        LD    A,(HL)
        CP    ' '
        JR    Z,NMS2
        LD    A,'.'
        LD    (DE),A
        INC   DE
        LD    B,3
        CALL  MMPART
NMS2:   XOR   A
        LD    (DE),A
        RET

MMENU1: DB    1Ah,"^",13,10     ; (half bright)
        DB    "C for CP/M: vi and BDS C 1.60",13,10
        DB    "-------------------------------------",13,10,13,10
        DB    "^W^ork file:  ^",0
MMENU2: DB    "^",13,10,"^P^arameters: ^",0
MMENU3: DB    "^",13,10,13,10
        DB    "^E^dit    ^C^ompile   ^R^un",13,10
        DB    "^S^ave    ^D^irectory ^H^elp  ^Q^uit",13,10,13,10
        DB    "Text:  ",0
MFREE:  DB    13,10,"Free:  ",0
MMENU4: DB    " chars",13,10,13,10,"^",0
MPROMP: DB    13,10,"> ",0
MASKNM: DB    "Work file name: ",0
MASKPA: DB    "Parameters: ",0
MASKSV: DB    "Changed. Save it (Y, N)? ",0
MDIR:   DB    13,10,13,10
MCRLF:  DB    13,10,0
MKEY2:  DB    "- a key: the menu -",0
MBACK2: DB    13,10,"- a key: back to the menu -",0
MCING:  DB    "Compiling ",0
MCC:    DB    "CC ",0
MCLINK: DB    "CLINK ",0
MCSELF: DB    "C ",0
MSTAR:  DB    " *",0
MSPC:   DB    " ",0
MCNH:   DB    "  (:cn next)",0
MHINT:  DB    "vi: i types text. ESC then ZZ: save, to the menu. :h help",0
MHINT4: DB    "ESC, ZZ: the menu  :h: help",0
MMORE:  DB    "- a key: more, ESC: enough -",0
MKEY3:  DB    13,10,"- a key: back -",0
MNOHLP: DB    "C.HLP is not on this drive",0
MNOERR: DB    "No compiler messages",0
MNOCC:  DB    "CC.COM is not on this drive",0
MNOCRL: DB    "Not compiled",0
MNOCOM: DB    "Not linked",0
MCOMP:  DB    "Compiled",0
MNOSUB: DB    "No room on A: for $$$.SUB",0
TCOM:   DB    "COM"
TCRL:   DB    "CRL"
CCNAME: DB    0,"CC      COM"
HLPNAM: DB    0,"C       HLP"
ERRNAM: DB    0,"PROGERRS$$$"
SUBNAM: DB    1,"$$$     SUB"
DIRFCB: DB    0,"????????C  "
PRHI:   DB    1
STAGE:  DB    0
CLINE1: DW    0
COMOK:  DB    0                 ; NAME.COM is as the text is
USRX:   DB    0
DIRN:   DB    0
DIRC:   DB    0
HLPU:   DB    0                 ; 0: the user area is changed
ERRP:   DW    0                 ; the next message (0: none)
ERRL:   DW    0
ERRTOT: DW    0                 ; the text's lines when they were read
CBP:    DW    0
PARGS:  DB    41 DUP (0)
ZENV:   DW    0                 ; HL at our start
C3SEP:  DB    0                 ; CP/M 3: what is between commands
C3P:    DW    0
CBUF:   DB    128 DUP (0)
        DB    160 DUP (0)
C3END:  DB    0
        INCLUDE "cpm3.inc"
