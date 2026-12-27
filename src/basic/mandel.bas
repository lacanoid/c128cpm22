REM MANDEL - the Mandelbrot set, with whole numbers (1024 is 1)
ON ERROR IF ERR=17 THEN PROCend ELSE PROCattr(0):PRINT:REPORT:PRINT " at line ";ERL:END
PROCinit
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
