; bdosrand.asm - random BDOS calls, for tests/test_bdosfast.py: what each gives back (A, HL, the FCB, the
; DMA buffer) goes into a sum, printed now and then. SEED: -D
        CPU   Z80
        ORG   0100h
START:  LD    SP,STK
        LD    HL,ZERO
        LD    DE,ZERO+1
        LD    BC,STK-ZERO-1
        LD    (HL),0
        LDIR
        LD    HL,(SEEDV)
        LD    (RND),HL
        LD    BC,CALLS
MAIN:   PUSH  BC
        CALL  RAND              ; the FCB: one of four
        AND   3
        LD    HL,FCBS
        LD    DE,36
        JR    Z,M2
        LD    B,A
M1:     ADD   HL,DE
        DJNZ  M1
M2:     LD    (FP),HL
        EX    DE,HL             ; its drive and name as they were (after a rename, say)
        LD    HL,NAMES-FCBS
        ADD   HL,DE
        LD    BC,12
        LDIR
        LD    A,(LASTF)         ; after a rename (it leaves a block number there), and at times: it as new
        CP    23
        JR    Z,M2B
        CALL  RAND
        AND   15
        JR    NZ,M3
M2B:    LD    HL,FCBS+12
        LD    C,4
        CP    23
        JR    Z,M2C
        LD    HL,(FP)
        LD    DE,12
        ADD   HL,DE
        LD    C,1
M2C:    LD    B,24
M2A:    LD    (HL),0
        INC   HL
        DJNZ  M2A
        LD    DE,12
        ADD   HL,DE
        DEC   C
        JR    NZ,M2C
M3:     CALL  RAND              ; a random record
        LD    HL,(FP)
        LD    DE,33
        ADD   HL,DE
        LD    (HL),A
        INC   HL
        CALL  RAND
        AND   1
        LD    (HL),A
        INC   HL
        LD    (HL),0
        CALL  RAND              ; the buffer
        LD    (0080h),A
        LD    (00FFh),A
        CALL  RAND
        AND   31
        LD    HL,FUNCS
        LD    E,A
        LD    D,0
        ADD   HL,DE
        LD    A,(HL)
        LD    C,A
        LD    DE,(FP)
        CP    9
        JR    NZ,M4
        LD    DE,TEXT
M4:     CP    2
        JR    NZ,M5
        CALL  RAND
        AND   7
        LD    HL,CHARS
        LD    E,A
        LD    D,0
        ADD   HL,DE
        LD    E,(HL)
        LD    C,2
M5:     CP    32
        JR    NZ,M6
        CALL  RAND
        AND   1
        LD    E,A
        LD    C,32
M6:     LD    A,C
        CP    18                ; after "make" it would look for the BDOS's own mark: a search first
        JR    NZ,M7
        PUSH  DE
        LD    C,17
        CALL  5
        POP   DE
        LD    C,18
M7:     LD    A,C
        LD    (LASTF),A
        CP    23                ; to the name of one of the first two
        JR    NZ,M8
        PUSH  DE
        LD    HL,16
        ADD   HL,DE
        EX    DE,HL
        LD    HL,NAMES
        CALL  RAND
        AND   1
        JR    Z,M7A
        LD    HL,NAMES+36
M7A:    LD    BC,12
        LDIR
        POP   DE
        LD    C,23
M8:     CALL  5
        CALL  SUM               ; A = L, B = H
        LD    A,B
        CALL  SUM
        LD    A,H
        CALL  SUM
        LD    A,L
        CALL  SUM
        LD    HL,(FP)
        LD    B,36
        CALL  SUMS
        LD    HL,0080h
        LD    B,128
        CALL  SUMS
        POP   BC
        DEC   BC
        LD    A,C
        AND   127
        CALL  Z,SHOW
        LD    A,B
        OR    C
        JP    NZ,MAIN
        LD    DE,FCBS           ; what is open is closed
        LD    B,4
E1:     PUSH  BC
        PUSH  DE
        LD    C,16
        CALL  5
        POP   DE
        LD    HL,36
        ADD   HL,DE
        EX    DE,HL
        POP   BC
        DJNZ  E1
        JP    0
SUMS:   LD    A,(HL)
        INC   HL
        CALL  SUM
        DJNZ  SUMS
        RET
SUM:    PUSH  HL
        PUSH  DE
        LD    HL,(TOTAL)
        LD    D,H
        LD    E,L
        ADD   HL,HL
        ADD   HL,HL
        ADD   HL,DE             ; * 5 + it
        LD    E,A
        LD    D,0
        ADD   HL,DE
        INC   HL
        LD    (TOTAL),HL
        POP   DE
        POP   HL
        RET
SHOW:   PUSH  BC
        LD    A,(TOTAL+1)
        CALL  HEX
        LD    A,(TOTAL)
        CALL  HEX
        LD    E,' '
        LD    C,2
        CALL  5
        POP   BC
        RET
HEX:    PUSH  AF
        RRCA
        RRCA
        RRCA
        RRCA
        CALL  HEX1
        POP   AF
HEX1:   AND   15
        ADD   A,90h
        DAA
        ADC   A,40h
        DAA
        LD    E,A
        LD    C,2
        JP    5
RAND:   PUSH  HL
        PUSH  BC
        LD    B,5
RA1:    LD    HL,(RND)          ; 16 bits, x^16+x^14+x^13+x^11+1
        LD    A,L
        AND   1
        SRL   H
        RR    L
        OR    A
        JR    Z,RA2
        LD    A,H
        XOR   0B4h
        LD    H,A
RA2:    LD    (RND),HL
        DJNZ  RA1
        LD    A,L
        POP   BC
        POP   HL
        RET
FUNCS:  DB    2,9,11,12,14-2,15,16,17,18,19,20,21,22,15,23,24
        DB    25,31-7,32,33,34,35,36,40,21,21,20,34,33,22,16,2
CHARS:  DB    "aB",9,8,13,10,7Fh,1
TEXT:   DB    "a",9,"text",8,13,10,"$"
SEEDV:  DW    SEED
FCBS:   DB    0,"ONE     TXT"
        DS    24
        DB    1,"TWO     TXT"
        DS    24
        DB    2,"ONE     DAT"
        DS    24
        DB    0,"ONE     ???"
        DS    24
NAMES:  DB    0,"ONE     TXT"
        DS    24
        DB    1,"TWO     TXT"
        DS    24
        DB    2,"ONE     DAT"
        DS    24
        DB    0,"ONE     ???"
        DS    24
ZERO:
TOTAL:  DS    2
RND:    DS    2
FP:     DS    2
LASTF:  DS    1
        DS    64
STK:
