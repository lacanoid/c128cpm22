REM PHONE - a list of names and numbers, kept in the file PHONE.DAT
ON ERROR IF ERR=17 THEN CLOSE #0:PROCend ELSE PROCattr(0):PRINT:REPORT:PRINT " at line ";ERL:END
PROCinit
max%=100
DIM name$(max%),num$(max%)
PROCload
REPEAT
  CLS
  PRINT "Names and numbers: ";count%'
  PRINT "L list  F find  A add  D delete  Q quit ";
  k$=GET$:IF k$>"Z" THEN k$=CHR$(ASC(k$)-32)
  PRINT k$'
  CASE k$ OF
    WHEN "L":PROClist("")
    WHEN "F":INPUT LINE "Which letters? " a$:PRINT:PROClist(a$)
    WHEN "A":PROCadd
    WHEN "D":PROCdelete
  ENDCASE
  IF INSTR("LFAD",k$) THEN PRINT '"Press a key";:r%=GET
UNTIL k$="Q"
PROCend

DEF PROCload
LOCAL f%
count%=0
f%=OPENIN("PHONE.DAT")
IF f%=0 THEN ENDPROC
WHILE NOT EOF#f% AND count%<max%
  INPUT #f%,a$,b$
  IF a$<>"" THEN count%=count%+1:name$(count%)=a$:num$(count%)=b$
ENDWHILE
CLOSE #f%
ENDPROC
DEF PROCsave
LOCAL f%,i%
f%=OPENOUT("PHONE.DAT")
FOR i%=1 TO count%
  PRINT #f%,name$(i%),num$(i%)
NEXT
CLOSE #f%
ENDPROC
DEF PROClist(a$)
LOCAL i%,n%
FOR i%=1 TO count%
  IF INSTR(FNupper(name$(i%)),FNupper(a$)) OR a$="" THEN PROCline(i%)
NEXT
IF n%=0 THEN PRINT "None."
ENDPROC
DEF PROCline(i%)
PRINT RIGHT$("  "+STR$(i%),3);"  ";name$(i%);SPC(26-LEN(name$(i%)));num$(i%)
n%=n%+1
IF n% MOD 16=0 THEN PRINT "More ...";:r%=GET:PRINT CHR$(13);
ENDPROC
DEF PROCadd
LOCAL i%
IF count%=max% THEN PRINT "The list is full.":ENDPROC
INPUT LINE "Name:   " a$
IF a$="" THEN ENDPROC
INPUT LINE "Number: " b$
a$=LEFT$(a$,25)
REM its place in the alphabet
i%=count%
WHILE i%>0 AND FNupper(name$(i%))>FNupper(a$)
  name$(i%+1)=name$(i%):num$(i%+1)=num$(i%):i%=i%-1
ENDWHILE
name$(i%+1)=a$:num$(i%+1)=b$
count%=count%+1
PROCsave
PRINT '"Saved."
ENDPROC
DEF PROCdelete
LOCAL i%,n%
INPUT "Which number in the list? " n%
IF n%<1 OR n%>count% THEN PRINT "There is none.":ENDPROC
PRINT name$(n%);" goes. Sure (Y/N)? ";
IF INSTR("Yy",GET$)=0 THEN ENDPROC
FOR i%=n% TO count%-1
  name$(i%)=name$(i%+1):num$(i%)=num$(i%+1)
NEXT
count%=count%-1
PROCsave
PRINT '"Gone."
ENDPROC
DEF FNupper(a$)
LOCAL i%
FOR i%=1 TO LEN(a$)
  IF MID$(a$,i%,1)>="a" THEN MID$(a$,i%,1)=CHR$(ASC(MID$(a$,i%,1))-32)
NEXT
=a$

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
