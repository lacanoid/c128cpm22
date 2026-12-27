REM TUNE - the Ode to Joy on the SID chip
ON ERROR IF ERR=17 THEN PROCquiet:PROCend ELSE PROCquiet: PROCattr(0):PRINT:REPORT:PRINT " at line ";ERL:END
PROCinit
sid%=&D400
CLS
PRINT "Beethoven: Ode to Joy. ESC ends."
FOR r%=0 TO 6:PUT sid%+r%,0:NEXT
PUT sid%+3,8:REM a square wave
PUT sid%+5,&09:PUT sid%+6,&A5:REM how a note starts and dies away
PUT sid%+24,12:REM the volume
REM Each note: its number (0 is middle C) and its length
x%=2:row%=3
REPEAT
  READ n%,l%
  IF l%>0 THEN PROCnote(n%,l%)
UNTIL l%=0
PROCquiet
PRINT TAB(0,22);"Press a key";
k%=GET
PROCend
DATA 4,2,4,2,5,2,7,2,7,2,5,2,4,2,2,2,0,2,0,2,2,2,4,2,4,3,2,1,2,4
DATA 4,2,4,2,5,2,7,2,7,2,5,2,4,2,2,2,0,2,0,2,2,2,4,2,2,3,0,1,0,4
DATA 0,0

DEF PROCnote(n%,l%)
LOCAL f%,t%
t%=TIME
f%=261.63*2^(n%/12)*17.03
PUT sid%,f% AND 255:PUT sid%+1,f% DIV 256
PUT sid%+4,&41:REM the note on
IF x%+l%>mb%?1-2 THEN x%=2:row%=row%+9
PROCattr(4):PROCcolour(9+n% MOD 7)
PRINT TAB(x%,row%+7-n%);SPC(l%);
PROCattr(0):PROCcolour(fg%)
x%=x%+l%+1
REPEAT:UNTIL TIME>t%+l%*20-4
PUT sid%+4,&40:REM off
REPEAT:UNTIL TIME>=t%+l%*20
ENDPROC
DEF PROCquiet
PUT &D404,0:PUT &D405,0:PUT &D406,0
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
