; ===========================================================================
; sdcpm.s - SDCPM: start CP/M from a disk image on an SD2IEC (ca65, 8502; docs/SD2IEC.md "The card's own starter")
;
; It lies on the card beside the images: RUN"SDCPM",U9 (or whatever the device is). It shows the .D81 images and
; folders of the directory, mounts the one chosen with the DOS command CD, and starts it as the C128 does:
; the KERNAL's BOOT_CALL runs the disk's own boot sector (loader.s), so any of our disks will do, older ones too. A: is
; then this drive (startcpm.inc). The boot sector loads 25K with the KERNAL's LOAD; that goes through the
; vector at 0330, where jload, here, does it by jiffy.s: 5 s instead of 80. A drive that does not know JiffyDOS gets
; the KERNAL's own.
;
; In memory: this program at 1C01, gone once BIOS8502 is loaded (2200 up); jload and jiffy.s at 1300; the names at 3000.
; ===========================================================================

        .setcpu "6502"

FA      = $BA                   ; the KERNAL's: device, name, data bank
FNLEN   = $B7
SAD     = $B9
FNADR   = $BB
BA      = $C6
STATUS  = $90
ILOAD   = $0330
SETBNK  = $FF68
BOOTCALL = $FF53                ; A = the drive '0', X = the device
PRIMM   = $FF7D                 ; prints the text after the JSR, to a 0
SETLFS  = $FFBA
SETNAM  = $FFBD
OPEN    = $FFC0
CLOSE   = $FFC3
CHKIN   = $FFC6
CLRCHN  = $FFCC
CHRIN   = $FFCF
CHROUT  = $FFD2
GETIN   = $FFE4
READST  = $FFB7
MMUCR   = $FF00

NAMES   = $3000                 ; 32 bytes each: 16 of the name, 16: its length, 17: 1 a folder
MOST    = 120
PAGE    = 16                    ; on the screen at a time: the letters A-P
PTR     = $FB
DST     = $FD
JZ      = $60
JWAIT   = 6
MOVER   = $0140                 ; the stack's end: seen in both banks

        .segment "CODE"
        .word   $1C01           ; the file's load address
        .word   @next           ; 10 SYS7181
        .word   10
        .byte   $9E, "7181", 0
@next:  .word   0
        .assert * = 7181, error, "SYS address"

start:  lda     FA
        bne     @dev
        lda     #8
@dev:   sta     dev
        ldx     #0              ; what has to outlive this program
@c:     lda     __HIGH_LOAD__,x
        sta     __HIGH_RUN__,x
        lda     __HIGH_LOAD__+$100,x
        sta     __HIGH_RUN__+$100,x
        lda     __HIGH_LOAD__+$200,x
        sta     __HIGH_RUN__+$200,x
        lda     __HIGH_LOAD__+$300,x
        sta     __HIGH_RUN__+$300,x
        inx
        bne     @c
        .import __HIGH_LOAD__, __HIGH_RUN__
        lda     dev
        sta     hdev
        lda     #0
        ldx     #0
        jsr     SETBNK
        jsr     ask             ; can it do JiffyDOS?

again:  jsr     read
show:   jsr     PRIMM
        .byte   147, "CP/M FOR THE COMMODORE 128", 13, 13, 0
        lda     knows
        bne     @fast
        jsr     PRIMM
        .byte   "THIS DRIVE HAS NO JIFFYDOS: SLOW", 13, 13, 0
@fast:  lda     count
        bne     @some
        jsr     PRIMM
        .byte   "NO .D81 IMAGES HERE", 13, 0
        jmp     @keys
@some:  lda     first
        sta     item
        lda     #0
        sta     line
@l:     jsr     entry
        lda     #' '
        jsr     CHROUT
        lda     line
        clc
        adc     #'A'
        jsr     CHROUT
        lda     #' '
        jsr     CHROUT
        jsr     CHROUT
        jsr     name
        ldy     #17
        lda     (PTR),y
        beq     @img
        lda     #'/'
        jsr     CHROUT
