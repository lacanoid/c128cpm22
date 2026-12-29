;=====================================================================
; fkeys.inc - keys that type a text (mode.z80: MODE KEY, [KEYS] in
; CONFIG.INI; docs/CONSOLE.md "Function keys")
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
FKROOM   EQU  256-FKLEN-1       ; for the keys (and the FFh)

; DOKEY - KEY name=text: the rest of the line. KEY name= takes it away,
; KEY OFF all of them; KEY alone shows them
DOKEY:  LD    A,(VER)
        CP    17
        JP    C,NOTOUR
        CALL  FKGET             ; what there is (CONFIG: nothing yet)
        LD    HL,(TP)
FKN0:   LD    A,(HL)            ; its name
        OR    A
        IF    CFGPGM
        JP    Z,NOARG
        ELSE
        JP    Z,FKLIST
        ENDIF
        CP    ' '
        JR    NZ,FKN1
        INC   HL
        JR    FKN0
FKN1:   LD    C,0               ; C = the layer
FKN2:   LD    DE,TOK            ; a word, to + or =, at least 1 character
        LD    B,15
FKN3:   LD    A,(HL)
        OR    A
        JR    Z,FKN5
        INC   HL
        CALL  UPPER
        LD    (DE),A
        INC   DE
        LD    A,(HL)
        CP    '='
        JR    Z,FKN5
        CP    ' '
        JR    Z,FKN5
        CP    '+'
        JR    Z,FKN4
        DJNZ  FKN3
        JR    FKN5
FKN4:   INC   HL                ; SHIFT+ or CTRL+
        XOR   A
        LD    (DE),A
        PUSH  HL
        LD    HL,FKMTAB
        CALL  LOOKUP
        LD    A,L
        POP   HL
        JP    C,BADTOK
        LD    C,A
        JR    FKN2
FKN5:   XOR   A
        LD    (DE),A
        PUSH  HL
        PUSH  BC
        LD    HL,FKNAMS         ; F1 ...: L = the key, H = its layer
        CALL  LOOKUP
        JR    NC,FKN7
        CALL  FKCHR             ; or what it types
        JR    NC,FKN7
        POP   BC
        POP   HL
        LD    DE,TOK            ; OFF?
        LD    A,(DE)
        CP    'O'
        JP    NZ,BADTOK
        INC   DE
        LD    A,(DE)
        CP    'F'
        JP    NZ,BADTOK
        LD    (TP),HL
        LD    HL,FKBUF
        LD    (HL),0FFh
        JR    FKSET
FKN7:   POP   BC
        LD    A,C
        OR    A
        JR    NZ,FKN8
        LD    A,H
FKN8:   LD    B,L
        LD    C,A               ; B = key, C = layer
        POP   HL
FKN9:   LD    A,(HL)            ; the =
        INC   HL
        CP    ' '
        JR    Z,FKN9
        CP    '='
        JP    NZ,NOARG
FKN10:  LD    A,(HL)            ; blanks before the text do not count
        CP    ' '
        JR    NZ,FKN11
        INC   HL
        JR    FKN10
FKN11:  CALL  FKTXT             ; -> FKNEW, A = its length
        LD    (TP),HL
        PUSH  AF
        CALL  FKDEL             ; the old one away: HL = the end
        POP   AF
        OR    A
        JR    Z,FKSET
        LD    E,A               ; room? 2 + its length + the FFh
        LD    D,0
        PUSH  HL
        ADD   HL,DE
        LD    DE,1-FKBUF-FKROOM
        ADD   HL,DE
        LD    E,A
        POP   HL
        JR    C,FKFULL
        LD    (HL),B
        INC   HL
        LD    A,C
        OR    E
        LD    (HL),A
        INC   HL
        EX    DE,HL
        LD    C,L
        LD    B,0
        LD    HL,FKNEW
        LDIR
        LD    A,0FFh
        LD    (DE),A
FKSET:  LD    A,1
        LD    (FKCHG),A
        RET
FKFULL: LD    DE,MFKFUL
        CALL  PSTR
        JP    ERR2

