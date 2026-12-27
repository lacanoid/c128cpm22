REM PAINT - draw with a 1351 mouse in port 1; some Z80 code
ON ERROR IF ERR=17 THEN PROCoff:PROCend ELSE PROCoff:PROCattr(0):PRINT:REPORT:PRINT " at line ";ERL:END
PROCinit
IF ?mb%=0 THEN PRINT "PAINT needs MODE CO80. Press a key";:r%=GET:PROCend
REM The mouse is the BIOS's function 10 (C), with a request in E:
REM &FF reads it: A the buttons, H the column, L the row.
DIM code% 50
FOR pass%=0 TO 2 STEP 2
  P%=code%
  [OPT pass%
  .mouse
  LD   C,10
  CALL cm%
  LD   (but%),A
  LD   (pos%),HL
  LD   (dot%),DE
  RET
  .but%
  DEFB 0
  .pos%
  DEFW 0
  .dot%
  DEFW 0
  ]
NEXT
was%=FNmouse(&FF):was%=?but%
D%=?mb%:B%=mb%?1
r%=FNmouse(1)
IF FNlowres THEN PROCpicture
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
VDU 27,86,48
IF was%=255 THEN r%=FNmouse(0)
ENDPROC

REM Low-res, if this C128 has it (64K for its 80-column screen):
REM 160 x 100 dots. It has no pointer of its own, so ours is four dots
REM around the place. The Z80 code draws a line from where the mouse was
REM the last time, or a quick move would leave gaps.
DEF FNlowres
LOCAL ask%
DIM ask% 9
P%=ask%
[OPT 0
LD C,11
CALL cm%
PUSH AF
POP HL
RET
]
=(USR(ask%)>>>24)<3
DEF PROCpicture
LOCAL i%,k%
PRINT "The left button draws, the right one erases, in the colour chosen"
PRINT "at the bottom. Keys: 1 to 6 the size of the brush, C clears, ESC ends."
PRINT "Press a key";
i%=GET
PROCdraws
VDU 27,86,49
PROCpalette
r%=FNmouse(&FF):?old%=?dot%:old%?1=dot%?1
CALL show%
REPEAT
  CALL poll%
  IF ?but% THEN IF dot%?1>91 THEN IF ?dot%<128 THEN PROCink(?dot% DIV 8)
  k%=INKEY(0)
  IF k%>48 AND k%<55 THEN ?size%=k%-48:size%?1=k%-48:PROCink(?ink%)
  IF k%=67 OR k%=99 THEN CALL hide%:VDU 26:PROCpalette:CALL show%
UNTIL FALSE
DEF PROCink(n%)
CALL hide%
?ink%=n%
PROCbox(92,132,8,28,1)
PROCbox(93,146-?size% DIV 2,?size%,?size%,n%)
CALL show%
ENDPROC
DEF PROCpalette
LOCAL i%
FOR i%=0 TO 15:PROCbox(92,i%*8,8,8,i%):NEXT
PROCbox(91,0,1,160,1)
PROCbox(92,132,8,28,1)
PROCbox(93,146-?size% DIV 2,?size%,?size%,?ink%)
ENDPROC
DEF PROCbox(D%,E%,H%,L%,B%)
LOCAL C%
C%=12:CALL cm%
ENDPROC
DEF PROCdraws
LOCAL pass%
DIM more% 260
FOR pass%=0 TO 2 STEP 2
  P%=more%
  [OPT pass%
  .poll%
  LD   C,10
  LD   E,255
  CALL cm%
  LD   (but%),A
  LD   (dot%),DE
  LD   HL,last%
  LD   B,(HL)
  LD   (HL),A
  OR   A
  JR   NZ,press%
  LD   HL,(old%)
  SBC  HL,DE
  RET  Z
  CALL hide%
  LD   DE,(dot%)
  LD   (old%),DE
  JP   show%
  .press%
  LD   C,A
  LD   A,(ink%)
  RR   C
  JR   C,left%
  XOR  A
  .left%
  LD   (hue%),A
  PUSH BC
  CALL hide%
  POP  BC
  LD   A,B
  OR   A
  JR   NZ,line%
  LD   DE,(dot%)
  LD   (old%),DE
  .line%
  LD   DE,(old%)
  LD   HL,(size%)
  LD   A,D
  ADD  A,H
  CP   92
  JR   NC,skip%
  LD   A,(hue%)
  LD   B,A
  LD   C,12
  CALL cm%
  .skip%
  LD   DE,(old%)
  LD   HL,(dot%)
  LD   A,D
  CP   H
  JR   Z,row%
  INC  D
  JR   C,row%
  DEC  D
  DEC  D
  .row%
  LD   A,E
  CP   L
  JR   Z,col%
  INC  E
  JR   C,col%
  DEC  E
  DEC  E
  .col%
  LD   HL,(old%)
  LD   (old%),DE
  OR   A
  SBC  HL,DE
  JR   NZ,line%
  .show%
  LD   HL,arms%
  LD   B,4
  .show2%
  PUSH BC
  CALL arm%
  PUSH HL
  PUSH DE
  LD   C,14
  CALL cm%
  POP  DE
  POP  HL
  LD   (HL),A
  LD   B,15
  CP   B
  JR   NZ,show3%
  LD   B,0
  .show3%
  CALL dot1%
  POP  BC
  DJNZ show2%
  RET
  .hide%
  LD   HL,arms%
  LD   B,4
  .hide2%
  PUSH BC
  CALL arm%
  LD   B,(HL)
  CALL dot1%
  POP  BC
  DJNZ hide2%
  RET
  .dot1%
  PUSH HL
  LD   HL,&101
  LD   C,12
  CALL cm%
  POP  HL
  INC  HL
  RET
  .arm%
  LD   DE,(old%)
  LD   A,D
  ADD  A,(HL)
  LD   D,A
  INC  HL
  LD   A,E
  ADD  A,(HL)
  LD   E,A
  INC  HL
  RET
  .arms%
  DEFB -2
  DEFB 0
  DEFB 0
  DEFB 2
  DEFB 0
  DEFB 0
  DEFB 0
  DEFB -2
  DEFB 0
  DEFB 0
  DEFB 2
  DEFB 0
  .old%
  DEFW 0
  .size%
  DEFW &202
  .ink%
  DEFB 5
  .hue%
  DEFB 0
  .last%
  DEFB 0
  ]
NEXT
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
