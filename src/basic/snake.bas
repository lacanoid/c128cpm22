REM SNAKE - eat the apples; don't bite the wall or yourself
ON ERROR IF ERR=17 THEN PROCend ELSE PROCattr(0):PRINT:REPORT:PRINT " at line ";ERL:END
PROCinit
w%=mb%?1 DIV 2-2:IF w%>30 THEN w%=30
h%=20:max%=400
DIM cell% w%*h%+w%,sx&(max%),sy&(max%)
r%=RND(-TIME-1)
best%=0
REPEAT
  PROCgame
  IF score%>best% THEN best%=score%
  PROCcolour(fg%):PRINT TAB(2,h%+2);"Score ";score%;", best ";best%;". Again (Y/N)? ";:VDU 27,84
  REPEAT:k$=GET$:UNTIL INSTR("YyNn",k$)
UNTIL INSTR("Nn",k$)
PROCend

DEF PROCgame
LOCAL i%
CLS
PROCattr(4):PROCcolour(6)
PRINT TAB(0,0);SPC(w%*2+4);
FOR i%=1 TO h%
  PRINT TAB(0,i%);"  ";TAB(w%*2+2,i%);"  ";
NEXT
PRINT TAB(0,h%+1);SPC(w%*2+4);
PROCattr(0):PROCcolour(fg%)
PRINT TAB(2,h%+2);"I J K M: up left right down; ESC";
FOR i%=0 TO w%*h%-1:cell%?i%=0:NEXT
x%=w% DIV 2:y%=h% DIV 2:dx%=1:dy%=0
head%=0:tail%=0:grow%=3:score%=0:dead%=FALSE
sx&(0)=x%:sy&(0)=y%:cell%?(y%*w%+x%)=1
PROCbox(x%,y%,5)
PROCapple
t%=TIME
REPEAT
  k%=INKEY(0):IF k%>96 THEN k%=k%-32
  CASE k% OF
    WHEN 73:IF dy%=0 THEN dx%=0:dy%=-1
    WHEN 77:IF dy%=0 THEN dx%=0:dy%=1
    WHEN 74:IF dx%=0 THEN dx%=-1:dy%=0
    WHEN 75:IF dx%=0 THEN dx%=1:dy%=0
  ENDCASE
  x%=x%+dx%:y%=y%+dy%
  IF x%<0 OR x%=w% OR y%<0 OR y%=h% THEN dead%=TRUE ELSE PROCstep
  REPEAT:UNTIL TIME>=t%+16
  t%=TIME
UNTIL dead%
VDU 7
ENDPROC
DEF PROCstep
LOCAL c%
IF grow%>0 THEN grow%=grow%-1 ELSE PROCcut
c%=cell%?(y%*w%+x%)
IF c%=1 THEN dead%=TRUE:ENDPROC
head%=(head%+1) MOD max%
sx&(head%)=x%:sy&(head%)=y%:cell%?(y%*w%+x%)=1
PROCbox(x%,y%,5)
IF c%=2 THEN score%=score%+1:grow%=grow%+2:PROCapple
ENDPROC
DEF PROCcut
cell%?(sy&(tail%)*w%+sx&(tail%))=0
PRINT TAB(sx&(tail%)*2+2,sy&(tail%)+1);"  ";
tail%=(tail%+1) MOD max%
ENDPROC
DEF PROCapple
LOCAL i%
REPEAT i%=RND(w%*h%)-1:UNTIL cell%?i%=0
cell%?i%=2
PROCattr(0):PROCcolour(9):PRINT TAB(i% MOD w%*2+2,i% DIV w%+1);"()";
ENDPROC
DEF PROCbox(i%,j%,n%)
PROCattr(4):PROCcolour(n%)
PRINT TAB(i%*2+2,j%+1);"  ";
PROCattr(0)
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
