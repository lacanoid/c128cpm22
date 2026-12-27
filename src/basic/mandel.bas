REM MANDEL - the Mandelbrot set, with whole numbers (1024 is 1)
ON ERROR VDU 27,86,48:IF ERR=17 THEN PROCend ELSE PROCattr(0):PRINT:REPORT:PRINT " at line ";ERL:END
PROCinit
IF FNlowres THEN PROCpicture:PROCend
CLS
c%=mb%?1 DIV 2-1:m%=12
t%=TIME
REM A point is two characters wide, so it is square.
REM The lower half is the upper half's mirror image: both at once.
FOR y%=0 TO 11
  b%=(11-y%)*106
  FOR x%=0 TO c%-1
    a%=x%*3072 DIV c%-2200
    u%=a%:v%=b%:n%=0:p%=0:q%=0
    IF FNinside THEN n%=m%
    WHILE n%<m% AND p%+q%<4096
      p%=u%*u%>>10:q%=v%*v%>>10
      v%=(u%*v%>>9)+b%:u%=p%-q%+a%
      n%+=1
    ENDWHILE
    PROCcell(x%,y%)
    IF y%<11 THEN PROCcell(x%,22-y%)
  NEXT
NEXT
PROCattr(0):PROCcolour(fg%)
PRINT TAB(0,23);(TIME-t%) DIV 100;" seconds. Press a key";
k%=GET
PROCend

REM Low-res, if this C128 has it (64K for its 80-column screen):
REM 160 x 100 points, first big ones, then smaller. A row of them is Z80
REM code. The lower half is the upper half's mirror image here too.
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
LOCAL s%,y%,i%,t%
PROCcode
FOR i%=0 TO 16:READ pal%?i%:NEXT
DATA 2,2,3,6,7,5,4,12,13,9,8,10,11,14,1,15,0
VDU 27,86,49
t%=TIME
s%=8
REPEAT
  s%=s% DIV 2
  FOR y%=0 TO 49 STEP s%
    PROCrow(y%,s%)
    IF INKEY(0)=27 THEN s%=1:y%=49
  NEXT
UNTIL s%=1
t%=TIME-t%
VDU 7
i%=GET
VDU 27,86,48
PRINT t% DIV 100;" seconds. Press a key";
i%=GET
ENDPROC
DEF PROCrow(y%,s%)
LOCAL x%,d%,b%
x%=0:d%=s%
REM (every other point is there from the time before)
IF s%<4 THEN IF y% MOD (2*s%)=0 THEN x%=s%:d%=2*s%
b%=y%*23-1139
size%?0=s%:size%?1=s%
xpos%?0=x%:xadd%?0=d%
ypos%?0=y%:ymir%?0=100-y%-s%
PROCword(are%,x%*19-2150)
PROCword(aim%,b%)
PROCword(aadd%,d%*19)
CALL row%
ENDPROC
DEF PROCword(p%,v%)
p%?0=v%:p%?1=v%>>8
ENDPROC
DEF PROCcode
LOCAL pass%
DIM code% 320
FOR pass%=0 TO 2 STEP 2
  P%=code%
  [OPT pass%
  .row%
  LD   HL,(are%)
  LD   (zre%),HL
  LD   HL,(aim%)
  LD   (zim%),HL
  XOR  A
  LD   (num%),A
  .again%
  LD   HL,(zre%)
  CALL sq%
  LD   (mp%),HL
  LD   HL,(zim%)
  CALL sq%
  LD   (mq%),HL
  LD   DE,(mp%)
  ADD  HL,DE
  LD   A,H
  CP   16
  JR   NC,out%
  LD   (mr%),HL
  LD   HL,(zre%)
  LD   DE,(zim%)
  ADD  HL,DE
  CALL sq%
  LD   DE,(mr%)
  OR   A
  SBC  HL,DE
  LD   DE,(aim%)
  ADD  HL,DE
  LD   (zim%),HL
  LD   HL,(mp%)
  LD   DE,(mq%)
  OR   A
  SBC  HL,DE
  LD   DE,(are%)
  ADD  HL,DE
  LD   (zre%),HL
  LD   HL,num%
  INC  (HL)
  LD   A,(HL)
  CP   16
  JR   C,again%
  .out%
  LD   A,(num%)
  LD   E,A
  LD   D,0
  LD   HL,pal%
  ADD  HL,DE
  LD   A,(HL)
  LD   (hue%),A
  LD   A,(ypos%)
  CALL box%
  LD   A,(ymir%)
  CALL box%
  LD   HL,(are%)
  LD   DE,(aadd%)
  ADD  HL,DE
  LD   (are%),HL
  LD   HL,xadd%
  LD   A,(xpos%)
  ADD  A,(HL)
  LD   (xpos%),A
  CP   160
  JP   C,row%
  RET
  .box%
  LD   D,A
  LD   A,(xpos%)
  LD   E,A
  LD   A,(hue%)
  LD   B,A
  LD   HL,(size%)
  LD   C,12
  JP   cm%
  .sq%
  BIT  7,H
  JR   Z,plus%
  XOR  A
  SUB  L
  LD   L,A
  SBC  A,A
  SUB  H
  LD   H,A
  .plus%
  LD   B,H
  LD   C,L
  EX   DE,HL
  LD   HL,0
  LD   A,10
  .low%
  SRL  B
  RR   C
  JR   NC,low2%
  ADD  HL,DE
  .low2%
  SRL  H
  RR   L
  DEC  A
  JR   NZ,low%
  .high%
  LD   A,C
  OR   A
  RET  Z
  SRL  C
  JR   NC,high2%
  ADD  HL,DE
  .high2%
  EX   DE,HL
  ADD  HL,HL
  EX   DE,HL
  JR   high%
  .zre%
  DEFW 0
  .zim%
  DEFW 0
  .are%
  DEFW 0
  .aim%
  DEFW 0
  .aadd%
  DEFW 0
  .mp%
  DEFW 0
  .mq%
  DEFW 0
  .mr%
  DEFW 0
  .size%
  DEFW 0
  .num%
  DEFB 0
  .hue%
  DEFB 0
  .xpos%
  DEFB 0
  .xadd%
  DEFB 0
  .ypos%
  DEFB 0
  .ymir%
  DEFB 0
  .pal%
  ]
NEXT
ENDPROC

REM In the two largest black areas? Then there is nothing to count.
DEF FNinside
LOCAL e%,r%
e%=a%-256:r%=e%*e%+b%*b%>>10
IF r%*(r%+e%)<(b%*b%>>2) THEN =TRUE
=(a%+1024)*(a%+1024)+b%*b%<65536
DEF PROCcell(i%,j%)
IF ?mb%=0 THEN PRINT TAB(i%*2,j%);STRING$(2,MID$(" .:-=+*ox%#@ ",n%+1,1));:ENDPROC
IF n%=m% THEN ENDPROC
PROCattr(4):PROCcolour(n%+1)
PRINT TAB(i%*2,j%);"  ";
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
