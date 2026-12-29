; RACE.COM, the speed comparison (takes RN, RC): waits until the disk is quiet, then prints
; the same text on any CP/M with BDOS call 2.
        cpu z80
        org 0100h
        ld c,9
        ld de,HD
        call 5
        ld b,60
W1:     push bc
        ld hl,0
W2:     dec hl
        ld a,h
        or l
        jr nz,W2
        pop bc
        dec b
        jr z,W3
        ld a,b
        cp 55
        jr nz,W1
W3:     ld hl,TX
W4:     ld a,(hl)
        or a
        jr z,W5
        push hl
        ld e,a
        ld c,2
        call 5
        pop hl
        inc hl
        jr W4
W5:     ld c,9
        ld de,EN
        call 5
W6:     jr W6
HD:     db 1Ah,"Ready...",13,10,"$"
EN:     db 13,10,"Done.$"
TX:
        db "CP/M was born in 1974 and ran on more kinds of computers than anything",13,10
        db "before it. The Commodore 128 has a Z80 inside, next to its 8502, and starts",13,10
        db "CP/M from a disk. Every character you see here goes through the same calls",13,10
        db "of the system, one at a time, in the same program, on both screens. Nothing",13,10
        db "is read from the disk while it runs. The only difference is the code that",13,10
        db "puts a letter on the 80 column screen. CP/M was born in 1974 and ran on more",13,10
        db "kinds of computers than anything before it. The Commodore 128 has a Z80",13,10
        db "inside, next to its 8502, and starts CP/M from a disk. Every character you",13,10
        db "see here goes through the same calls of the system, one at a time, in the",13,10
        db "same program, on both screens. Nothing is read from the disk while it runs.",13,10
        db "The only difference is the code that puts a letter on the 80 column screen.",13,10
        db "CP/M was born in 1974 and ran on more kinds of computers than anything",13,10
        db "before it. The Commodore 128 has a Z80 inside, next to its 8502, and starts",13,10
        db "CP/M from a disk. Every character you see here goes through the same calls",13,10
        db "of the system, one at a time, in the same program, on both screens. Nothing",13,10
        db "is read from the disk while it runs. The only difference is the code that",13,10
        db "puts a letter on the 80 column screen. CP/M was born in 1974 and ran on more",13,10
        db "kinds of computers than anything before it. The Commodore 128 has a Z80",13,10
        db "inside, next to its 8502, and starts CP/M from a disk. Every character you",13,10
        db "see here goes through the same calls of the system, one at a time, in the",13,10
        db "same program, on both screens. Nothing is read from the disk while it runs.",13,10
        db "The only difference is the code that puts a letter on the 80 column screen.",13,10
        db "CP/M was born in 1974 and ran on more kinds of computers than anything",13,10
        db "before it. The Commodore 128 has a Z80 inside, next to its 8502, and starts",13,10
        db "CP/M from a disk. Every character you see here goes through the same calls",13,10
        db "of the system, one at a time, in the same program, on both screens. Nothing",13,10
        db "is read from the disk while it runs. The only difference is the code that",13,10
        db "puts a letter on the 80 column screen. CP/M was born in 1974 and ran on more",13,10
        db "kinds of computers than anything before it. The Commodore 128 has a Z80",13,10
        db "inside, next to its 8502, and starts CP/M from a disk. Every character you",13,10
        db "see here goes through the same calls of the system, one at a time, in the",13,10
        db "same program, on both screens. Nothing is read from the disk while it runs.",13,10
        db "The only difference is the code that puts a letter on the 80 column screen.",13,10
        db "CP/M was born in 1974 and ran on more kinds of computers than anything",13,10
        db "before it. The Commodore 128 has a Z80 inside, next to its 8502, and starts",13,10
        db "CP/M from a disk. Every character you see here goes through the same calls",13,10
        db "of the system, one at a time, in the same program, on both screens. Nothing",13,10
        db "is read from the disk while it runs. The only difference is the code that",13,10
        db "puts a letter on the 80 column screen. CP/M was born in 1974 and ran on more",13,10
        db "kinds of computers than anything before it. The Commodore 128 has a Z80",13,10
        db "inside, next to its 8502, and starts CP/M from a disk. Every character you",13,10
        db "see here goes through the same calls of the system, one at a time, in the",13,10
        db "same program, on both screens. Nothing is read from the disk while it runs.",13,10
        db "The only difference is the code that puts a letter on the 80 column screen.",13,10
        db "CP/M was born in 1974 and ran on more kinds of computers than anything",13,10
        db "before it. The Commodore 128 has a Z80 inside, next to its 8502, and starts",13,10
        db "CP/M from a disk. Every character you see here goes through the same calls",13,10
        db "of the system, one at a time, in the same program, on both screens. Nothing",13,10
        db 0
