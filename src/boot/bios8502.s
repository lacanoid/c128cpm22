; ===========================================================================
; bios8502.s - the 8502 half of the BIOS (ca65), in RAM bank 0 at B85ORG
;
; Loaded as the CBM file BIOS8502 by the boot sector or the CPM program
; (startcpm.inc; bios8502.cfg has the memory map). Runs each time the Z80 calls B85CALL (src/bios/b85.z80):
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
;           (0: not cached), +7 the sector's position on the track, in
;           the order the drive sends them
;           (the 1571 sends a track in skew 5 order: its position)
;      out: B85DAT+3 = 0 OK, 1 error
;      CP/M 3, read: +8, +9 = the address it should go to, in bank 0 or
;      common memory, not D000-DFFF (I/O); +9 = 1: to $FE00. +9 comes
;      back 0 if it went to that address, else it is at $FE00 (also when
;      the drive has no burst: no cache)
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
;  10  (VDCTEST builds only, without 6-9, for CKVDC.COM: docs/SPEED.md) write runs to
;      the VDC: +0/+1 the VDC address, +2 n (1-128) characters from
;      $FF10, +3 r runs (1-255), +4 1 = each run's attributes too (+5,
;      by the VDC's block fill at the address + $0800)
;
;  10  print the character +0 on the serial bus (popt: the device; MODE
;      PRT). Not kept: a printer has it at once
;
;  11  send the character +0 on the user port's RS-232 line (sopt: MODE BAUD)
;  12  receive: +0 = 1 take a character, 0 only look; out: +0 = FFh one is
;      there, 0 none; +1 the character
;
; Burst (1571, 1581 manual chapter 9, as CP/M 3's fast8502.asm and
; cxdisk.asm): "U0" + command + track + sector + 1 through the KERNAL
; on channel 15; if the KERNAL found the drive fast ($0A1C bit 6), the
; 256 bytes go through CIA1's serial port, clocked by toggling CLK out
; (DD00 bit 4). A drive that is not fast is marked slow and gets U1/U2
; from then on. A failed burst sector is retried once after an INQUIRE
; (needed after a disk change).
; A 1581 is read through our own code in the drive (drv1581.s, dfill): one
; handshake a sector and a checksum. If that fails, the ROM's burst does it.
; Sector cache: 160 sectors of 256 bytes in bank 0 (3000-CFFF), each
; with its own device, track and age (cdev, ctrk, cage). A sector has 4
; places, by its position in the track (0-39: page $30 + position + 0,
; 40, 80, 120), and takes an empty one or the least recently used. A
; sector not there is read by burst with the ones after it, up to one
; CP/M block (RAHEAD); when the reads go on where the last one ended
; (a file read through), up to the end of the track, in one command.
; Writes go to the disk and into the cache. A login (each warm boot)
; keeps the device's sectors when the disk is the same (tverify); an
; INQUIRE (a new disk) or an error forgets them.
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
B85TP   = $FD10                 ; the sector's position on the track
B85ADR  = $FD11                 ; CP/M 3: the read's address
.ifdef CPM3                     ; (banked CP/M 3: BDOS and BIOS from 8800)
CPAGE   = $38
NLINE   = 79                    ; sectors: 2 for each position; the last page
                                ; (8700) is the function keys' (fkeys.inc)
.else
CPAGE   = $30                   ; the sector cache: first page,
NLINE   = 159                   ; sectors: 4 for each position; the last page
                                ; (CF00) is the function keys' (fkeys.inc)