; FKTXT - the text at HL to FKNEW: ^M and so on are control characters,
; ^^ is ^, "^;" ; and "^ " a blank at the start or end. A = its length, HL at the 0
FKTXT:  LD    DE,FKNEW
        PUSH  BC
        LD    BC,0              ; B = up to its last non-blank, C = so far
FKX1:   LD    A,(HL)
        OR    A
        JR    Z,FKX9
        INC   HL
        CP    ' '
        JR    Z,FKX4
        CP    9
        JR    Z,FKX4
        CP    '^'
        JR    NZ,FKX3
        LD    A,(HL)
        OR    A
        JR    Z,FKX2
        INC   HL
        CALL  UPPER
        CP    '?'
        JR    NZ,FKX5
        LD    A,7Fh
        JR    FKX3
FKX5:   CP    '@'+1             ; (^@ is @: a 0 cannot be typed)
        JR    C,FKX3
        CP    '^'
        JR    Z,FKX3
        CP    60h
        JR    NC,FKX3
        AND   1Fh
        JR    FKX3
FKX2:   LD    A,'^'
FKX3:   LD    B,C
        INC   B
FKX4:   LD    (DE),A
        INC   DE
        INC   C
        LD    A,C
        CP    64
        JR    C,FKX1
        POP   BC                ; more than 63
        JR    FKFULL
FKX9:   LD    A,B
        POP   BC
        RET

; FKDEL - key B, layer C out of FKBUF; HL = the FFh at its end
FKDEL:  LD    HL,FKBUF
FKD1:   LD    A,(HL)
        CP    0FFh
        RET   Z
        LD    D,H               ; this one starts at DE
        LD    E,L
        CP    B
        INC   HL
        LD    A,(HL)
        PUSH  AF
        AND   3Fh
        INC   A
        CALL  FKADD             ; HL = the next one
        POP   AF
        JR    NZ,FKD1
        AND   0C0h
        CP    C
        JR    NZ,FKD1
        PUSH  BC
        PUSH  DE
FKD2:   LD    BC,256            ; what follows over it
        LDIR
        POP   HL
        POP   BC
        JR    FKD1
FKADD:  ADD   A,L               ; HL = HL + A
        LD    L,A
        JR    NC,FKA1
        INC   H
FKA1:   RET

; FKCHR - TOK, one character -> L = the key that types it, H = its layer;
; C: no such key
FKCHR:  LD    A,(TOK+1)
        OR    A
        SCF
        RET   NZ
        LD    A,(TOK)
        CP    'A'
        JR    C,FKC1
        CP    'Z'+1
        JR    NC,FKC1
        ADD   A,20h
FKC1:   LD    DE,KEYTAB
        LD    H,0
        CALL  FKC2
        RET   NC
        LD    DE,KEYTAB+1
        LD    H,40h
FKC2:   LD    C,A
        LD    L,0
FKC3:   LD    A,(DE)
        CP    C
        RET   Z                 ; (NC)
        INC   DE
        INC   DE
        INC   L
        LD    A,L
        CP    58h
        LD    A,C
        JR    C,FKC3
        SCF
        RET

; FKGET - the keys as they are to FKBUF, once
FKGET:  LD    A,(FKHAVE)
        OR    A
        RET   NZ
        INC   A
        LD    (FKHAVE),A
        LD    A,0FFh
        LD    (FKBUF),A
        CALL  FKWHER
        IF    CFGPGM
        RET                     ; CONFIG: only the file's
        ELSE
        LD    HL,(FKSCN)        ; ours already?
        LD    A,L
        OR    A
        RET   NZ
        LD    A,(FKPAG)
        CP    H
        RET   NZ
        LD    L,FKTAB & 0FFh
        LD    DE,FKBUF
        LD    B,128
        LD    C,8
        PUSH  HL
        CALL  CMCALL
        POP   HL
        LD    DE,128
        ADD   HL,DE
        LD    DE,FKBUF+128
        LD    BC,(FKROOM+1-128)*256+8
        JP    CMCALL
        ENDIF

; FKWHER - FKPAG = our page, FKVEC = KSVEC, FKSCN = what is there
FKWHER: LD    A,(CMV3)
        OR    A
        LD    A,FKPG>>8
        JR    Z,FKW1
        LD    A,FKPG3>>8