@img:   lda     #13
        jsr     CHROUT
        inc     item
        inc     line
        lda     item
        cmp     count
        bcs     @keys
        lda     line
        cmp     #PAGE
        bcc     @l
@keys:  jsr     PRIMM
        .byte   13, "LETTER: START IT, OR OPEN THE FOLDER/", 13
        .byte   "SPACE: MORE   U: UP A FOLDER   Q: END", 13
        .byte   "RETURN: START WHAT IS MOUNTED NOW", 13, 0
@k:     jsr     GETIN
        beq     @k
        and     #$7F
        cmp     #13
        beq     @now
        cmp     #' '
        beq     @more
        cmp     #'Q'
        beq     @quit
        cmp     #'U'
        beq     @up
        sec
        sbc     #'A'
        cmp     #PAGE
        bcs     @k
        adc     first           ; (C = 0)
        cmp     count
        bcs     @k
        sta     item
        jmp     choose
@now:   jmp     boot
@quit:  rts
@more:  lda     first
        clc
        adc     #PAGE
        cmp     count
        bcc     @f
        lda     #0
@f:     sta     first
        jmp     show
@up:    ldy     #0              ; "CD:" and the left arrow
        lda     #$5F
        sta     cdnam
        ldy     #1
        jsr     cd
        jmp     again

choose: jsr     entry
        jsr     PRIMM
        .byte   13, 0
        jsr     name
        ldy     #16
        lda     (PTR),y
        sta     line
        ldy     #0
@c:     lda     (PTR),y
        sta     cdnam,y
        iny
        cpy     line
        bne     @c
        jsr     cd
        bcs     @bad
        jsr     entry
        ldy     #17
        lda     (PTR),y
        beq     boot
        jmp     again
@bad:   jsr     PRIMM
        .byte   13, "THE DRIVE SAYS: ", 0
        ldx     #0
@s:     lda     stat,x
        beq     @se
        jsr     CHROUT
        inx
        bne     @s
@se:    jsr     key
        jmp     again

; boot: this disk, as the C128 does. Back: it has no boot sector
boot:   jsr     PRIMM
        .byte   13, "STARTING ...", 13, 0
        lda     ILOAD
        sta     hold
        lda     ILOAD+1
        sta     hold+1
        lda     #<jload
        ldx     #>jload
        sei
        sta     ILOAD
        stx     ILOAD+1
        cli
        lda     #'0'
        ldx     dev
        jsr     BOOTCALL
        lda     hold
        ldx     hold+1
        sei
        sta     ILOAD
        stx     ILOAD+1
        cli
        jsr     PRIMM
        .byte   13, "THIS DISK DOES NOT START", 13, 0
        jsr     key
        lda     #$5F            ; out of the image again
        sta     cdnam
        ldy     #1
        jsr     cd
        jmp     again

key:    jsr     PRIMM
        .byte   13, "PRESS A KEY", 0
@k:     jsr     GETIN
        beq     @k
        rts

; entry: PTR = the name number `item`. name: prints it
entry:  lda     #0
        sta     PTR+1
        lda     item
        ldx     #5
@s:     asl
        rol     PTR+1
        dex
        bne     @s
        sta     PTR
        lda     PTR+1
        clc
        adc     #>NAMES
        sta     PTR+1
        rts
name:   ldy     #16
        lda     (PTR),y
        sta     len
        ldy     #0
@c:     lda     (PTR),y
        jsr     CHROUT
        iny
        cpy     len
        bne     @c
        rts

; cd: "CD:" + Y characters at cdnam, as a DOS command; its answer to stat. C = 1: not 00-19
cd:     tya
        clc
        adc     #3
        ldx     #<cdcmd
        ldy     #>cdcmd
        jsr     SETNAM
        lda     #15
        ldx     dev
        ldy     #15
        jsr     SETLFS
        jsr     OPEN
        ldx     #0
        stx     stat
        bcs     @e
        ldx     #15
        jsr     CHKIN
        ldx     #0
