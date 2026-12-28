;=====================================================================
; systime.inc - set the system's clock, also from a WiC64 (wic64.inc), for
; NET.COM and TWCLOCK.COM; SYSSET alone (SYSONLY) for CONTROL.ACC. Needs
; clkdate.inc (DAYN); BDOS.
;
; The C128's clock is CIA1's time of day. CP/M 3 keeps its time in it too,
; and the date in the SCB; CP/M 2.2 has no date.
;=====================================================================

CIA1    EQU   0DC00h
TOD10   EQU   0DC08h

        IFNDEF SYSONLY          ; (defined: only SYSSET, for the accessories)
; NTGET - ask for the time: HOUR, MIN, SEC, DAYN, with CORR minutes added.
; Z: there. NZ: not a time. Carry: the WiC64 said no, nine times in 20
; seconds (it has no network yet, just after power on); ^C stops that
NTGET:  LD    A,9
        LD    (NTTRY),A
NTG1:   LD    A,15h             ; GET_LOCAL_TIME: HH:MM:SS DD-MM-YYYY
        LD    BC,0
        LD    DE,0
        CALL  WREQ
        CALL  WANSW
        JR    Z,NTG3
        LD    HL,NTTRY
        DEC   (HL)
        SCF
        RET   Z
        LD    B,20              ; two seconds
NTG2:   PUSH  BC
        CALL  NTTEN
        CALL  BCONST
        OR    A
        CALL  NZ,BCONIN
        POP   BC
        CP    CTRLC
        JP    Z,WSTOP
        DJNZ  NTG2
        JR    NTG1
NTG3:   LD    HL,NTBUF
        LD    B,20
NTG4:   PUSH  HL
        PUSH  BC
        CALL  WLEFT
        JR    Z,NTG5
        CALL  WGETB
        POP   BC
        POP   HL
        LD    (HL),A
        INC   HL
        DJNZ  NTG4
        PUSH  HL
        PUSH  BC
NTG6:   CALL  WLEFT             ; (what is over)
        JR    Z,NTG5
        CALL  WGETB
        JR    NTG6
NTG5:   POP   BC
        POP   HL
        LD    (HL),0
        ; (falls into NTPARS)
; NTPARS - NTBUF, 'HH:MM:SS DD-MM-YYYY', and CORR. Z, no carry: a time
NTPARS: LD    HL,NTBUF
        LD    C,':'
        CALL  NTNUM
        CP    24
        JP    NC,NTBAD
        LD    (HOUR),A
        CALL  NTNUM
        CP    60
        JP    NC,NTBAD
        LD    (MIN),A
        LD    C,' '
        CALL  NTNUM
        CP    62                ; (a leap second)
        JP    NC,NTBAD
        CP    60
        JR    C,NTP1
        LD    A,59
NTP1:   LD    (SEC),A
        LD    C,'-'
        CALL  NTNUM
        LD    (DAY),A
        CALL  NTNUM
        LD    (MONTH),A
        CALL  NUM
        LD    (YEAR),DE
        CALL  TODAYN
        JP    C,NTBAD
        LD    A,(HOUR)          ; minutes of the day, + CORR
        LD    E,A
        LD    D,0
        LD    HL,0
        LD    B,60
NTP2:   ADD   HL,DE
        DJNZ  NTP2
        LD    A,(MIN)
        LD    E,A
        ADD   HL,DE
        LD    DE,(CORR)
        ADD   HL,DE
        LD    DE,1440
        BIT   7,H
        JR    Z,NTP3
        ADD   HL,DE             ; the day before
        LD    BC,(DAYN)
        DEC   BC
        LD    (DAYN),BC
        JR    NTP4
NTP3:   OR    A
        SBC   HL,DE
        JR    NC,NTP5
        ADD   HL,DE
        JR    NTP4
NTP5:   LD    BC,(DAYN)         ; the day after
        INC   BC
        LD    (DAYN),BC
NTP4:   LD    DE,60
        CALL  DIV
        LD    A,C
        LD    (HOUR),A
        LD    A,L
        LD    (MIN),A
        CALL  DAYNTO
        XOR   A
        RET
NTBAD:  LD    A,1
        OR    A
        RET
; NTNUM - A = the number at HL (99 at most), then C must be there; else 255
NTNUM:  CALL  NUM
        LD    A,(HL)
        INC   HL
        CP    C
        LD    A,255
        RET   NZ
        LD    A,D
        OR    A
        LD    A,255
        RET   NZ
        LD    A,E
        RET
; NUM - DE = the number at HL
NUM:    LD    DE,0
NUM1:   LD    A,(HL)
        SUB   '0'
        RET   C
        CP    10
        RET   NC
        INC   HL
        PUSH  HL
        LD    H,D
        LD    L,E
        ADD   HL,HL
        ADD   HL,HL
        ADD   HL,DE
        ADD   HL,HL
        LD    E,A
        LD    D,0
        ADD   HL,DE
        EX    DE,HL
        POP   HL
        JR    NUM1

; NTCORR - CORR from +h, -h, +h:mm at HL; HL behind it. Carry: no
NTCORR: LD    A,(HL)
        INC   HL
        LD    (NTSIGN),A
        CP    '+'
        JR    Z,NTC1
        CP    '-'
        SCF
        RET   NZ
NTC1:   LD    A,(HL)
        CP    '0'
        RET   C
        CP    '9'+1
        CCF
        RET   C
        CALL  NUM
        LD    A,D
        OR    A
        SCF
        RET   NZ
        LD    A,23
        CP    E
        RET   C
        LD    B,60
        LD    A,(HL)            ; hours: E
        PUSH  AF
        PUSH  HL
        LD    HL,0
