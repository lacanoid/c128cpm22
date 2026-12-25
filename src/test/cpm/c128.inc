;=====================================================================
; c128.inc - find this BIOS's CONMODE, for all our programs (INCLUDE
; it; asl). CALL CMFIND once: Z = our BIOS, HL = its base, CMCALL then
; calls CONMODE (C = the function, docs/CONSOLE.md); NZ = not ours.
;
; Where CONMODE is:
;   CP/M 2.2 (this system): entry 17, BIOS+51; 'C128' and a version
;     byte (not 0) at BIOS+54.
;   CP/M 3 (docs/CPM3BIOS.md; CMV3 = 1 then): USERF's entry 30, BIOS+90; 'C128'
;     and the version at BIOS+99, after the 33 entries. BIOS+51 and +54
;     are CONOST and AUXIST there.
; The BIOS is at (0001h) - 3. XSUB moves that vector to itself, so
; also at the fixed address CMBIOS (config.mk BIOS_ORG).
;=====================================================================

CMBIOS  EQU   0E800h            ; config.mk BIOS_ORG

CMFIND: LD    HL,(0001h)        ; WBOOT = BIOS + 3
        DEC   HL
        DEC   HL
        DEC   HL
        CALL  CMF1
        RET   Z
        LD    HL,CMBIOS
CMF1:   LD    DE,54             ; CP/M 2.2's place
        CALL  CMSIG
        LD    DE,51
        JR    Z,CMF2
        LD    DE,99             ; CP/M 3's
        CALL  CMSIG
        LD    DE,90
        RET   NZ
        LD    A,1
        LD    (CMV3),A
CMF2:   PUSH  HL
        ADD   HL,DE
        LD    (CMCALL+1),HL
        POP   HL
        XOR   A                 ; Z
        RET

; CMSIG - Z if 'C128' and a version not 0 are at HL + DE; HL kept
CMSIG:  PUSH  HL
        ADD   HL,DE
        LD    DE,CMSIGS
        LD    B,4
CMS1:   LD    A,(DE)
        CP    (HL)
        JR    NZ,CMS2
        INC   HL
        INC   DE
        DJNZ  CMS1
        LD    A,(HL)            ; the version: 0 is not ours
        CP    1
        SBC   A,A               ; 0 -> FFh (NZ), else 0 (Z)
CMS2:   POP   HL
        RET

CMCALL: JP    0                 ; patched: CONMODE
CMSIGS: DB    "C128"
CMV3:   DB    0                 ; 1: CP/M 3 with our BIOS
