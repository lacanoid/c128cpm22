REM COLOURS - the screen's colours and attributes
ON ERROR IF ERR=17 THEN PROCend ELSE PROCattr(0):PRINT:REPORT:PRINT " at line ";ERL:END
PROCinit
CLS
PRINT "The C128's 16 colours (80-column chip)"
IF ?mb%=0 THEN PRINT "(Monochrome: MODE CO80 has colours)" ELSE PRINT
PRINT
FOR n%=0 TO 15
  READ n$
  PROCcolour(7):PRINT RIGHT$(" "+STR$(n%),2);"  ";
  PROCcolour(n%)
  PROCattr(4):PRINT SPC(6);:PROCattr(0)
  PRINT "  ";n$;SPC(14-LEN(n$));
  IF mb%?1>40 THEN PROCkinds
  PRINT
NEXT
PROCcolour(7)
PRINT TAB(0,21);"SPACE: the background; ESC ends"
b%=bg%
REPEAT
  k%=GET
  IF k%=32 THEN b%=(b%+1) MOD 16:VDU 27,27,27,48+b%
UNTIL FALSE
DATA black,dark grey,dark blue,light blue,dark green,light green
DATA dark cyan,light cyan,dark red,light red,dark purple,light purple
DATA brown,yellow,light grey,white

DEF PROCkinds
PROCattr(1):PRINT "underline";:PROCattr(0):PRINT "  ";
PROCattr(2):PRINT "blink";:PROCattr(0):PRINT "  ";
PROCattr(4):PRINT "reverse";:PROCattr(0):PRINT "  ";
VDU 27,66,49:PRINT "half";:VDU 27,67,49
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
