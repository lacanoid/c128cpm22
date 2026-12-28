;=====================================================================
; clkdate.inc - dates for TWCLOCK.COM: day, month, year from the days since
; 1.1.1978 (= 1, as CP/M 3 counts) and back, the weekday, the moon.
; 1978-2077. tests/test_clock.py tries every day.
;=====================================================================

; MDAYS - A = the days of month C (1-12) in YEAR; keeps HL, DE
MDAYS:  PUSH  HL
        LD    HL,TMDAY-1
        LD    B,0
        ADD   HL,BC
        LD    A,C
        CP    2
        LD    A,(HL)
        POP   HL
        RET   NZ
; LEAP: 29 in a leap year (1978-2077: every fourth)
        LD    A,(YEAR)
        AND   3
        LD    A,28
        RET   NZ
        INC   A
        RET
; YDAYS - BC = the days of YEAR
YDAYS:  LD    BC,365
        LD    A,(YEAR)
        AND   3
        RET   NZ
        INC   BC
        RET
; TODAYN - DAYN from DAY, MONTH, YEAR; carry: no such date. Keeps HL
TODAYN: PUSH  HL
        LD    HL,(YEAR)
        LD    DE,1978
        OR    A
        SBC   HL,DE
        JR    C,TDN9
        LD    DE,100
        SBC   HL,DE
        CCF
        JR    C,TDN9
        LD    A,(MONTH)
        DEC   A
        CP    12
        CCF
        JR    C,TDN9
        LD    A,(MONTH)
        LD    C,A
        CALL  MDAYS
        LD    HL,DAY
        CP    (HL)
        JR    C,TDN9
        LD    A,(HL)
        OR    A
        SCF
        JR    Z,TDN9
        LD    DE,(YEAR)         ; the years before
        LD    HL,1978
        LD    (YEAR),HL
        LD    HL,0
TDN1:   LD    A,(YEAR)          ; (100 years at most: the low byte will do)
        CP    E
        JR    Z,TDN2
        CALL  YDAYS
        ADD   HL,BC
        PUSH  HL
        LD    HL,(YEAR)
        INC   HL
        LD    (YEAR),HL
        POP   HL
        JR    TDN1
TDN2:
        LD    C,1               ; the months before
TDN3:   LD    A,(MONTH)
        CP    C
        JR    Z,TDN4
        CALL  MDAYS
        LD    E,A
        LD    D,0
        ADD   HL,DE
        INC   C
        JR    TDN3
TDN4:   LD    A,(DAY)
        LD    E,A
        LD    D,0
        ADD   HL,DE
        LD    (DAYN),HL
        OR    A
TDN9:   POP   HL
        RET
; DAYNTO - DAY, MONTH, YEAR, WDAY (0 = Sunday) from DAYN
DAYNTO: LD    HL,1978
        LD    (YEAR),HL
        LD    HL,(DAYN)
DNT1:   CALL  YDAYS
        OR    A
        SBC   HL,BC
        JR    C,DNT2
        JR    Z,DNT2
        PUSH  HL
        LD    HL,(YEAR)
        INC   HL
        LD    (YEAR),HL
        POP   HL
        JR    DNT1
DNT2:   ADD   HL,BC
        LD    C,1
DNT3:   CALL  MDAYS
        LD    E,A
        LD    D,0
        OR    A
        SBC   HL,DE
        JR    C,DNT4
        JR    Z,DNT4
        INC   C
        JR    DNT3
DNT4:   ADD   HL,DE
        LD    A,L
        LD    (DAY),A
        LD    A,C
        LD    (MONTH),A
        LD    HL,(DAYN)
        DEC   HL                ; 1.1.1978 was a Sunday
        LD    DE,7
        CALL  DIV
        LD    A,L
        LD    (WDAY),A
        RET
; DIV - HL / DE: BC, the rest HL
DIV:    LD    B,H
        LD    C,L
        LD    HL,0
        LD    A,16
DIV1:   SLA   C
        RL    B
        ADC   HL,HL
        SBC   HL,DE
        JR    NC,DIV2
        ADD   HL,DE
        JR    DIV3
DIV2:   INC   C
DIV3:   DEC   A
        JR    NZ,DIV1
        RET
; MOONPH - A = the moon's phase, 0 new, 4 full: new on 6 January 2000,
; 18:14; 49 months are 1447 days
MOONPH: LD    HL,(DAYN)
        LD    A,H
        OR    L
        LD    A,4
        RET   Z
        LD    DE,8041
        OR    A
        SBC   HL,DE
        JR    NC,MPH1
        LD    DE,1447*6
        ADD   HL,DE
MPH1:   LD    DE,1447
        CALL  DIV
        ADD   HL,HL             ; in 1/32 days, 945 a month
        ADD   HL,HL
        ADD   HL,HL
        ADD   HL,HL
        ADD   HL,HL
        LD    DE,945-24
        ADD   HL,DE
        LD    DE,945
        CALL  DIV
        ADD   HL,HL             ; rounded to an eighth
        ADD   HL,HL
        ADD   HL,HL
        LD    DE,472
        ADD   HL,DE
        LD    DE,945
        CALL  DIV
        LD    A,C
        AND   7
        RET

TMDAY:  DB    31,28,31,30,31,30,31,31,30,31,30,31
DAY:    DB    1
MONTH:  DB    1
YEAR:   DW    0
WDAY:   DB    0
DAYN:   DW    0
