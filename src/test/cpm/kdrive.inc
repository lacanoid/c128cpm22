;=====================================================================
; kdrive.inc - the drive CBM MOUNT made (cbmrsx.z80, CP/M 3), which the
; BIOS does not know: DRVS[n] = 1 for it, KDRV = n (FFh: none)
;=====================================================================
KPROBE: LD    HL,0
        LD    (KDPB+4),HL
        LD    A,(CMV3)
        OR    A
        RET   Z
        LD    DE,KDPB           ; the RSX's address, if it is there
        LD    C,60
        CALL  5
        LD    HL,(KDPB+4)
        LD    A,H
        OR    L
        RET   Z
        LD    DE,1Bh            ; ACT, DRV
        ADD   HL,DE
        LD    A,(HL)
        OR    A
        RET   Z
        INC   HL
        LD    A,(HL)
        LD    (KDRV),A
        LD    E,A
        LD    HL,DRVS
        ADD   HL,DE
        LD    (HL),1
        RET
KDPB:   DB    0C8h,2,"KD",0,0
KDRV:   DB    0FFh
