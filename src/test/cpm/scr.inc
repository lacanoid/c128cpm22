;=====================================================================
; scr.inc - .SCR files: packing (docs/SCREENS.md; INCLUDE it)
;
; A packed run of bytes: n < 80h: the next byte n times; 80h + n: n bytes
; as they are; 0: the end. As tools/scr.py (tools/mkpic.py packs another way).
;=====================================================================

SC_KND  EQU   4                 ; the header (32 bytes, after "SCR1"):
SC_W    EQU   5                 ; kind (0 text, 1 low-res), width, height
SC_H    EQU   6
SC_FLG  EQU   7                 ; text: 1 attributes, 2 glyphs; low-res: 1
SC_N    EQU   8                 ; colour 0 is see-through; how many frames
SC_COL  EQU   9                 ; text: COLOR, BGCOL
SC_DAT  EQU   11                ; date (days, as CP/M 3), hour, minute; 0
SC_LEN  EQU   32

; UNPK - HL to DE; both past the end after it
UNPK:   LD    A,(HL)
        INC   HL
        OR    A
        RET   Z
        JP    M,UNP2
        LD    B,A
        LD    A,(HL)
        INC   HL
UNP1:   LD    (DE),A
        INC   DE
        DJNZ  UNP1
        JR    UNPK
UNP2:   AND   7Fh
        LD    C,A
        LD    B,0
        LDIR
        JR    UNPK

; SCSIG - Z: "SCR1" at HL (kept)
SCSIG:  PUSH  HL
        LD    DE,SCSIGT
        LD    B,4
SCS1:   LD    A,(DE)
        CP    (HL)
        JR    NZ,SCS2
        INC   HL
        INC   DE
        DJNZ  SCS1
SCS2:   POP   HL
        RET
SCSIGT: DB    "SCR1"
