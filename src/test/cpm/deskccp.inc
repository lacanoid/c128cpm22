; deskccp.inc - the desktop disk's shell: what to do next (twrun.z80, SHELL)
;
; What it has to remember while a program runs is in the SCB's four bytes
; for users (06h-09h):
;   06h  0 TWDESK next; 1 TWDESK runs; 2 the A> prompt, wanted by TWDESK's
;        Quit; 3 TWDESK's program runs
;   07h  the program's drive * 16 + the drive TWDESK had at its start
;   08h  that one's user area * 16 + the program's
;   09h  TWDESK's own drive * 16 + 8 (system files are shown) + the kind of
;        file: 0, 1 .BBC, 2 .SCR (TWDESK asks for no key after those)
; TWDESK gets them back as its command tail, in RUNF's form.
CCPFL1  EQU   17h               ; the SCB: bit 7: a command waits at 0080h
SCBDRV  EQU   13h
SCBUSR  EQU   14h
DSKST   EQU   06h

        LD    E,1               ; what a program may have left, as DRI's CCP
        LD    C,44
        CALL  BDOS
        LD    E,0
        LD    C,45
        CALL  BDOS
        LD    DE,0
        LD    C,109
        CALL  BDOS
        LD    DE,'$'
        LD    C,110
        CALL  BDOS
        LD    DE,0080h
        LD    C,26
        CALL  BDOS
        LD    A,DSKST
        CALL  SCBGET
        LD    (AFTER),A
        AND   3
        LD    (STATE),A
        LD    A,CCPFL1
        CALL  SCBGET
        LD    (FLAG1),A
        AND   80h
        JP    NZ,DWAITS
        LD    A,(STATE)
        CP    3
        JP    Z,DBACK
        OR    A
        JP    NZ,DPROMP         ; TWDESK has ended, or the prompt goes on
        LD    A,SCBDRV          ; TWDESK, at the start: from M: if the BIOS starts there
        CALL  SCBGET            ; (REU BOOT ON) and it is there
        CP    12
        JP    NZ,DGA
        LD    HL,MOVL
        LD    DE,FCB
        LD    BC,12
        LDIR
        XOR   A
        CALL  OPEN
        JP    Z,DGA
        LD    A,'M'
        LD    (MDESK),A
DGA:    LD    HL,MDESK
        JP    DGO
; back from TWDESK's program: "A:TWDESK B:X.COM RA00-03"
DBACK:  LD    A,(AFTER)
        LD    B,A
        BIT   4,B
        JP    Z,DBK5
        LD    DE,DSKST+300h     ; first "A:OPEN *=18F"
        CALL  SCBPUT
        LD    A,(AFTER)
        LD    B,A
        LD    HL,MOPB+9
        BIT   5,B
        JP    Z,DBK3
        LD    A,'0'
        BIT   6,B
        JP    Z,DBK1
        INC   A
DBK1:   LD    (HL),A
        INC   HL
        LD    A,'8'
        BIT   7,B
        JP    Z,DBK2
        LD    A,'4'
DBK2:   LD    (HL),A
        INC   HL
DBK3:   BIT   3,B
        JP    Z,DBK4
        LD    (HL),'F'
        INC   HL
DBK4:   LD    (HL),0
        XOR   A
        LD    (DRV),A
        LD    (USR),A
        LD    HL,MOPB
        JP    RUNPRG
DBK5:   LD    A,DSKST+3
        CALL  SCBGET
        LD    C,A
        RRCA
        RRCA
        RRCA
        RRCA
        CALL  DLET
        LD    (MDESK),A
        LD    (MBACK),A
        LD    A,C
        AND   3
        LD    B,A
        ADD   A,A
        ADD   A,B
        LD    HL,TYPS
        LD    E,A
        LD    D,0
        ADD   HL,DE
        LD    A,'-'
        BIT   3,C
        JP    Z,DB1
        LD    A,'S'
