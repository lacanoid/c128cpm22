; what tests/bdosprof.py measures, one part at a time (T = 1 to 8)
	cpu z80
	org 100h
	ld c,13
	call 5
MARK	equ 0E80Fh
	if T=1
	call MARK
	ld de,4000
L1:	push de
	ld a,e
	and 63
	ld e,'x'
	jr nz,L2
	ld e,13
L2:	dec a
	jr nz,L3
	ld e,10
L3:	ld c,2
	call 5
	pop de
	dec de
	ld a,d
	or e
	jr nz,L1
	endif
	if T=2
	ld hl,2000h
	ld bc,4000
L1:	ld a,c
	and 63
	ld (hl),'x'
	jr nz,L2
	ld (hl),13
L2:	dec a
	jr nz,L3
	ld (hl),10
L3:	inc hl
	dec bc
	ld a,b
	or c
	jr nz,L1
	ld (hl),'$'
	call MARK
	ld de,2000h
	ld c,9
	call 5
	endif
	if T=3
	ld de,F
	ld c,15
	call 5
	call MARK
	ld de,1600
L1:	push de
	ld de,F
	ld c,20
	call 5
	pop de
	dec de
	ld a,d
	or e
	jr nz,L1
	endif
	if T=4
	ld de,G
	ld c,22
	call 5
	call MARK
	ld de,800
L1:	push de
	ld de,G
	ld c,21
	call 5
	pop de
	dec de
	ld a,d
	or e
	jr nz,L1
	endif
	if T=5
	call MARK
	ld b,20
L1:	push bc
	xor a
	ld (F+12),a
	ld de,F
	ld c,15
	call 5
	pop bc
	djnz L1
	endif
	if T=6
	ld de,F
	ld c,15
	call 5
	call MARK
	ld de,1000
L1:	push de
	ld hl,(F+33)
	ld bc,613
	add hl,bc
	ld a,h
	cp 6
	jr c,L2
	sub 6
	ld h,a
L2:	ld (F+33),hl
	ld de,F
	ld c,33
	call 5
	pop de
	dec de
	ld a,d
	or e
	jr nz,L1
	endif
	if T=7
	call MARK
	ld b,10
L1:	push bc
	ld c,13
	call 5
	pop bc
	djnz L1
	endif
	if T=8
	call MARK
	ld b,200
L1:	push bc
	ld c,11
	call 5
	pop bc
	djnz L1
	endif
	call MARK
	jp 0
F:	db 0,"BIG        ",0,0,0,0
	db 20 dup (0)
G:	db 0,"NEW        ",0,0,0,0
	db 20 dup (0)
