;=====================================================================
; wic64.inc - requests to a WiC64 on the user port (docs/NETWORK.md), for
; NET.COM and TWCLOCK.COM. How the wires work: net.z80.
;
; The program has: CIA2, CTRLC; BCONST, BCONIN (the BIOS's; BCONIN: A = the
; key); WSTOP (^C while it waits) and NOWIC (no answer), where it goes on
; with a new stack; WARG 1, WHDR 6 (the last two 0), WSTAT 1, WSIZE 4 bytes,
; WPROT 'R'.
;=====================================================================

; WREQ - send command A with the BC bytes at DE. WPROT is 'R' again
; afterwards. No WiC64: a message, and the command ends
WREQ:   LD    (WHDR+1),A
        LD    (WHDR+2),BC
        LD    A,(WPROT)
        LD    (WHDR),A
        PUSH  DE
        PUSH  BC
        LD    BC,CIA2+2         ; PA2 out, high: we send
        DI
        IN    A,(C)
        OR    4
        OUT   (C),A
        LD    C,0
        IN    A,(C)
        OR    4
        OUT   (C),A
        EI
        LD    C,3
        LD    A,0FFh
        OUT   (C),A
        LD    C,0Dh
        IN    A,(C)             ; forget an old FLAG2
        LD    HL,WHDR
        LD    DE,4
        LD    A,(HL)
        CP    'E'
        JR    NZ,WQ1
        LD    E,6
WQ1:    CALL  WPUT
        POP   DE
        POP   HL
        LD    A,D
        OR    E
        RET   Z
; WPUT - the DE bytes at HL out
WPUT:   LD    BC,CIA2+1
        LD    A,(HL)
        OUT   (C),A
        CALL  WAITB
        INC   HL
        DEC   DE
        LD    A,D
        OR    E
        JR    NZ,WPUT
        RET

; WANSW - the answer's first bytes: WSTAT (Z: 0, all right), WSIZE = its
; length, 4 bytes. ^C while it is slow stops the program
WANSW:  LD    BC,CIA2+3         ; port B in
        XOR   A
        OUT   (C),A
        LD    C,A
        DI
        IN    A,(C)             ; PA2 low: we receive
        AND   0FBh
        OUT   (C),A
        EI
        LD    C,0Dh
WA1:    CALL  WFLAG             ; the direction changed: soon
        JP    C,NOWIC
        LD    C,1
        IN    A,(C)             ; (a dummy byte)
        LD    A,(WPROT)
        CP    'E'
        LD    A,'R'
        LD    (WPROT),A
        LD    E,2
        JR    NZ,WA2
        LD    E,4
WA2:    LD    D,45              ; the status: when the work is done
WA3:    LD    C,0Dh
        CALL  WFLAG
        JR    NC,WA4
        PUSH  DE
        CALL  BCONST
        OR    A
        CALL  NZ,BCONIN
        POP   DE
        CP    CTRLC
        LD    BC,CIA2+0Dh
        JP    Z,WSTOP
        DEC   D
        JR    NZ,WA3
        JP    NOWIC
WA4:    LD    C,1
        IN    A,(C)
        LD    (WSTAT),A
        LD    HL,0
        LD    (WSIZE+2),HL
        LD    HL,WSIZE
WA5:    CALL  WBYTE
        LD    (HL),A
        INC   HL
        DEC   E
        JR    NZ,WA5
        LD    A,(WSTAT)
        OR    A
        RET

; WLEFT - Z: nothing left of the answer
WLEFT:  LD    HL,(WSIZE)
        LD    A,H
        OR    L
        RET   NZ
        LD    HL,(WSIZE+2)
        LD    A,H
        OR    L
        RET
; WGETB - A = the answer's next byte, counted
WGETB:  LD    HL,(WSIZE)
        LD    A,H
        OR    L
        DEC   HL
        LD    (WSIZE),HL
        JR    NZ,WBYTE
        LD    HL,(WSIZE+2)
        DEC   HL
        LD    (WSIZE+2),HL
; WBYTE - the next byte, as it comes; keeps DE, HL
WBYTE:  CALL  WAITB
        LD    C,1
        IN    A,(C)
        RET
; WBLK - BC bytes to HL (0: none); HL = behind them
WBLK:   LD    D,B
        LD    E,C
        LD    B,CIA2>>8
WB1:    LD    A,D
        OR    E
        RET   Z
        LD    C,0Dh
        IN    A,(C)
        AND   10h
        CALL  Z,WAITB
        LD    C,1
        IN    A,(C)
        LD    (HL),A
        INC   HL
        DEC   DE
        JR    WB1
; WAITB - wait until it took or gave a byte; keeps DE, HL
WAITB:  LD    BC,CIA2+0Dh
        IN    A,(C)
        AND   10h
        RET   NZ
        CALL  WFLAG
        RET   NC
        JP    NOWIC
; WFLAG - the same for 1.7 s at most: C = 1, nothing came. BC = CIA2+0Dh
WFLAG:  PUSH  DE
        LD    DE,0
WF1:    IN    A,(C)
        AND   10h               ; (C = 0)
        JR    NZ,WF2
        DEC   DE
        LD    A,D
        OR    E
        JR    NZ,WF1
        SCF
WF2:    POP   DE
        RET
; WIDLE - port B in: nobody drives it
WIDLE:  LD    BC,CIA2+3
        XOR   A
        OUT   (C),A
        RET