DB1:    LD    (MBSYS),A
        LD    DE,MBTYP
        LD    BC,3
        LDIR
        LD    A,DSKST+1
        CALL  SCBGET
        PUSH  AF
        CALL  DLET
        LD    (MBOLD),A
        POP   AF
        RRCA
        RRCA
        RRCA
        RRCA
        CALL  DLET
        LD    (MBDRV),A
        LD    A,DSKST+2
        CALL  SCBGET
        PUSH  AF
        LD    HL,MBPU
        CALL  DTWO
        POP   AF
        RRCA
        RRCA
        RRCA
        RRCA
        LD    HL,MBOU
        CALL  DTWO
        LD    HL,MBACK
; HL = TWDESK's command: user area 0 of the drive it names is current
DGO:    PUSH  HL
        LD    DE,DSKST+100h     ; it runs
        CALL  SCBPUT
        POP   HL
        LD    A,(HL)
        SUB   'A'
        LD    (DRV),A
        XOR   A
        LD    (USR),A
        LD    (QUIET),A
        JP    RUNPRG

; a command waits: TWDESK's two, or something else
DWAITS:
        LD    HL,0080h
        LD    DE,LINE
        LD    BC,128
        LDIR
        LD    HL,LINE           ; the first ends at a !
DW1:    LD    A,(HL)
        OR    A
        JP    Z,DW3
        INC   HL
        CP    '!'
        JP    NZ,DW1
        LD    (SEPAT),HL
        PUSH  HL                ; "d:TWDESK d:NAME.TYP Rduusuu" behind it?
        INC   HL
        LD    DE,MDESK+1
        LD    B,7
DW2:    LD    A,(DE)
        CP    (HL)
        JP    NZ,DW2N
        INC   HL
        INC   DE
        DJNZ  DW2
        JP    DOURS
DW2N:   POP   HL                ; several commands: the CCP's until they are
        LD    A,(STATE)         ; done, and then the prompt
        CP    3
        JP    NZ,DW2S
; "OPEN *TE!OPEN *=18F" from TWDESK's program: the second one puts the screen and the font back (appfile.hz).
; It is kept in the state: bit 4; 5: the screen, 6: in colour, 7: 40 columns; 3: the font
DWB1:   LD    A,(HL)
        OR    A
        JP    Z,DW2S
        INC   HL
        CP    '*'
        JP    NZ,DWB1
        LD    A,(HL)
        CP    '='
        JP    NZ,DWB1
        LD    B,13h
DWB2:   INC   HL
        LD    A,(HL)
        OR    A
        JP    Z,DWB5
        CP    'F'
        JP    NZ,DWB3
        SET   3,B
DWB3:   CP    '1'+1
        JP    NC,DWB4
        SET   5,B
        CP    '1'
        JP    NZ,DWB2
        SET   6,B
DWB4:   CP    '4'
        JP    NZ,DWB2
        SET   7,B
        JP    DWB2
DWB5:   LD    HL,(SEPAT)
        DEC   HL
        LD    (HL),0
        LD    D,B
        LD    E,DSKST
        CALL  SCBPUT
        JP    DRUN
DW2S:   LD    A,(STATE)
        CP    2
        LD    DE,DSKST+100h
        CALL  NZ,SCBPUT
        JP    DCCP
DW3:    LD    A,(STATE)         ; one command: in the prompt's time it is the
        CP    2                 ; CCP's, else the program and then TWDESK
        JP    Z,DCCP
        CP    3                 ; (from TWDESK's program, as SHOW runs REU: the
        LD    DE,DSKST          ; way back stays)
        CALL  NZ,SCBPUT
        LD    A,(FLAG1)         ; it chained from its own drive and user area
        AND   40h               ; (BDOS 47 with E = FF): there, not at the
        LD    (CHAINS),A        ; prompt's: TEKDEMO, whose line names itself
        JP    DRUN
DOURS:  LD    A,(HL)            ; (the space)
        CP    ' '
        JP    NZ,DW2N
        INC   HL
        LD    A,(HL)            ; the program's drive
        SUB   'A'
        ADD   A,A
        ADD   A,A
        ADD   A,A
        ADD   A,A
        LD    C,A
        LD    B,0               ; the kind of file
