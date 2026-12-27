REM MENU - a menu in a frame of line-drawing characters
ON ERROR IF ERR=17 THEN PROCend ELSE PROCattr(0):PRINT:REPORT:PRINT " at line ";ERL:END
PROCinit
DIM item$(4)
FOR i%=0 TO 4:READ item$(i%):NEXT
DATA Squares and roots,A sine wave,Throw the dice,Free memory,Quit
s%=0
REPEAT
  CLS
  PROCframe(4,2,30,9,"A menu")
  PRINT TAB(4,12);"Up, down, RETURN; ESC ends."
  FOR i%=0 TO 4:PROCitem(i%,i%=s%):NEXT
  REPEAT
    k%=GET
    PROCitem(s%,FALSE)
    IF k%=5 THEN s%=(s%+4) MOD 5
    IF k%=24 THEN s%=(s%+1) MOD 5
    PROCitem(s%,TRUE)
  UNTIL k%=13
  CLS
  CASE s% OF
    WHEN 0:PROCsquares
    WHEN 1:PROCwave
    WHEN 2:PROCdice
    WHEN 3:PRINT "BASIC has ";HIMEM-END;" bytes free."
    WHEN 4:PROCend
  ENDCASE
  PRINT TAB(0,22);"Press a key";
  k%=GET
UNTIL FALSE

DEF PROCitem(i%,on%)
IF on% THEN PROCattr(4)
PRINT TAB(6,4+i%);" ";item$(i%);SPC(25-LEN(item$(i%)));
PROCattr(0)
PRINT TAB(0,13);
ENDPROC
REM In attribute 8 these print as lines: - | and the corners [ ] { }
DEF PROCframe(x%,y%,w%,h%,t$)
LOCAL i%
PROCattr(8)
PRINT TAB(x%,y%);"[";STRING$(w%-2,"-");"]";
FOR i%=1 TO h%-2
  PRINT TAB(x%,y%+i%);"|";TAB(x%+w%-1,y%+i%);"|";
NEXT
PRINT TAB(x%,y%+h%-1);"{";STRING$(w%-2,"-");"}";
PROCattr(0)
PRINT TAB(x%+2,y%);" ";t$;" ";
ENDPROC
DEF PROCsquares
LOCAL i%
PRINT "    n    n*n   root"'
FOR i%=1 TO 18
  @%=5:PRINT i%,i%*i%;:@%=&20408:PRINT SQR(i%)
NEXT
@%=&90A
ENDPROC
DEF PROCwave
LOCAL i%
FOR i%=0 TO 38
  PRINT TAB(i%,INT(10.5-9*SIN(i%/6)));"*";
NEXT
ENDPROC
DEF PROCdice
LOCAL i%
i%=RND(-TIME-1)
FOR i%=1 TO 5
  PRINT "You throw ";RND(6);" and ";RND(6)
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