@r:     jsr     CHRIN
        cmp     #13
        beq     @x
        sta     stat,x
        inx
        jsr     READST
        bne     @x
        cpx     #38
        bne     @r
@x:     lda     #0
        sta     stat,x
@e:     jsr     CLRCHN
        lda     #15
        jsr     CLOSE
        lda     stat
        beq     @bad
        cmp     #'2'
        rts
@bad:   sec
        rts

; read: the directory's images and folders to NAMES
read:   lda     #0
        sta     count
        sta     first
        sta     item
        jsr     PRIMM
        .byte   147, "READING THE DIRECTORY ...", 0
        lda     #1
        ldx     #<dollar
        ldy     #>dollar
        jsr     SETNAM
        lda     #1
        ldx     dev
        ldy     #0
        jsr     SETLFS
        jsr     OPEN
        bcs     @end
        ldx     #1
        jsr     CHKIN
        bcs     @end
        jsr     CHRIN           ; the load address
        jsr     CHRIN
        jsr     @line           ; (the disk's name)
@l:     jsr     @line
        bcs     @end
        jsr     keep
        jmp     @l
@end:   jsr     CLRCHN
        lda     #1
        jmp     CLOSE
; a line of it to text; C = 1: that was all
@line:  jsr     CHRIN           ; the link: 0 at the end
        sta     len
        jsr     CHRIN
        ora     len
        beq     @no
        jsr     CHRIN           ; blocks
        jsr     CHRIN
        ldx     #0
@t:     jsr     READST
        bne     @no
        jsr     CHRIN
        cpx     #60
        bcs     @s
        sta     text,x
        inx
@s:     cmp     #0
        bne     @t
        lda     #0
        sta     text,x
        clc
        rts
@no:    sec
        rts

; keep: text's name, if it is an image or a folder
keep:   ldx     #$FF
@q:     inx
        lda     text,x
        beq     @x
        cmp     #$22
        bne     @q
        stx     len
        jsr     entry
        ldx     len
        ldy     #0
@n:     inx
        lda     text,x
        beq     @x
        cmp     #$22
        beq     @e
        cpy     #16
        bcs     @n
        sta     (PTR),y
        iny
        bne     @n
@e:     tya
        beq     @x
        sta     len
        ldy     #16
        sta     (PTR),y
        iny
        lda     #0
        sta     (PTR),y
        ldy     len             ; ".D81" at the end?
        cpy     #5
        bcc     @dir
        ldx     #3
@c:     dey
        lda     (PTR),y
        and     #$7F
        cmp     d81,x
        bne     @dir
        dex
        bpl     @c
@ok:    inc     item
        lda     item
        sta     count
        cmp     #MOST
        bcc     @x
        dec     item            ; (full: the last one is written over)
@x:     rts
@dir:   ldx     #$FF            ; the type, after the second quote: DIR?
        ldy     #2
@f:     inx
        lda     text,x
        beq     @x
        cmp     #$22
        bne     @f
        dey
        bne     @f
@g:     inx
        lda     text,x
        beq     @x
        cmp     #' '
        beq     @g
        and     #$7F
        cmp     #'D'
        bne     @x
        lda     text+1,x
        and     #$7F
        cmp     #'I'
        bne     @x
        ldy     #17
        lda     #1
        sta     (PTR),y
        bne     @ok

; ask: knows = 1 if the drive knows JiffyDOS
ask:    lda     dev
        jsr     hask
        lda     jknew
        sta     knows
        rts

cdcmd:  .byte   "CD:"
cdnam:  .res    17, 0
dollar: .byte   "$"
d81:    .byte   ".D81"
dev:    .byte   0
knows:  .byte   0
count:  .byte   0
first:  .byte   0
item:   .byte   0
line:   .byte   0
len:    .byte   0
hold:   .word   0
stat:   .res    40, 0
text:   .res    62, 0

; ===========================================================================
; at 1300: the KERNAL's LOAD for this drive
; ===========================================================================
        .segment "HIGH"
        .include "jiffy.s"
hdev:   .byte   0
jknew:  .byte   0
hsp:    .byte   0
hvic:   .byte   0
hcr:    .byte   0
herr:   .byte   0

; hask: jknew = the drive's answer
hask:   tsx
        stx     hsp
        jsr     hon
        ldx     hdev
        lda     #$6F
        jsr     jlisten
        bcs     @no
        lda     jknows
        sta     jknew
        jsr     junlisten
@no:    jmp     hoff
jabort: ldx     hsp
        txs
        lda     jbase
        sta     PORT
        sec
; 2.5 ms of quiet, then the VIC and the interrupts again. Keeps C
hoff:   ldx     #0
        jsr     jwait
        jsr     jwait
        lda     hvic
        sta     $D011
        cli
        rts
; 1 MHz, the VIC dark from its next picture on
hon:    sei
        lda     #0
        sta     $D030
        lda     $D011
        and     #$7F
        sta     hvic
        and     #$6F
        sta     $D011
@a:     bit     $D011
        bpl     @a
@b:     bit     $D011
        bmi     @b
        rts

; jload, by the vector 0330: A = 0 load, FA, SAD, FNLEN, FNADR (bank 0), BA as the KERNAL has them. It loads to the address in the
; file. Out: C = 0, the end in X, Y; C = 1, A = 4: not there
jload:  tay
        bne     @kern
        lda     jknew
        beq     @kern
        lda     FA
        cmp     hdev
        beq     @ours
@kern:  tya
        jmp     $F26C           ; the KERNAL's own
@ours:  lda     #$3F            ; all RAM: bank 0 or 1
        ldx     BA
        beq     @b0
        lda     #$7F
@b0:    sta     hcr
        ldx     #movlen-1
@m:     lda     mover,x
        sta     MOVER,x
        dex
        bpl     @m
        lda     hcr
        sta     MOVER+1
        tsx
        stx     hsp
        jsr     hon
        ldx     hdev
        lda     #$F0            ; open channel 0
        jsr     jlisten
        bcs     @bad
        ldy     #0
@n:     lda     (FNADR),y
        iny
        cpy     FNLEN           ; (C = 1: the last one)
        jsr     jsend
        cpy     FNLEN
        bne     @n
        jsr     junlisten
        ldx     hdev            ; is it there?
        lda     #$6F
        jsr     jtalk
        bcs     @bad
        jsr     jrecv
        sta     herr
@r:     bcs     @re
        jsr     jrecv
        jmp     @r
@re:    jsr     juntalk
        lda     herr
        cmp     #'0'
        bne     @bad
        ldx     hdev
        lda     #$60
        jsr     jtalk
        bcs     @bad
        jsr     jrecv
        sta     DST
        bcs     @bad
        jsr     jrecv
        sta     DST+1
        bcs     @bad
        ldy     #0
@l:     jsr     jrecv
        php
        jsr     MOVER
        iny
        bne     @s
        inc     DST+1
@s:     plp
        bcc     @l
        jsr     juntalk
        ldx     hdev            ; close it
        lda     #$E0
        jsr     jlisten
        jsr     junlisten
        jsr     hoff
        tya
        clc
        adc     DST
        tax
        lda     DST+1
        adc     #0
        tay
        lda     #0
        sta     STATUS
        clc
        rts
@bad:   sec
        jsr     hoff
        lda     #4
        sec
        rts
; A to (DST),Y in the other RAM. At 0140; its LDX is changed to hcr
mover:  ldx     #$3F
        .assert * = mover+2, error, "mover"
        stx     MMUCR
        sta     (DST),y
        ldx     #0
        stx     MMUCR
        rts
movlen  = * - mover
