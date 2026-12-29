; goread.inc - GO_READ: the last step of a program that starts another one (gsxload.hz, open.hz).
; HL = the program's open FCB, DE = the end of its memory, A = its user area. No return: the
; program is started at 0100h, a 0 on its stack (a RET ends it). The tail and the names at 5Ch, 6Ch are there already.
; the program's file is open: read it to 0100h, go back to user area A, and start it
GO_READ:
        LD    (GRF+1),HL
        LD    (GRU+1),A
        LD    HL,GRCODE
        LD    BC,GREND-GRCODE
        CALL  GOCOPY
        PUSH  HL                ; the FCB goes below them
        LD    DE,GRF+1-GRCODE
        ADD   HL,DE             ; where they name it
        PUSH  HL
        LD    HL,(GRF+1)
        LD    BC,36
        EX    DE,HL
        POP   HL                ; (HL = the place, DE = the FCB)
        EX    (SP),HL           ; HL = the bytes, the place on the stack
        PUSH  HL
        EX    DE,HL
        CALL  GOCOPY            ; HL = the FCB's new place
        EX    DE,HL
        POP   BC                ; the bytes
        POP   HL                ; the place
        LD    (HL),E
        INC   HL
        LD    (HL),D
        EX    DE,HL
        LD    SP,HL
        LD    DE,0
        PUSH  DE
        PUSH  BC
        LD    HL,100h
        RET
GRCODE: PUSH  HL
        EX    DE,HL
        LD    C,26
        CALL  5
GRF:    LD    DE,0
        LD    C,20
        CALL  5
        POP   HL
        LD    DE,128
        ADD   HL,DE
        OR    A
        JR    Z,GRCODE
        LD    DE,80h
        LD    C,26
        CALL  5
GRU:    LD    E,0
        LD    C,32
        CALL  5
        JP    100h
GREND:
; BC bytes from HL go right below DE; HL = where
GOCOPY: PUSH  HL
        EX    DE,HL
        OR    A
        SBC   HL,BC
        EX    DE,HL
        POP   HL
        PUSH  DE
        LDIR
        POP   HL
        RET