FKW1:   LD    (FKPAG),A
        LD    HL,(DBLK)         ; FDDEV
        INC   HL
        INC   HL
        LD    E,(HL)
        INC   HL
        LD    D,(HL)
        LD    (FKVEC),DE
        EX    DE,HL
        LD    DE,FKSCN
FKW2:   LD    BC,2*256+8
        JP    CMCALL

; FKPUT - the keys and the code to bank 0 (APPLY)
FKPUT:  CALL  FKWHER
        LD    HL,(FKSCN)        ; the scan itself
        LD    A,(FKPAG)
        CP    H
        JR    NZ,FKU1
        LD    A,L
        OR    A
        JR    NZ,FKU1
        LD    L,FKORGL          ; (we are there: we know it)
        LD    DE,FKSCN
        CALL  FKW2
        LD    HL,FKSCN          ; out of the way meanwhile
        CALL  FKW3
FKU1:   LD    A,(FKBUF)         ; nothing: it stays out
        INC   A
        RET   Z
        LD    HL,(FKSCN)
        LD    (FKCODE+FKORG-FKPG+1),HL
        INC   HL                ; its LD (KRPT),HL gives KREP
        LD    DE,FKREP
        CALL  FKW2
        LD    HL,(FKREP)
        LD    DE,-4
        ADD   HL,DE
        LD    (FKCODE+FKREP1-FKPG+1),HL
        LD    (FKCODE+FKREP2-FKPG+1),HL
        LD    A,(FKPAG)
        LD    (FKCODE+FKENT-FKPG+2),A
        LD    (FKCODE+FKT1-FKPG+2),A
        LD    (FKCODE+FKREP2-FKPG-6),A ; LD (FKLEFT),A
        LD    (FKCODE+FKREP2-FKPG-3),A ; LD (FKPTR),HL
        LD    (FKCODE+FKP1-FKPG+2),A
        LD    (FKCODE+FKP2-FKPG+2),A
        LD    (FKCODE+FKL1-FKPG+2),A
        LD    D,A
        LD    E,0
        LD    HL,FKCODE
        LD    BC,FKLEN*256+7
        PUSH  DE
        CALL  CMCALL
        POP   DE
        LD    E,FKTAB & 0FFh
        LD    HL,FKBUF
        LD    BC,80h*256+7
        PUSH  DE
        CALL  CMCALL
        POP   HL
        LD    DE,128
        ADD   HL,DE
        EX    DE,HL
        LD    HL,FKBUF+128
        LD    BC,(FKROOM+1-128)*256+7
        CALL  CMCALL
        LD    HL,FKPAG-1        ; and in
FKW3:   LD    DE,(FKVEC)
        LD    BC,2*256+7
        JP    CMCALL

        IF    CFGPGM = 0
; FKLIST - MODE KEY: all of them, as they are written
FKLIST: LD    HL,FKBUF
        LD    A,(HL)
        INC   A
        LD    DE,MFKNO
        JR    NZ,FKI1
        CALL  PSTR
        JP    0
FKI1:   LD    B,(HL)            ; the key
        INC   HL
        LD    A,B
        INC   A
        JP    Z,0
        LD    C,(HL)            ; layer, length
        INC   HL
        PUSH  HL
        PUSH  BC
        CALL  FKNAME
        LD    E,'='
        CALL  PUTC
        POP   BC
        POP   HL
        LD    A,C
        AND   3Fh
        LD    B,A
FKI2:   LD    C,(HL)
        INC   HL
        PUSH  HL
        PUSH  BC
        LD    A,C
        CP    7Fh
        LD    D,'?'
        JR    Z,FKI3
        LD    D,A
        CP    '^'
        JR    Z,FKI3
        CP    ';'
        JR    Z,FKI3
        CP    ' '
        JR    C,FKI5
        JR    NZ,FKI4
        DEC   B                 ; a blank at the end
        JR    Z,FKI3
        JR    FKI4
FKI5:
        ADD   A,40h
        LD    D,A
FKI3:   PUSH  DE
        LD    E,'^'
        CALL  PUTC
        POP   DE
        LD    A,D
FKI4:   LD    E,A
        CALL  PUTC
        POP   BC
        POP   HL
        DJNZ  FKI2
        PUSH  HL
        LD    DE,MCRLF
        CALL  PSTR
        POP   HL
        JR    FKI1
