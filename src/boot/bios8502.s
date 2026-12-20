; ===========================================================================
; bios8502.s - the 8502 half of the BIOS (ca65), in RAM bank 0 at B85ORG
;
; Loaded by the KERNAL with the boot sector (src/boot/loader.s, as its
; extra sectors). Runs each time the Z80 calls B85CALL (src/bios/b85.z80):
; return_z80 (FFDC) jumps here with CR = $3E (bank 0 + I/O), interrupts
; off, and the MMU's page 0 and 1 in bank 0. It does the command in
; the mailbox and hands the bus back through enable_z80 (FFD0).
;
; Mailbox (common area; must match src/bios/b85.z80):
;   B85CMD  $FD08  command
;   B85DAT  $FD09  data, 15 bytes
; Commands:
;   0  nothing
;   1  B85DAT = processor port $01 (CAPS LOCK: bit 6, 0 = down)
;   2  read  a 256-byte DOS sector to the common buffer at $FE00
;   3  write a 256-byte DOS sector from $FE00
;      in:  B85DAT+0 device, +1 DOS track, +2 DOS sector (for U1/U2),
;           +4 burst command bits (80h: 1581 logical sector; 10h: side
;           1; FFh: no burst), +5 burst track, +6 sectors on that track
;           (0: no track cache), +7 the sector's page in the cached track
;           (the 1571 sends a track in skew 5 order: its position)
;      out: B85DAT+3 = 0 OK, 1 error
;   5  log the disk in (burst INQUIRE DISK)
;      in:  B85DAT+0 device   out: B85DAT+3 = burst status, FFh: no
;           burst (a slow drive, or none)
;   6-9  CBM files (CBM.COM), on logical file 3, with logical file 14 as
;      their command channel (secondary address 15). Not 15: closing a
;      drive's command channel closes all its files, so CP/M's channels
;      15 and 2 stay apart, and are opened again (curdev = 0) after a
;      CBM file on their drive is closed. Data and names go through
;      BKBUF/REUBUF ($FF10, 128 bytes).
;   6  open: +0 device, +1 secondary address (0: "$" or a PRG read,
;      2-14 a file; 15: the name is a DOS command, done at once),
;      +2 the name's length, the name at $FF10
;   7  read up to 128 bytes to $FF10: out +4 how many, +5 1 = the end
;   8  write +2 bytes (1-128) from $FF10
;   9  close: the file, then its command channel
;      6-9 out: +3 0 = OK, 1 error; 6, 9: +6/+7 the DOS status's two
;      digits ("00": OK, "62" file not found, ...)
;  10  (VDCTEST builds only, for CKVDC.COM: docs/SPEED.md) write runs to
;      the VDC: +0/+1 the VDC address, +2 n (1-128) characters from
;      $FF10, +3 r runs (1-255), +4 1 = each run's attributes too (+5,
;      by the VDC's block fill at the address + $0800)
;
; Burst (1571, 1581 manual chapter 9, as CP/M 3's fast8502.asm and
; cxdisk.asm): "U0" + command + track + sector + 1 through the KERNAL
; on channel 15; if the KERNAL found the drive fast ($0A1C bit 6), the
; 256 bytes go through CIA1's serial port, clocked by toggling CLK out
; (DD00 bit 4). A drive that is not fast is marked slow and gets U1/U2
; from then on. A failed burst sector is retried once after an INQUIRE
; (needed after a disk change).
; Track cache: a sector read brings its whole track (burst, one
; command, sectors 0..n-1) into one of four 10K slots in bank 0
; (3000-CFFF; 10K is a 1581 track), shared by the devices, the least
; recently used replaced. Later sectors of it are copied from there.
; Writes go to the disk and into the cached track. A login (each warm
; boot) keeps them when the disk is the same (tverify); an INQUIRE (a
; new disk) or an error forgets the device's tracks.
;
; Disk I/O goes through the KERNAL, with the DOS's block commands on two
; channels kept open between calls: 15 (commands, error channel) and 2
; (a buffer, "#"): "U1 2 0 t s" reads a sector into the buffer, which is
; then read byte by byte; "B-P 2 0" + 256 bytes + "U2 2 0 t s" writes.
; Any drive the KERNAL can talk to works (1541, 1571, 1581, SD2IEC);
; the C128 KERNAL uses fast serial by itself where the drive has it.
;
; While the KERNAL runs (CR = $00), FC00-FFFF reads as KERNAL ROM, not
; the common RAM: the mailbox and FE00 are read before the KERNAL is
; switched in (writes go through to the RAM).
; While the KERNAL runs: ROMs mapped (CR = $00), CIA1's timer B
; interrupt (the Z80's keyboard tick) masked, so the KERNAL's IRQ
; handler, should it CLI, finds no source. The KERNAL's serial code may
; use timer B, so it is set up again on the way out (KTICK, as kbd.z80).
; ===========================================================================

        .setcpu "6502"

B85CMD  = $FD08
B85DEV  = $FD09                 ; B85DAT+0
B85TRK  = $FD0A
B85SEC  = $FD0B
B85RES  = $FD0C
B85BFL  = $FD0D                 ; burst command bits
B85BTR  = $FD0E                 ; burst track
B85TN   = $FD0F                 ; sectors on the burst track
B85TP   = $FD10                 ; the sector's page in the cached track
NSLOT   = 4                     ; track slots, 10K each from $3000

B85DAT  = B85DEV
SERIAL  = $0A1C                 ; KERNAL: bit 6 = fast serial device
D1SDR   = $DC0C
D1ICR   = $DC0D
D2PRA   = $DD00
SPINSP  = $FF47                 ; KERNAL SPIN_SPOUT: C=0 in, C=1 out
HSTBUF  = $FE00                 ; common buffer
ENAZ80  = $FFD0                 ; enable_z80
MMUCR   = $FF00
CIA1    = $DC00
KTICK   = 16667                 ; must match src/bios/kbd.z80

SETMSG  = $FF90
READST  = $FFB7
SETLFS  = $FFBA
SETNAM  = $FFBD
OPEN    = $FFC0
CLOSE   = $FFC3
CHKIN   = $FFC6
CHKOUT  = $FFC9
CLRCHN  = $FFCC
CHRIN   = $FFCF
CHROUT  = $FFD2
SETBNK  = $FF68

        .segment "CODE"

        jmp     entry           ; B85ORG: the Z80's calls (return_z80)
                                ; B85ORG+3: vicmsg, for the boot
; vicmsg (B85ORG+3, called once by the boot, startcpm.inc, under the
; KERNAL's map): booted on the 40-column screen, the VIC's (bank 0 0400,
; colour D800) gets a note that CP/M is on the 80-column one, shown for
; about 2 s (TIME's low byte counts the KERNAL's 60 Hz ticks), then
; ldcpm blanks the VIC. Lower/upper case set (VM1 is what the KERNAL's
; interrupt copies to D018 each frame).
MODE40  = $D7                   ; KERNAL: bit 7 set = 80-column screen
TIMELO  = $A2
VICSCR  = $0400
VICCOL  = $D800
VM1     = $0A2C
ZPS     = $FB                   ; FB-FE: free zero page
ZPD     = $FD

vicmsg: lda     #$16            ; screen 0400, lower/upper case set
        sta     VM1
        sta     $D018
        ldx     #0
@clr:   lda     #$20            ; spaces, white
        sta     VICSCR,x
        sta     VICSCR+$100,x
        sta     VICSCR+$200,x
        sta     VICSCR+$2E8,x
        lda     #1
        sta     VICCOL,x
        sta     VICCOL+$100,x
        sta     VICCOL+$200,x
        sta     VICCOL+$2E8,x
        inx
        bne     @clr
        lda     #<vlines
        sta     ZPS
        lda     #>vlines
        sta     ZPS+1
@line:  ldy     #0              ; .word screen address (0 ends), text, 0
        lda     (ZPS),y
        sta     ZPD
        iny
        lda     (ZPS),y
        beq     @done
        sta     ZPD+1
        lda     ZPS             ; ZPS -> the text
        clc
        adc     #2
        sta     ZPS
        bcc     @t0
        inc     ZPS+1
@t0:    ldy     #0
@ch:    lda     (ZPS),y
        beq     @eol
        cmp     #'a'            ; ASCII -> screen code (lower/upper set)
        bcc     @put
        sbc     #$60            ; a-z -> 01-1A (A-Z and the rest stay)
@put:   sta     (ZPD),y
        iny
        bne     @ch
@eol:   iny                     ; past the 0
        tya
        clc
        adc     ZPS
        sta     ZPS
        bcc     @line
        inc     ZPS+1
        bne     @line
@done:  lda     TIMELO          ; about 2 s
        clc
        adc     #120
@wait:  cmp     TIMELO
        bne     @wait
        rts

.macro  vline row, str
        .word   VICSCR + row*40 + (40 - .strlen(str))/2
        .byte   str, 0
.endmacro
vlines: vline   9, "CP/M 2.2 for the Commodore 128"
        vline   11, "runs on the 80-column screen:"
        vline   13, "switch the monitor to 80 columns"
        vline   15, "(the RGBI output)."
        .word   0


entry:  ldx     #$FF            ; a fresh stack each call
        txs
        lda     B85CMD
        cmp     #NCMD
        bcs     done            ; unknown: nothing
        asl
        tax
        lda     cmds,x
        sta     vec
        lda     cmds+1,x
        sta     vec+1
        jsr     call
done:   sei
        lda     #$3E            ; RAM at FFD0 again
        sta     MMUCR
        jmp     ENAZ80

call:   jmp     (vec)

cmds:   .word   c_nop           ; 0
        .word   c_port          ; 1
        .word   c_read          ; 2
        .word   c_write         ; 3
        .word   c_reu           ; 4
        .word   c_inq           ; 5
        .word   c_fopen         ; 6
        .word   c_fread         ; 7
        .word   c_fwrite        ; 8
        .word   c_fclose        ; 9
.if VDCTEST
        .word   c_vdct          ; 10
.endif
NCMD    = (* - cmds) / 2

c_nop:  rts

.if VDCTEST
; c_vdct - command 10: r runs of n characters (and attributes) to the VDC
VDCREG  = $D600
VDCDATA = $D601
c_vdct: ldx     #18             ; the update address
        lda     B85DAT+1
        jsr     vdcw
        inx
        lda     B85DAT
        jsr     vdcw
        ldx     #31             ; the characters, waiting before each
        stx     VDCREG
        ldy     #0
@ch:    lda     $FF10,y
@w:     bit     VDCREG
        bpl     @w
        sta     VDCDATA
        iny
        cpy     B85DAT+2
        bne     @ch
        lda     B85DAT+4
        beq     @next
        ldx     #18             ; the attributes: one, then a fill
        lda     B85DAT+1
        clc
        adc     #$08
        jsr     vdcw
        inx
        lda     B85DAT
        jsr     vdcw
        ldx     #24             ; R24 bit 7 clear: fill, not copy
        stx     VDCREG
@w2:    bit     VDCREG
        bpl     @w2
        lda     VDCDATA
        and     #$7F
        jsr     vdcw
        ldx     #31
        lda     B85DAT+5
        jsr     vdcw
        ldy     B85DAT+2
        dey
        beq     @next
        tya
        ldx     #30
        jsr     vdcw
@next:  dec     B85DAT+3
        bne     c_vdct
        rts
vdcw:   stx     VDCREG          ; register X = A
@w:     bit     VDCREG
        bpl     @w
        sta     VDCDATA
        rts
.endif

c_port: lda     $01
        sta     B85DAT
        rts

; --- REU: start the DMA the Z80 has set up (reu.z80); B85DAT = command -
c_reu:  lda     B85DAT
        sta     $DF01
        rts

; --- the end of a disk command: B85RES, KERNAL off ---------------------
dok:    lda     #0
        beq     dexit

derr:   jsr     tforget         ; the cached tracks may be wrong now
        jsr     CLRCHN
        jsr     dclose          ; open again next time
        lda     #1
dexit:  sta     B85RES
        ; fall through

; --- KERNAL off: timer B for the Z80 again -----------------------------
koff:   sei
        lda     #0              ; 1 MHz again
        sta     $D030
        lda     #<KTICK
        sta     CIA1+6
        lda     #>KTICK
        sta     CIA1+7
        lda     #$11            ; start, load the latch, continuous
        sta     CIA1+15
        lda     #$82            ; timer B interrupt on
        sta     CIA1+13
        rts

; --- read a sector -----------------------------------------------------
c_read: jsr     getarg
        jsr     kon
        jsr     dopen
        bcs     rderr
        jsr     canbst
        bcs     @u1
        lda     atn
        beq     @one
        jsr     thit            ; the track in the cache?
        bcc     @hit
        jsr     tread
        bcc     @hit
        bvs     @u1
        jsr     binq
        jsr     tread
        bcs     rderr
@hit:   jsr     tget
        jmp     dok
@one:   jsr     bread
        bcc     dok
        bvs     @u1             ; not fast after all
        jsr     binq
        jsr     bread
        bcc     dok
        bcs     rderr
@u1:    lda     #'1'
        jsr     ucmd            ; U1 2 0 t s
        jsr     dstat
        bcs     rderr
        ldx     #2
        jsr     CHKIN
        bcs     rderr
        ldy     #0
@r:     jsr     CHRIN
        sta     HSTBUF,y        ; (writes reach the RAM under the ROM)
        iny
        bne     @r
        jsr     READST
        and     #$83            ; device absent / timeout
        bne     rderr
        jsr     CLRCHN
        jmp     dok
rderr:  jmp     derr

werr:   jmp     derr            ; (branch range)
wok:    jmp     dok

; --- write a sector ----------------------------------------------------
c_write:
        jsr     getarg
        ldy     #0              ; ROMs still off: copy the data where
@c:     lda     HSTBUF,y        ; the 8502 can read it with ROMs on
        sta     wbuf,y
        iny
        bne     @c
        jsr     kon
        jsr     dopen
        bcs     werr
        jsr     tput            ; the cached track too
        jsr     canbst
        bcs     @u2
        jsr     bwrite
        bcc     wok
        bvs     @u2
        jsr     binq
        jsr     bwrite
        bcc     wok
        bcs     werr
@u2:    ldx     #15             ; B-P 2 0
        jsr     CHKOUT
        bcs     werr
        lda     #'B'
        jsr     CHROUT
        lda     #'-'
        jsr     CHROUT
        lda     #'P'
        jsr     CHROUT
        jsr     ch20
        jsr     CLRCHN
        ldx     #2
        jsr     CHKOUT
        bcs     werr
        ldy     #0
@w:     lda     wbuf,y
        jsr     CHROUT
        iny
        bne     @w
        jsr     CLRCHN
        lda     #'2'
        jsr     ucmd            ; U2 2 0 t s
        jsr     dstat
        bcs     werr
        jmp     dok

; --- log in: burst INQUIRE DISK ----------------------------------------
c_inq:  jsr     getarg
        lda     #0              ; +4 = 0: a full login
        sta     B85DAT+4
        jsr     kon
        jsr     dopen
        bcc     @o
        jsr     CLRCHN          ; no drive
        jsr     dclose
        lda     #$FF
        jmp     dexit
@o:
        lda     #$FF
        sta     bstat
        jsr     canbst
        bcs     @x
        jsr     tverify         ; the same disk as at the last login?
        bcs     @full
        lda     #1              ; yes: its tracks stay cached, the last
        sta     B85DAT+4        ; status stands, +4 = 1 (warm boots)
        lda     adev
        and     #7
        tax
        lda     qstat,x
        jmp     dexit
@full:  jsr     binq
        lda     bstat           ; a 1571 (256-byte sectors)?
        cmp     #$FF
        beq     @x
        and     #$30
        cmp     #$20
        beq     @x
        lda     #<m1cmd         ; "U0>M1": 1571 mode (both sides, 2 MHz)
        ldy     #m1len
        jsr     dcmd
        jsr     binq
@x:     lda     adev
        and     #7
        tax
        lda     bstat
        sta     qstat,x
        jmp     dexit

; tverify: C = 0 if adev's most recently used cached track still holds
; what the disk holds: its first sector, read again from the disk (one
; burst sector, uncached), is the cached copy. Each warm boot logs the
; disks in again; this keeps the cache over it. A new disk differs (or
; fails to read until an INQUIRE): then the login is done in full.
tverify:
        lda     #$FF
        sta     tbest
        ldy     #$FF            ; no slot yet
        ldx     #NSLOT-1
@f:     lda     tval,x
        beq     @n
        lda     tdev,x
        cmp     adev
        bne     @n
        lda     tage,x
        cmp     tbest
        bcs     @n
        sta     tbest
        txa
        tay
@n:     dex
        bpl     @f
        tya
        bmi     @no
        tax
        stx     tx
        lda     ttrk,x
        sta     abtr
        lda     tfl,x
        sta     abfl
        lda     #0
        sta     asec
        jsr     bread           ; to HSTBUF
        bcs     @no
        ldx     tx
        lda     tpage,x
        sta     @c+2
        jsr     ram
        ldy     #0
@c:     lda     $FF00,y
        cmp     HSTBUF,y
        bne     @d
        iny
        bne     @c
        jsr     rom
        clc
        rts
@d:     jsr     rom
@no:    sec
        rts

; --- the mailbox's device, track, sector, while it can be read ----------
getarg: lda     B85DEV
        sta     adev
        lda     B85TRK
        sta     atrk
        lda     B85SEC
        sta     asec
        lda     B85BFL
        sta     abfl
        lda     B85BTR
        sta     abtr
        lda     B85TN
        sta     atn
        lda     B85TP
        sta     atp
        rts

; --- the track cache -----------------------------------------------------
; NSLOT slots of 10K in bank 0 (tpage), shared by all devices; a miss
; replaces the least recently used (the largest tage).
; thit: C = 0 if a slot holds adev's abtr (with abfl's side): X = it,
; A = its first page, and it becomes the most recently used
thit:   ldx     #NSLOT-1
@c:     lda     tval,x
        beq     @n
        lda     tdev,x
        cmp     adev
        bne     @n
        lda     ttrk,x
        cmp     abtr
        bne     @n
        lda     tfl,x
        cmp     abfl
        beq     @y
@n:     dex
        bpl     @c
        sec
        rts
@y:     jsr     tuse
        lda     tpage,x
        clc
        rts

; tuse: slot X is the most recently used (tage 0, the others older)
tuse:   ldy     #NSLOT-1
@a:     lda     tage,y
        cmp     #$FF
        beq     @s
        clc
        adc     #1
        sta     tage,y
@s:     dey
        bpl     @a
        lda     #0
        sta     tage,x
        rts

; tvict: X = the slot to load (an empty one, else the oldest)
tvict:  ldx     #NSLOT-1
@e:     lda     tval,x
        beq     @x
        dex
        bpl     @e
        ldx     #0
        ldy     #NSLOT-1
@o:     lda     tage,y
        cmp     tage,x
        bcc     @s
        tya
        tax
@s:     dey
        bpl     @o
@x:     rts

; tforget: no slot holds adev's tracks any more (a new disk, an error)
tforget:
        ldx     #NSLOT-1
@f:     lda     tdev,x
        cmp     adev
        bne     @n
        lda     #0
        sta     tval,x
@n:     dex
        bpl     @f
        rts

; tget: sector atp of slot X (thit's) to HSTBUF; tput: wbuf into the
; slot that holds this track, if one does. RAM all through (CR = $3E)
; while reading a slot: they are under the ROMs.
tget:   clc
        adc     atp
        sta     @s+2
        jsr     ram
        ldy     #0
@s:     lda     $FF00,y
        sta     HSTBUF,y
        iny
        bne     @s
        jmp     rom
tput:   jsr     thit
        bcs     @x
        clc
        adc     atp
        sta     @d+2
        ldy     #0
@c:     lda     wbuf,y          ; (writes reach the RAM under the ROM)
@d:     sta     $FF00,y
        iny
        bne     @c
@x:     rts

ram:    sei
        lda     MMUCR
        sta     tcr
        lda     #$3E
        sta     MMUCR
        rts
rom:    lda     tcr
        sta     MMUCR
        rts

; tread: burst-read sectors 0..atn-1 of abtr into a slot; C, V as
; bread; on success X = the slot, A = its first page
tread:  jsr     tvict
        stx     tx
        lda     #0
        sta     tval,x
        lda     tpage,x
        sta     @st+2
        lda     asec
        pha
        lda     #0
        sta     asec
        lda     #$00
        jsr     bcmd
        ldx     atn
        stx     fbuf+5
        lda     #1              ; pages a sector
        sta     tpps
.if FD81PHYS                    ; (config.mk)
        cpx     #40             ; a 1581 track (logical mode asked for)?
        bne     @go
        lda     fbuf+2          ; physical mode streams from the drive's
        and     #$7F            ; track cache (logical runs a job a
        sta     fbuf+2          ; sector): 512-byte sectors 1..20, side
        dec     fbuf+3          ; 0 then 1 (the drive turns over after
        lda     #1              ; sector 10), as CP/M 3's fast8502;
        sta     fbuf+4          ; physical tracks count from 0
        ldx     #20
        stx     fbuf+5
        asl                     ; 2 pages a sector
        sta     tpps
.endif
@go:    pla
        sta     asec
        jsr     bsend
        bcs     @x
        ldx     fbuf+5          ; sectors to come
@sec:   jsr     toggle          ; this sector's status
        jsr     wbyte
        bcs     @e
        sta     bstat
        and     #$0E
        bne     @e
        lda     tpps
        sta     tpc
        ldy     #0
@l:     lda     D2PRA           ; toggle CLK: the next byte
        eor     #$10
        sta     D2PRA
        lda     #8
@w:     bit     D1ICR           ; (no time-out inside a sector)
        beq     @w
        lda     D1SDR
@st:    sta     $FF00,y         ; (to the RAM under the ROM)
        iny
        bne     @l
        inc     @st+2
        dec     tpc
        bne     @l
        dex
        bne     @sec
        jsr     clkhi
        ldx     tx
        lda     adev
        sta     tdev,x
        lda     abtr
        sta     ttrk,x
        lda     abfl
        sta     tfl,x
        lda     #1
        sta     tval,x
        jsr     tuse
        lda     tpage,x
        clc
@x:     rts
@e:     jsr     clkhi
        clv
        sec
        rts

; --- burst ---------------------------------------------------------------
; canbst: C = 0 if burst is worth a try on adev (not marked slow, and
; asked for: abfl <> FFh). X = the device's bit.
canbst: lda     adev
        and     #7
        tax
        lda     bits,x
        and     slow
        bne     @no
        lda     abfl
        cmp     #$FF
        beq     @no
        clc
        rts
@no:    sec
        rts

; bsend: "U0" + Y-2 bytes of fcmd to channel 15. C = 1, V = 1 if the
; drive is not fast (then marked slow); C = 1, V = 0 if the channel failed.
bsend:  lda     SERIAL
        and     #$BF
        sta     SERIAL
        sty     blen
        ldx     #15
        jsr     CHKOUT
        bcs     @err
        ldy     #0
@s:     lda     fbuf,y
        jsr     CHROUT
        iny
        cpy     blen
        bne     @s
        jsr     CLRCHN
        bit     SERIAL
        bvc     @slow
        sei
        bit     D1ICR           ; clear the serial flag
        clv
        clc
        rts
@err:   jsr     CLRCHN
        clv
        sec
        rts
@slow:  lda     adev
        and     #7
        tax
        lda     bits,x
        ora     slow
        sta     slow
        bit     @v              ; V = 1
        sec
@v:     rts                     ; ($60: bit 6 set)

; bread / bwrite: the sector at abtr, asec (abfl's bits) to / from
; HSTBUF (wbuf for writes). C = 0 OK; C = 1: V = 1 not fast, V = 0 error.
bread:  lda     #$00
        jsr     bcmd
        jsr     bsend
        bcs     @x
        jsr     toggle          ; status, please
        jsr     wbyte
        bcs     @e
        sta     bstat
        and     #$0E
        bne     @e
        ldy     #0
@l:     lda     D2PRA           ; toggle CLK: the next byte
        eor     #$10
        sta     D2PRA
        lda     #8
@w:     bit     D1ICR
        beq     @w
        lda     D1SDR
        sta     HSTBUF,y        ; (to the RAM under the ROM)
        iny
        bne     @l
        jsr     clkhi
        clc
@x:     rts
@e:     jsr     clkhi
        clv
        sec
        rts

bwrite: lda     #$02
        jsr     bcmd
        jsr     bsend
        bcs     @x
        sec                     ; serial port out
        jsr     SPINSP
        sei
        lda     #$40
        sta     curclk
        ldy     #0
@l:     jsr     wclk            ; the drive's CLK changes: next byte
        bcs     @e
        lda     wbuf,y
        sta     D1SDR
        jsr     wsent
        bcs     @e
        iny
        bne     @l
        clc                     ; serial port in
        jsr     SPINSP
        sei
        bit     D1ICR
        lda     D2PRA           ; CLK low: ready for the status
        ora     #$10
        sta     D2PRA
        jsr     wbyte
        bcs     @e
        sta     bstat
        jsr     clkhi
        lda     bstat
        and     #$0E
        bne     @e2
        clc
@x:     rts
@e:     clc
        jsr     SPINSP
@e2:    jsr     clkhi
        clv
        sec
        rts

; binq: INQUIRE DISK, the status to bstat (FFh if it failed)
binq:   jsr     tforget         ; a new disk, maybe
        lda     #$FF
        sta     bstat
        lda     #$04
        sta     fbuf+2
        ldy     #3
        jsr     bsend
        bcs     @x
        jsr     toggle
        jsr     wbyte
        bcs     @h
        sta     bstat
@h:     jsr     clkhi
@x:     rts

; dcmd: Y bytes at A (page of m1cmd) to channel 15, then the error
; channel read
dcmd:   sta     @p+1
        sty     blen
        ldx     #15
        jsr     CHKOUT
        bcs     @e
        ldy     #0
@p:     lda     m1cmd,y
        jsr     CHROUT
        iny
        cpy     blen
        bne     @p
@e:     jsr     CLRCHN
        jmp     dstat

; bcmd: fbuf = "U0", A OR abfl's bits (80h, 10h), abtr, asec, 1; Y = 6
bcmd:   sta     fbuf+2
        lda     abfl
        and     #$90
        ora     fbuf+2
        sta     fbuf+2
        lda     abtr
        sta     fbuf+3
        lda     asec
        sta     fbuf+4
        lda     #1
        sta     fbuf+5
        ldy     #6
        rts

toggle: lda     D2PRA
        eor     #$10
        sta     D2PRA
        rts

clkhi:  lda     D2PRA
        and     #$EF
        sta     D2PRA
        rts

; wbyte: wait for a byte from the drive: A = it, C = 0; C = 1 after
; ~8 s without one. wsent: wait until a byte has gone out.
wbyte:  jsr     wsdr
        bcs     @x
        lda     D1SDR
@x:     rts
wsent:
wsdr:   lda     #0
        sta     tmo
        sta     tmo+1
        lda     #8
        sta     tmo+2
@w:     lda     #8
        bit     D1ICR
        bne     @ok
        dec     tmo
        bne     @w
        dec     tmo+1
        bne     @w
        dec     tmo+2
        bne     @w
        sec
        rts
@ok:    clc
        rts

; wclk: wait for the drive's CLK in (DD00 bit 6) to change, C = 1 on
; a timeout
wclk:   lda     #0
        sta     tmo
        sta     tmo+1
        lda     #8
        sta     tmo+2
@w:     lda     D2PRA
        cmp     D2PRA
        bne     @w
        tax
        eor     curclk
        and     #$40
        bne     @ok
        dec     tmo
        bne     @w
        dec     tmo+1
        bne     @w
        dec     tmo+2
        bne     @w
        sec
        rts
@ok:    stx     curclk
        clc
        rts

; --- KERNAL on ---------------------------------------------------------
kon:    lda     #$02            ; timer B interrupt off
        sta     CIA1+13
        lda     #1              ; 2 MHz (the boot blanked the VIC; with
        sta     $D030           ; MODE VIC its picture breaks up then)
        lda     #$00            ; ROMs + I/O
        sta     MMUCR
        lda     #0              ; no KERNAL messages
        jmp     SETMSG

; --- channels 15 and 2 open on B85DEV? C = 1: no -------------------------
dopen:  lda     adev
        cmp     curdev
        beq     @ok
        jsr     dclose
        lda     #0
        tax
        jsr     SETBNK          ; data and file name in bank 0
        lda     #0
        jsr     SETNAM
        lda     #15
        ldx     adev
        ldy     #15
        jsr     SETLFS
        jsr     OPEN
        bcs     @err
        lda     #1
        ldx     #<hash
        ldy     #>hash
        jsr     SETNAM
        lda     #2
        ldx     adev
        ldy     #2
        jsr     SETLFS
        jsr     OPEN
        bcs     @err
        jsr     dstat
        bcs     @err
        lda     adev
        sta     curdev
@ok:    clc
        rts
@err:   jsr     CLRCHN
        jsr     dclose
        sec
        rts

dclose: lda     #2
        jsr     CLOSE
        lda     #15
        jsr     CLOSE
        lda     #0
        sta     curdev
        rts

; --- read the error channel (X = its logical file, dstat: 15):
; C = 0 for "00" or "01" ------------------------------------------------
dstat:  ldx     #15
dstatx: jsr     CHKIN
        bcs     @bad
        jsr     CHRIN
        sta     err1
        jsr     READST
        and     #$83
        bne     @bad
        jsr     CHRIN
        sta     err2
@skip:  jsr     READST          ; the rest of the line
        bne     @end
        jsr     CHRIN
        cmp     #13
        bne     @skip
@end:   jsr     CLRCHN
        lda     err1
        cmp     #'0'
        bne     @no
        lda     err2
        cmp     #'2'            ; "00" OK, "01" files scratched
        rts                     ; C = 1 if >= "02"
@no:    sec
        rts
@bad:   jsr     CLRCHN
        sec
        rts

; --- "U<A> 2 0 t s" to channel 15 ----------------------------------------
ucmd:   pha
        ldx     #15
        jsr     CHKOUT
        lda     #'U'
        jsr     CHROUT
        pla
        jsr     CHROUT
        jsr     ch20
        lda     #' '
        jsr     CHROUT
        lda     atrk
        jsr     decout
        lda     #' '
        jsr     CHROUT
        lda     asec
        jsr     decout
        jmp     CLRCHN          ; (unlisten: the drive runs the command)

ch20:   lda     #' '            ; " 2 0"
        jsr     CHROUT
        lda     #'2'
        jsr     CHROUT
        lda     #' '
        jsr     CHROUT
        lda     #'0'
        jmp     CHROUT

decout: ldx     #0              ; A (< 100) in decimal
@t:     cmp     #10
        bcc     @u
        sbc     #10
        inx
        bne     @t
@u:     pha
        txa
        beq     @n
        ora     #'0'
        jsr     CHROUT
@n:     pla
        ora     #'0'
        jmp     CHROUT

; --- CBM files: commands 6-9 ------------------------------------------
FLFN    = 3                     ; the file
FCLFN   = 14                    ; its command channel
BKBUF   = $FF10
FSA     = $FD0A                 ; B85DAT+1
FLEN    = $FD0B                 ; B85DAT+2
FCNT    = $FD0D                 ; B85DAT+4
FEOF    = $FD0E                 ; B85DAT+5
FERR    = $FD0F                 ; B85DAT+6, +7

; fin - the mailbox's FSA and FLEN, then FLEN bytes of BKBUF to wbuf:
; all before kon (the KERNAL hides them)
fin:    lda     FSA
        sta     fsa
        ldy     FLEN
        sty     flen
        beq     @e
        ldx     #0
@l:     lda     BKBUF,x
        sta     wbuf,x
        inx
        dey
        bne     @l
@e:     rts

c_fopen:
        lda     B85DEV
        sta     adev
        jsr     fin
        jsr     kon
        jsr     fshut           ; one left open (a program stopped)
        lda     adev
        sta     fdev
        lda     #0
        tax
        jsr     SETBNK
        lda     fsa
        cmp     #15
        beq     @cmd
        lda     #0              ; the command channel, no name
        jsr     SETNAM
        lda     #FCLFN
        ldx     adev
        ldy     #15
        jsr     SETLFS
        jsr     OPEN
        bcs     @err
        lda     flen            ; the file
        ldx     #<wbuf
        ldy     #>wbuf
        jsr     SETNAM
        lda     #FLFN
        ldx     adev
        ldy     fsa
        jsr     SETLFS
        jsr     OPEN
        bcs     @err
        jsr     fstat
        bcs     @errs
        jmp     dok
@cmd:   lda     flen            ; a DOS command: the name, on 14
        ldx     #<wbuf
        ldy     #>wbuf
        jsr     SETNAM
        lda     #FCLFN
        ldx     adev
        ldy     #15
        jsr     SETLFS
        jsr     OPEN
        bcs     @err
        jsr     fstat
        php
        jsr     fshut
        plp
        bcs     @err2
        jmp     dok
@err:   lda     #'?'            ; no drive answers: "??"
        sta     FERR
        sta     FERR+1
@errs:  jsr     CLRCHN          ; (the drive's status in FERR)
        jsr     fshut
@err2:  lda     #1
        jmp     dexit

; fstat - the DOS status on 14 to FERR: C = 1 if not "00"/"01"
fstat:  lda     #'?'
        sta     err1
        sta     err2
        ldx     #FCLFN
        jsr     dstatx
        php
        lda     err1
        sta     FERR
        lda     err2
        sta     FERR+1
        plp
        rts

; fshut - close the file and its command channel; CP/M's channels on
; that drive are opened again at its next sector
fshut:  lda     #FLFN
        jsr     CLOSE
        lda     #FCLFN
        jsr     CLOSE
        lda     fdev
        cmp     curdev
        bne     @e
        jsr     dclose
@e:     rts

c_fread:
        jsr     kon
        lda     #0
        sta     FEOF
        ldx     #FLFN
        jsr     CHKIN
        bcs     @err
        ldy     #0
@l:     jsr     CHRIN
        sta     wbuf,y
        iny
        jsr     READST
        bne     @st
        cpy     #128
        bne     @l
        beq     @ok
@st:    tax
        and     #$40            ; the end
        bne     @eof
        txa
        and     #$83            ; an error, else this block ends here
        bne     @err
        beq     @ok
@eof:   lda     #1
        sta     FEOF
@ok:    sty     FCNT            ; (writes reach the RAM)
        sty     flen
        jsr     CLRCHN
        ldx     #0              ; to BKBUF (the RAM under the ROM)
@c:     cpx     flen
        beq     @d
        lda     wbuf,x
        sta     BKBUF,x
        inx
        bne     @c
@d:     jmp     dok
@err:   jsr     CLRCHN
ferr:   jsr     fstat           ; what the drive says
        lda     #1
        jmp     dexit

c_fwrite:
        jsr     fin
        jsr     kon
        ldx     #FLFN
        jsr     CHKOUT
        bcs     @err
        ldy     #0
@l:     lda     wbuf,y
        jsr     CHROUT
        iny
        cpy     flen
        bne     @l
        jsr     CLRCHN
        jsr     READST
        and     #$83
        bne     @err2
        jmp     dok
@err:   jsr     CLRCHN
@err2:  sta     FCNT            ; (ST, to see)
        jmp     ferr

c_fclose:
        jsr     kon
        lda     #FLFN
        jsr     CLOSE
        jsr     fstat
        php
        jsr     fshut
        plp
        bcs     @err
        jmp     dok
@err:   lda     #1
        jmp     dexit

hash:   .byte   "#"
fbuf:   .byte   "U0",0,0,0,0
m1cmd:  .byte   "U0>M1"
m1len   = * - m1cmd
blen:   .byte   0
bits:   .byte   1,2,4,8,16,32,64,128
slow:   .byte   0               ; devices (bit = device AND 7) without burst
bstat:  .byte   0
curclk: .byte   0
tmo:    .res    3

vec:    .word   0
adev:   .byte   0               ; from the mailbox
abtr:   .byte   0
abfl:   .byte   0
atn:    .byte   0
atp:    .byte   0
atrk:   .byte   0
asec:   .byte   0
tpage:  .byte   $30, $58, $80, $A8  ; per slot: first page (10K each)
tval:   .byte   0, 0, 0, 0      ;   holds a track
tdev:   .byte   0, 0, 0, 0      ;   of which device
ttrk:   .byte   0, 0, 0, 0      ;   which (burst track)
tfl:    .byte   0, 0, 0, 0      ;   its burst bits (side)
tage:   .byte   0, 0, 0, 0      ;   accesses since its last use
tx:     .byte   0
tpps:   .byte   0               ; tread: pages a sector (1, 2)
tpc:    .byte   0
tcr:    .byte   0
curdev: .byte   0               ; device the channels are open on, 0: none
fdev:   .byte   0               ; the CBM file's device (commands 6-9)
fsa:    .byte   0               ; from the mailbox
flen:   .byte   0
err1:   .byte   0
err2:   .byte   0
qstat:  .res    8               ; per device (AND 7): its last INQUIRE status
tbest:  .byte   0
wbuf    = $2500                 ; 256 bytes, bank 0's free 1C00-25FF