.endif
NPOS    = 40                    ; positions (a 1581 track's sectors)
.ifndef RAHEAD
RAHEAD  = 8                     ; sectors read at a time: a 2K block
.endif

B85DAT  = B85DEV
.ifndef JIFFY
JIFFY   = 1                     ; jiffy.s, for an SD2IEC (config.mk, docs/SD2IEC.md)
.endif
.ifndef NOBURST
NOBURST = 0                     ; for tests: devices (bit = device AND 7) not asked for burst (docs/SD2IEC.md)
.endif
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
; KERNAL's map) copies the LOW segment to 0400. Before that, booted on the 40-column screen, the VIC's (bank 0 0400,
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

        jmp     vicmsg
        .segment "VICMSG"       ; at wbuf: gone after the first write
vicmsg: lda     MODE40          ; the 80-column screen: no note
        bmi     lowcp
        lda     #$16            ; screen 0400, lower/upper case set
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
lowcp:  jmp     __LOW_LOAD__    ; its first lines
        .import __LOW_LOAD__, __LOW_RUN__, __B85ORG__

.macro  vline row, str
        .word   VICSCR + row*40 + (40 - .strlen(str))/2
        .byte   str, 0
.endmacro
.ifndef LIGHTS
LIGHTS  = 1                     ; the drive lights (config.mk)
.endif
.ifndef LIGHTM
LIGHTM  = 1
.endif
.ifndef ZSYS
ZSYS    = 0                     ; -D ZSYS=1: ZSDOS; -D ZPM3=1 (with CPM3)
.endif
.ifndef ZPM3
ZPM3    = 0
.endif
.if ZPM3
.define SYSNAME "ZPM3"
.elseif .defined(CPM3)
.define SYSNAME "CP/M 3"
.elseif ZSYS
.define SYSNAME "ZSDOS 1.1"
.else
.define SYSNAME "CP/M 2.2"
.endif
; the settings MODE PRT writes, at 2201 (after the lights'), by CONMODE 7
.ifndef PRINTER
PRINTER = 1                     ; the printer (config.mk)
.endif
.ifndef RS232
RS232   = 1                     ; the user port's RS-232 (config.mk)
.endif
.macro  prtopt
.if PRINTER
popt:   .byte   4, 7, 0         ; the device (0: off), the secondary address,
.else                           ; 0: a Commodore printer, 1: as it is
        .byte   $FF, 0, 0
.endif
.if RS232                       ; at 2204, MODE BAUD: the baud rate (sbaud's
sopt:   .byte   2, 0, 1         ; index; 1200), parity (0 none: 8 bits; 1 even,
.else                           ; 2 odd: 7 bits), 1: wait for CTS
        .byte   $FF, 0, 0
.endif
.endmacro
vlines: vline   9, .concat(SYSNAME, " for the Commodore 128")
        vline   11, "runs on the 80-column screen:"
        vline   13, "switch the monitor to 80 columns"
        vline   15, "(the RGBI output)."
        .word   0

        .segment "CODE"

; B85ORG+6: how many sectors the cache may keep. A program may borrow the last set of
; them (10K, side by side in memory): it takes NPOS off and sets cdev of those to 0 (the GSX
; driver, src/gsx/ddc128.hz). Each warm boot sets it again (vdc.z80 CACHEB)
nline:  .byte   NLINE
        .assert nline = __B85ORG__ + 6, lderror, "vdc.z80 and ddc128.hz have B85ORG+6"

entry:  ldx     #$FF            ; a fresh stack each call
        txs
        lda     B85CMD
        sta     lcmd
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
.if VDCTEST                     ; (no room for both)
        .word   c_nop, c_nop, c_nop, c_nop
.else
        .word   c_fopen         ; 6
        .word   c_fread         ; 7
        .word   c_fwrite        ; 8
        .word   c_fclose        ; 9
.endif
.if VDCTEST
        .word   c_vdct          ; 10
.elseif PRINTER
        .word   c_prt           ; 10
.elseif RS232
        .word   c_nop           ; 10
.endif
.if RS232 && (VDCTEST = 0)
        .word   c_stx           ; 11
        .word   c_srx           ; 12
.endif
        .res    cmds + 26 - *, 0
        .word   $0D00           ; 13: the GSX driver's own (src/gsx/ddcfast.s)
        .word   c_run           ; 14: a program's 8502 code, at the address in B85DAT
NCMD    = (* - cmds) / 2

; what is sent to the drives (in one page: dsend, bsendx)
hash:   .byte   "#"
fbuf:   .byte   "U0",0,0,0,0
m1cmd:  .byte   "U0>M1"
m1len   = * - m1cmd
ubuf:   .byte   "U1 2 0 00 00"
ulen    = * - ubuf
bpstr:  .byte   "B-P 2 0"
bplen   = * - bpstr
        .assert >(*-1) = >m1cmd, error, "dsend: not one page"
.if DRVCODE
mwcmd:  .byte   "M-W", <DRVORG, >DRVORG, 32
mecmd:  .byte   "M-E", <DRVORG, >DRVORG, 0, 0, 0
        .assert >mecmd = >fbuf, error, "bsendx: not the page of fbuf"
.endif

c_nop:  rts
c_run:  jmp     (B85DAT)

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
.if LIGHTS
        jmp     ltick           ; the drive lights' clock (every 8th tick)
.else
        rts
.endif

; --- REU: start the DMA the Z80 has set up (reu.z80); B85DAT = command -
c_reu:
.if LIGHTS && LIGHTM
        jsr     lightm
.endif
        lda     B85DAT
        sta     $DF01
        rts

; --- the end of a disk command: B85RES, KERNAL off ---------------------
dok:    lda     #0
        beq     dexit

derr:   jsr     tforget         ; the cached sectors may be wrong now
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
        lda     atn
        beq     @one
        lda     abfl            ; (FFh: no burst asked for, a CBM disk's)
        cmp     #$FF
        beq     @one
        jsr     chit            ; in the cache?
        bcc     @hit
        jsr     cvict           ; no place for it?
        bcs     @one
        jsr     canbst
        bcs     @slow
        jsr     cfill
        bcc     @hit
        bvs     @slow
        jsr     binq
        jsr     cfill
        bcs     rderr
@hit:   jsr     tget
@ok:    jmp     dok
@one:   jsr     canbst
        bcs     @s1
        jsr     bread
        bcc     @ok
        bvs     @s1             ; not fast after all
        jsr     binq
        jsr     bread
        bcc     @ok
        bcs     rderr
@s1:    jsr     sread
        bcc     @ok
        bcs     rderr
@slow:  jsr     sread           ; no burst: this sector alone, but it is kept too
        bcs     rderr
        jsr     cpage
        sta     @d+2
        jsr     ram
        ldy     #0
@c:     lda     HSTBUF,y
@d:     sta     $FF00,y
        iny
        bne     @c
        jsr     rom
        ldx     tx
        jsr     ctag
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
        jsr     tput            ; the cache too
        jsr     canbst
        bcs     @u2
        jsr     bwrite
        bcc     wok
        bvs     @u2
        jsr     binq
        jsr     bwrite
        bcc     wok
        bcs     werr
@u2:    jsr     swrite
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
.if JIFFY
        jsr     jfind           ; (the first time: is jiffy.s wanted?)
.endif
        jsr     tverify         ; the same disk as at the last login?
        bcs     @full
        lda     #1              ; yes: its sectors stay cached, the last
        sta     B85DAT+4        ; status stands, +4 = 1 (warm boots)
        lda     adev
        and     #7
        tax
        lda     qstat,x
        jmp     dexit
@full:  lda     #0
        sta     abfl
        jsr     canbst
        bcc     @b
        jsr     tforget         ; without burst nobody knows what disk it is
        jmp     @x
@b:     jsr     binq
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

; tverify: C = 0 if the disk in adev is the one its cached sectors are
; from: its key sector (the first one cached after the login, ckey: the
; directory's first, as the BDOS reads that first), read again from the
; disk (one burst sector), is the cached copy. Each warm boot logs the
; disks in again; this keeps the cache over it. A new disk differs (or
; fails to read until an INQUIRE): then the login is done in full, and
; so it is when the key sector is no longer cached.
tverify:
        lda     adev
        and     #7
        tax
        lda     ktrk,x
        beq     @no
        sta     abtr
        lda     kpos,x
        sta     atp
        lda     kfl,x
        sta     abfl
        lda     ksec,x
        sta     asec
        jsr     chit
        bcs     @no
        stx     tx
        jsr     canbst          ; the sector to HSTBUF
        bcs     @sl
        jsr     bread
        bcc     @have
        bcs     @no
@sl:    ldy     kdtrk,x         ; (X = device AND 7)
        jsr     sreadt
        bcs     @no
@have:
        lda     tx
        adc     #CPAGE          ; (C = 0)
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
        lda     cini            ; the first time: an empty cache
        bne     @x
        tax
@z:     sta     cdev,x
        inx
        bne     @z
        inc     cini
.if JIFFY
        lda     #$FF            ; (jprobe's place, until jfind has run)
        sta     cdev+3
@x:     lda     jmask           ; jiffy.s's three places: taken, and never the oldest. Said anew each
        beq     @y              ; time, as DUP and others empty all of cdev
        lda     #$FF
        sta     cdev
        sta     cdev+1
        sta     cdev+2
        lda     #0
        sta     cage
        sta     cage+1
        sta     cage+2
@y:     rts
.else
@x:     rts
.endif

; --- the sector cache ----------------------------------------------------
; Line X (0-159) is page CPAGE + X; lines atp, + 40, + 80, + 120 are for
; position atp. cdev = 0: empty.
; chit: C = 0 if sector atp of adev's track abtr is cached: X = its line
chit:   ldx     atp
@c:     lda     cdev,x
        cmp     adev
        bne     @n
        lda     ctrk,x
        cmp     abtr
        beq     @y
@n:     txa
        clc
        adc     #NPOS
        tax
        cpx     nline
        bcc     @c
        rts                     ; (C = 1)
@y:     clc
        rts

; cuse: line X is the most recently used of its four (cage 0, the
; others older)
cuse:   lda     cage,x          ; (it is already)
        beq     @x
        ldy     atp
@a:
.if JIFFY
        lda     cdev,y          ; (jiffy.s's stay at 0: never the oldest)
        bmi     @s
.endif
        lda     cage,y
        cmp     #$FF
        bcs     @s
        adc     #1
        sta     cage,y
@s:     tya
        clc
        adc     #NPOS
        tay
        cpy     nline
        bcc     @a
        lda     #0
        sta     cage,x
@x:     rts

; cvict: X = the line for sector atp: its own, an empty one, else the
; oldest; empty now. C = 1: there is none (CP/M 3 while the GSX driver has
; borrowed the other ones: jiffy.s is in it)
cvict:  jsr     chit
        bcc     @x
        lda     atp
        tax
        tay
@o:     lda     cdev,y
        beq     @t
        lda     cage,y
        cmp     cage,x
        bcc     @s
        tya
        tax
@s:     tya
        clc
        adc     #NPOS
        tay
        cpy     nline
        bcc     @o
        bcs     @x
@t:     tya
        tax
@x:
.if JIFFY
        lda     cdev,x
        cmp     #$FF            ; (C = 1)
        beq     @no
.endif
        lda     #0
        sta     cdev,x
        clc
@no:    rts

; ctag: line X holds sector atp of adev's track abtr. The first one
; after a login is the key sector (tverify): not the CBM directory's
; (a 1581's track 40, FDLOGIN reads it), alike on all our disks.
ctag:   lda     adev
        sta     cdev,x
        lda     abtr
        sta     ctrk,x
        lda     #$FF
        sta     cage,x
        jsr     cuse
        lda     adev
        and     #7
        tay
        lda     ktrk,y
        bne     @x
        lda     abtr
        cmp     #40
        bne     @k
        bit     abfl
        bmi     @x
@k:     sta     ktrk,y
        lda     atp
        sta     kpos,y
        lda     abfl
        sta     kfl,y
        lda     asec
        sta     ksec,y
        lda     atrk
        sta     kdtrk,y
@x:     rts

; tforget: no sector of adev's is cached any more (a new disk, an error)
tforget:
        ldx     #NLINE
@f:     lda     cdev-1,x
        cmp     adev
        bne     @n
        lda     #0
        sta     cdev-1,x
@n:     dex
        bne     @f
        lda     adev
        and     #7
        tay
        txa                     ; (0)
        sta     ktrk,y
        rts

; tget: line X to HSTBUF (CP/M 3: or to B85ADR); tput: wbuf into the cache, for sector atp.
; RAM all through (CR = $3E) while reading a line: they are under the
; ROMs.
tget:   jsr     cuse
        txa
        clc
        adc     #CPAGE
        sta     @s+2
        jsr     ram
.ifdef CPM3
        ldy     B85ADR
        lda     B85ADR+1
        cmp     #2
        bcs     @a
        ldy     #0
        lda     #>HSTBUF
        bne     @b
@a:     ldx     #0
        stx     B85ADR+1        ; it goes there
@b:     sty     @d+1
        sta     @d+2
.endif
        ldy     #0
@s:     lda     $FF00,y
@d:     sta     HSTBUF,y
        iny
        bne     @s
        jmp     rom
tput:   lda     atn
        beq     @x
        jsr     cpage
        bcs     @x
        sta     @d+2
        ldy     #0
@c:     lda     wbuf,y          ; (writes reach the RAM under the ROM)
@d:     sta     $FF00,y
        iny
        bne     @c
        jmp     ctag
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

; cfill: burst-read sector atp (asec) of abtr and the ones after it into
; the cache: RAHEAD of them, or the rest of the track if this one is
; where the last cfill ended; only up to one that is there already. C, V
; as bread; on success X = atp's line. An error after the first sector
; is left for the read that needs that one.
cfill:  lda     atp
        sta     fpos
        lda     atn
        sec
        sbc     atp
        tay                     ; Y = the rest of the track
        lda     adev
        cmp     ldev
        bne     @new
        lda     atp
        beq     @t0
        cmp     lend
        bne     @new
        lda     abtr
        cmp     ltrk
        beq     @go
        bne     @new
@t0:    lda     lend            ; a track's start after the end of the one
        cmp     ltn             ; before (or a track more: 40 is left out),
        bne     @new            ; not the directory's between two of a file
        lda     abtr
        clc
        sbc     ltrk            ; (- 1)
        cmp     #2
        bcc     @go
@new:   cpy     #RAHEAD
        bcc     @go
        ldy     #RAHEAD
@go:
.if FD81PHYS                    ; (no room for the look ahead)
        sty     fcnt
.else
        sty     fmax
@sc:    inc     atp             ; up to one already there
        lda     atp
        sec
        sbc     fpos
        cmp     fmax
        bcs     @n
        jsr     chit
        bcs     @sc
@n:     lda     atp
        sec
        sbc     fpos
        sta     fcnt
        lda     fpos
        sta     atp
.endif
.if DRVCODE
        lda     atn             ; a 1581 track: our code in the drive
        cmp     #40
        bne     @rom
        jsr     dfill
        bcc     @dend
        lda     fpos
        cmp     atp
        beq     @rom
@dend:  jmp     @end            ; the wanted one is there: enough
@rom:
.endif
        jsr     bcmd0
        lda     fcnt
        sta     fbuf+5
.if FD81PHYS                    ; (config.mk)
        lda     #1              ; pages a sector
        sta     tpps
        lda     atn
        cmp     #40             ; a 1581 track (logical mode asked for)?
        bne     @log
        lda     fbuf+2          ; physical mode streams from the drive's
        and     #$7F            ; track cache (logical runs a job a
        sta     fbuf+2          ; sector): 512-byte sectors 1..20, side
        dec     fbuf+3          ; 0 then 1 (the drive turns over after
        lda     #1              ; sector 10), as CP/M 3's fast8502;
        sta     fbuf+4          ; physical tracks count from 0. Always
        lda     #20             ; the whole track
        sta     fbuf+5
        asl
        sta     fcnt
        lda     #0
        sta     atp
        inc     tpps            ; 2 pages a sector
@log:
.endif
        jsr     bsend
        bcc     @sec
        rts
@sec:
.if FD81PHYS
        lda     tpps
        sta     tpc
.endif
        jsr     cpage           ; (while the drive gets the sector)
        jsr     rdsec
        bcs     @e
@pg:
        ldx     tx
        jsr     ctag
        inc     atp
        dec     fcnt
.if FD81PHYS
        dec     tpc
        beq     @ns
        jsr     cpage
        sta     rdst+2
        jsr     rdpage
        bcc     @pg             ; (always)
@ns:    lda     fcnt
        bne     @sec
.else
        bne     @sec
.endif
@end:   jsr     clkhi
        lda     adev            ; where this one ended
        sta     ldev
        lda     abtr
        sta     ltrk
        lda     atn
        sta     ltn
        lda     atp
        sta     lend
        lda     fpos
        sta     atp
        jmp     chit
@e:     lda     fpos            ; the wanted one is there: enough
        cmp     atp
        bcc     @end
        sta     atp
        jmp     rderr2

.if DRVCODE
; dfill: fcnt sectors from atp through our code in the 1581 (drv1581.s).
; C = 1: atp = the first one missing; the ROM's burst then has to try it
DRVORG  = $0900                 ; the drive's buffer 6
dfill:  lda     drvon           ; is the code there?
        bne     @up
        jsr     dload
        bcc     @up
        rts
@up:    lda     abtr
        sta     mecmd+5
        lda     asec
        sta     mecmd+6
        lda     fcnt
        sta     mecmd+7
        lda     #<mecmd
        ldy     #8
        jsr     bsendx
        bcs     @x
@sec:   jsr     cpage
        sta     @d+2
        bit     D1ICR
        jsr     toggle          ; the next one, please
        jsr     wbyte           ; its status
        bcs     @e
        cmp     #2
        bcs     @e
        ldy     #0
        sty     dsum
@b:     jsr     dbyte
        bcs     @e
@d:     sta     $FF00,y
        eor     dsum
        sta     dsum
        iny
        bne     @b
        jsr     dbyte
        bcs     @e
        cmp     dsum
        bne     @e
        ldx     tx
        jsr     ctag
        inc     atp
        dec     fcnt
        bne     @sec
        jsr     clkhi
        clc
        rts
@e:     jsr     dbyte           ; let it finish the sector
        bcc     @e
        lda     D2PRA           ; then ATN for 1 ms, no command: the
        ora     #$08            ; drive's code ends
        sta     D2PRA
        jsr     dbyte
        lda     D2PRA
        and     #$E7            ; (CLK too)
        sta     D2PRA
        jsr     dbyte
        lda     #0
        sta     drvon
        sec
@x:     rts
; dbyte: A = the next byte (C = 1: none within 1 ms)
dbyte:  ldx     #0
        lda     #8
@w:     bit     D1ICR
        bne     @ok
        dex
        bne     @w
        sec
        rts
@ok:    lda     D1SDR
        clc
        rts
; dload: the code to the drive: "M-W", address, 32, 32 bytes
; (both start a page)
dload:  lda     #<DRVORG
        sta     mwcmd+3
@c:     sta     @s+1
        ldx     #15
        jsr     CHKOUT
        bcs     @x
        ldy     #0
@h:     lda     mwcmd,y
        jsr     CHROUT
        iny
        cpy     #6
        bne     @h
        ldy     #0
@s:     lda     drvcod,y
        jsr     CHROUT
        iny
        cpy     #32
        bne     @s
        jsr     CLRCHN
        lda     mwcmd+3
        clc
        adc     #32
        sta     mwcmd+3
        cmp     #<(drvlen+31) & $E0
        bne     @c
        inc     drvon
        clc
@x:     rts
        .segment "DRVCODE"
drvcod: .incbin "drv1581.bin"
drvlen  = * - drvcod
        .assert <drvcod = 0 .and drvlen <= 256, error, "the drive code's page"
        .segment "CODE"
        .assert drvlen <= 254, error, "drvon, dsum"
drvon   = $24FF                 ; the code is in the drive (curdev's); 0
dsum    = $24FE                 ;   at first: bios8502.cfg's fill
.endif

; cpage: tx = the line for sector atp (cvict), A = its page
cpage:  jsr     cvict
        stx     tx
        bcs     @x
        txa
        adc     #CPAGE          ; (C = 0, before and after)
@x:     rts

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
; bsendx: Y bytes at A (page of fbuf) instead.
bsend:  lda     #<fbuf
bsendx: sta     @s+1
        lda     SERIAL
        and     #$BF
        sta     SERIAL
        sty     blen
.if LIGHTS
        jsr     light
.endif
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
bread:  jsr     bcmd0
        jsr     bsend
        bcs     @x
        lda     #>HSTBUF
        jsr     rdsec
        bcs     rderr2
        jsr     clkhi
        clc
@x:     rts
rderr2: jsr     clkhi
        clv
        sec
        rts

; rdsec: a sector of a burst read: its status (bstat; C = 1: an error),
; then 256 bytes to page A (the RAM under the ROM). rdpage: the bytes
; alone (to rdst's page).
rdsec:  sta     rdst+2
        jsr     toggle          ; the status, please
        jsr     wbyte
        bcs     rdx
        sta     bstat
        and     #$0E
        beq     rdpage
        sec
rdx:    rts
rdpage: ldy     #0
rdloop: lda     D2PRA           ; toggle CLK: the next byte
        eor     #$10
        sta     D2PRA
        lda     #8
@w:     bit     D1ICR           ; (no time-out inside a sector)
        beq     @w
        lda     D1SDR
rdst:   sta     $FF00,y
        iny
        bne     rdloop
        clc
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
.if DRVCODE
        lda     #0              ; (it may use our buffer)
        sta     drvon
.endif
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
; channel read; dsend: only that
dcmd:   jsr     dsend
        jmp     dstat
dsend:  sta     @p+1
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
@e:     jmp     CLRCHN

; bcmd: fbuf = "U0", A OR abfl's bits (80h, 10h), abtr, asec, 1; Y = 6
bcmd0:  lda     #$00            ; (a read)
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
wsdr:   jsr     tset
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

tset:   lda     #0
        sta     tmo
        sta     tmo+1
        lda     #8
        sta     tmo+2
        rts

; wclk: wait for the drive's CLK in (DD00 bit 6) to change, C = 1 on
; a timeout
wclk:   jsr     tset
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
.if DRVCODE
        sta     drvon
.endif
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

; --- a drive without burst ------------------------------------------------
; sread: sector atrk, asec to HSTBUF (sreadt: track Y); swrite: wbuf to it.
; By jiffy.s if the drive knows that, else by the KERNAL. C = 1: an error
sread:  ldy     atrk
sreadt: lda     #'1'
        jsr     ustr
.if JIFFY
        jsr     jmay
        beq     @k
        jmp     jread
@k:
.endif
        lda     #<ubuf
        ldy     #ulen
        jsr     dcmd
        bcs     @e
        ldx     #2
        jsr     CHKIN
        bcs     @e
        ldy     #0
@r:     jsr     CHRIN
        sta     HSTBUF,y        ; (writes reach the RAM under the ROM)
        iny
        bne     @r
        jsr     CLRCHN
        jsr     READST
        and     #$83            ; device absent / timeout
        bne     @e
        clc
        rts
@e:     jsr     CLRCHN
        sec
        rts

swrite: lda     #'2'
        ldy     atrk
        jsr     ustr
.if JIFFY
        jsr     jmay
        beq     @k
        jmp     jwrite
@k:
.endif
        lda     #<bpstr
        ldy     #bplen
        jsr     dsend
        ldx     #2
        jsr     CHKOUT
        bcs     @e
        ldy     #0
@w:     lda     wbuf,y
        jsr     CHROUT
        iny
        bne     @w
        jsr     CLRCHN
        lda     #<ubuf
        ldy     #ulen
        jmp     dcmd
@e:     rts

; ustr: ubuf = "U<A> 2 0 track sector", track Y, sector asec
ustr:   sta     ubuf+1
        tya
        jsr     dec2
        stx     ubuf+7
        sta     ubuf+8
        lda     asec
        jsr     dec2
        stx     ubuf+10
        sta     ubuf+11
.if LIGHTS
        jmp     light
.else
        rts
.endif
dec2:   ldx     #'0'            ; A (< 100): two digits, X and A
@t:     cmp     #10
        bcc     @u
        sbc     #10
        inx
        bne     @t
@u:     ora     #'0'
        rts

.if JIFFY
; jmay: Z = 0 if adev is a drive for jiffy.s
jmay:   lda     adev
        and     #7
        tax
        lda     bits,x
        and     jmask
        rts
; jfind, at the first login: who is on the bus? Nobody for jiffy.s: its place is the cache's
jfind:  lda     jasked
        bne     @x
        inc     jasked
        lda     #0
        sta     jmask
        jsr     jprobe
        lda     #0              ; (its own place, the fourth, is free now)
        sta     cdev+3
        lda     jmask
        bne     @x
        sta     cdev
        sta     cdev+1
        sta     cdev+2
@x:     rts
.endif

.if .not VDCTEST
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

        .segment "LOW"          ; at 0400
; run once where it was loaded (no address of its own in it): the segment
; to its place, the VIC's screen, not used from here on
        ldx     #0
@lc:    lda     __LOW_LOAD__,x
        sta     __LOW_RUN__,x
        lda     __LOW_LOAD__+$100,x
        sta     __LOW_RUN__+$100,x
        lda     __LOW_LOAD__+$200,x
        sta     __LOW_RUN__+$200,x
        lda     __LOW_LOAD__+$300,x
        sta     __LOW_RUN__+$300,x
        inx
        bne     @lc
.if JIFFY
        jmp     jcopy           ; (this is where jiffy.s goes)
        .import __JIF_LOAD__, __JIF_RUN__
jcopy:  lda     __JIF_LOAD__,x  ; to the cache's first four places
        sta     __JIF_RUN__,x
        lda     __JIF_LOAD__+$100,x
        sta     __JIF_RUN__+$100,x
        lda     __JIF_LOAD__+$200,x
        sta     __JIF_RUN__+$200,x
        lda     __JIF_LOAD__+$300,x
        sta     __JIF_RUN__+$300,x
        inx
        bne     jcopy
.endif
        rts
c_fopen:
        lda     B85DEV
        sta     adev
.if LIGHTS
        jsr     light
.endif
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
.if LIGHTS
        jsr     lightf
.endif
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
.if LIGHTS
        jsr     lightf
.endif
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

.if PRINTER
; c_prt - a character to the printer: LISTEN, the secondary address, the
; character, UNLISTEN (a printer has no name, so no OPEN is sent). Without a
; printer the character is lost
LISTEN  = $FFB1
SECOND  = $FF93
CIOUT   = $FFA8
UNLSN   = $FFAE
ST      = $90
c_prt:  lda     popt
        beq     @x
        lda     B85DAT          ; (hidden once the KERNAL is there)
        ldx     popt+2
        bne     @put            ; as it is
        jsr     ptasc
        bcs     @x
@put:   sta     pchr
        jsr     kon
        lda     #0
        sta     ST
        lda     popt
        jsr     LISTEN
        lda     popt+1
        ora     #$60
        jsr     SECOND
        lda     pchr
        jsr     CIOUT
        jsr     UNLSN
        jmp     dok
@x:     rts
; ptasc - ASCII A to PETSCII, upper and lower case set (secondary address
; 7); C = 1: nothing to print. CR is a new line there, so the LF after it goes
ptasc:  ldx     plast
        sta     plast
        cmp     #$0A
        bne     @1
        cpx     #$0D
        beq     @no
@1:     cmp     #$08            ; (graphics mode there)
        beq     @no
        cmp     #$09
        bne     @2
        lda     #' '
@2:     cmp     #'A'
        bcc     @ok
        cmp     #'Z'+1
        bcs     @3
        ora     #$80
@ok:    clc
        rts
@3:     cmp     #'a'
        bcc     @tab
        cmp     #'z'+1
        bcs     @tab
        and     #$5F
        clc
        rts
@tab:   ldx     #ptn-1          ; the signs that differ
@l:     cmp     ptfr,x
        beq     @f
        dex
        bpl     @l
        clc
        rts
@f:     lda     ptto,x
        clc
        rts
@no:    sec
        rts
ptfr:   .byte   $5C, $5F, $60, $7B, $7C, $7D, $7E       ; \ _ ` { | } ~
ptn     = * - ptfr
ptto:   .byte   $BF, $A4, $AD, $B3, $DD, $AB, $B1       ; the nearest (cc65's)
pchr:   .byte   0
plast:  .byte   0
.endif

.if RS232
; ===========================================================================
; RS-232 on the user port, as the KERNAL has it (device 2): TXD PA2 (1 =
; idle), RXD PB0, RTS PB1, DTR PB2, CTS PB6 (1 = go on, also with nothing
; connected). Made here bit by bit at 2 MHz, interrupts off, timed by CIA1's
; timer A (the KERNAL sets it up for each fast serial transfer). A frame is
; always 10 bits: 8 bits, or 7 and parity.
; Nobody listens while CP/M does something else, so RTS is on only in here:
; c_srx turns it on, takes what comes (sbmax characters, then RTS off and
; what the other side still sends) and keeps it in srbuf for the next calls.
; ===========================================================================
UPB     = $DD01
UDDRB   = $DD03
srbuf   = $0C00                 ; the KERNAL's RS-232 buffer: free
C1TA    = CIA1+4
C1CRA   = CIA1+14
c_stx:  jsr     sbegin
        lda     B85DAT
        ldx     sopt+1
        beq     @8
        jsr     spar            ; 7 bits: the parity in bit 7
@8:     sta     schr
        lda     sopt+2
        beq     @go
        ldy     #0              ; CTS: about half a second at most, then
        ldx     #0              ; it goes out anyway
@cts:   bit     UPB
        bvs     @go
        lda     #18
@d:     sec
        sbc     #1
        bne     @d
        inx
        bne     @cts
        iny
        cpy     #40
        bne     @cts
@go:    jsr     sbit1           ; the timer: one bit
        clc                     ; the start bit
        ldy     #10
@bit:   lda     D2PRA
        and     #$FB
        bcc     @o
        ora     #$04
@o:     sta     D2PRA
        jsr     stick
        sec                     ; (the stop bit comes in)
        ror     schr
        dey
        bne     @bit
        jmp     send

; spar - parity in bit 7 of A
spar:   and     #$7F
        sta     schr
        ldy     #0
        ldx     #7
@l:     lsr
        bcc     @n
        iny
@n:     dex
        bne     @l
        tya                     ; bit 0: the number of ones is odd
        ldx     sopt+1
        cpx     #2
        bne     @e
        eor     #1
@e:     lsr
        lda     schr
        bcc     @x
        ora     #$80
@x:     rts

c_srx:  ldx     srget           ; one left from the last time?
        cpx     srput
        bne     @have
        ldx     #0
        stx     srget
        stx     srput
        jsr     sbegin
        lda     UPB
        ora     #$02            ; RTS on
        sta     UPB
@next:  ldx     #0              ; wait for a start bit: about 8 ms
        ldy     #6
@w:     lda     UPB
        lsr
        bcc     @start
        inx
        bne     @w
        dey
        bne     @w
        jsr     srts0
        jsr     send
        ldx     srget
        cpx     srput
        bne     @have
        lda     #0
        sta     B85DAT
        rts
@have:  lda     srbuf,x
        ldy     B85DAT
        beq     @look
        inc     srget
@look:  sta     B85DAT+1
        lda     #$FF
        sta     B85DAT
        rts
@start: jsr     sbit15          ; to the middle of the first bit
        ldy     #8
@bit:   jsr     stick
        lda     UPB
        lsr
        ror     schr
        dey
        bne     @bit
        jsr     stick           ; the middle of the stop bit
        lda     schr
        ldx     sopt+1
        beq     @8
        and     #$7F
@8:     ldx     srput
        sta     srbuf,x
        inx
        beq     @next           ; (full: the last one is written over)
        stx     srput
        txa
        ldx     sopt
        cmp     sbmax,x
        bcc     @next
        jsr     srts0           ; enough: what is on its way, too
        jmp     @next

srts0:  lda     UPB
        and     #$FD
        sta     UPB
        rts

; sbegin, send - the port's directions, 2 MHz; and back
sbegin: lda     #$06
        sta     UDDRB
        lda     #1
        sta     $D030
        lda     UPB
        ora     #$04            ; DTR on
        sta     UPB
        jmp     sbtab
send:   lda     #$08            ; the timer off, no serial clock
        sta     C1CRA
        lda     #0
        sta     $D030
        rts

; sbtab - from sopt: sbl = a bit's cycles, sb15 = one and a half (a little
; less: the time from the edge to the timer's start)
sbtab:  lda     sopt
        asl
        tax
        lda     $0A03           ; the KERNAL: FFh PAL, 0 NTSC
        bne     @p
        txa
        adc     #sbntsc-sbpal   ; (C = 0 from the ASL)
        tax
@p:     lda     sbpal+1,x
        sta     sbl+1
        lsr
        sta     sb15+1
        lda     sbpal,x
        sta     sbl
        ror
        clc
        adc     sbl
        sta     sb15
        lda     sb15+1
        adc     sbl+1
        sta     sb15+1
        lda     sb15
        sec
        sbc     #12
        sta     sb15
        bcs     @x
        dec     sb15+1
@x:     rts
; sbit1, sbit15 - timer A: now one bit, or one and a half; then one
sbit15: lda     sb15
        ldx     sb15+1
        bcc     sbgo            ; (C = 0: the start bit)
sbit1:  lda     sbl
        ldx     sbl+1
sbgo:   sta     C1TA
        stx     C1TA+1
        lda     #$11            ; load, start, over and over
        sta     C1CRA
        lda     sbl             ; from the next bit on
        sta     C1TA
        lda     sbl+1
        sta     C1TA+1
        lda     D1ICR           ; (an old end forgotten)
        rts
stick:  lda     D1ICR
        lsr
        bcc     stick
        rts
sbpal:  .word   3283, 1641, 820, 410, 204, 102  ; 300, 600, 1200 .. 9600
sbntsc: .word   3408, 1704, 851, 425, 212, 106
sbmax:  .byte   2, 4, 8, 16, 32, 64
srget:  .byte   0
srput:  .byte   0
schr:   .byte   0
sbl:    .word   0
sb15:   .word   0
.endif
        .segment "CODE"
.endif

bits:   .byte   1,2,4,8,16,32,64,128
slow:   .byte   NOBURST         ; devices (bit = device AND 7) without burst
.if JIFFY
jasked: .byte   0               ; jfind has looked
jmask:  .byte   $FF             ; devices for jiffy.s (FFh: nobody has looked yet)
.endif

ldev:   .byte   0               ; where the last cfill ended: device,
ltrk:   .byte   0               ;   track,
lend:   .byte   0               ;   the next position,
ltn:    .byte   0               ;   sectors on that track
fpos:   .byte   0               ; cfill: the sector asked for
.if .not FD81PHYS
fmax:   .byte   0
.endif
fcnt:   .byte   0               ;   sectors to come
cini:   .byte   0               ; cdev cleared
ktrk:   .res    8               ; per device (AND 7): its key sector
                                ;   (tverify): track (0: none)
.if FD81PHYS
tpps:   .byte   0               ; cfill: pages a sector (1, 2)
tpc:    .byte   0
.endif
curdev: .byte   0               ; device the channels are open on, 0: none
fdev:   .byte   0               ; the CBM file's device (commands 6-9)
; bank 0's free 1F20-21FF (1C00: clip.z80; 2200: this file)
cdev    = $1F20                 ; per line of the sector cache: device,
ctrk    = $1FC0                 ;   burst track,
cage    = $2060                 ;   uses of its position since its own
                                ;   last one
; (nothing here needs a value at the start)
kpos    = $2100                 ; the key sectors' position,
ksec    = $2108                 ;   sector
kdtrk   = $2148                 ;   DOS track (8 bytes),
kfl     = $2110                 ;   and burst bits
qstat   = $2118                 ; per device (AND 7): its last INQUIRE status
wbuf    = $2500                 ; 256 bytes (vicmsg is there at the boot)
vec     = $2120
adev    = $2122                 ; from the mailbox
abtr    = $2123
abfl    = $2124
atn     = $2125
atp     = $2126
atrk    = $2127
asec    = $2128
blen    = $2129
bstat   = $212A
curclk  = $212B
tmo     = $212C                 ; 3 bytes
tx      = $212F
tcr     = $2130
fsa     = $2131                 ; from the mailbox
flen    = $2132
err1    = $2133
err2    = $2134
ldnow   = $2135                 ; the lights
lcol    = $2136                 ;   the screen's columns
lcnt    = $2137                 ;   cells to write
lbg     = $2138                 ;   the background's colour
latm    = $2139                 ;   40h: colour mode (attributes)
lpass   = $213A                 ;   0 characters, 1 attributes
loff    = $213B
lad     = $213C                 ;   2 bytes
lcmd    = $213E                 ;   the command
lone    = $2140
lop     = $213F                 ;   lcell: ldv's byte

; ===========================================================================
; the drive lights (the user; docs/CONSOLE.md "Drive lights"): a 26th row
; on the VDC's screen, " Drive 8 ", green reading, red writing (monochrome:
; " Read 8 ", " Write 8 " in reverse), only there while a drive works: R6 =
; 26 rows instead of 25. light is called where a command goes to a drive (not
; for a sector from the cache), lightm for each REU transfer, ltick by the
; timer tick's CAPS LOCK call: LTIME of them after the last one the light
; goes off. Four places: even devices, odd devices, M:, before them " Ready. " while a
; program waits in CONIN (the user; only with LIGHTS=KEY).
; In colour the row's cells 48-79 are the first row's attributes: only the
; background shows there. The row's attributes end at 101F.
; The Z80 may be anywhere in its own work when a disk command comes, but
; not in a VDC access; the tick can come in one: VDCBSY (vdc.z80) says so.
; ===========================================================================
LTIME   = 4                     ; about half a second (the user)
VDCBSY  = $FD04
KWAIT   = $FD07                 ; kbd.z80: 0 = CONIN waits for a key
VREG    = $D600
        .segment "LIGHTS"
.if LIGHTS = 0
        .byte   $FF             ; at 2200: built without the lights (MODE)
        prtopt
.else
lopt:   .byte   0               ; at 2200: 1 on, 0 off, 2 the key's too; off until
                                ; CONFIG.INI's LIGHTS=ON (the user)
        prtopt
        .segment "DRVCODE"      ; (room after the drive's code)
ldv:    .byte   0, 0, 0, 0         ; the devices shown (bit 7: writing), 0: none
ltm:    .byte   0, 0, 0, 0         ; the time each has left
.if DRVCODE
        .assert * - drvcod <= 254, error, "drvon, dsum"
.endif
        .segment "LIGHTS"

lightf: lda     fdev            ; the CBM file's drive works
        jmp     light1
light:                          ; adev works; changes A, X, Y
        lda     adev
light1: sta     ldnow
        and     #1
        tay
        lda     lcmd            ; bit 7: it writes
        cmp     #3
        beq     @w
        cmp     #8
        bne     @rd
@w:     lda     ldnow
        ora     #$80
        bne     @s
@rd:    lda     ldnow
@s:     jmp     lshow

.if LIGHTM                      ; (config.mk)
lightm: lda     B85DAT          ; M:, the REU's command: bit 0 = 1: from it
        lsr
        lda     #'M'
        bcs     @r
        ora     #$80
@r:     ldy     #2
.endif
; lshow: place Y shows A (ldv's byte)
lshow:  sta     ldnow
        lda     lopt
        beq     @x
        lda     #LTIME
        sta     ltm,y
        lda     ldnow
        cmp     ldv,y
        bne     @d
        ldx     #6              ; (smooth scrolling hides the row)
        jsr     vdcrd
        cmp     #26
        beq     @x
        lda     ldnow
@d:     sta     ldv,y
        jmp     ldraw
@x:     rts

ltick:  lda     VDCBSY
        bne     @x
        tay
        jsr     lkey
        ldx     #3
@l:     lda     ltm,x
        beq     @n
        dec     ltm,x
        bne     @n
        lda     #0
        sta     ldv,x
        iny
@n:     dex
        bpl     @l
        tya
        bne     ldraw
@x:     rts

loff25: lda     #25             ; no light: the row away
l6:     ldx     #6
        jmp     vdcwr
ldrts:  rts
; ldraw: the row as ldv has it; nothing if the screen is a program's own
ldraw:  ldx     #6
        jsr     vdcrd
        cmp     #25
        beq     @o
        cmp     #26
        bne     ldrts
@o:     lda     ldv
        ora     ldv+1
        ora     ldv+2
        ora     ldv+3
        beq     loff25
        ldx     #1
        jsr     vdcrd
        sta     lcol
        ldx     #$07            ; row 26: 25 * columns
        ldy     #$D0
        cmp     #80
        beq     @a
        ldx     #$03
        ldy     #$E8
        cmp     #40
        bne     ldrts
@a:     stx     lad+1
        sty     lad
        ldx     #18             ; the update address: put back at the end
        jsr     vdcrd
        pha
        inx
        jsr     vdcrd
        pha
        ldx     #26
        jsr     vdcrd
        and     #$0F
        sta     lbg
        dex
        jsr     vdcrd
        and     #$40
        sta     latm
        beq     @m
        lda     #48             ; colour: not into the attributes
        cmp     lcol
        bcc     @c
@m:     lda     lcol
@c:     ldy     #0
        jsr     lrow
        lda     latm
        beq     @e
        lda     lad+1
        clc
        adc     #$08
        sta     lad+1
        lda     lcol
        iny                     ; (Y = 1: lrow leaves 0)
        jsr     lrow
@e:     pla
        ldx     #19
        jsr     vdcwr
        pla
        dex
        jsr     vdcwr
        lda     #26
        jmp     l6

; lrow: A cells at lad: Y = 0 characters, 1 attributes; Y = 0 after
lrow:   sta     lcnt
        sty     lpass
        ldx     #18
        lda     lad+1
        jsr     vdcwr
        inx
        lda     lad
        jsr     vdcwr
        ldy     #0
@c:     jsr     lcell
        ldx     #31
        jsr     vdcwr
        iny
        cpy     lcnt
        bne     @c
        ldy     #0
        rts

lblank: lda     #' '            ; lcell: a cell without a light
        ldx     lpass
        beq     @r
        lda     lbg
@r:     rts
lkj:    jmp     lckey
; lcell: A = the cell in column Y (keeps Y)
lcell:  tya                     ; columns 0-7 Ready., 9-18 even, 19-28 odd
        ldx     #0              ; device, 29-39 M:
        sec
        sbc     #9
        bcc     lkj
        cmp     #10
        bcc     @in
        inx
        sbc     #10
        cmp     #10
        bcc     @in
        inx
        sbc     #10
        cmp     #11
        bcs     lblank
@in:    sta     loff
        lda     ldv,x
        beq     lblank
        sta     lop
        and     #$7F
        cmp     #'M'
        bne     @n
        ldx     loff            ; "REU"
        cpx     #7
        bcc     @tx
        lda     lreu-7,x
        bne     @ch
@n:     ldx     #'0'            ; A = its last digit, X = the first
@t:     cmp     #10
        bcc     @t1
        sbc     #10
        inx
        bne     @t
@t1:    ora     #'0'
        cpx     #'0'
        bne     @two
        ldx     loff            ; one digit: the light is 9 wide
        cpx     #9
        beq     lblank
        cpx     #7
        beq     @ch
        bne     @tx
@two:   sta     lone
        txa
        ldx     loff
        cpx     #7
        beq     @ch
        lda     lone
        cpx     #8
        beq     @ch
@tx:    lda     latm            ; monochrome: Read, Write
        bne     @dr
        bit     lop
        bmi     @wr
        lda     lrtxt,x
        bne     @ch
@wr:    lda     lwtxt,x
        bne     @ch
@dr:    lda     ltxt,x
@ch:    ldx     lpass
        bne     @red
        ldx     latm
        bne     @r
        ora     #$80            ; monochrome: the reverse glyph
@r:     rts
@red:   lda     #$49            ; reverse, light red: writing
        bit     lop
        bmi     @r
        lda     #$45            ; light green: reading
        rts
        .segment "CODE"         ; (no room here)
ltxt:   .byte   " Drive    "
lrtxt:  .byte   " Read     "
lreu:   .byte   "REU "
lwtxt:  .byte   " Write    "
lktxt:  .byte   " Ready. "
; lcell's first place (the user), column Y = 0-8
lckey:  cpy     #8
        bcs     @no
        tya
        tax
        lda     ldv+3
        beq     @no
        lda     lpass
        bne     @at
        lda     lktxt,x
        ldx     latm
        bne     @r
        ora     #$80
@r:     rts
@at:    lda     #$47            ; reverse, light cyan
        rts
@no:    jmp     lblank
; lkey: ltick's: a program waits for a key: its light on for this tick and the
; next; Y + 1: to draw
lkey:   lda     lopt
        cmp     #2
        bne     @x
        lda     KWAIT
        bne     @x
        lda     #$FF
        sta     KWAIT
        lda     #2
        sta     ltm+3
        lda     ldv+3
        beq     @n
        ldx     #6              ; (the row hidden, by a new mode?)
        jsr     vdcrd
        cmp     #26
        beq     @x
@n:     lda     #'K'
        sta     ldv+3
        iny
@x:     rts
        .segment "LIGHTS"

vdcrd:  stx     VREG            ; A = register X
@w:     bit     VREG
        bpl     @w
        lda     VREG+1
        rts
vdcwr:  stx     VREG            ; register X = A
@w:     bit     VREG
        bpl     @w
        sta     VREG+1
        rts
.endif                          ; LIGHTS

.if JIFFY
; ===========================================================================
; jiffy.s and its sector commands, loaded at __JIF_LOAD__, run in the cache's first three places (docs/SD2IEC.md)
; while there is a drive for it. All of it at 1 MHz, interrupts off.
; ===========================================================================
        .segment "JIF"
JZ      = $60                   ; (BASIC's: nobody has it now)
JWAIT   = 6
jbegin:
        .include "jiffy.s"

; jread, jwrite: as sread, swrite; ubuf has the command
jread:  tsx
        stx     jsp
        jsr     jon
        jsr     jucmd
        bcs     joff
        ldx     adev
        lda     #$62
        jsr     jtalk
        bcs     joff
        ldy     #0
@b:     jsr     jrecv
        sta     HSTBUF,y
        iny
        bcs     @last
        bne     @b
@last:  php                     ; Z = 0: too short
        jsr     juntalk
        plp
        clc
        beq     joff
        sec
joff:   ldx     #0              ; 2.5 ms: a burst drive that has just seen this on the bus misses the
        jsr     jwait           ; KERNAL's fast byte, and would be taken for a slow one
        jsr     jwait
        lda     jvic
        sta     $D011
        lda     #1
        sta     $D030
        rts

jwrite: tsx
        stx     jsp
        jsr     jon
        lda     #<bpstr
        ldy     #bplen
        jsr     jcmd
        bcs     joff
        ldx     adev
        lda     #$62
        jsr     jlisten
        bcs     joff
        ldy     #0
@b:     lda     wbuf,y
        cpy     #$FF            ; (C = 1: the last one)
        jsr     jsend
        iny
        bne     @b
        jsr     junlisten
        jsr     jucmd
        jmp     joff

; jabort: the drive does not answer any more
jabort: ldx     jsp
        txs
        lda     jbase
        sta     PORT
        sec
        bcs     joff

; 1 MHz, and the VIC dark from its next picture on (only MODE VIC has it lit)
jon:    sei
        lda     #0
        sta     $D030
        lda     $D011
        and     #$7F
        sta     jvic
        and     #$10
        beq     @x
        lda     jvic
        and     #$6F
        sta     $D011
@a:     bit     $D011
        bpl     @a
@b:     bit     $D011
        bmi     @b
@x:     rts

; jucmd: ubuf to channel 15, then the drive's status; C = 1: not 00, 01
jucmd:  lda     #<ubuf
        ldy     #ulen
        jsr     jcmd
        bcs     @x
        ldx     adev
        lda     #$6F
        jsr     jtalk
        bcs     @x
        jsr     jrecv
        bcs     @x
        sta     err1
        jsr     jrecv
        sta     err2
@r:     bcs     @e
        jsr     jrecv
        jmp     @r
@e:     jsr     juntalk
        lda     err1
        cmp     #'0'
        bne     @no
        lda     err2
        cmp     #'2'
@x:     rts
@no:    sec
        rts
; jcmd: Y bytes at A (page of ubuf) to channel 15
jcmd:   sta     @p+1
        sty     blen
        ldx     adev
        lda     #$6F
        jsr     jlisten
        bcs     @x
        ldy     #0
@p:     lda     ubuf,y
        iny
        cpy     blen            ; (C = 1: the last one)
        jsr     jsend
        cpy     blen
        bne     @p
        jsr     junlisten
        clc
@x:     rts

jsp:    .byte   0
jvic:   .byte   0
jdev:   .byte   0
        .assert * - jbegin <= $300, error, "jiffy.s: three pages"
        .res    $300 - (* - jbegin), 0

; jprobe: jmask = the devices 8-30 that know JiffyDOS and not the C128's fast bus (those may have burst)
LISTN   = $FFB1
SECND   = $FF93
CIOUTB  = $FFA8
UNLST   = $FFAE
jprobe: tsx
        stx     jsp
        lda     #8
        sta     jdev
@d:     jsr     jon
        ldx     jdev
        lda     #$6F
        jsr     jlisten
        bcs     @none           ; nobody at all
        lda     jknows          ; (junlisten asks anew)
        pha
        jsr     junlisten
        jsr     joff
        pla
        beq     @next
        lda     jdev            ; (known not to have burst: a second look, or a test)
        and     #7
        tax
        lda     bits,x
        and     slow
        bne     @want
        lda     SERIAL
        and     #$BF
        sta     SERIAL
        lda     jdev
        jsr     LISTN
        lda     #$6F
        jsr     SECND
        lda     #13             ; (an empty command)
        jsr     CIOUTB
        jsr     UNLST
        bit     SERIAL
        bvs     @next
@want:  lda     jdev
        and     #7
        tax
        lda     bits,x
        ora     jmask
        sta     jmask
@next:  inc     jdev
        lda     jdev
        cmp     #31
        bne     @d
        rts
@none:  jmp     joff

        .assert * - jbegin <= $400, error, "jprobe: one page"
        .assert >jrecv = >jrecvz, error, "jrecv: a page boundary"
        .assert >jsend = >jsendz, error, "jsend: a page boundary"
        .segment "CODE"
.endif
