; ccprun.inc - SHR3: go to CP/M 2.2's CCP with the command in SHBUF (its length, the text in upper
; case, 0; SHLEN + 3 bytes at most). NET TIME SET ! command; CONFIG (SHELL=) does the same in config.hz
SHR3:   LD    HL,(0006h)        ; the CCP below the BDOS: its command
        LD    DE,-0806h         ; buffer
        ADD   HL,DE
        LD    A,(HL)
        CP    0C3h
        JP    NZ,0
        PUSH  HL
        LD    DE,6
        ADD   HL,DE
        LD    A,(HL)
        INC   HL
        PUSH  HL
        CP    127
        JR    NZ,SHR2
        INC   HL                ; DRI's: its pointer to the text
        EX    DE,HL
        LD    HL,128
        ADD   HL,DE
        LD    (HL),E
        INC   HL
        LD    (HL),D
SHR2:   POP   DE
        LD    HL,SHBUF
        LD    BC,SHCOPY
        LDIR
        LD    DE,0080h
        LD    C,26
        CALL  BDOS
        LD    A,(0004h)
        LD    C,A
        RET                     ; (to the CCP)
