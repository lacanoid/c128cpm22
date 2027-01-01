;=====================================================================
; accapi.inc - for a desk accessory (docs/TWIN.md "Desk accessories")
;
; An accessory is a file NAME.ACC, code at ACCORG, which a TWIN program
; loads there and calls (twacc.inc). The program waits meanwhile. The
; accessory draws and gets its events through the table at ACCTAB, which
; leads to the program's own TWIN code (twin.z80 says what each does), keeps
; what is under its window with AVSAVE, and ends with RET.
;
; It starts with   JP start / DB "TWAC",ACCVER / DB "its name",0
; Its stack is the program's; it must not write outside ACCORG..ACCEND.
;=====================================================================
ACCVER  EQU   3                 ; (2: from AVCPUT on, 3: AOUTL; twacc.inc runs 1, 2 too)
ACCORG  EQU   0C000h
ACCEND  EQU   0D200h
ACCTAB  EQU   0BFC0h

ATWBEG  EQU   ACCTAB+0          ; the draw lock
ATWEND  EQU   ACCTAB+3
AVBAR   EQU   ACCTAB+6
AVBOX   EQU   ACCTAB+9
AVTEXT  EQU   ACCTAB+12
AVCELL  EQU   ACCTAB+15
AVSAVE  EQU   ACCTAB+18
AVREST  EQU   ACCTAB+21
ATWEVT  EQU   ACCTAB+24
ATWDLY  EQU   ACCTAB+27
ATWSND  EQU   ACCTAB+30
AATTR   EQU   ACCTAB+33         ; TWAT = A
AFILL   EQU   ACCTAB+36         ; TWCH = A (AVBAR's character)
AFRAME  EQU   ACCTAB+39         ; TWFRM = A (AVBOX's style)
AVCPUT  EQU   ACCTAB+42         ; copy: BC characters at HL to the clipboard
AVCGET  EQU   ACCTAB+45         ; paste: at most BC to DE, a 0 after them; BC =
                                ; how many, Z: none (twclip.inc)
ACONMD  EQU   ACCTAB+48         ; the BIOS's CONMODE (vdc.z80)
AOUTL   EQU   ACCTAB+51         ; over a picture: a window's outline at D, E, B rows, C
                                ; columns, turned round: a second time it is gone. Not a
                                ; JP: the text screen, accwin.inc DROUT does it
