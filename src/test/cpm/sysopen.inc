;=====================================================================
; sysopen.inc - open one of the system's data files (fonts, sounds): in
; the current user area, else in user 4, where the system disk keeps
; them, else in user 0 (disks up to v0.4)
;
; SYSOPN: FCB (drive, name and type set) is opened. NZ: there, and its user
; area is the current one now (the warm boot at a program's end sets
; it back); Z: not there, the user area is as it was.
;=====================================================================
SYSOPN: LD    E,0FFh
        LD    C,32
        CALL  BDOS
        LD    (SOUSR),A
        CALL  SOP1
        RET   NZ
        LD    E,4
        CALL  SOPU
        RET   NZ
        LD    E,0
        CALL  SOPU
        RET   NZ
        LD    A,(SOUSR)
        LD    E,A
        LD    C,32
        CALL  BDOS
        XOR   A
        RET
SOPU:   LD    C,32
        CALL  BDOS
SOP1:   LD    HL,FCB+12
        LD    B,24
SOP2:   LD    (HL),0
        INC   HL
        DJNZ  SOP2
        LD    DE,FCB
        LD    C,15
        CALL  BDOS
        INC   A
        RET
SOUSR:  DB    0
