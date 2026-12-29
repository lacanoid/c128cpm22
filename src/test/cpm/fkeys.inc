;=====================================================================
; fkeys.inc - keys that type a text: the part in bank 0 (keytext.hz: MODE KEY,
; [KEYS] in CONFIG.INI; docs/CONSOLE.md "Function keys")
;
; An extension, as clip.z80 is one: this file's first part goes to a page
; of bank 0 that the disk cache leaves alone (CF00; CP/M 3: 8700; bios8502.s
; NLINE) and puts itself before the keyboard's scan (kbscan.z80 KSCN0), by
; the address at KSVEC, which the BIOS gives at FDDEV+2 (CONMODE version 17).
; It lets the scan do its work, looks at the key it found (KREP, KMODS), and
; gives another character for it, or a text: a character each tick, 60 a
; second, while the key buffer has room. So all programs get them, also
; those that don't ask the BDOS. Until the text is out no key is looked at.
;=====================================================================
FKPG     EQU  0CF00h
FKPG3    EQU  8700h             ; CP/M 3

FKCODE:
        PHASE FKPG
FKENT:  LD    A,(FKLEFT)
        OR    A
        JR    NZ,FKFEED
FKORG:  CALL  0                 ; KSCN0
        LD    A,D
        OR    A
        RET   Z                 ; no key
        PUSH  BC
FKREP1: LD    HL,0              ; KREP: the key (FFh: one with C=)
        LD    C,(HL)
        INC   HL
        INC   HL
        LD    A,(HL)            ; KMODS: 1 SHIFT, 2 CTRL (also with SHIFT)
        RRCA
        RRCA
        CP    0C0h
        JR    NZ,FK0
        LD    A,80h
FK0:    LD    B,A
FKT1:   LD    HL,FKTAB          ; key, layer + length, text ...; FFh ends
FK1:    LD    A,(HL)
        INC   A
        JR    Z,FKX
        DEC   A
        CP    C
        INC   HL
        LD    A,(HL)
        JR    NZ,FK2
        XOR   B
        CP    40h
        JR    C,FK3             ; this one: A = its length
FK2:    LD    A,(HL)
        AND   3Fh
        ADD   A,L               ; (all in one page)
        LD    L,A
        INC   L
        JR    FK1
FK3:    INC   HL
        LD    E,(HL)
        CP    2
        JR    C,FKX             ; one character: as any key, it repeats
        LD    E,0
        LD    (FKLEFT),A
        LD    (FKPTR),HL
        LD    A,0FFh
FKREP2: LD    (0),A             ; KREP: no repeat
FKX:    POP   BC                ; (B = 0: a key is down)
        RET
; the next character, if the key buffer has room
FKFEED: LD    A,E               ; KHEAD
        INC   A
        AND   15
        CP    D                 ; KTAIL
        LD    BC,0              ; B = 0: look again at the next tick
        LD    D,B
        RET   Z
FKP1:   LD    HL,(FKPTR)
        LD    E,(HL)
        INC   HL
FKP2:   LD    (FKPTR),HL
FKL1:   LD    HL,FKLEFT
        DEC   (HL)
        LD    D,2
        RET
FKLEFT: DB    0
FKPTR:  DW    0
FKTAB:                          ; to the page's end
        DEPHASE
FKORGL   EQU  FKORG+1-FKPG
FKLEN    EQU  $-FKCODE
FKTABL   EQU  FKLEN
FKROOM   EQU  256-FKLEN-1       ; for the keys (and the FFh)

; what keytext.hz fills in, in our copy of it
P_SCAN   EQU  FKCODE+FKORG-FKPG+1
P_KREP1  EQU  FKCODE+FKREP1-FKPG+1
P_KREP2  EQU  FKCODE+FKREP2-FKPG+1
P_PG1    EQU  FKCODE+FKENT-FKPG+2 ; the page: CP/M 3 has another
P_PG2    EQU  FKCODE+FKT1-FKPG+2
P_PG3    EQU  FKCODE+FKREP2-FKPG-6 ; LD (FKLEFT),A
P_PG4    EQU  FKCODE+FKREP2-FKPG-3 ; LD (FKPTR),HL
P_PG5    EQU  FKCODE+FKP1-FKPG+2
P_PG6    EQU  FKCODE+FKP2-FKPG+2
P_PG7    EQU  FKCODE+FKL1-FKPG+2

MFKFUL: DB    "KEY: no room for all that (63 characters a key, ",'0'+FKROOM/100,'0'+FKROOM/10#10,'0'+FKROOM#10," in all)",0Dh,0Ah,0
JOYKEYS:                        ; the joystick in port 2
        IFDEF JOYSTICK
        IF    JOYSTICK
        DB    "JUP",0D8h,"JDOWN",0D9h,"JLEFT",0DAh,"JRIGHT",0DBh,"FIRE",0DCh
        ENDIF
        ENDIF
        DB    0
        INCLUDE "kbtab.z80"
