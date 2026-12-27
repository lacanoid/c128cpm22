REM PAINT - draw with a 1351 mouse in port 1; some Z80 code
ON ERROR IF ERR=17 THEN PROCoff:PROCend ELSE PROCoff: PROCattr(0):PRINT:REPORT:PRINT " at line ";ERL:END
PROCinit
IF ?mb%=0 THEN PRINT "PAINT needs MODE CO80. Press a key";:r%=GET:PROCend
REM The mouse is the BIOS's function 10 (C), with a request in E:
REM &FF reads it: A the buttons, H the column, L the row.
DIM code% 40
FOR pass%=0 TO 2 STEP 2
  P%=code%
  [OPT pass%
  .mouse
  LD   C,10
  CALL cm%
  LD   (but%),A
  LD   (pos%),HL
  RET
  .but%
  DEFB 0
  .pos%
  DEFW 0
  ]
NEXT
was%=FNmouse(&FF):was%=?but%
D%=?mb%:B%=mb%?1
r%=FNmouse(1)
c%=mb%?1:ink%=5
CLS
FOR i%=0 TO 15
  PROCattr(4):PROCcolour(i%):PRINT TAB(i%*2,0);"  ";
NEXT
PROCattr(0):PROCcolour(fg%)
PRINT TAB(0,23);"Left draws, right erases, C clears; ESC";
REPEAT
  r%=FNmouse(&FF)
  IF ?but% THEN PROCdraw(pos%?1,?pos%)
  k%=INKEY(0)
  IF k%=67 OR k%=99 THEN PROCclear
UNTIL FALSE

DEF FNmouse(E%)
LOCAL C%
CALL mouse
=0
DEF PROCdraw(x%,y%)
IF y%=0 THEN IF x%<32 THEN ink%=x% DIV 2
IF y%=0 OR y%>21 OR x%>c%-2 THEN ENDPROC
IF ?but% AND 1 THEN PROCattr(4):PROCcolour(ink%)
PRINT TAB(x%,y%);" ";
PROCattr(0):PROCcolour(fg%)
ENDPROC
DEF PROCclear
LOCAL i%
FOR i%=1 TO 21:PRINT TAB(0,i%);:VDU 27,84:NEXT
ENDPROC
DEF PROCoff
IF was%=255 THEN r%=FNmouse(0)
ENDPROC

REM --- the same in each sample ---
REM This CP/M's console settings are at mb%: ?mb% is 1 in colour,
REM mb%?1 the columns, mb%?3 and mb%?4 the text and back colours.
DEF PROCinit
cm%=(!1 AND &FFFF)+48
IF !(cm%+3)<>&38323143 THEN cm%=cm%+39:REM CP/M 3's place
C%=0:mb%=(USR(cm%)>>>16) AND &FFFF
fg%=mb%?3:bg%=mb%?4
ENDPROC
DEF PROCcolour(n%)
VDU 27,27,27,32+n%
ENDPROC
DEF PROCattr(n%)
REM add up: 1 underline, 2 blink, 4 reverse, 8 lines
VDU 27,71,48+n%-7*(n%>9)
ENDPROC
DEF PROCend
PROCattr(0):PROCcolour(fg%):VDU 27,27,27,48+bg%
CLS
QUIT
