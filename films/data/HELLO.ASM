; HELLO.ASM - a small program

	ORG	100H
	MVO	C,9		; print a text
	LXI	D,TEXT
	JMP	5

TEXT:	DB	'Hello from the Commodore 128!$'
	END
