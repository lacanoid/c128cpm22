REM SIEVE - prime numbers, in BASIC and in Z80 code
ON ERROR IF ERR=17 THEN PROCend ELSE PROCattr(0):PRINT:REPORT:PRINT " at line ";ERL:END
PROCinit
n%=1000
DIM f% n%,code% 100
CLS
PRINT "The primes up to ";n%;", first in BASIC ..."
t%=TIME
FOR i%=2 TO n%:f%?i%=1:NEXT
FOR i%=2 TO SQR(n%)
  IF f%?i% THEN FOR j%=i%*i% TO n% STEP i%:f%?j%=0:NEXT
NEXT
t%=TIME-t%
PRINT '"BASIC took ";t%/100;" seconds:"'
PROCshow
PROCassemble
PRINT "The same in Z80 code, 100 times ..."
u%=TIME
FOR i%=1 TO 100:CALL sieve:NEXT
u%=TIME-u%
PRINT "Each time took ";u%/10000;" seconds: ";INT(t%*100/u%);" times as fast."
PRINT '"Press a key";
k%=GET
PROCend

DEF PROCshow
LOCAL c%,i%
FOR i%=2 TO n%
  IF f%?i% THEN c%=c%+1:IF c%<=60 THEN PRINT RIGHT$("    "+STR$(i%),5);
NEXT
PRINT " ..."'"There are ";c%;"."'
ENDPROC
DEF PROCassemble
LOCAL pass%
FOR pass%=0 TO 2 STEP 2
  P%=code%
  [OPT pass%
  .sieve
  LD   HL,f%        ; all 1
  LD   DE,f%+1
  LD   BC,n%
  LD   (HL),1
  LDIR
  LD   DE,2         ; DE = i
  .next
  LD   HL,f%
  ADD  HL,DE
  LD   A,(HL)
  OR   A
  JR   Z,skip
  LD   HL,0         ; HL = i*i
  LD   B,E
  .square
  ADD  HL,DE
  DJNZ square
  LD   BC,f%
  ADD  HL,BC
  .strike
  LD   BC,f%+n%+1   ; the end?
  OR   A
  SBC  HL,BC
  JR   NC,skip
  ADD  HL,BC
  LD   (HL),0
  ADD  HL,DE
  JR   strike
  .skip
  INC  E
  LD   A,E
  CP   SQR(n%)+1
  JR   C,next
  RET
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