DO1:    LD    A,(HL)
        OR    A
        JP    Z,DW2N
        INC   HL
        CP    '.'
        JP    NZ,DO2
        LD    A,(HL)
        INC   HL
        LD    D,(HL)
        CP    'B'
        JP    NZ,DO1B
        CP    D
        JP    NZ,DO1
        INC   B
        JP    DO1
DO1B:   CP    'S'
        JP    NZ,DO1
        LD    A,D
        CP    'C'
        JP    NZ,DO1
        LD    B,2
        JP    DO1
DO2:    CP    ' '
        JP    NZ,DO1
        LD    A,(HL)
        CP    'R'
        JP    NZ,DW2N
        INC   HL
        LD    A,(HL)            ; the drive before TWDESK
        SUB   'A'
        AND   0Fh
        OR    C
        LD    (NOTE+1),A
        INC   HL
        CALL  DNUM              ; its user area
        ADD   A,A
        ADD   A,A
        ADD   A,A
        ADD   A,A
        LD    C,A
        LD    A,(HL)
        INC   HL
        CP    'S'
        JP    NZ,DO3
        SET   3,B
DO3:    CALL  DNUM
        OR    C
        LD    (NOTE+2),A
        POP   HL                ; TWDESK's drive
        LD    A,(HL)
        DEC   HL
        LD    (HL),0
        SUB   'A'
        ADD   A,A
        ADD   A,A
        ADD   A,A
        ADD   A,A
        OR    B
        LD    (NOTE+3),A
        LD    A,3
        LD    (NOTE),A
        LD    HL,NOTE
        LD    BC,4*256+DSKST
DO4:    LD    D,(HL)
        LD    E,C
        PUSH  HL
        PUSH  BC
        CALL  SCBPUT
        POP   BC
        POP   HL
        INC   HL
        INC   C
        DJNZ  DO4
; the program of the line LINE: as DRI's CCP, from the current drive and
; user area, or TWRUN's "uuD" in front of it. What we cannot do is its.
DRUN:   LD    A,SCBDRV
        CALL  SCBGET
        LD    (DRV),A
        LD    A,SCBUSR
        CALL  SCBGET
        LD    (USR),A
        LD    A,(CHAINS)
        OR    A
        JP    Z,DR0
        LD    A,3Eh             ; the BDOS's current drive, and user area
        CALL  SCBGET
        LD    (DRV),A
        LD    A,44h
        CALL  SCBGET
        LD    (USR),A
DR0:    LD    HL,LINE
        CALL  SKIPB
        LD    A,(HL)            ; "A:TWRUN 03B "
        OR    A
        JP    Z,DPROMP
        PUSH  HL
        INC   HL
        LD    DE,MTWR
        LD    B,7
DR1:    LD    A,(DE)
        CP    (HL)
        JP    NZ,DR2
        INC   HL
        INC   DE
        DJNZ  DR1
        POP   DE
        JP    RUNLIN
DR2:    POP   HL
        JP    RUNPRG

; DCCP - DRI's CCP with the command that waits; DPROMP - and from now on
DPROMP: LD    DE,DSKST+200h
        CALL  SCBPUT
DCCP:   LD    A,SCBUSR          ; (all as we found it)
        CALL  SCBGET
        LD    (DCUSR),A
        LD    A,SCBDRV
        CALL  SCBGET
        LD    E,A
        LD    C,14
        CALL  BDOS
        LD    HL,NCCP
        LD    DE,FCB
        LD    BC,12
        LDIR
        XOR   A
        CALL  OPEN
        JP    Z,DNOCCP
        LD    E,32
        LD    C,44
        CALL  BDOS
        LD    HL,0100h
DC1:    PUSH  HL
        EX    DE,HL
        LD    C,26
        CALL  BDOS
        LD    DE,FCB
        LD    C,20
        CALL  BDOS
        POP   HL
        LD    DE,4096
        ADD   HL,DE
        OR    A
        JP    Z,DC1
        CALL  LONE
        LD    A,(DCUSR)
        CALL  SETUSR
        LD    DE,0080h
        LD    C,26
        CALL  BDOS
        JP    0100h