NTC2:   ADD   HL,DE
        DJNZ  NTC2
        LD    (CORR),HL
        POP   HL
        POP   AF
        CP    ':'
        JR    NZ,NTC3
        INC   HL
        CALL  NUM
        LD    A,D
        OR    A
        SCF
        RET   NZ
        LD    A,59
        CP    E
        RET   C
        PUSH  HL
        LD    HL,(CORR)
        ADD   HL,DE
        LD    (CORR),HL
        POP   HL
NTC3:   LD    A,(NTSIGN)
        CP    '+'
        RET   Z                 ; (no carry)
        PUSH  HL
        LD    DE,(CORR)
        LD    HL,0
        OR    A
        SBC   HL,DE
        LD    (CORR),HL
        POP   HL
        OR    A
        RET

; NTTEXT - NTBUF = the time and date as they are now, '$' after them
NTTEXT: LD    HL,NTBUF
        LD    A,(HOUR)
        LD    C,':'
        CALL  NTT2
        LD    A,(MIN)
        CALL  NTT2
        LD    A,(SEC)
        LD    C,' '
        CALL  NTT2
        LD    A,(DAY)
        LD    C,'-'
        CALL  NTT2
        LD    A,(MONTH)
        CALL  NTT2
        PUSH  HL
        LD    HL,(YEAR)
        LD    DE,100
        CALL  DIV
        LD    B,L
        POP   HL
        LD    A,C
        CALL  NTT1
        LD    A,B
        CALL  NTT1
        LD    (HL),'$'
        RET
NTT2:   CALL  NTT1
        LD    (HL),C
        INC   HL
        RET
NTT1:   LD    (HL),'0'-1        ; A, two digits
NTT3:   INC   (HL)
        SUB   10
        JR    NC,NTT3
        ADD   A,'0'+10
        INC   HL
        LD    (HL),A
        INC   HL
        RET

; NTTEN - a tenth of a second, or a little more if the clock stands
NTTEN:  LD    BC,TOD10
        IN    A,(C)
        LD    L,A
        LD    DE,2000h
NTN1:   IN    A,(C)
        CP    L
        RET   NZ
        DEC   DE
        LD    A,D
        OR    E
        JR    NZ,NTN1
        RET

        ENDIF
; SYSV3 - no carry: CP/M 3
SYSV3:  LD    C,12
        CALL  BDOS
        LD    A,L
        CP    30h
        RET
; SYSSET - the system's clock: the time if SETT, the date if SETD
SYSSET: CALL  SYSV3
        JR    NC,SYS3
        LD    A,(SETT)
        OR    A
        RET   Z
        LD    HL,(HOUR)         ; L = hour, H = minute
        LD    A,H
        LD    H,L
        LD    L,A
        CALL  SETTOD
        XOR   A
        RET
SYS3:   LD    HL,(SETD)         ; both
        LD    A,H
        OR    L
        RET   Z
        LD    DE,SCBTIM
        LD    C,105
        CALL  BDOS
        LD    A,(SETD)
        OR    A
        JR    Z,SYS4
        LD    HL,(DAYN)
        LD    (SCBTIM),HL
SYS4:   LD    A,(SETT)
        OR    A
        JR    Z,SYS5
        LD    A,(HOUR)
        CALL  TOBCD
        LD    (SCBTIM+2),A
        LD    A,(MIN)
        CALL  TOBCD
        LD    (SCBTIM+3),A
SYS5:   LD    DE,SCBTIM
        LD    C,104
        CALL  BDOS
        LD    A,(SETT)          ; its seconds are 0 then: ours
        OR    A
        RET   Z
        LD    A,(SEC)
        CALL  TOBCD
        LD    BC,TOD10+1
        OUT   (C),A
        XOR   A
        RET

; SETTOD - the C128's clock: H = hour, L = minute, (SEC)
SETTOD: LD    BC,CIA1+15        ; CRB bit 7 = 0: writes set the clock
        IN    A,(C)
        AND   7Fh
        OUT   (C),A
        LD    A,H
        LD    D,0
        CP    12
        JR    C,STD1
        SUB   12
        LD    D,80h
STD1:   OR    A
        JR    NZ,STD2
        LD    A,12              ; the 6526 turns PM over with a 12
        LD    E,A
        LD    A,D
        XOR   80h
        LD    D,A
        LD    A,E
STD2:   CALL  TOBCD
        OR    D
        LD    BC,TOD10+3        ; hours stop it, tenths start it
        OUT   (C),A
        LD    A,L
        CALL  TOBCD
        LD    BC,TOD10+2
        OUT   (C),A
        LD    A,(SEC)
        CALL  TOBCD
        LD    BC,TOD10+1
        OUT   (C),A
        XOR   A
        DEC   C
        OUT   (C),A
        RET
TOBCD:  LD    B,0FFh            ; A to BCD
TBC1:   INC   B
        SUB   10
        JR    NC,TBC1
        ADD   A,10
        LD    C,A
        LD    A,B
        ADD   A,A
        ADD   A,A
        ADD   A,A
        ADD   A,A
        OR    C
        RET

HOUR:   DB    0                 ; (in this order)
MIN:    DB    0
SEC:    DB    0
SETD:   DB    0                 ; (in this order)
SETT:   DB    0
CORR:   DW    0                 ; minutes to add
SCBTIM: DS    5
        IFNDEF SYSONLY
NTTRY:  DB    0
NTSIGN: DB    0
NTBUF:  DS    21
        ENDIF