; FKNAME - key B, layer C (bits 7, 6) in words
FKNAME: LD    A,C
        AND   0C0h
        LD    C,A
        LD    HL,FKNAMS         ; a name of its own?
FKM1:   LD    D,H
        LD    E,L
        LD    A,(HL)
        OR    A
        JR    Z,FKM4
FKM2:   LD    A,(HL)
        INC   HL
        OR    A
        JR    NZ,FKM2
        LD    A,(HL)
        INC   HL
        CP    B
        LD    A,(HL)
        INC   HL
        JR    NZ,FKM1
        CP    C
        JR    NZ,FKM3
        EX    DE,HL
        JP    PZSTR
FKM3:   OR    A                 ; its plain name after SHIFT+ or CTRL+
        JR    NZ,FKM1
        PUSH  DE
        CALL  FKMOD
        POP   HL
        JP    PZSTR
FKM4:   PUSH  BC                ; a character's key
        CALL  FKMOD
        POP   BC
        LD    L,B
        LD    H,0
        ADD   HL,HL
        LD    DE,KEYTAB
        ADD   HL,DE
        LD    A,(HL)
        CALL  UPPER
        LD    E,A
        JP    PUTC
FKMOD:  LD    A,C
        OR    A
        RET   Z
        LD    DE,MFKSH
        RLCA
        JR    NC,FKM5
        LD    DE,MFKCT
FKM5:   PUSH  BC
        CALL  PSTR
        POP   BC
        RET
MFKSH:  DB    "SHIFT+$"
MFKCT:  DB    "CTRL+$"
MFKNO:  DB    "No keys with a text. MODE KEY F1=DIR^M",0Dh,0Ah,"$"
        ENDIF

FKMTAB: DB    "SHIFT",0
        DW    40h
        DB    "CTRL",0
        DW    80h
        DB    0
; the keys with names (their numbers: kbtab.z80); + 4000h: with SHIFT,
; before the key alone (FKNAME)
FKNAMS: DB    "F2",0
        DW    4004h
        DB    "F1",0
        DW    04h
        DB    "F4",0
        DW    4005h
        DB    "F3",0
        DW    05h
        DB    "F6",0
        DW    4006h
        DB    "F5",0
        DW    06h
        DB    "F8",0
        DW    4003h
        DB    "F7",0
        DW    03h
        DB    "HELP",0
        DW    40h
        DB    "CLR",0
        DW    4033h
        DB    "HOME",0
        DW    33h
        DB    "ALT",0
        DW    50h
        DB    "ESC",0
        DW    48h
        DB    "TAB",0
        DW    43h
        DB    "LF",0
        DW    4Bh
        DB    "ENTER",0
        DW    4Ch
        DB    "RETURN",0
        DW    01h
        DB    "INST",0
        DW    4000h
        DB    "DEL",0
        DW    00h
        DB    "UP",0
        DW    53h
        DB    "DOWN",0
        DW    54h
        DB    "LEFT",0
        DW    55h
        DB    "RIGHT",0
        DW    56h
        DB    "STOP",0
        DW    3Fh
        DB    "SPACE",0
        DW    3Ch
        IFDEF JOYSTICK
        IF    JOYSTICK
        DB    "JUP",0             ; the joystick in port 2
        DW    58h
        DB    "JDOWN",0
        DW    59h
        DB    "JLEFT",0
        DW    5Ah
        DB    "JRIGHT",0
        DW    5Bh
        DB    "FIRE",0
        DW    5Ch
        ENDIF
        ENDIF
        DB    0
        INCLUDE "kbtab.z80"
MFKFUL: DB    "KEY: no room for all that (63 characters a key, ",'0'+FKROOM/100,'0'+FKROOM/10#10,'0'+FKROOM#10," in all)",0Dh,0Ah,"$"
FKHAVE: DB    0                 ; 1: FKBUF is filled
FKCHG:  DB    0                 ; 1: to be written
        DB    0                 ; (FKPAG-1: the address of our page)
FKPAG:  DB    0
FKVEC:  DW    0
FKSCN:  DW    0
FKREP:  DW    0