DNOCCP: LD    DE,MNOCCP
        LD    C,9
        CALL  BDOS
        LD    C,1
        CALL  BDOS
        LD    DE,DSKST
        CALL  SCBPUT
        JP    0
; DFAIL - the program is not there, too big or has RSXs: the whole line is
; DRI's CCP's (it waits at 0080h still, or again)
DFAIL:  LD    A,(FLAG1)
        AND   80h
        JP    Z,DPROMP          ; TWDESK itself is not there
        LD    HL,(NAME)         ; without "A:TWRUN 03B ", which refuses RSXs:
        LD    A,H               ; from that drive and user area
        OR    A
        JP    Z,DF1
        LD    DE,LINE
        OR    A
        SBC   HL,DE
        LD    DE,0080h
        ADD   HL,DE
        LD    B,D
        LD    C,E
        LDIR
        LD    A,(DRV)
        LD    D,A
        LD    E,SCBDRV
        CALL  SCBPUT
        LD    A,(USR)
        LD    D,A
        LD    E,SCBUSR
        CALL  SCBPUT
DF1:    LD    DE,DSKST+100h     ; (the CCP starts TWDESK after it, then)
        LD    A,(NOTE)
        OR    A
        CALL  NZ,SCBPUT
        JP    DCCP

; DSTART - about to start the program: no command waits any more
DSTART: LD    A,(FLAG1)
        AND   3Fh
        LD    D,A
        LD    E,CCPFL1
        CALL  SCBPUT
        LD    A,(QUIET)
        OR    A
        RET   Z
        LD    DE,MCRLF          ; (where DRI's CCP leaves the cursor)
        LD    C,9
        JP    BDOS

; SCBGET - A = the SCB's byte A; keeps C. SCBPUT - byte E becomes D
SCBGET: PUSH  BC
        LD    (SCBPB),A
        XOR   A
        LD    (SCBPB+1),A
        CALL  SCBCAL
        POP   BC
        RET
SCBPUT: LD    A,E
        LD    (SCBPB),A
        LD    A,D
        LD    (SCBPB+2),A
        LD    A,0FFh
        LD    (SCBPB+1),A
SCBCAL: LD    DE,SCBPB
        LD    C,49
        JP    BDOS
; DLET - A's low half as a drive's letter
DLET:   AND   0Fh
        ADD   A,'A'
        RET
; DTWO - A's low half in two digits at HL; DNUM - two digits at HL
DTWO:   AND   0Fh
        LD    (HL),'0'
        CP    10
        JP    C,DT1
        LD    (HL),'1'
        SUB   10
DT1:    INC   HL
        ADD   A,'0'
        LD    (HL),A
        RET
DNUM:   LD    A,(HL)
        INC   HL
        AND   1
        JP    Z,DN1
        LD    A,10
DN1:    ADD   A,(HL)
        INC   HL
        SUB   '0'
        AND   0Fh
        RET
MDESK:  DB    "A:TWDESK",0
MBACK:  DB    "A:TWDESK "
MBDRV:  DB    "A:X."
MBTYP:  DB    "COM R"
MBOLD:  DB    "A"
MBOU:   DB    "00"
MBSYS:  DB    "-"
MBPU:   DB    "00",0
TYPS:   DB    "COMBBCSCRCOM"
MTWR:   DB    ":TWRUN "
NCCP:   DB    1,"DRICCP  COM"
MOVL:   DB    13,"TWDESK  OVL"
MNOCCP: DB    0Dh,0Ah,"No TWDESK.COM or DRICCP.COM on A: - press a key$"
MCRLF:  DB    0Dh,0Ah,0Dh,0Ah,"$"
STATE:  DB    0
AFTER:  DB    0                 ; as it was, with what is to be put back
SEPAT:  DW    0
MOPB:   DB    "A:OPEN *=",0,0,0,0
FLAG1:  DB    0
CHAINS: DB    0
QUIET:  DB    1                 ; 0: TWDESK, which draws the screen itself
DCUSR:  DB    0
NOTE:   DB    0,0,0,0
SCBPB:  DB    0,0,0,0
DESKGO:
