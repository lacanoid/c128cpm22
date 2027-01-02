# CP/M for the Commodore 128: what make can build
#
# First time:
#   make tools         install or build the toolchain (tools/bootstrap.sh)
#   make refs          fetch the sources and programs we build on into refs/
#   make config        choose the build's options in a menu
#
# The systems (1581 disk images):
#   make system        CP/M 2.2:  build/cpm22.d81, and its test disks
#   make zsys          ZSDOS + ZCPR:  build/zsys/cpm22.d81
#   make cpm3          CP/M 3:  build/cpm3/cpm3.d81
#   make build/bdsc.d81    CP/M 2.2 with the BDS C compiler (build/cpm3/bdsc.d81: CP/M 3)
#   make zpm3          ZPM3 + ZCCP:  build/zpm3/zpm3.d81
#   make desktop       starts in TWDESK, for the mouse: build/desktop/desktop.d81
#   make images        the first three, with the default options, into images/
#   make cpmimg        build/cpmimg: copy files to and from CP/M disk images
#   make unix          build/cpm128: runs these disks in a terminal, without VICE (docs/UNIX.md)
#
# Try it here in the terminal: make run-unix
# Try it in VICE:
#   make run-system    boot build/cpm22.d81
#   make run           boot the smoke test
#   make run-vdctest   the console test; make run-kbdtest: the keyboard's
#
# Tests:
#   make test          the tests that need no emulator
#   make shots         boot the test disks in the background, check them and
#                      save their screens as build/*.png
#   make speed         measure the console's speed
#
# Other:
#   make all           2.2's disks, the BIOS, the console tests and cpmimg
#   make clean         remove what is in build/ and can be built again
#   make distclean     remove build/, refs/ and the built tools
#
# Options and tools for one build: make system VDCATTR=1 X128=/path/to/x128
# More: docs/TOOLCHAIN.md
#

include config.mk
# this checkout's own choices (make config; not in git). STOCK=1: without
# them, as make images builds the disks for the repository
ifneq ($(STOCK),1)
-include local.mk
endif

ASL    ?= $(if $(wildcard tools/bin/asl),tools/bin/asl,asl)
P2BIN  ?= $(if $(wildcard tools/bin/p2bin),tools/bin/p2bin,p2bin)
CA65   ?= ca65
LD65   ?= ld65
PYTHON ?= python3
X128   ?= x128
C1541  ?= c1541

# asl finds its message files (*.msg) through AS_MSGPATH
ifneq ($(wildcard tools/bin/as.msg),)
export AS_MSGPATH := $(abspath tools/bin)
endif

B := build

.PHONY: help config unix run-unix cpm3 cpm3ref zsys zsys-speed speed all tools cpmimg refs lint system smoke vdctest cpm22 run run-system run-vdctest run-kbdtest shots check-image test clean distclean speed-attr cpmtest-attr images

# make alone: the comment at the top of this file
.DEFAULT_GOAL := help
help:
	@sed -n -e '/^#/!q' -e 's/^# \{0,1\}//p' Makefile

all: lint system smoke vdctest cpmimg

config:
	@$(PYTHON) tools/config.py

tools:
	tools/bootstrap.sh

# cpmimg: CP/M files on .d64/.d71/.d81 images from the host (tools/cpmimg.c)
CC ?= cc
cpmimg: $(B)/cpmimg
$(B)/cpmimg: tools/cpmimg.c
	@mkdir -p $(B)
	$(CC) -std=c99 -Wall -Wextra -O2 -o $@ $<

# cpm128: our CP/M disks booted on this computer, in a terminal or by a script (unix/cpm128.c, docs/UNIX.md)
unix: $(B)/cpm128
$(B)/cpm128: unix/cpm128.c unix/z80.h | $(B)
	$(CC) -O2 -Wall -Wno-misleading-indentation -Wno-dangling-else -Wno-parentheses -o $@ $<
run-unix: $(B)/cpm128 $(B)/cpm22.d81
	$(B)/cpm128 $(B)/cpm22.d81

refs:
	tools/fetch-refs.sh

$(B):
	mkdir -p $(B)

# a tool that fails must not leave its half-made file: the next make would
# take it as done (a damaged bios-init.bin: a disk that hangs at "BOOTING")
.DELETE_ON_ERROR:

# the build number in the sign-on: the number of the commit these sources
# are in, or will be (one more if something here is not committed yet);
# the file changes only when the number does
.PHONY: FORCE
$(B)/buildno.inc: FORCE | $(B)
	@n=$${BUILDNO:-$$(git rev-list --count HEAD 2>/dev/null || echo 0)}; \
	if [ -z "$$BUILDNO" ] && [ -n "$$(git status --porcelain -- src tools Makefile config.mk 2>/dev/null)" ]; then n=$$((n+1)); fi; \
	l="BUILDT  EQU \"build $$n\""; \
	[ "$$(cat $@ 2>/dev/null)" = "$$l" ] || echo "$$l" > $@

# the options this directory was built with: what depends on them is built
# anew when they change, also by the command line (make LIGHTM=0)
CFG = config.mk $(B)/options.txt
$(B)/options.txt: FORCE | $(B)
	@l="VDCATTR=$(VDCATTR) NHDPART=$(NHDPART) REUNEW=$(REUNEW) LIGHTS=$(LIGHTS) LIGHTM=$(LIGHTM) LOWRES=$(LOWRES) MOUSE=$(MOUSE) JOYSTICK=$(JOYSTICK) BDOSFAST=$(BDOSFAST) PICTURES=$(PICTURES) SMOOTH=$(SMOOTH) PRINTER=$(PRINTER) RS232=$(RS232) BBCBASIC=$(BBCBASIC) BDSC=$(BDSC) SAMARUX=$(SAMARUX) FD81PHYS=$(FD81PHYS) FD81CODE=$(FD81CODE) FD81CLK=$(FD81CLK) JIFFY=$(JIFFY) NOBURST=$(NOBURST)"; \
	[ "$$(cat $@ 2>/dev/null)" = "$$l" ] || echo "$$l" > $@

# --- BIOS (src/bios/bios.z80): resident part + cold-boot part ---------
BIOSSRC := $(wildcard src/bios/*.z80)
lint: $(B)/bios.p

$(B)/bios.p: $(BIOSSRC) $(CFG) $(B)/buildno.inc | $(B)
	$(ASL) -q -L -OLIST $(B)/bios.lst -i src/bios -i $(B) -D BIOSORG=0$(BIOS_ORG)h,INITORG=0$(INIT_ORG)h,CCPORG=0$(CCP_ORG)h,B0ORG=0$(B0_ORG)h,BDOSORG=0$(BDOS_ORG)h,VDCATTR=$(VDCATTR),NHDPART=$(NHDPART),REUNEW=$(REUNEW),LOWRES=$(LOWRES),MOUSE=$(MOUSE),JOYSTICK=$(JOYSTICK),SMOOTH=$(SMOOTH),PRINTER=$(PRINTER),RS232=$(RS232),BDOSFAST=$(BDOSFAST),ZSYS=$(if $(ZSYS),$(ZSYS),0) -o $@ src/bios/bios.z80
	@echo "lint OK: $(B)/bios.lst"

# --- the system disk: loader + BIOS8502 boot sectors, CPM22.SYS -------
# CPM22.SYS = cold-boot part (INIT_ORG..INIT_END), CCP, BDOS, resident BIOS
system: $(B)/cpm22.d81 $(B)/cpmtest.d81 $(B)/cpmrun.d81 $(B)/utiltest.d81 \
	$(B)/drivetest.d81 $(B)/drivetest-b.d81 $(B)/swaptest.d81 $(B)/swaptest-2.d81 $(if $(filter 1$(ZSYS),$(BDSC)),$(B)/bdsc.d81)

$(B)/bios-init.bin: $(B)/bios.p
	$(P2BIN) -q -l '$$00' -r '$$$(INIT_ORG)-$$$(INIT_END)' $< $@

$(B)/bios-res.bin: $(B)/bios.p
	$(P2BIN) -q -l '$$00' -r '$$$(BIOS_ORG)-$$' $< $@

$(B)/cpm22.sys: $(B)/bios-init.bin $(B)/ccp.bin $(B)/bdos.bin $(B)/bios-res.bin
	cat $^ > $@

$(B)/loader.o: src/boot/loader.s src/boot/startcpm.inc $(CFG) | $(B)
	$(CA65) -t none -I src/boot -D B85ORG='$$$(B85_ORG)' -D INITORG='$$$(INIT_ORG)' -D ZSYS=$(if $(ZSYS),$(ZSYS),0) -l $(B)/loader.lst -o $@ $<

# CPM: the same as a program, LOAD"CPM",8 and RUN (src/boot/cpmprg.s)
$(B)/cpmprg.o: src/boot/cpmprg.s src/boot/startcpm.inc $(CFG) | $(B)
	$(CA65) -t none -I src/boot -D B85ORG='$$$(B85_ORG)' -D INITORG='$$$(INIT_ORG)' -l $(B)/cpmprg.lst -o $@ $<

# cpm22.prg: all of CP/M in one program (src/boot/onefile.s)
$(B)/cpm22.prg: src/boot/onefile.s src/boot/startcpm.inc src/boot/onefile.cfg $(B)/bios8502.bin $(B)/cpm22.sys $(CFG)
	$(CA65) -t none -I src/boot --bin-include-dir $(B) -D B85ORG='$$$(B85_ORG)' -D B85LOAD='$$$(B85_LOAD)' -D INITORG='$$$(INIT_ORG)' -l $(B)/onefile.lst -o $(B)/onefile.o $<
	$(LD65) -C src/boot/onefile.cfg -o $@ $(B)/onefile.o

$(B)/cpmprg.bin: $(B)/cpmprg.o src/boot/cpmprg.cfg
	$(LD65) -C src/boot/cpmprg.cfg -o $@ $<

$(B)/loader.bin: $(B)/loader.o src/boot/boot.cfg
	$(LD65) -C src/boot/boot.cfg -o $@ $<

# our code for the 1581 (src/boot/drv1581.s), carried by BIOS8502
DRVCODE = $(if $(filter 1,$(FD81PHYS)),0,$(FD81CODE))
$(B)/drv1581.bin: src/boot/drv1581.s src/boot/drv1581.cfg $(CFG) | $(B)
	$(CA65) -t none -D LATCH=$(FD81CLK) -l $(B)/drv1581.lst -o $(B)/drv1581.o $<
	$(LD65) -C src/boot/drv1581.cfg -o $@ $(B)/drv1581.o

$(B)/bios8502.o: src/boot/bios8502.s src/boot/jiffy.s $(B)/drv1581.bin $(CFG) | $(B)
	$(CA65) -t none --bin-include-dir $(B) -D DRVCODE=$(DRVCODE) -D FD81PHYS=$(FD81PHYS) -D LIGHTS=$(LIGHTS) -D LIGHTM=$(LIGHTM) -D JIFFY=$(JIFFY) -D NOBURST=$(NOBURST) -D PRINTER=$(PRINTER) -D RS232=$(RS232) -D VDCTEST=$(if $(VDCTEST),$(VDCTEST),0) -D ZSYS=$(if $(ZSYS),$(ZSYS),0) -l $(B)/bios8502.lst -o $@ $<

$(B)/bios8502.bin: $(B)/bios8502.o src/boot/bios8502.cfg $(CFG)
	$(LD65) -C src/boot/bios8502.cfg -D __JIFORG__='$$3000' -D __B85ORG__='$$$(B85_ORG)' -o $@ $<

# README.TXT on the disk: src/help/readme.txt with CR LF and ^Z
$(B)/readme.txt: src/help/readme.txt | $(B)
	$(PYTHON) -c "import sys; d=open(sys.argv[1],'rb').read().replace(b'\n',b'\r\n'); open(sys.argv[2],'wb').write(d+b'\x1a')" $< $@

# make images: the system disk and its readme into images/ (committed,
# so the repository has a disk to try without building)
# (the disks are built anew: one that was run in VICE has been written to;
# it is kept as NAME-used.d81)
images: src/help/readme.txt src/help/readme3.txt
	mkdir -p images
	for d in cpm22 bdsc diag desktop/desktop cpm3/cpm3 cpm3/bdsc zsys/cpm22; do \
	  if [ -f $(B)/$$d.d81 ]; then mv -f $(B)/$$d.d81 $(B)/$$d-used.d81; fi; done
	$(MAKE) STOCK=1 $(B)/cpm22.d81 $(B)/cpm3/cpm3.d81
	cp $(B)/cpm22.d81 images/cpm22.d81
	$(MAKE) STOCK=1 $(B)/cpm22.prg $(B)/cpm3.prg
	cp $(B)/cpm22.prg images/cpm22.prg
	$(MAKE) STOCK=1 $(B)/sdcpm.prg
	cp $(B)/sdcpm.prg images/sdcpm.prg
	cp $(B)/cpm3.prg images/cpm3.prg
	$(MAKE) STOCK=1 $(B)/bdsc.d81 $(B)/cpm3/bdsc.d81
	cp $(B)/bdsc.d81 images/bdsc.d81
	$(MAKE) STOCK=1 $(B)/diag.d81
	cp $(B)/diag.d81 images/diag.d81
	cp $(B)/cpm3/bdsc.d81 images/bdsc-cpm3.d81
	$(MAKE) STOCK=1 desktop
	cp $(B)/desktop/desktop.d81 images/desktop.d81
	cp src/help/readme.txt images/readme.txt
	cp $(B)/cpm3/cpm3.d81 images/cpm3.d81
	cp src/help/readme3.txt images/readme-cpm3.txt
	$(MAKE) STOCK=1 B=$(B)/zsys ZSYS=1 $(B)/zsys/cpm22.d81
	cp $(B)/zsys/cpm22.d81 images/zsdos.d81
	rm -rf images/free-src.zip $(B)/free-src && mkdir -p $(B)/free-src
	cp -R $(TEDIR) $(KCDIR) $(CALDIR) $(CWDIR) $(BBDIR) refs/cpmtris $(B)/free-src/
	cp tools/mktris.py $(B)/free-src/cpmtris/ && cp src/test/cpm/basic.z80 src/test/cpm/c128.inc $(B)/free-src/$(notdir $(BBDIR))/
	cd $(B)/free-src && zip -qrX ../../images/free-src.zip . -x '*.png' '*.jpg'
	rm -f images/fonts-src.zip
	cd refs/fonts && zip -qrX ../../images/fonts-src.zip kbd font8x8 && \
	  cd ../../tools && zip -qX ../images/fonts-src.zip mkfn1.py aplfont.py

# the language sets for font 1 (codes 80-FF, colour mode; FONT LATIN2):
# tools/mkfn1.py from refs/fonts (font8x8, public domain; kbd's console
# fonts, GPL: their source in images/fonts-src.zip)
FN1SETS = LATIN1 LATIN2 LATIN9 CP437 GREEK CYRILLIC ARABIC APL
$(addprefix $(B)/,$(addsuffix .FN1,$(FN1SETS))): tools/mkfn1.py tools/aplfont.py | $(B)
	$(PYTHON) tools/mkfn1.py $(B)

# DRI's CP/M 2.2 programs for the system disk (make refs: refs/cpm22bin)
DRIBIN  := refs/cpm22bin
# (without ED.COM since 2026-12-31: VI is there, and the disks are full)
DRIUTIL0 := PIP.COM STAT.COM SUBMIT.COM XSUB.COM
DRIDEV  := ASM.COM LOAD.COM DDT.COM
DRIUTIL := $(DRIUTIL0) $(DRIDEV)
# (not the zip's DUMP.ASM: a record of it is lost, all E5h; SAMPLE.ASM
# is the ASM example instead. DUMP.COM is ours: src/test/cpm/dump.z80,
# hex and characters)

# CP/M test programs (src/test/cpm/*.z80), assembled at 0100h
uc = $(shell echo $(1) | tr a-z A-Z)
CPMCOM := $(B)/ckhello.com $(B)/ckwrite.com $(B)/ckspeed.com $(B)/help.com $(B)/ckswap.com $(B)/ckterm.com $(B)/ckcur.com $(B)/ckbell.com $(B)/mode.com $(B)/font.com $(B)/reu.com $(B)/reboot.com $(B)/net.com $(B)/cls.com $(B)/dump.com $(B)/xdir.com $(B)/sound.com $(B)/cbm.com $(B)/ckmouse.com $(B)/ckwboot.com $(B)/cktop.com $(B)/twdemo.com $(B)/twdesk.com $(B)/setup.com $(B)/config.com $(B)/vi.com $(B)/twrun.com $(B)/screen.com $(B)/twclock.com $(B)/twww.com \
	$(B)/alarms.sfx $(B)/game.sfx $(B)/system.sfx $(B)/effects.sfx
$(B)/twdesk.cp: src/test/cpm/twin.z80
$(B)/twdesk.cp: src/test/cpm/twacc.inc src/test/cpm/twclip.inc src/test/cpm/accapi.inc src/test/cpm/sysopen.inc
# desk accessories (docs/TWIN.md): code at C000
ACCNAMES = calc calendar charmap control keycaps mines notepad puzzle sounds
ACCS = $(foreach f,$(ACCNAMES),$(B)/$(f).acc)
# (MEMORY.ACC: CP/M 3's and the desktop disk only, the others are full)
$(B)/keycaps.acc: src/bios/kbtab.z80
$(B)/calendar.acc $(B)/control.acc: src/test/cpm/clkdate.inc src/test/cpm/systime.inc
$(B)/%.acc: src/test/cpm/%.z80 src/test/cpm/accapi.inc src/test/cpm/accwin.inc | $(B)
	$(ASL) -q -L -OLIST $(B)/$*.lst -i src/test/cpm -i src/bios -o $(B)/$*.ap $<
	$(P2BIN) -q -l '$$00' -r '$$C000-$$' $(B)/$*.ap $@
$(B)/twdesk.cp: src/test/cpm/twaes.inc
$(B)/twdesk.cp $(B)/twstart.cp: src/test/cpm/twpic.inc src/test/cpm/sysopen.inc src/test/cpm/c128.inc
$(B)/twdesk.cp: src/test/cpm/twshell.inc
$(B)/twdesk.cp: src/test/cpm/kdrive.inc
$(B)/twdesk.cp: src/test/cpm/reboot.inc
$(addprefix $(B)/,$(addsuffix .cp,cbm net cklores ckmouse ckterm reboot reu xdir twdesk vi)): src/test/cpm/c128.inc
# the clock's pictures and sprites
PICSRC = tools/mkpic.py tools/scr.py $(wildcard tools/pictures/*.py)
$(B)/clkspr.inc: tools/mkclock.py $(PICSRC) $(CFG) | $(B)
	$(PYTHON) tools/mkclock.py -p $(PICTURES) $(B)/twclock.scr $@
$(B)/twclock.scr: $(B)/clkspr.inc ;
$(B)/twclock.com: $(B)/clkspr.inc src/test/cpm/clkdate.inc src/test/cpm/systime.inc src/test/cpm/wic64.inc
$(B)/net.cp: src/test/cpm/clkdate.inc src/test/cpm/systime.inc src/test/cpm/wic64.inc
$(addprefix $(B)/,$(addsuffix .cp,twdesk xdir)): src/test/cpm/cpm3.inc
$(B)/reu.cp $(B)/reboot.cp: src/test/cpm/reboot.inc
$(B)/font.com $(B)/ckterm.cp: src/test/cpm/chars.inc
$(B)/ckterm.cp: src/test/cpm/lores.inc $(B)/lrpic.inc
$(B)/lrpic.inc: $(PICSRC) $(CFG) | $(B)
	$(PYTHON) tools/mkpic.py -p $(PICTURES) $@
# tests/test_vi.py runs VI.COM on the host, on a small Z80 + BDOS
$(B)/z80run: tests/z80run.c | $(B)
	$(CC) -O2 -Wall -Wno-misleading-indentation -o $@ $<
$(B)/%.cp: src/test/cpm/%.z80 | $(B)
	$(ASL) -q -L -OLIST $(B)/$*.lst -i $(B) -i src/bios -D JOYSTICK=$(JOYSTICK) -o $@ $<

$(B)/%.com: $(B)/%.cp
	$(P2BIN) -q -l '$$00' -r '$$0100-$$' $< $@

# TWDESK and the parts it reads when they are needed (tools/mkovl.py)
$(B)/twdesk.com: $(B)/twdesk.cp $(B)/twstart.cp tools/mkovl.py
	$(P2BIN) -q -l '$$00' -r '$$0100-$$' $< $(B)/twdesk-all.bin
	$(P2BIN) -q -l '$$00' -r '$$0100-$$' $(B)/twstart.cp $(B)/twstart.bin
	$(PYTHON) tools/mkovl.py $(B)/twdesk-all.bin $(B)/twdesk.lst $(B)/twstart.bin $@ $(B)/twdesk.ovl
$(B)/twdesk.ovl: $(B)/twdesk.com ;

# TWWW is in HZ/M (docs/LANGUAGE.md)
$(B)/twww.z80: src/test/cpm/twww.hz src/test/cpm/twin.hzi tools/hzm.py tools/hzmgen.py | $(B)
	$(PYTHON) tools/hzm.py $< -o $@
$(B)/twww.com: $(B)/twww.z80 src/test/cpm/twin.z80 src/test/cpm/c128.inc src/test/cpm/wic64.inc tools/z80flow.py
	$(ASL) -q -L -OLIST $(B)/twww.lst -i src/test/cpm -i $(B) -o $(B)/twww.cp $<
	$(P2BIN) -q -l '$$00' -r '$$0100-$$' $(B)/twww.cp $@
	$(PYTHON) tools/hzm.py --check $< $@ $(B)/twww.lst

# our small programs, in HZ/M since v0.10
HZAPPS = help font sound screen twclock bloki tekdemo gplot

# which hi-res modes the VDC shows (docs/GRAPHICS.md); on the test disk
$(B)/ckhires.z80 $(B)/cklend.z80 $(B)/open.z80 $(B)/dup.z80 $(B)/ckops.z80 $(B)/compile.z80 $(B)/setshow.z80 $(B)/ckgsx.z80 $(B)/gsxdraw.z80 $(B)/gsxplot.z80 $(B)/ckui.z80 $(B)/cktwin.z80 $(B)/ckdraw.z80 $(B)/twdemo.z80 $(B)/twmines.z80 $(B)/twsol.z80 $(HZAPPS:%=$(B)/%.z80): $(B)/%.z80: src/test/cpm/%.hz tools/hzm.py tools/hzmgen.py | $(B)
	$(PYTHON) tools/hzm.py $< -o $@
$(B)/sound.z80: src/test/cpm/words.hz
$(B)/screen.z80: $(addprefix src/test/cpm/,scr.hz scrprt.hz)
$(B)/twclock.z80: src/test/cpm/scr.hz
$(B)/open.z80 $(B)/compile.z80 $(B)/setshow.z80 $(B)/gsxdraw.z80 $(HZAPPS:%=$(B)/%.z80): src/test/cpm/shell.hz
$(B)/gsxplot.z80: $(addprefix src/test/cpm/,shell.hz hiui.hz twui.hz hiacc.hz acclist.hz filebox.hz drawing.hz float.hz expr.hz plotter.hz handover.hz)
$(B)/gsxdraw.z80: $(addprefix src/test/cpm/,hiui.hz twui.hz hiacc.hz acclist.hz filebox.hz drawing.hz measure.hz ftl.hz ftlcall.hz)
$(B)/ckui.z80 $(B)/cktwin.z80 $(B)/twdemo.z80 $(B)/twmines.z80 $(B)/twsol.z80: src/test/cpm/twin.hzi src/test/cpm/twui.hz
$(B)/cktwin.z80 $(B)/ckdraw.z80: $(addprefix src/test/cpm/,twtime.hz timing.hz)
$(B)/ckdraw.z80: $(addprefix src/test/cpm/,hiui.hz twui.hz)
$(B)/twdemo.z80 $(B)/twmines.z80 $(B)/twsol.z80: $(addprefix src/test/cpm/,shell.hz twwin.hz twacc.hz acclist.hz)
$(B)/ckui.com $(B)/cktwin.com $(B)/twdemo.com $(B)/twmines.com $(B)/twsol.com: src/test/cpm/twin.z80
$(B)/twdemo.com $(B)/twmines.com $(B)/twsol.com: $(addprefix src/test/cpm/,twacc.inc twclip.inc accapi.inc sysopen.inc twshell.inc)
$(B)/net.cp: src/test/cpm/ccprun.inc src/test/cpm/cpm3.inc
$(B)/open.z80 $(B)/compile.z80 $(B)/setshow.z80 $(B)/tekdemo.z80 $(B)/gplot.z80: src/test/cpm/handover.hz
$(B)/gplot.z80: $(addprefix src/test/cpm/,float.hz expr.hz plotter.hz)
$(B)/gplot.com: src/test/cpm/float.inc
$(B)/ckhires.com $(B)/cklend.com $(B)/open.com $(B)/dup.com $(B)/ckops.com $(B)/compile.com $(B)/ckui.com $(B)/cktwin.com $(B)/twdemo.com $(B)/twmines.com $(B)/twsol.com $(HZAPPS:%=$(B)/%.com): $(B)/%.com: $(B)/%.z80 src/test/cpm/c128.inc src/test/cpm/cpm3.inc src/test/cpm/goread.inc tools/z80flow.py
	$(ASL) -q -L -OLIST $(B)/$*.lst -i src/test/cpm -i $(B) -o $(B)/$*.cp $<
	$(P2BIN) -q -l '$$00' -r '$$0100-$$' $(B)/$*.cp $@
	$(PYTHON) tools/hzm.py --check $< $@ $(B)/$*.lst

# MODE.COM, CONFIG.COM and SETUP.COM: the settings (setmode.hz has what the first two do)
$(B)/mode.z80 $(B)/config.z80: $(addprefix src/test/cpm/,setmode.hz keytext.hz)
$(B)/setup.z80: src/test/cpm/twin.hzi
$(B)/setup.com: src/test/cpm/twin.z80
$(B)/mode.z80 $(B)/config.z80 $(B)/setup.z80: $(B)/%.z80: src/test/cpm/%.hz $(addprefix src/test/cpm/,words.hz shell.hz handover.hz) tools/hzm.py tools/hzmgen.py | $(B)
	$(PYTHON) tools/hzm.py $< -o $@
$(B)/mode.com $(B)/config.com $(B)/setup.com: $(B)/%.com: $(B)/%.z80 $(addprefix src/test/cpm/,c128.inc cpm3.inc clip.z80 fkeys.inc) src/bios/kbtab.z80 $(B)/buildno.inc $(CFG) tools/z80flow.py
	$(ASL) -q -L -OLIST $(B)/$*.lst -i src/test/cpm -i src/bios -i $(B) -D JOYSTICK=$(JOYSTICK) -o $(B)/$*.cp $<
	$(P2BIN) -q -l '$$00' -r '$$0100-$$' $(B)/$*.cp $@
	$(PYTHON) tools/hzm.py --check $< $@ $(B)/$*.lst

# REPORT.COM: what a real C128 is like, for us (docs/REPORT.md); askdrive.s is 8502 code in it
$(B)/askdrive.inc: src/test/cpm/askdrive.s | $(B)
	$(CA65) -t none -o $(B)/askdrive.o $<
	$(LD65) -t none --start-addr 0x3C00 -o $(B)/askdrive.bin $(B)/askdrive.o
	$(PYTHON) -c 'd=open("$(B)/askdrive.bin","rb").read(); assert len(d)<=256; d=d.ljust(256,b"\0"); print("ASKBIN: DB "+"\n        DB ".join(",".join(map(str,d[i:i+16])) for i in range(0,256,16)))' > $@
$(B)/report.z80: src/test/cpm/report.hz tools/hzm.py tools/hzmgen.py | $(B)
	$(PYTHON) tools/hzm.py $< -o $@
$(B)/report.com: $(B)/report.z80 $(B)/askdrive.inc $(B)/buildno.inc src/test/cpm/c128.inc src/test/cpm/wic64.inc tools/z80flow.py
	$(ASL) -q -L -OLIST $(B)/report.lst -i src/test/cpm -i $(B) -o $(B)/report.cp $<
	$(P2BIN) -q -l '$$00' -r '$$0100-$$' $(B)/report.cp $@
	$(PYTHON) tools/hzm.py --check $< $@ $(B)/report.lst

$(B)/gsxdraw0.com $(B)/gsxplot0.com: $(addprefix src/test/cpm/,c128.inc kdrive.inc twclip.inc)
$(B)/gsxplot0.com: src/test/cpm/float.inc src/test/cpm/cpm3.inc
$(B)/ckdraw0.com: src/test/cpm/c128.inc
# CKGSX.COM, a demo of GSX, and GSXDRAW.COM: with GSX.COM's loader in front (GSX /A does that)
GSXPROGS = ckgsx gsxdraw gsxplot ckdraw
$(GSXPROGS:%=$(B)/%0.com): $(B)/%0.com: $(B)/%.z80 tools/z80flow.py
	$(ASL) -q -L -OLIST $(B)/$*.lst -i src/test/cpm -o $(B)/$*.cp $<
	$(P2BIN) -q -l '$$00' -r '$$0100-$$' $(B)/$*.cp $@
	$(PYTHON) tools/hzm.py --check $< $@ $(B)/$*.lst
$(GSXPROGS:%=$(B)/%.com): $(B)/%.com: $(B)/%0.com $(B)/gsx.com $(B)/z80run
	mkdir -p $(B)/$*.d && cp $< $(B)/$*.d/$(call uc,$*).COM && : > $(B)/$*.d/KEYS
	$(B)/z80run $(B)/gsx.com $(B)/$*.d $(B)/$*.d/KEYS /A $(call uc,$*) > /dev/null
	mv $(B)/$*.d/$(call uc,$*).COM $@

# SET.COM and SHOW.COM: one source (docs/CONFIG.md "SET and SHOW")
$(B)/set.com $(B)/show.com: $(B)/%.com: $(B)/setshow.z80 src/test/cpm/cpm3.inc tools/z80flow.py
	$(ASL) -q -L -OLIST $(B)/$*.lst -i src/test/cpm -D SHOWCOM=$(if $(filter show,$*),1,0) -o $(B)/$*.cp $<
	$(P2BIN) -q -l '$$00' -r '$$0100-$$' $(B)/$*.cp $@
	$(PYTHON) tools/hzm.py --check $< $@ $(B)/$*.lst

# DDC128.PRL, the GSX driver (docs/GRAPHICS.md): two programs in one file, ddc128
# for the program's memory and ddcdraw for bank 0, each assembled for two pages, so
# that mkprl.py can tell what has to be moved
$(B)/ddc%.z80: src/gsx/ddc%.hz src/gsx/flat/shape.hz tools/hzm.py tools/hzmgen.py src/test/cpm/c128.inc | $(B)
	$(PYTHON) tools/hzm.py -I src/gsx/flat $< -o $@
$(B)/ddc%-1.bin: $(B)/ddc%.z80 src/test/cpm/c128.inc tools/z80flow.py
	$(ASL) -q -L -OLIST $(B)/ddc$*-1.lst -i src/test/cpm -i $(B) -D HZORG=0100h,MONO=0,TALL=0 -o $(B)/ddc$*-1.cp $<
	$(P2BIN) -q -l '$$00' -r '$$0100-$$' $(B)/ddc$*-1.cp $@
	$(PYTHON) tools/hzm.py --check $< $@ $(B)/ddc$*-1.lst
$(B)/ddc%-2.bin: $(B)/ddc%.z80 src/test/cpm/c128.inc
	$(ASL) -q -L -OLIST $(B)/ddc$*-2.lst -i src/test/cpm -i $(B) -D HZORG=0200h,MONO=0,TALL=0 -o $(B)/ddc$*-2.cp $<
	$(P2BIN) -q -l '$$00' -r '$$0200-$$' $(B)/ddc$*-2.cp $@
# (for two colours: only to compare)
$(B)/ddcdraw-m.bin: $(B)/ddcdraw.z80 $(B)/ddcfast.inc src/test/cpm/c128.inc
	$(ASL) -q -L -OLIST $(B)/ddcdraw-m.lst -i src/test/cpm -i $(B) -D HZORG=0100h,MONO=1,TALL=0 -o $(B)/ddcdraw-m.cp $<
	$(P2BIN) -q -l '$$00' -r '$$0100-$$' $(B)/ddcdraw-m.cp $@
# its 8502 part goes behind them
$(B)/ddcfast.bin: src/gsx/ddcfast.s src/gsx/ddcfast.cfg | $(B)
	$(CA65) -t none -g -D MONO=0 -D TALL=0 -l $(B)/ddcfast.lst -o $(B)/ddcfast.o $<
	$(LD65) -C src/gsx/ddcfast.cfg -Ln $(B)/ddcfast.lbl -o $@ $(B)/ddcfast.o
$(B)/ddcfast-m.bin: src/gsx/ddcfast.s src/gsx/ddcfast.cfg $(B)/ddcfast.inc
	$(CA65) -t none -g -D MONO=1 -D TALL=0 -l $(B)/ddcfast-m.lst -o $(B)/ddcfast-m.o $<
	$(LD65) -C src/gsx/ddcfast.cfg -Ln $(B)/ddcfast-m.lbl -o $@ $(B)/ddcfast-m.o
	$(call FASTINC,$(B)/ddcfast-m.lbl) | cmp - $(B)/ddcfast.inc
# where its routines are, for the 8502's code in ddcdraw.hz
FASTINC = awk '$$3 ~ /^\.(flush|aside|many|less80|addr|pnt|letters|fetch)$$/ { print "X_" toupper(substr($$3, 2)) " EQU 0" substr($$2, 3) "h" }' $1 | sort
$(B)/ddcfast.inc: $(B)/ddcfast.bin
	$(call FASTINC,$(B)/ddcfast.lbl) > $@
$(B)/ddcdraw-1.bin $(B)/ddcdraw-2.bin: $(B)/ddcfast.inc
$(B)/ddc128.prl: $(B)/ddc128-1.bin $(B)/ddc128-2.bin $(B)/ddcdraw-1.bin $(B)/ddcdraw-2.bin $(B)/ddcdraw-m.bin $(B)/ddcfast.bin $(B)/ddcfast-m.bin tools/mkprl.py tools/mkspr.py
	$(PYTHON) tools/mkprl.py $@ $(B)/ddc128-1.bin $(B)/ddc128-2.bin $(B)/ddc128-1.lst $(B)/ddcdraw-1.bin $(B)/ddcdraw-2.bin $(B)/ddcdraw-1.lst $(B)/ddcdraw-m.bin $(B)/ddcfast.bin $(B)/ddcfast-m.bin

# our own GSX: GSX.SYS, the core, made the same way, and GSX.COM, the loader
$(B)/gsx.z80: src/gsx/gsx.hz tools/hzm.py tools/hzmgen.py | $(B)
	$(PYTHON) tools/hzm.py $< -o $@
$(B)/gsx.sys: $(B)/gsx.z80 tools/mkprl.py tools/mkspr.py tools/z80flow.py
	$(ASL) -q -L -OLIST $(B)/gsx1.lst -D HZORG=0100h -o $(B)/gsx1.cp $<
	$(ASL) -q -L -OLIST $(B)/gsx2.lst -D HZORG=0200h -o $(B)/gsx2.cp $<
	$(P2BIN) -q -l '$$00' -r '$$0100-$$' $(B)/gsx1.cp $(B)/gsx1.bin
	$(P2BIN) -q -l '$$00' -r '$$0200-$$' $(B)/gsx2.cp $(B)/gsx2.bin
	$(PYTHON) tools/hzm.py --check $< $(B)/gsx1.bin $(B)/gsx1.lst
	$(PYTHON) tools/mkprl.py $@ $(B)/gsx1.bin $(B)/gsx2.bin $(B)/gsx1.lst
# META.PRL, the driver that draws into a .GEM file: workstation 31
$(B)/meta.z80: src/gsx/meta.hz src/ftl/gemhead.hz tools/hzm.py tools/hzmgen.py | $(B)
	$(PYTHON) tools/hzm.py -I src/ftl $< -o $@
$(B)/meta.prl: $(B)/meta.z80 tools/mkprl.py tools/mkspr.py tools/z80flow.py
	$(ASL) -q -L -OLIST $(B)/meta-1.lst -D HZORG=0100h -o $(B)/meta-1.cp $<
	$(ASL) -q -L -OLIST $(B)/meta-2.lst -D HZORG=0200h -o $(B)/meta-2.cp $<
	$(P2BIN) -q -l '$$00' -r '$$0100-$$' $(B)/meta-1.cp $(B)/meta-1.bin
	$(P2BIN) -q -l '$$00' -r '$$0200-$$' $(B)/meta-2.cp $(B)/meta-2.bin
	$(PYTHON) tools/hzm.py --check $< $(B)/meta-1.bin $(B)/meta-1.lst
	$(PYTHON) tools/mkprl.py $@ $(B)/meta-1.bin $(B)/meta-2.bin $(B)/meta-1.lst
$(B)/gsxload.z80: src/gsx/gsxload.hz src/gsx/prlload.hz tools/hzm.py tools/hzmgen.py | $(B)
	$(PYTHON) tools/hzm.py $< -o $@
$(B)/gsx.com: $(B)/gsxload.z80 $(B)/gsx.sys src/test/cpm/goread.inc tools/z80flow.py
	$(ASL) -q -L -OLIST $(B)/gsxload.lst -i src/test/cpm -o $(B)/gsxload.cp $<
	$(P2BIN) -q -l '$$00' -r '$$0100-$$' $(B)/gsxload.cp $@
	$(PYTHON) tools/hzm.py --check $< $@ $(B)/gsxload.lst

# TERM.COM, VT52.PRL, ANSI.PRL and TEK.PRL: programs for other machines' screens (docs/CONSOLE.md "TERM")
$(B)/vt52.z80 $(B)/ansi.z80 $(B)/tek.z80: $(B)/%.z80: src/term/%.hz src/term/front.hz tools/hzm.py tools/hzmgen.py | $(B)
	$(PYTHON) tools/hzm.py $< -o $@
$(B)/vt52.prl $(B)/ansi.prl $(B)/tek.prl: $(B)/%.prl: $(B)/%.z80 src/test/cpm/c128.inc tools/mkprl.py tools/mkspr.py tools/z80flow.py
	$(ASL) -q -L -OLIST $(B)/$*-1.lst -i src/test/cpm -D HZORG=0100h -o $(B)/$*-1.cp $<
	$(ASL) -q -L -OLIST $(B)/$*-2.lst -i src/test/cpm -D HZORG=0200h -o $(B)/$*-2.cp $<
	$(P2BIN) -q -l '$$00' -r '$$0100-$$' $(B)/$*-1.cp $(B)/$*-1.bin
	$(P2BIN) -q -l '$$00' -r '$$0200-$$' $(B)/$*-2.cp $(B)/$*-2.bin
	$(PYTHON) tools/hzm.py --check $< $(B)/$*-1.bin $(B)/$*-1.lst
	$(PYTHON) tools/mkprl.py $@ $(B)/$*-1.bin $(B)/$*-2.bin $(B)/$*-1.lst
# file translators (docs/FTL.md): NAME.FTD reads .NAME files for GSXDRAW
TRANSLATORS = gem wmf
$(TRANSLATORS:%=$(B)/%ftd.z80): $(B)/%ftd.z80: src/ftl/%.hz src/ftl/shapes.hz src/test/cpm/drawing.hz src/test/cpm/ftlcall.hz tools/hzm.py tools/hzmgen.py | $(B)
	$(PYTHON) tools/hzm.py -I src/test/cpm $< -o $@
$(TRANSLATORS:%=$(B)/%.ftd): $(B)/%.ftd: $(B)/%ftd.z80 tools/mkprl.py tools/mkspr.py tools/z80flow.py
	$(ASL) -q -L -OLIST $(B)/$*ftd-1.lst -D HZORG=0100h -o $(B)/$*ftd-1.cp $<
	$(ASL) -q -L -OLIST $(B)/$*ftd-2.lst -D HZORG=0200h -o $(B)/$*ftd-2.cp $<
	$(P2BIN) -q -l '$$00' -r '$$0100-$$' $(B)/$*ftd-1.cp $(B)/$*ftd-1.bin
	$(P2BIN) -q -l '$$00' -r '$$0200-$$' $(B)/$*ftd-2.cp $(B)/$*ftd-2.bin
	$(PYTHON) tools/hzm.py --check $< $(B)/$*ftd-1.bin $(B)/$*ftd-1.lst
	$(PYTHON) tools/mkprl.py -b $@ $(B)/$*ftd-1.bin $(B)/$*ftd-2.bin $(B)/$*ftd-1.lst
# NAME.FTS saves drawings as .NAME, from src/ftl/NAMEsave.hz
SAVERS = gem wmf svg
$(SAVERS:%=$(B)/%fts.z80): $(B)/%fts.z80: src/ftl/%save.hz src/ftl/gemhead.hz src/ftl/page.hz src/test/cpm/measure.hz src/test/cpm/drawing.hz src/test/cpm/ftlcall.hz tools/hzm.py tools/hzmgen.py | $(B)
	$(PYTHON) tools/hzm.py -I src/test/cpm $< -o $@
$(SAVERS:%=$(B)/%.fts): $(B)/%.fts: $(B)/%fts.z80 tools/mkprl.py tools/mkspr.py tools/z80flow.py
	$(ASL) -q -L -OLIST $(B)/$*fts-1.lst -D HZORG=0100h -o $(B)/$*fts-1.cp $<
	$(ASL) -q -L -OLIST $(B)/$*fts-2.lst -D HZORG=0200h -o $(B)/$*fts-2.cp $<
	$(P2BIN) -q -l '$$00' -r '$$0100-$$' $(B)/$*fts-1.cp $(B)/$*fts-1.bin
	$(P2BIN) -q -l '$$00' -r '$$0200-$$' $(B)/$*fts-2.cp $(B)/$*fts-2.bin
	$(PYTHON) tools/hzm.py --check $< $(B)/$*fts-1.bin $(B)/$*fts-1.lst
	$(PYTHON) tools/mkprl.py -b $@ $(B)/$*fts-1.bin $(B)/$*fts-2.bin $(B)/$*fts-1.lst
# DDC400.PRL: the same sources with TALL = 1 (src/gsx/tall/shape.hz): 640 x 400 points, interlaced, two colours
T400 = $(B)/tall
$(T400)/ddcfast.bin: src/gsx/ddcfast.s src/gsx/ddcfast.cfg | $(B)
	mkdir -p $(T400)
	$(CA65) -t none -g -D MONO=1 -D TALL=1 -l $(T400)/ddcfast.lst -o $(T400)/ddcfast.o $<
	$(LD65) -C src/gsx/ddcfast.cfg -Ln $(T400)/ddcfast.lbl -o $@ $(T400)/ddcfast.o
	$(call FASTINC,$(T400)/ddcfast.lbl) > $(T400)/ddcfast.inc
$(T400)/ddc%.z80: src/gsx/ddc%.hz src/gsx/tall/shape.hz $(T400)/ddcfast.bin tools/hzm.py tools/hzmgen.py src/test/cpm/c128.inc
	$(PYTHON) tools/hzm.py -I src/gsx/tall $< -o $@
$(T400)/ddc%-1.bin: $(T400)/ddc%.z80 tools/z80flow.py
	$(ASL) -q -L -OLIST $(T400)/ddc$*-1.lst -i src/test/cpm -i $(T400) -D HZORG=0100h,MONO=1,TALL=1 -o $(T400)/ddc$*-1.cp $<
	$(P2BIN) -q -l '$$00' -r '$$0100-$$' $(T400)/ddc$*-1.cp $@
	$(PYTHON) tools/hzm.py -I src/gsx/tall --check $< $@ $(T400)/ddc$*-1.lst
$(T400)/ddc%-2.bin: $(T400)/ddc%.z80
	$(ASL) -q -L -OLIST $(T400)/ddc$*-2.lst -i src/test/cpm -i $(T400) -D HZORG=0200h,MONO=1,TALL=1 -o $(T400)/ddc$*-2.cp $<
	$(P2BIN) -q -l '$$00' -r '$$0200-$$' $(T400)/ddc$*-2.cp $@
$(B)/ddc400.prl: $(T400)/ddc128-1.bin $(T400)/ddc128-2.bin $(T400)/ddcdraw-1.bin $(T400)/ddcdraw-2.bin $(T400)/ddcfast.bin tools/mkprl.py tools/mkspr.py
	$(PYTHON) tools/mkprl.py -t $@ $(T400)/ddc128-1.bin $(T400)/ddc128-2.bin $(T400)/ddc128-1.lst $(T400)/ddcdraw-1.bin $(T400)/ddcdraw-2.bin $(T400)/ddcdraw-1.lst $(T400)/ddcfast.bin

$(B)/term.z80: src/term/term.hz src/gsx/prlload.hz tools/hzm.py tools/hzmgen.py | $(B)
	$(PYTHON) tools/hzm.py $< -o $@
$(B)/term.com: $(B)/term.z80 $(B)/vt52.prl $(B)/ansi.prl $(B)/tek.prl src/test/cpm/c128.inc src/test/cpm/goread.inc tools/z80flow.py
	$(ASL) -q -L -OLIST $(B)/term.lst -i src/test/cpm -o $(B)/term.cp $<
	$(P2BIN) -q -l '$$00' -r '$$0100-$$' $(B)/term.cp $@
	$(PYTHON) tools/hzm.py --check $< $@ $(B)/term.lst

# sound tables for SOUND.COM: sonido64's KLING rows (src/sounds/*.s)
$(B)/%.sfx: src/sounds/%.s tools/mksfx.py | $(B)
	python3 tools/mksfx.py $< $@

# The system disk by user area (the CCP runs a command from user 0 when
# the current one has none: tools/ccppatch.py; HELP and SOUND find their
# files there too):
#   0  everyday programs, HELP, README; the CK* tests with the SYS
#      attribute (DIR leaves them out, XDIR [S] shows them)
#   1  assemblers: DRI's, linker, debuggers, SAMPLE.ASM
#   2  applications: TE, CAL; SamaruX (config.mk SAMARUX)
#   3  games: BLOKI and TWMINES, ours (TWMINES not on ZSDOS's disk, which is full); CPMTRIS; TWSOL on our CP/M 3's
#   4  data files of the system: language sets, sounds (FONT, SOUND,
#      CONFIG and SETUP look there: src/test/cpm/sysopen.inc)
#   5  BBC BASIC and its samples (each language its own area, the user;
#      the command BASIC is in 0)
#   6  demos: TWDEMO, CKTERM, CKHIRES (the user: "so one can run them nicely from twdesk")
#  13  TWDESK's trash
#  14  settings: CONFIG.INI, DESKTOP.INI (the programs try 0 too)
#  15  kept for programs, as ZPM3's
# NET BBS's list, as a CP/M text file
$(B)/bbs.lst: src/help/bbs.lst | $(B)
	$(PYTHON) -c "import sys; d=open(sys.argv[1],'rb').read().replace(b'\n',b'\r\n'); open(sys.argv[2],'wb').write(d+b'\x1a')" $< $@
ACCFILES = $(foreach f,$(ACCNAMES),--cpmfile 4:$(call uc,$(f)).ACC=$(B)/$(f).acc)
# (CP/M 3's disk has room for it)
$(B)/cpm3/cpm3.d81: EFFECTS = --cpmfile 4:EFFECTS.SFX=$(B)/effects.sfx --cpmfile 4:GAME.SFX=$(B)/game.sfx
DATAFILES = --cpmfile 4:BBS.LST=$(B)/bbs.lst $(ACCFILES) --cpmfile 4:SYSTEM.SFX=$(B)/system.sfx --cpmfile 4:ALARMS.SFX=$(B)/alarms.sfx \
	$(EFFECTS) \
	$(foreach f,$(FN1SETS),--cpmfile 4:$(f).FN1=$(B)/$(f).FN1)
# src/basic: BBC BASIC programs as text, NAME.BBC on the disks
BBCSAMPLES = colours mandel menu paint phone sieve snake tune
$(B)/%.bbc: src/basic/%.bas tools/mkbbc.py | $(B)
	$(PYTHON) tools/mkbbc.py $< $@
ifeq ($(BBCBASIC),1)
BBCDEPS = $(B)/basic.com $(BBDIR)/bin/cpm/BBCBASIC.COM $(addprefix $(B)/,$(addsuffix .bbc,$(BBCSAMPLES)))
BBCFILES = --cpmfile BASIC.COM=$(B)/basic.com --cpmfile 5:BBCBASIC.COM/S=$(BBDIR)/bin/cpm/BBCBASIC.COM \
	$(foreach f,$(BBCSAMPLES),--cpmfile 5:$(call uc,$(f)).BBC=$(B)/$(f).bbc)
BBC3FILES = --cpmfile 5:BASIC.COM/S=$(B)/basic.com
endif
# the clock and its pictures (not on ZPM3's disk: it is full)
CLOCKFILES = --cpmfile 2:TWCLOCK.COM=$(B)/twclock.com --cpmfile 4:TWCLOCK.SCR=$(B)/twclock.scr
# the diagnostics disk's (the user: not on the others)
CKTESTS = ckhello ckwrite ckspeed ckcur ckbell ckmouse ckwboot cktop ckzap cklores cklend ckops ckui
# (REPORT.COM is on the diagnostics disk too, but not on the test disks)
DEMOS = twdemo ckterm ckhires tekdemo
DEMOFILES = $(foreach f,$(DEMOS),--cpmfile 6:$(call uc,$(f)).COM=$(B)/$(f).com) $(GSXFILES)
# GSXDRAW and CKGSX with our GSX and its driver, which are found in user 0 from everywhere (not on ZPM3's disk: it is full)
GSXFILES = --cpmfile 6:CKGSX.COM=$(B)/ckgsx.com --cpmfile 2:GSXDRAW.COM=$(B)/gsxdraw.com $(FTLFILES) --cpmfile GSX.SYS/S=$(B)/gsx.sys --cpmfile DDC128.PRL/S=$(B)/ddc128.prl $(TERMFILES)
# example pictures for GSXDRAW, beside it (not on ZPM3's disk, nor on the test disks, which have to leave room)
DRAWINGS = HOUSE HARBOUR C128 STAR SYSTEM STYLES SPACE CITY BALLOONS BUSINESS HAT WAVE
# more of them where there is room: CP/M 3's disk, the desktop disk
DRAWINGS3 = $(DRAWINGS) TRAIN DESERT TOUCAN CUBES PLAN
# the desktop disk's (AMIGA takes 4K, CP/M 3's disk has 2K)
DRAWINGS7 = $(DRAWINGS3) AMIGA
FTLFILES = $(foreach f,$(TRANSLATORS),--cpmfile 4:$(call uc,$(f)).FTD=$(B)/$(f).ftd) $(foreach f,$(SAVERS),--cpmfile 4:$(call uc,$(f)).FTS=$(B)/$(f).fts)
DRAWFILES = $(foreach f,$(DRAWINGS),--cpmfile 2:$(f).DRW=$(B)/$(f).DRW)
DRAWFILES3 = $(foreach f,$(DRAWINGS3),--cpmfile 2:$(f).DRW=$(B)/$(f).DRW)
# TERM: programs for other machines' screens (not on ZPM3's disk: full)
TERMFILES = --cpmfile TERM.COM=$(B)/term.com --cpmfile VT52.PRL/S=$(B)/vt52.prl --cpmfile ANSI.PRL/S=$(B)/ansi.prl --cpmfile TEK.PRL/S=$(B)/tek.prl
GSXDEPS = $(B)/term.com $(B)/vt52.prl $(B)/ansi.prl $(B)/tek.prl $(B)/ckgsx.com $(B)/gsxdraw.com $(TRANSLATORS:%=$(B)/%.ftd) $(SAVERS:%=$(B)/%.fts) $(B)/gsx.sys $(B)/ddc128.prl $(B)/ddc400.prl $(DRAWINGS7:%=$(B)/%.DRW)
$(DRAWINGS7:%=$(B)/%.DRW): $(B)/%.DRW: tools/mkdrw.py | $(B)
	$(PYTHON) tools/mkdrw.py $@
SYSFILES = --prg "CPM=$(B)/cpmprg.bin,1C01" --prg "BIOS8502=$(B)/bios8502.bin,$(B85_LOAD)" \
	--prg "CPM22.SYS=$(B)/cpm22.sys,$(INIT_ORG)" --cpm1581 \
	--cpmfile HELP.COM=$(B)/help.com --cpmfile HELP.HLP=$(HELPHLP) \
	--cpmfile README.TXT=$(B)/readme.txt \
	$(foreach f,$(DRIUTIL0),--cpmfile $(f)=$(DRIBIN)/$(f)) \
	--cpmfile MODE.COM=$(B)/mode.com --cpmfile FONT.COM=$(B)/font.com --cpmfile REU.COM=$(B)/reu.com --cpmfile REBOOT.COM=$(B)/reboot.com --cpmfile CLS.COM=$(B)/cls.com --cpmfile DUMP.COM=$(B)/dump.com --cpmfile XDIR.COM=$(B)/xdir.com --cpmfile VI.COM=$(B)/vi.com \
	--cpmfile SOUND.COM=$(B)/sound.com --cpmfile CBM.COM=$(B)/cbm.com --cpmfile NET.COM=$(B)/net.com --cpmfile TWWW.COM=$(B)/twww.com --cpmfile SCREEN.COM=$(B)/screen.com --cpmfile TWDESK.COM=$(B)/twdesk.com --cpmfile TWDESK.OVL/S=$(B)/twdesk.ovl --cpmfile OPEN.COM=$(B)/open.com --cpmfile COMPILE.COM=$(B)/compile.com --cpmfile SET.COM=$(B)/set.com --cpmfile SHOW.COM=$(B)/show.com --cpmfile DUP.COM=$(B)/dup.com --cpmfile SETUP.COM=$(B)/setup.com --cpmfile CONFIG.COM=$(B)/config.com --cpmfile 14:CONFIG.INI=$(B)/config.ini --cpmfile 14:DESKTOP.INI=$(B)/desktop.ini $(DATAFILES) \
	$(foreach f,$(ZSTOOLS),--cpmfile $(f)=$(ZSTDIR)/$(f)) \
	$(foreach f,$(DRIDEV),--cpmfile 1:$(f)=$(DRIBIN)/$(f)) \
	$(foreach f,$(DEVTOOLS),--cpmfile 1:$(notdir $(f))=$(f)) \
	--cpmfile 1:SAMPLE.ASM=src/help/sample.asm
ifeq ($(SAMARUX),1)
SYSFILES += --cpmfile 2:SX.COM=$(SXDIR)/SX.COM \
	$(foreach f,$(SXCMDS),--cpmfile 2:$(call uc,$(f)).X=$(SXDIR)/$(f).x) --cpmfile 2:SAMARUX.MAN=$(SXDIR)/samarux.man \
	--cpmfile 2:PROFILE.SX=src/samarux/profile.sx --cpmfile 2:PROFCPM.SX=src/samarux/profcpm.sx --cpmfile 2:FORTUNES.TXT=$(SXDIR)/fortunes.txt
endif
# the test disks are without these: the tests write 50K, and ZSDOS's disk is nearly full
# 640 x 400 for GSXDRAW's View menu: where 18K are free (not on ZSDOS's disk, nor CP/M 3's)
TALLFILE = $(if $(filter 1,$(ZSYS)),,--cpmfile DDC400.PRL/S=$(B)/ddc400.prl)
NOTTEST = $(FREEFILES) $(CLOCKFILES) $(DRAWFILES) $(TALLFILE)
SYSFILES += $(NOTTEST) $(DEMOFILES)
SYSDISK = --boot $(B)/loader.bin $(SYSFILES)
# the Z80 build's disk also gets ZSDOS's programs that need no clock
# (refs/zsystem/tools, docs/ZSDOS.md)
# DRI's development tools (tools/fetch-refs.sh): MAC with its Z80 macros, ZSID
DEVTOOLS = refs/macbin/MAC.COM refs/macbin/Z80.LIB refs/zsidbin/ZSID.COM \
	refs/drilink/RMAC.COM refs/drilink/LINK.COM refs/drilink/XREF.COM
# SamaruX 3.01 (tools/fetch-refs.sh), user 2: SX.COM with its external
# commands (.X; SX2.COM, all built in, leaves too little memory in our
# TPA: fortune and man hang). Only with SAMARUX = 1 (config.mk); who gives
# such a disk away gives its C source too (GPL): $(SXDIR)
SXVER = samarux-4ce8d5f812faa023cced0595b38e8970bd130340
SXDIR = refs/samarux/$(SXVER)
SXCMDS = $(basename $(notdir $(wildcard $(SXDIR)/*.x)))
$(B)/desktop.ini: $(B)/%.ini: src/help/%.ini | $(B)
	$(crlf) $< $@
# (built without the lights: not its line, MODE would say so at each boot)
$(B)/config.ini: src/help/config.ini $(CFG) | $(B)
	sed '$(if $(filter 0,$(LIGHTS)),s/^LIGHTS=/; &/)' $< > $@.tmp
	$(crlf) $@.tmp $@
# free programs (tools/fetch-refs.sh; all GPL: their source goes beside
# the image, images/free-src.zip): user 2 TE, CAL; user 3 games
TEDIR = refs/te/te-95d1d33be82513825bd7d455f0f5af06539a6b9f
KCDIR = refs/kcalc/KCalc-CPM-dd486707b43e14a4a7ded2f2c3b62a4c2b6bbe6c
CALDIR = refs/cpmcal/cpm-cal-62615a6b1fc05aeb181ba7001ff7bd441dba2333
CWDIR = refs/cwordle/cwordle-6a2a404fadc4337473f33d56021a00cf9657e543
# BBC BASIC (zlib licence): the author's program unchanged, started by our
# BASIC.COM (src/test/cpm/basic.z80); cpmtris (GPL v2+): changed for our
# screen and keys by tools/mktris.py
BBDIR = refs/bbcbasic/BBCZ80-1e932b5ad88e13edda54c785d0ce26ff6fa42089
$(B)/cpmtris.z80: tools/mktris.py $(wildcard refs/cpmtris/*.z) | $(B)
	$(PYTHON) tools/mktris.py $@
$(B)/cpmtris.p: $(B)/cpmtris.z80
	$(ASL) -q -L -OLIST $(B)/cpmtris.lst -o $@ $<
$(B)/cpmtris.com: $(B)/cpmtris.p
	$(P2BIN) -q -r '$$0100-$$' $< $@
# TWMINES, ours, took the place of Find That Mine! (2026-12-31)
MINESFILE = --cpmfile 3:TWMINES.COM=$(B)/twmines.com
# TWSOL, solitaire, and GSXPLOT, GPLOT with menus (2027-01-01), where there is room
SOLFILE = --cpmfile 3:TWSOL.COM=$(B)/twsol.com
GPFILES = --cpmfile 2:GSXPLOT.COM=$(B)/gsxplot.com --cpmfile META.PRL/S=$(B)/meta.prl --cpmfile 2:HILLS.PLT=$(B)/hills.plt --cpmfile 2:DAYS.DAT=$(B)/days.dat
# GPLOT, the small plotter, with an example (docs/GPLOT.md): on CP/M 3's disk and the desktop disk only, for the same reason
# more of them for the desktop disk, in the folder Pictures
PLOTS7 = hills.plt days.dat ripple.plt saddle.plt eggbox.plt bells.plt beats.plt spring.plt months.plt months.dat heart.plt heart.dat
$(addprefix $(B)/,$(PLOTS7)): $(B)/%: src/gplot/% | $(B)
	$(PYTHON) -c "import sys; d=open(sys.argv[1],'rb').read().replace(b'\n',b'\r\n'); open(sys.argv[2],'wb').write(d+b'\x1a')" $< $@
PLOTDEPS = $(B)/gplot.com $(B)/gplot.app $(B)/hills.plt $(B)/days.dat
PLOTFILES = --cpmfile 2:GPLOT.COM=$(B)/gplot.com --cpmfile 2:GPLOT.APP=$(B)/gplot.app --cpmfile 2:HILLS.PLT=$(B)/hills.plt --cpmfile 2:DAYS.DAT=$(B)/days.dat
crlf = $(PYTHON) -c "import sys; d=open(sys.argv[1],'rb').read().replace(b'\r',b'').replace(b'\n',b'\r\n'); open(sys.argv[2],'wb').write(d+b'\x1a')"
$(B)/te.txt: $(TEDIR)/README.MD | $(B)
	$(crlf) $< $@
$(B)/cal.txt: $(CALDIR)/CAL.TXT | $(B)
	$(crlf) $< $@
$(B)/cwordle.txt: $(CWDIR)/CWORDLE.TXT | $(B)
	$(crlf) $< $@
$(B)/gpl2.txt: $(TEDIR)/copying.txt | $(B)
	$(crlf) $< $@
$(B)/gpl3.txt: $(CWDIR)/COPYING | $(B)
	$(crlf) $< $@
FREEDEPS = $(TEDIR)/TE_C128.COM $(CALDIR)/cal.com $(CWDIR)/cwordle.com $(CWDIR)/cwordle.lst \
	$(BBCDEPS) $(B)/bloki.com $(B)/cpmtris.com $(B)/twmines.com $(B)/twsol.com $(B)/gsxplot.com $(B)/meta.prl $(B)/hills.plt $(B)/days.dat \
	$(addprefix $(B)/,te.app te.txt cal.txt cwordle.txt gpl2.txt gpl3.txt)
FREEFILES = --cpmfile 2:TE.COM=$(TEDIR)/TE_C128.COM --cpmfile 2:TE.TXT=$(B)/te.txt \
	--cpmfile 2:TE.APP=$(B)/te.app \
	--cpmfile 2:CAL.COM=$(CALDIR)/cal.com --cpmfile 2:CAL.TXT=$(B)/cal.txt \
	--cpmfile 2:COPYING.TXT=$(B)/gpl2.txt --cpmfile 2:GPL3.TXT=$(B)/gpl3.txt \
	$(BBCFILES) \
	--cpmfile 3:CPMTRIS.COM=$(B)/cpmtris.com \
	$(BLOKIFILE) $(if $(filter 1,$(ZSYS)),,$(MINESFILE))
# (40K: on CP/M 3's disk only. KCALC, as large, is on no disk since 2026-12-31; it is in images/free-src.zip)
CWFILES = --cpmfile 3:CWORDLE.COM=$(CWDIR)/cwordle.com \
	--cpmfile 3:CWORDLE.LST=$(CWDIR)/cwordle.lst --cpmfile 3:CWORDLE.TXT=$(B)/cwordle.txt
BLOKIFILE = --cpmfile 3:BLOKI.COM=$(B)/bloki.com
ZSTDIR = refs/zsystem/tools
ZSTOOLS = $(if $(filter 1,$(ZSYS)),COPY.COM ZXD.COM ZSCONFIG.COM FILEATTR.COM RELOG.COM)
ifeq ($(SAMARUX),1)
SXDEPS = $(SXDIR)/SX.COM $(SXDIR)/samarux.man src/samarux/profile.sx src/samarux/profcpm.sx $(SXDIR)/fortunes.txt
endif
# HELP.HLP without the topics of what is left out
HELPHLP = $(B)/help22.hlp
HELPON = $(if $(filter 1,$(BBCBASIC)),-o BBC)
$(B)/help22.hlp: src/help/help.hlp tools/mkhelp3.py $(CFG) | $(B)
	$(PYTHON) tools/mkhelp3.py $(HELPON) $(if $(filter 1,$(SAMARUX)),-o SX) $< $@
SYSDEPS = $(CFG) $(GSXDEPS) $(B)/open.com $(B)/compile.com $(B)/set.com $(B)/show.com $(B)/dup.com $(B)/ckhires.com $(B)/tekdemo.com $(B)/twdesk.ovl $(B)/bbs.lst $(FREEDEPS) $(ACCS) $(addprefix $(B)/,$(addsuffix .FN1,$(FN1SETS))) $(SXDEPS) $(DEVTOOLS) $(addprefix $(ZSTDIR)/,$(ZSTOOLS)) $(HELPHLP) src/help/sample.asm $(B)/readme.txt $(B)/config.ini $(B)/desktop.ini $(addprefix $(DRIBIN)/,$(DRIUTIL)) $(B)/loader.bin $(B)/bios8502.bin $(B)/cpmprg.bin $(B)/cpm22.sys $(CPMCOM) tools/mkd64.py

# the system disk: a CP/M 2.2 1581 disk (docs/STORAGE.md "1581")
$(B)/cpm22.d81: $(SYSDEPS)
	$(PYTHON) tools/mkd64.py $@ $(SYSDISK) --name "$(if $(filter 1,$(ZSYS)),ZSDOS,CPM22)"

# bdsc.d81: BDS C 1.60 (public domain; refs/bdsc) on a disk of its own (the
# user), which starts CP/M too: src/help/readmec.txt, docs/CLANG.md
BDS = refs/bdsc/bdsc160
CSAMPLES = hello guess wc sieve life snake mandel oops
$(B)/bdsc/CC.COM: tools/mkbdsc.py $(BDS)/CC.COM $(B)/z80run
	$(PYTHON) tools/mkbdsc.py $(BDS) $(B)/z80run $(B)/bdsc
$(B)/%.ctxt: src/c/% | $(B)
	$(crlf) $< $@
$(B)/open.z80: src/test/cpm/appfile.hz src/test/cpm/handover.hz
# descriptions of programs (docs/CONFIG.md ".APP files")
$(B)/%.app: src/app/%.app | $(B)
	$(crlf) $< $@
$(B)/readmec.txt: src/help/readmec.txt | $(B)
	$(crlf) $< $@
# C.COM: a menu around vi, as Turbo Pascal's (cide.inc), and its help
$(B)/cide.cp: src/test/cpm/vi.z80 src/test/cpm/cide.inc src/test/cpm/c128.inc src/test/cpm/cpm3.inc
$(B)/c.com: $(B)/cide.cp
	$(P2BIN) -q -l '$$00' -r '$$0100-$$' $< $@
$(B)/c.hlp: src/help/c.hlp | $(B)
	$(crlf) $< $@
CDISKDEPS = $(SYSDEPS) $(B)/c.com $(B)/c.hlp $(B)/bdsc/CC.COM $(B)/readmec.txt $(B)/c.sub.ctxt $(addprefix $(B)/,$(addsuffix .c.ctxt,$(CSAMPLES)))
CFILES = $(foreach f,CC CLINK,--cpmfile $(f).COM=$(B)/bdsc/$(f).COM) \
	$(foreach f,CC2.COM CLIB.COM C.CCC DEFF.CRL DEFF2.CRL work/STDIO.H,--cpmfile $(notdir $(f))=$(BDS)/$(f)) \
	--cpmfile C.COM=$(B)/c.com --cpmfile C.HLP=$(B)/c.hlp --cpmfile C.SUB=$(B)/c.sub.ctxt $(foreach f,$(CSAMPLES),--cpmfile $(call uc,$(f)).C=$(B)/$(f).c.ctxt)
# (user areas 1 and 2 as mkbdsc.py unpacked them: known only by then)
CSRCS = `cd $(B)/bdsc/sources && for f in *; do echo --cpmfile 1:$$f=$(B)/bdsc/sources/$$f; done` \
	`cd $(B)/bdsc/examples && for f in *; do echo --cpmfile 2:$$f=$(B)/bdsc/examples/$$f; done`
CDISK = --boot $(B)/loader.bin --prg "CPM=$(B)/cpmprg.bin,1C01" --prg "BIOS8502=$(B)/bios8502.bin,$(B85_LOAD)" \
	--prg "CPM22.SYS=$(B)/cpm22.sys,$(INIT_ORG)" --cpm1581 --cpmfile README.TXT=$(B)/readmec.txt \
	$(CFILES) \
	$(foreach f,PIP STAT SUBMIT XSUB,--cpmfile $(f).COM=$(DRIBIN)/$(f).COM) \
	$(foreach f,vi xdir mode cls reu cbm reboot dump config compile,--cpmfile $(call uc,$(f)).COM=$(B)/$(f).com) \
	--cpmfile 14:CONFIG.INI=$(B)/config.ini \
	$(CSRCS)
$(B)/bdsc.d81: $(CDISKDEPS)
	$(PYTHON) tools/mkd64.py $@ $(CDISK) --name "BDS C"
# its test: compile, link and run the samples; the mistakes in OOPS.C
$(B)/bdsctest.d81: $(CDISKDEPS)
	$(PYTHON) tools/mkd64.py $@ $(CDISK) --name "BDS C TEST" $(foreach f,HELLO SIEVE,--sub "CC $(f)" --sub "CLINK $(f)" --sub "$(f)") --sub "CC OOPS -X" --sub "NEVER"
$(B)/bdsctest.png: $(B)/bdsctest.d81 tools/vicetest.sh
	cp $< $(B)/bdsctest-run.d81
	X128=$(X128) tools/vicetest.sh $(B)/bdsctest-run.d81 $@ 300000000
	$(PYTHON) tests/check_bdsc.py $(B)/bdsctest-run.d81

# diag.d81: the test programs (the user: out of the way of those who use the others); it starts CP/M 2.2,
# and is as good a drive B: for CP/M 3. src/help/readmed.txt
$(B)/readmed.txt: src/help/readmed.txt | $(B)
	$(crlf) $< $@
$(B)/diag.d81: $(SYSDEPS) $(B)/report.com $(B)/readmed.txt $(wildcard src/gsx/graphs/*) $(addprefix $(B)/,$(addsuffix .com,$(CKTESTS) cktwin ckdraw) gsx.sys ddc128.prl ddc400.prl meta.prl ckgsx.com)
	$(PYTHON) tools/mkd64.py $@ --boot $(B)/loader.bin --prg "CPM=$(B)/cpmprg.bin,1C01" --prg "BIOS8502=$(B)/bios8502.bin,$(B85_LOAD)" \
	  --prg "CPM22.SYS=$(B)/cpm22.sys,$(INIT_ORG)" --cpm1581 --name DIAGNOSTICS --cpmfile README.TXT=$(B)/readmed.txt \
	  --cpmfile REPORT.COM=$(B)/report.com --cpmfile GSX.SYS/S=$(B)/gsx.sys --cpmfile DDC128.PRL/S=$(B)/ddc128.prl --cpmfile DDC400.PRL/S=$(B)/ddc400.prl --cpmfile META.PRL/S=$(B)/meta.prl --cpmfile CKGSX.COM=$(B)/ckgsx.com $(foreach f,$(CKTESTS) cktwin ckdraw,--cpmfile $(call uc,$(f)).COM=$(B)/$(f).com) \
	  $(foreach f,PIP STAT SUBMIT,--cpmfile $(f).COM=$(DRIBIN)/$(f).COM) \
	  $(foreach f,mode vi xdir reu cbm dump reboot config,--cpmfile $(call uc,$(f)).COM=$(B)/$(f).com) --cpmfile 14:CONFIG.INI=$(B)/config.ini \
	  $(foreach f,MEMORY SPEED DAYS,--cpmfile 2:$(f)=src/gsx/graphs/$(f))

# cpmtest.d81: the system disk plus test files and a $$$.SUB that the
# CCP runs at boot; `make shots` boots a copy (cpmtest-run.d81, which
# VICE writes to) and tests/check_cpmtest.py checks what was written.
# Without NOTTEST's programs: the tests write 50K
TESTSYS = $(subst $(NOTTEST),,$(SYSDISK))
CPMTEST = $(foreach f,$(CKTESTS),--cpmfile $(call uc,$(f)).COM/S=$(B)/$(f).com) \
	  --cpmfile TEST.TXT=src/test/cpm/test.txt \
	  --cpmfile FAR.TXT=src/test/cpm/far.txt@380 \
	  --sub CKZAP --sub CKLORES --sub DIR --sub "TYPE TEST.TXT" --sub "TYPE FAR.TXT" --sub CKHELLO \
	  --sub CKWRITE --sub CKLEND --sub "SAVE 1 X.COM" --sub "REN Y.COM=X.COM" --sub DIR \
	  --sub "ERA Y.COM" --sub DIR
$(B)/cpmtest.d81: $(SYSDEPS) src/test/cpm/test.txt src/test/cpm/far.txt $(B)/ckzap.com $(B)/cklores.com $(B)/ckhires.com $(B)/cklend.com $(B)/ckops.com $(B)/ckui.com
	$(PYTHON) tools/mkd64.py $@ $(TESTSYS) --name "CPM22 TEST" $(CPMTEST)

# utiltest.d81: HELP and DRI's programs, checked by tests/check_utiltest.py
# utiltest: in user 1 (our CCP reads $$$.SUB in user 0, so USER works
# in it, and runs PIP and HELP from user 0). ZCPR 1.0 (ZSYS) reads
# $$$.SUB in the current user area: there PIP copies ASM, LOAD and
# SAMPLE.ASM to user 0 first ([G1]: tools/zsys2asl.py CLOSU). UTILROOM
# makes room on the disk for what the test writes.
UTILROOM = --sub "ERA TW*.COM"
ifeq ($(ZSYS),1)
UTILSUB = --sub "PIP ASM.COM=ASM.COM[G1]" --sub "PIP LOAD.COM=LOAD.COM[G1V]" \
	  --sub "PIP SAMPLE.ASM=SAMPLE.ASM[G1]" \
	  --sub "ASM SAMPLE" --sub "LOAD SAMPLE" --sub SAMPLE --sub "HELP ASM"
UTILUSER = 0
else
UTILSUB = --sub "USER 1" --sub "ASM SAMPLE" --sub "LOAD SAMPLE" --sub SAMPLE \
	  --sub "PIP X1.TXT=SAMPLE.ASM" --sub "HELP ASM" --sub "USER 0"
UTILUSER = 1
endif
$(B)/utiltest.d81: $(SYSDEPS)
	$(PYTHON) tools/mkd64.py $@ $(TESTSYS) --name "CPM22 UTIL" \
	  $(UTILROOM) --sub HELP --sub "HELP PIP" --sub STAT --sub "PIP X.TXT=HELP.HLP[V]" \
	  $(UTILSUB)

$(B)/utiltest.png: $(B)/utiltest.d81 tools/vicetest.sh
	cp $< $(B)/utiltest-run.d81
	X128=$(X128) tools/vicetest.sh $(B)/utiltest-run.d81 $@ 300000000
	$(PYTHON) tests/check_utiltest.py $(B)/utiltest-run.d81 $(UTILUSER) $(HELPHLP)

# drivetest: a second 1581 as B: (device 9). drivetest-b.d81 is B:'s
# disk; PIP copies to it, then the drive changes inside $$$.SUB.
$(B)/drivetest.d81: $(SYSDEPS)
	$(PYTHON) tools/mkd64.py $@ $(TESTSYS) --name "CPM22 DRV" \
	  --sub "DIR B:" --sub "PIP B:=HELP.HLP[V]" --sub "B:" --sub DIR \
	  --sub "TYPE ONB.TXT" --sub "A:STAT B:*.*"

$(B)/drivetest-b.d81: src/test/cpm/onb.txt tools/mkd64.py
	$(PYTHON) tools/mkd64.py $@ --name "CPM22 B" --cpm1581 \
	  --cpmfile ONB.TXT=src/test/cpm/onb.txt

# cpm3disk: a CP/M 3 format 1581 disk (cpmimg format -3) as B:: our
# BIOS tells it from ours at login and uses CP/M 3's DPB and mapping
$(B)/cpm3disk.d81: $(SYSDEPS)
	$(PYTHON) tools/mkd64.py $@ $(TESTSYS) --name "CPM22 3DISK" \
	  --sub "DIR B:" --sub "TYPE B:ONB.TXT" --sub "PIP B:=HELP.HLP[V]" \
	  --sub "STAT B:*.*"

$(B)/cpm3disk-b.d81: src/test/cpm/onb.txt $(B)/cpmimg
	$(B)/cpmimg $@ format -3 "CPM3 1581"
	$(B)/cpmimg $@ put -t src/test/cpm/onb.txt=ONB.TXT

$(B)/cpm3disk.png: $(B)/cpm3disk.d81 $(B)/cpm3disk-b.d81 tools/vicetest.sh
	cp $(B)/cpm3disk.d81 $(B)/cpm3disk-run.d81
	cp $(B)/cpm3disk-b.d81 $(B)/cpm3disk-b-run.d81
	X128=$(X128) VICE_OPTS="-drive9type 1581 -9 $(abspath $(B)/cpm3disk-b-run.d81)" \
	  tools/vicetest.sh $(B)/cpm3disk-run.d81 $@ 250000000
	cd $(B) && ./cpmimg cpm3disk-b-run.d81 get HELP.HLP
	head -c $$(wc -c < $(HELPHLP)) $(B)/help.hlp | cmp - $(HELPHLP)

$(B)/drivetest.png: $(B)/drivetest.d81 $(B)/drivetest-b.d81 tools/vicetest.sh
	cp $(B)/drivetest.d81 $(B)/drivetest-run.d81
	cp $(B)/drivetest-b.d81 $(B)/drivetest-b-run.d81
	X128=$(X128) VICE_OPTS="-drive9type 1581 -9 $(abspath $(B)/drivetest-b-run.d81)" \
	  tools/vicetest.sh $(B)/drivetest-run.d81 $@ 250000000
	$(PYTHON) tests/check_cpmfile.py $(B)/drivetest-b-run.d81 \
	  HELP.HLP $(HELPHLP) ONB.TXT src/test/cpm/onb.txt

# swaptest: CKSWAP.COM waits while tools/vicetest-swap.py puts another
# disk in drive 9; then DIR, TYPE and PIP must see the new disk
$(B)/swaptest.d81: $(SYSDEPS) $(B)/ckswap.com
	$(PYTHON) tools/mkd64.py $@ --boot $(B)/loader.bin $(subst $(NOTTEST),,$(SYSFILES)) --name "CPM22 CKSWAP" \
	  --cpmfile CKSWAP.COM=$(B)/ckswap.com \
	  --sub "DIR B:" --sub CKSWAP --sub "DIR B:" --sub "TYPE B:TWO.TXT" \
	  --sub "PIP B:Z.TXT=SAMPLE.ASM[G1]" --sub "DIR B:"

$(B)/swaptest-2.d81: src/test/cpm/two.txt tools/mkd64.py
	$(PYTHON) tools/mkd64.py $@ --name "CPM22 B2" --cpm1581 \
	  --cpmfile TWO.TXT=src/test/cpm/two.txt

$(B)/swaptest.png: $(B)/swaptest.d81 $(B)/drivetest-b.d81 $(B)/swaptest-2.d81 tools/vicetest-swap.py
	cp $(B)/swaptest.d81 $(B)/swaptest-run.d81
	cp $(B)/drivetest-b.d81 $(B)/swaptest-1-run.d81
	cp $(B)/swaptest-2.d81 $(B)/swaptest-2-run.d81
	X128=$(X128) VICE_OPTS="-9 $(abspath $(B)/swaptest-1-run.d81)" \
	  $(PYTHON) tools/vicetest-swap.py $(B)/swaptest-run.d81 $@ \
	  $(B)/swaptest-2-run.d81 200000000
	$(PYTHON) tests/check_cpmfile.py $(B)/swaptest-2-run.d81 \
	  Z.TXT src/help/sample.asm TWO.TXT src/test/cpm/two.txt

# cpmrun.d81: the same without a boot sector, started by RUN"CPM"
$(B)/cpmrun.d81: $(SYSDEPS) src/test/cpm/test.txt src/test/cpm/far.txt $(B)/ckzap.com $(B)/cklores.com $(B)/ckhires.com $(B)/cklend.com $(B)/ckops.com $(B)/ckui.com
	$(PYTHON) tools/mkd64.py $@ $(subst $(NOTTEST),,$(SYSFILES)) --name "CPM22 RUN" $(CPMTEST)

# --- SDCPM, for the card of an SD2IEC: starts CP/M from a disk image there (docs/SD2IEC.md)
$(B)/sdcpm.prg: src/boot/sdcpm.s src/boot/jiffy.s src/boot/sdcpm.cfg | $(B)
	$(CA65) -t none -I src/boot -l $(B)/sdcpm.lst -o $(B)/sdcpm.o $<
	$(LD65) -C src/boot/sdcpm.cfg -o $@ $(B)/sdcpm.o

# --- jiffy.s, the serial bus by JiffyDOS's protocol (docs/SD2IEC.md): a trial in VICE; needs the user's 1581 ROM, $(JIFFY1581)
jiffytest: $(B)/jiffytest.png
$(B)/jiffytest.d81: src/test/jiffytest.s src/test/jiffytest.cfg src/boot/jiffy.s tools/mkd64.py | $(B)
	$(CA65) -I src/boot -o $(B)/jiffytest.o $<
	$(LD65) -C src/test/jiffytest.cfg -o $(B)/jiffytest.bin $(B)/jiffytest.o
	$(PYTHON) tools/mkd64.py $@ --prg "JT=$(B)/jiffytest.bin,1C01" --name JIFFYTEST
$(B)/jiffytest.png: $(B)/jiffytest.d81 tools/vicetest.sh
	VICE_OPTS='-dos1581 $(abspath $(JIFFY1581)) -keybuf run"jt"\n' X128=$(X128) tools/vicetest.sh $< $@ 60000000
.PHONY: jiffytest

# --- smoke test: 8502 boot sector + Z80 code, as a bootable .d81 (1581) ---
smoke: $(B)/smoke.d81

$(B)/z80hello.p: src/test/z80hello.z80 | $(B)
	$(ASL) -q -L -OLIST $(B)/z80hello.lst -o $@ $<

$(B)/z80hello.bin: $(B)/z80hello.p
	$(P2BIN) -q -l '$$00' -r '$$-$$' $< $@

$(B)/smoke.o: src/boot/smoke.s | $(B)
	$(CA65) -t none -l $(B)/smoke.lst -o $@ $<

$(B)/smoke-boot.bin: $(B)/smoke.o src/boot/boot.cfg
	$(LD65) -C src/boot/boot.cfg -o $@ $<

$(B)/smoke.d81: $(B)/smoke-boot.bin $(B)/z80hello.bin tools/mkd64.py
	$(PYTHON) tools/mkd64.py $@ --boot $(B)/smoke-boot.bin --extra $(B)/z80hello.bin --name "CPM22 SMOKE"

# --- VDC console test: the smoke boot sector + src/test/vdctest.z80 ---
# vdctest.d81 is built as config.mk's VDCATTR says, vdctest-attr.d81
# always with attributes, so both builds get tested.
VDCTESTS := $(B)/vdctest.d81 $(B)/vdctest-attr.d81
vdctest: $(VDCTESTS) $(B)/kbdtest.d81

$(B)/vdctest.p: src/test/vdctest.z80 src/bios/vdc.z80 $(CFG) | $(B)
	$(ASL) -q -L -OLIST $(B)/vdctest.lst -i src/bios -D VDCATTR=$(VDCATTR),LOWRES=$(LOWRES),MOUSE=$(MOUSE),JOYSTICK=$(JOYSTICK),SMOOTH=$(SMOOTH),PRINTER=$(PRINTER),RS232=$(RS232) -o $@ $<

$(B)/vdctest-attr.p: src/test/vdctest.z80 src/bios/vdc.z80 | $(B)
	$(ASL) -q -L -OLIST $(B)/vdctest-attr.lst -i src/bios -D VDCATTR=1 -o $@ $<

# kbdtest.d81: the keyboard driver test (src/test/kbdtest.z80), echoes
# keys; its boot sector (src/boot/kbdboot.s) reads CAPS LOCK for it
$(B)/kbdtest.p: src/test/kbdtest.z80 src/bios/vdc.z80 src/bios/kbd.z80 src/bios/kbscan.z80 src/bios/kbtab.z80 $(CFG) | $(B)
	$(ASL) -q -L -OLIST $(B)/kbdtest.lst -i src/bios -D VDCATTR=$(VDCATTR),LOWRES=$(LOWRES),MOUSE=$(MOUSE),JOYSTICK=$(JOYSTICK),SMOOTH=$(SMOOTH),PRINTER=$(PRINTER),RS232=$(RS232) -o $@ $<

$(B)/kbdtest.bin: $(B)/kbdtest.p
	$(P2BIN) -q -l '$$00' -r '$$-$$' $< $@

$(B)/kbdboot.o: src/boot/kbdboot.s | $(B)
	$(CA65) -t none -l $(B)/kbdboot.lst -o $@ $<

$(B)/kbdboot.bin: $(B)/kbdboot.o src/boot/boot.cfg
	$(LD65) -C src/boot/boot.cfg -o $@ $<

$(B)/kbdtest.d81: $(B)/kbdboot.bin $(B)/kbdtest.bin tools/mkd64.py
	$(PYTHON) tools/mkd64.py $@ --boot $(B)/kbdboot.bin --extra $(B)/kbdtest.bin --name "CPM22 KBDTEST"

$(VDCTESTS:.d81=.bin): $(B)/%.bin: $(B)/%.p
	$(P2BIN) -q -l '$$00' -r '$$-$$' $< $@

$(VDCTESTS): $(B)/%.d81: $(B)/smoke-boot.bin $(B)/%.bin tools/mkd64.py
	$(PYTHON) tools/mkd64.py $@ --boot $(B)/smoke-boot.bin --extra $(B)/$*.bin --name "CPM22 $*"

run-vdctest: $(B)/vdctest.d81
	$(X128) -80col -drive8type 1581 -8 $(abspath $<)

run-system: $(B)/cpm22.d81
	$(X128) -80col -drive8type 1581 -8 $(abspath $<)

run-kbdtest: $(B)/kbdtest.d81
	$(X128) -80col -drive8type 1581 -8 $(abspath $<)

# --- unattended runs: boot each image in x128 in the background (no
# focus), save its screen as build/*.png (tools/vicetest.sh)
CPM3DISK := disks/28may87-1.d64
SHOTS := $(B)/reutest.png $(B)/reuebr1.png $(B)/reuebr2.png $(B)/reuebr3.png $(B)/reuinst.png $(B)/reuinst3.png $(if $(wildcard $(CPM3DISK)),$(B)/reu3back.png)
SHOTS += $(B)/cpm3/onefile.png $(B)/cpm3/bdsctest.png $(B)/cpmtest.png $(B)/cpmrun.png $(B)/onefile.png $(B)/bdsctest.png $(B)/utiltest.png $(B)/drivetest.png $(B)/cpm3disk.png $(B)/swaptest.png $(B)/cpm22.png $(B)/config.png $(B)/smoke.png $(B)/vdctest.png $(B)/vdctest-attr.png
# with a JiffyDOS 1581 too, if its ROM is in roms/ (not in git: the ROM
# is not ours to publish)
JIFFY1581 := roms/JiffyDOS_1581.bin
ifneq ($(wildcard $(JIFFY1581)),)
SHOTS += $(B)/cpmtest-jiffy.png
endif
ifneq ($(BDSC),1)
SHOTS := $(filter-out %bdsctest.png $(B)/cpm3/onefile.png,$(SHOTS))
endif
shots: $(SHOTS) cpmtest-attr

# the CP/M test on the attribute build too (VDCATTR = 1, in $(B)/attr)
cpmtest-attr:
	$(MAKE) B=$(B)/attr VDCATTR=1 $(B)/attr/cpmtest.png

# config: a CONFIG.INI with an error in it, then MODE shows what it set;
# (look at the screenshot: line 7's error, 40 columns, yellow on blue)
$(B)/smooth.d81: $(SYSDEPS) $(B)/smooth.com
	$(PYTHON) tools/mkd64.py $@ $(SYSDISK) --cpmfile SMOOTH.COM=$(B)/smooth.com --name "CPM22 SMOOTH"
$(B)/config/config.ini: src/test/cpm/config.ini | $(B)
	mkdir -p $(B)/config
	$(crlf) $< $@
$(B)/config.d81: $(SYSDEPS) $(B)/config/config.ini
	$(PYTHON) tools/mkd64.py $@ $(subst CONFIG.INI=$(B)/config.ini,CONFIG.INI=$(B)/config/config.ini,$(SYSDISK)) --name "CPM22 CONFIG" --sub MODE

$(B)/%.png: $(B)/%.d81 tools/vicetest.sh
	X128=$(X128) tools/vicetest.sh $< $@

# make speed: console output speed, CKSPEED.COM (src/test/cpm/ckspeed.z80)
# at boot, on this CP/M (build/speed.png) and, if Commodore's CP/M 3
# boot disk of 28 May 87 is in disks/ (git-ignored; zimmers.net
# pub/cpm/sys/c128/system/28may87-1.d64.gz), on CP/M 3 in 80 columns
# (build/cpm3speed.png). The result is the last line on each screen.
# speed-attr: the same with config.mk's VDCATTR = 1 (colour, attributes),
# built in $(B)/attr, screen in $(B)/attr/speed.png
speed: $(B)/speed.png speed-attr $(if $(wildcard $(CPM3DISK)),$(B)/cpm3speed.png)

speed-attr:
	$(MAKE) B=$(B)/attr VDCATTR=1 $(B)/attr/speed.png

# zsys: the Z80 build, ZCPR 1.0 + ZSDOS 1.1 (docs/ZSYSTEM.md), in $(B)/zsys:
# its system disk $(B)/zsys/cpm22.d81; zsys-speed: CKSPEED on it
zsys:
	$(MAKE) B=$(B)/zsys ZSYS=1 $(B)/zsys/cpm22.d81 $(B)/zsys/cpmtest.d81 $(B)/zsys/utiltest.d81

zsys-speed:
	$(MAKE) B=$(B)/zsys ZSYS=1 $(B)/zsys/speed.png

$(B)/speed.d81: $(SYSDEPS)
	$(PYTHON) tools/mkd64.py $@ $(SYSDISK) --name "CPM22 CKSPEED" --cpmfile CKSPEED.COM=$(B)/ckspeed.com --sub CKSPEED

$(B)/speed.png: $(B)/speed.d81 tools/vicetest.sh
	X128=$(X128) tools/vicetest.sh $< $@ 150000000

# MODE.COM at boot, a few settings (looked at by hand, no check)
$(B)/modetest.d81: $(SYSDEPS)
	$(PYTHON) tools/mkd64.py $@ $(SYSDISK) --name "CPM22 MODE" \
	  --sub "MODE CO40 COLOR YELLOW,DBLUE CURSOR LINE STEADY" --sub MODE \
	  --sub "MODE FOO" --sub DIR

$(B)/modetest.png: $(B)/modetest.d81 tools/vicetest.sh
	X128=$(X128) tools/vicetest.sh $< $@ 120000000

# CKTERM.COM at boot: the console's features (looked at by hand, no check)
$(B)/term.d81: $(SYSDEPS)
	$(PYTHON) tools/mkd64.py $@ $(SYSDISK) --name "CPM22 CKTERM" --sub "USER 6" --sub CKTERM

$(B)/term.png: $(B)/term.d81 tools/vicetest.sh
	X128=$(X128) tools/vicetest.sh $< $@ 120000000

$(B)/cpm3speed.d64: $(CPM3DISK) $(B)/ckspeed.com tools/cpm3d64.py
	cp $(CPM3DISK) $@
	printf 'CKSPEED\r\n' > $(B)/profile.sub
	$(PYTHON) tools/cpm3d64.py $@ put CKSPEED.COM $(B)/ckspeed.com
	$(PYTHON) tools/cpm3d64.py $@ put PROFILE.SUB $(B)/profile.sub

$(B)/cpm3speed.png: $(B)/cpm3speed.d64 tools/vicetest.sh
	cp $< $(B)/cpm3speed-run.d64
	VICE_OPTS="-drive8type 1541" X128=$(X128) tools/vicetest.sh $(B)/cpm3speed-run.d64 $@ 600000000

# reutest: M: on an empty 512K REU (VICE saves it to reutest.reu): the
# BIOS formats it in CP/M 3's layout, PIP copies to it;
# tests/check_reu.py reads the files back out of the REU image
REUVICE = -reu -reusize 512 -reuimagerw -reuimage
$(B)/reutest.d81: $(SYSDEPS)
	$(PYTHON) tools/mkd64.py $@ $(SYSDISK) --name "CPM22 REU" --sub "STAT M:" \
	  --sub "PIP M:=SAMPLE.ASM[VG1]" --sub "PIP M:=HELP.HLP[V]" --sub "DIR M:"

$(B)/reutest.png: $(B)/reutest.d81 tools/vicetest.sh
	cp $< $(B)/reutest-run.d81
	head -c 524288 /dev/zero > $(B)/reutest.reu
	VICE_OPTS="$(REUVICE) $(abspath $(B)/reutest.reu)" X128=$(X128) \
	  tools/vicetest.sh $(B)/reutest-run.d81 $@ 200000000
	$(PYTHON) tests/check_reu.py $(B)/reutest.reu SAMPLE.ASM src/help/sample.asm \
	  HELP.HLP $(HELPHLP)

# reuebr1-3: REUs with an EBR (docs/STORAGE.md), every other page filled
# with its number, which must stay: 1 = 512K, XDOS in the top bank, no
# CPM (M: gets 448K); 2 = 2 MB, a CP/M 3 RAM disk at 0 and no CPM entry
# (kept, entered); 3 = 2 MB, CPM = 1 MB at 256K (our large format)
$(B)/reuebr.d81: $(SYSDEPS)
	$(PYTHON) tools/mkd64.py $@ $(SYSDISK) --name "CPM22 EBR" --sub "REU" \
	  --sub "PIP M:=TWDESK.COM[OV]" --sub "PIP M:=PIP.COM[OV]" --sub "DIR M:"
REUEBR1 = 512 XDOS=0700-07FE
REUEBR2 = 2048 XDOS=1F00-1FFE
REUEBR3 = 2048 XDOS=1F00-1FFE CPM=0400-13FF
REUEBR2F = SAMPLE.ASM src/help/sample.asm HELP.HLP $(HELPHLP)
$(B)/reuebr%.png: $(B)/reuebr.d81 $(B)/reutest.png tools/vicetest.sh
	cp $< $(B)/reuebr$*-run.d81
	rm -f $(B)/reuebr$*.reu.base
	$(if $(filter 2,$*),cp $(B)/reutest.reu $(B)/reuebr$*.reu.base)
	$(PYTHON) tests/check_reu.py --make $(B)/reuebr$*.reu $(REUEBR$*)
	VICE_OPTS="-reu -reusize $(firstword $(REUEBR$*)) -reuimagerw -reuimage $(abspath $(B)/reuebr$*.reu)" \
	  X128=$(X128) tools/vicetest.sh $(B)/reuebr$*-run.d81 $@ 200000000
	$(PYTHON) tests/check_reu.py --rest $(B)/reuebr$*.reu
	$(PYTHON) tests/check_reu.py $(B)/reuebr$*.reu TWDESK.COM $(B)/twdesk.com \
	  PIP.COM $(DRIBIN)/PIP.COM $(REUEBR$*F)

# reuinst: REU INSTALL, twice (the second time over the first), every
# file compared; then a cold boot, which starts on M:
$(B)/reuinst.d81: $(SYSDEPS)
	$(PYTHON) tools/mkd64.py $@ $(SYSDISK) --name "CPM22 INST" \
	  --sub "REU INSTALL" --sub "REU INSTALL"
$(B)/reuinst2.d81: $(SYSDEPS)
	$(PYTHON) tools/mkd64.py $@ $(SYSDISK) --name "CPM22 INST" \
	  --sub "REU" --sub "ERA HELP.*" --sub "PIP HERE.TXT=README.TXT"
$(B)/reuinst.png: $(B)/reuinst.d81 $(B)/reuinst2.d81 $(B)/cpmimg tools/vicetest.sh
	cp $< $(B)/reuinst-run.d81
	cp $(B)/reuinst2.d81 $(B)/reuinst2-run.d81
	head -c 524288 /dev/zero > $(B)/reuinst.reu
	VICE_OPTS="$(REUVICE) $(abspath $(B)/reuinst.reu)" X128=$(X128) \
	  tools/vicetest.sh $(B)/reuinst-run.d81 $@ 500000000
	$(PYTHON) tests/check_reu.py --installed $(B)/reuinst.reu $(B)/reuinst-run.d81
	VICE_OPTS="$(REUVICE) $(abspath $(B)/reuinst.reu)" X128=$(X128) \
	  tools/vicetest.sh $(B)/reuinst2-run.d81 $(B)/reuinst2.png 100000000
	$(PYTHON) tests/check_reu.py $(B)/reuinst.reu HERE.TXT $(B)/readme.txt

# reuinst3: REU INSTALL in an empty 2 MB REU: the BIOS makes M: 1024K
# (REUNEW), every file fits
$(B)/reuinst3.d81: $(SYSDEPS)
	$(PYTHON) tools/mkd64.py $@ $(SYSDISK) --name "CPM22 INST" --sub "REU INSTALL"
$(B)/reuinst3.png: $(B)/reuinst3.d81 $(B)/cpmimg tools/vicetest.sh
	cp $< $(B)/reuinst3-run.d81
	head -c 2097152 /dev/zero > $(B)/reuinst3.reu
	VICE_OPTS="-reu -reusize 2048 -reuimagerw -reuimage $(abspath $(B)/reuinst3.reu)" \
	  X128=$(X128) tools/vicetest.sh $(B)/reuinst3-run.d81 $@ 300000000
	$(PYTHON) tests/check_reu.py --installed-all $(B)/reuinst3.reu $(B)/reuinst3-run.d81

# reu3, reu3back (with CPM3DISK): that REU under Commodore's CP/M 3,
# which lists and types our files and writes one with PIP (DRI's 2.2
# PIP, put on a copy of its disk); then ours reads that file back
$(B)/reu3.d64: $(CPM3DISK) $(DRIBIN)/PIP.COM tools/cpm3d64.py
	cp $(CPM3DISK) $@
	printf 'DIR M:\r\nTYPE M:SAMPLE.ASM\r\nPIP M:KEYFIG.TXT=KEYFIG.HLP\r\nDIR M:\r\n' > $(B)/reu3.sub
	$(PYTHON) tools/cpm3d64.py $@ put PIP.COM $(DRIBIN)/PIP.COM
	$(PYTHON) tools/cpm3d64.py $@ put PROFILE.SUB $(B)/reu3.sub
	$(PYTHON) tools/cpm3d64.py $@ get KEYFIG.HLP $(B)/keyfig.hlp

$(B)/reu3.png: $(B)/reu3.d64 $(B)/reutest.png
	cp $(B)/reutest.reu $(B)/reu3.reu
	cp $< $(B)/reu3-run.d64
	VICE_OPTS="-drive8type 1541 $(REUVICE) $(abspath $(B)/reu3.reu)" X128=$(X128) \
	  tools/vicetest.sh $(B)/reu3-run.d64 $@ 300000000
	$(PYTHON) tests/check_reu.py $(B)/reu3.reu KEYFIG.TXT $(B)/keyfig.hlp \
	  SAMPLE.ASM src/help/sample.asm

$(B)/reu3back.d81: $(SYSDEPS)
	$(PYTHON) tools/mkd64.py $@ $(TESTSYS) --name "CPM22 REU3" --sub "DIR M:" \
	  --sub "PIP A:=M:KEYFIG.TXT[V]"

$(B)/reu3back.png: $(B)/reu3back.d81 $(B)/reu3.png
	cp $(B)/reu3.reu $(B)/reu3back.reu
	cp $< $(B)/reu3back-run.d81
	VICE_OPTS="$(REUVICE) $(abspath $(B)/reu3back.reu)" X128=$(X128) \
	  tools/vicetest.sh $(B)/reu3back-run.d81 $@ 200000000
	$(PYTHON) tests/check_cpmfile.py $(B)/reu3back-run.d81 KEYFIG.TXT $(B)/keyfig.hlp

# RUN"CPM" from BASIC, typed by VICE once BASIC is up
$(B)/cpmrun.png: $(B)/cpmrun.d81 tools/vicetest.sh
	cp $< $(B)/cpmrun-run.d81
	VICE_OPTS='-keybuf run"cpm"\n' X128=$(X128) tools/vicetest.sh $(B)/cpmrun-run.d81 $@ 400000000
	$(PYTHON) tests/check_cpmtest.py $(B)/cpmrun-run.d81 $(LOWRES)

# onefile: and from cpm22.prg, on a disk without the system's files (VICE's
# -autostart stops at BASIC's sign-on when a disk is in the drive)
$(B)/onefile.d81: $(SYSDEPS) $(B)/cpm22.prg src/test/cpm/test.txt src/test/cpm/far.txt $(B)/ckzap.com $(B)/cklores.com $(B)/ckhires.com $(B)/cklend.com $(B)/ckops.com $(B)/ckui.com
	tail -c +3 $(B)/cpm22.prg > $(B)/onefile.bin
	$(PYTHON) tools/mkd64.py $@ --prg "CPM=$(B)/onefile.bin,1C01" $(filter-out --prg "CPM=% "BIOS8502=% "CPM22.SYS=%,$(subst $(NOTTEST),,$(SYSFILES))) --name "CPM22 ONE" $(CPMTEST)
$(B)/onefile.png: $(B)/onefile.d81 tools/vicetest.sh
	cp $< $(B)/onefile-run.d81
	VICE_OPTS='-keybuf run"cpm"\n' X128=$(X128) tools/vicetest.sh $(B)/onefile-run.d81 $@ 400000000
	$(PYTHON) tests/check_cpmtest.py $(B)/onefile-run.d81 $(LOWRES)

# the CCP writes to the test disk: boot a copy, and give it time
$(B)/cpmtest.png: $(B)/cpmtest.d81 tools/vicetest.sh
	cp $< $(B)/cpmtest-run.d81
	X128=$(X128) tools/vicetest.sh $(B)/cpmtest-run.d81 $@ 400000000
	$(PYTHON) tests/check_cpmtest.py $(B)/cpmtest-run.d81 $(LOWRES)

# the same test with a JiffyDOS 1581 (below), if its ROM is in roms/
$(B)/cpmtest-jiffy.png: $(B)/cpmtest.d81 tools/vicetest.sh
	cp $< $(B)/cpmtest-jiffy.d81
	VICE_OPTS="-dos1581 $(abspath $(JIFFY1581))" X128=$(X128) tools/vicetest.sh $(B)/cpmtest-jiffy.d81 $@ 400000000
	$(PYTHON) tests/check_cpmtest.py $(B)/cpmtest-jiffy.d81 $(LOWRES)

# --- DRI CP/M 2.2 CCP and BDOS (sources from refs/cpm22) ---------------
cpm22: $(B)/ccp.bin $(B)/bdos.bin

refs/cpm22/ccp.asm refs/cpm22/bdos.asm:
	tools/fetch-refs.sh

# the CCP: through tools/ccppatch.py (user 0 fallback, no serial check)
$(B)/ccp.asm: refs/cpm22/ccp.asm tools/ccppatch.py | $(B)
	$(PYTHON) tools/ccppatch.py $< $@

# the BDOS: through tools/bdospatch.py (two short cuts; BDOSFAST=0: only the dotted ".cpu 8080", which this asl
# does not take, becomes a plain one)
$(B)/bdos.asm: refs/cpm22/bdos.asm tools/bdospatch.py $(CFG) | $(B)
	$(PYTHON) tools/bdospatch.py $< $@ $(BDOSFAST)

ifeq ($(ZSYS),1)
# the Z80 build (make zsys): ZCPR 1.0 and ZSDOS 1.1 from refs/zsystem in
# the CCP and BDOS slots, converted to asl by tools/zsys2asl.py
ZSRC = refs/zsystem
$(ZSRC)/zcpr/zcpr.asm $(ZSRC)/zsdos/zsdos.z80 $(ZSRC)/zsdos/zsdos.lib:
	tools/fetch-refs.sh

$(B)/zcpr.asm: $(ZSRC)/zcpr/zcpr.asm tools/zsys2asl.py $(CFG) | $(B)
	$(PYTHON) tools/zsys2asl.py zcpr $< $@ 0$(CCP_ORG)h

$(B)/zsdos.asm: $(ZSRC)/zsdos/zsdos.z80 $(ZSRC)/zsdos/zsdos.lib tools/zsys2asl.py $(CFG) | $(B)
	$(PYTHON) tools/zsys2asl.py zsdos $< $(ZSRC)/zsdos/zsdos.lib $@ 0$(BDOS_ORG)h

$(B)/ccp.p: $(B)/zcpr.asm
	$(ASL) -q -L -OLIST $(B)/ccp.lst -o $@ $<

$(B)/bdos.p: $(B)/zsdos.asm
	$(ASL) -q -L -OLIST $(B)/bdos.lst -o $@ $<

$(B)/ccp.bin: $(B)/ccp.p
	$(P2BIN) -q -l '$$00' -r '$$$(CCP_ORG)-$$$(CCP_END)' $< $@
else
$(B)/ccp.p: $(B)/ccp.asm $(CFG)
	$(ASL) -q -L -OLIST $(B)/ccp.lst -D origin=0$(CCP_ORG)h -o $@ $<

$(B)/ccp.bin: $(B)/ccp.p
	$(P2BIN) -q -l '$$00' -r '$$$(CCP_ORG)-$$$(CCP_END)' $< $@

$(B)/bdos.p: $(B)/bdos.asm $(CFG)
	$(ASL) -q -L -OLIST $(B)/bdos.lst -D origin=0$(BDOS_ORG)h -o $@ $<
endif

$(B)/bdos.bin: $(B)/bdos.p
	$(P2BIN) -q -l '$$00' -r '$$$(BDOS_ORG)-$$$(BDOS_END)' $< $@

# --- running and checking ----------------------------------------------
run: $(B)/smoke.d81
	$(X128) -80col -drive8type 1581 -8 $(abspath $<)

check-image: $(B)/smoke.d81
	$(C1541) -attach $< -dir

test: $(B)/z80run $(B)/cpm128 $(B)/cpm22.d81 $(B)/term.com $(B)/open.com $(B)/compile.com $(B)/set.com $(B)/show.com $(B)/ccp.bin $(B)/dup.com $(B)/bdos.bin $(B)/vi.com $(B)/c.com $(B)/twww.com $(B)/ddc128.prl $(B)/ddc400.prl $(B)/gsx.com
	$(PYTHON) -m unittest discover -s tests -v

# --- our banked CP/M 3 (docs/CPM3BIOS.md): build/cpm3/cpm3.d81 --------
# the BIOS (bios3.z80) assembled for 0 and for 100h, an .SPR of the two,
# DRI's GENCPM on the host (z80run -t), one file for the loader
B3 = $(B)/cpm3
C3DRI = refs/c128cpm/cpm
C3UTIL = refs/c128cpm/releases/cpmfast
# (without ED: VI is there, and the room was needed)
C3FILES = DIR TYPE ERASE RENAME PIP SETDEF SUBMIT DATE DEVICE GET PUT SAVE
# DRI's SET and SHOW, which ours hand over to
C3SETSHOW = --cpmfile DRISET.COM=$(C3UTIL)/SET.COM --cpmfile DRISHOW.COM=$(C3UTIL)/SHOW.COM
# our programs, as on the 2.2 disk
# (OPEN with the SYS attribute: DRI's CCP finds it from every user area then)
C3OURS = TWRUN MODE CLS FONT REU REBOOT SOUND XDIR CBM NET TWWW SCREEN VI TWDESK OPEN COMPILE SET SHOW DUP SETUP HELP DUMP
C3CONF = $(B)/config.com
cpm3: $(B3)/cpm3.d81 $(if $(filter 1,$(BDSC)),$(B3)/bdsc.d81)

$(B3):
	mkdir -p $@
$(B3)/bios0.p $(B3)/bios100.p: $(B3)/bios%.p: $(BIOSSRC) $(CFG) $(B)/buildno.inc | $(B3)
	$(ASL) -q -L -OLIST $(B3)/bios$*.lst -i src/bios -i $(B) -D ORG0=0$*h,VDCATTR=$(VDCATTR),REUNEW=$(REUNEW),LOWRES=$(LOWRES),MOUSE=$(MOUSE),JOYSTICK=$(JOYSTICK),SMOOTH=$(SMOOTH),PRINTER=$(PRINTER),RS232=$(RS232) -o $@ src/bios/bios3.z80
$(B3)/bios0.bin $(B3)/bios100.bin: $(B3)/bios%.bin: $(B3)/bios%.p
	$(P2BIN) -q -l '$$00' -r '$$$*-$$' $< $@
$(B3)/BNKBIOS3.SPR: $(B3)/bios0.bin $(B3)/bios100.bin tools/mkspr.py
	$(PYTHON) tools/mkspr.py $@ $(B3)/bios0.bin $(B3)/bios100.bin --listing $(B3)/bios0.lst
# GENCPM joins it with a BDOS: DRI's, or ZPM3's (same sizes),
# with our type-ahead fix
define gencpm3
	cp $(C3DRI)/gencpm.com $(@D)/GENCPM.COM
	$(PYTHON) tools/bdos3patch.py $(1)/bnkbdos3.spr $(@D)/BNKBDOS3.SPR
	cp $(1)/resbdos3.spr $(@D)/RESBDOS3.SPR
	$(PYTHON) tools/cpm3sys.py --dat $(2) $(@D)/GENCPM.DAT
	$(B)/z80run -t $(@D)/GENCPM.COM $(@D) AUTO
endef
$(B3)/CPM3.SYS: $(B3)/BNKBIOS3.SPR tools/bdos3patch.py src/bios/gencpm3.dat $(B)/z80run
	$(call gencpm3,$(C3DRI),src/bios/gencpm3.dat)
$(B3)/cpm3.prg: $(B3)/CPM3.SYS tools/cpm3sys.py $(CFG)
	$(PYTHON) tools/cpm3sys.py $< $@ $(BIOS3_ORG) 8800
$(B3)/bios8502.o: src/boot/bios8502.s src/boot/jiffy.s $(B)/drv1581.bin $(CFG) | $(B3)
	$(CA65) -t none --bin-include-dir $(B) -D DRVCODE=$(DRVCODE) -D CPM3=1 -D FD81PHYS=$(FD81PHYS) -D LIGHTS=$(LIGHTS) -D LIGHTM=$(LIGHTM) -D JIFFY=$(JIFFY) -D NOBURST=$(NOBURST) -D PRINTER=$(PRINTER) -D RS232=$(RS232) -D VDCTEST=0 -o $@ $<
$(B3)/bios8502.bin: $(B3)/bios8502.o src/boot/bios8502.cfg
	$(LD65) -C src/boot/bios8502.cfg -D __JIFORG__='$$3800' -D __B85ORG__='$$$(B85_ORG)' -o $@ $<
$(B3)/loader.o: src/boot/loader.s src/boot/startcpm.inc $(CFG) | $(B3)
	$(CA65) -t none -I src/boot -D CPM3=1 -D ZPM3=0 -D B85ORG='$$$(B85_ORG)' -D INITORG='$$$(BIOS3_ORG)' -D ZSYS=0 -o $@ $<
$(B3)/loader.bin: $(B3)/loader.o src/boot/boot.cfg
	$(LD65) -C src/boot/boot.cfg -o $@ $<
# cpm3.prg: all of it in one program, as cpm22.prg
$(B)/cpm3.prg: src/boot/onefile.s src/boot/startcpm.inc src/boot/onefile.cfg $(B3)/bios8502.bin $(B3)/cpm3.prg $(CFG)
	$(CA65) -t none -I src/boot --bin-include-dir $(B3) -D CPM3=1 -D B85ORG='$$$(B85_ORG)' -D B85LOAD='$$$(B85_LOAD)' -D INITORG='$$$(BIOS3_ORG)' -l $(B3)/onefile.lst -o $(B3)/onefile.o $<
	$(LD65) -C src/boot/onefile.cfg -o $@ $(B3)/onefile.o
C3CCP = --cpmfile CCP.COM=$(C3UTIL)/CCP.COM
C3NAME = CPM3
C3HELP = $(B3)/help.hlp
C3README = $(B3)/readme.txt
# (its licence with it; ZPM3's disk has no room for that and is given to nobody)
C3GAMES = $(BLOKIFILE) $(MINESFILE) $(SOLFILE)
C3DISK = --boot $(@D)/loader.bin --prg "BIOS8502=$(@D)/bios8502.bin,$(B85_LOAD)" --name "$(C3NAME)" --cpm1581 \
	--shared CPM3.SYS=$(@D)/cpm3.prg $(C3CCP) \
	$(foreach f,$(C3FILES),--cpmfile $(f).COM=$(C3UTIL)/$(f).COM) $(C3SETSHOW) \
	$(foreach f,$(filter-out CBM,$(C3OURS)),--cpmfile $(f).COM$(if $(filter OPEN,$(f)),/S)=$(B)/$(shell echo $(f) | tr A-Z a-z).com) --cpmfile CBM.COM=$(B)/cpm3/cbm.com \
	--cpmfile CONFIG.COM=$(C3CONF) --cpmfile README.TXT=$(C3README) \
	--cpmfile 14:CONFIG.INI=$(B)/config.ini --cpmfile 14:DESKTOP.INI=$(B)/desktop.ini --cpmfile HELP.HLP=$(C3HELP) \
	--cpmfile TWDESK.OVL/S=$(B)/twdesk.ovl $(DEMOFILES) $(DATAFILES) $(BBCFILES) $(C3GAMES)
$(B3)/cpm3.d81: ACCNAMES += memory
C3DEPS = $(CFG) $(B)/memory.acc $(PLOTDEPS) $(B)/gsxplot.com $(B)/meta.prl $(B)/twmines.com $(B)/twsol.com $(B)/gpl3.txt $(GSXDEPS) $(B)/open.com $(B)/compile.com $(B)/set.com $(B)/show.com $(B)/dup.com $(B)/ckhires.com $(B)/tekdemo.com $(B)/twdesk.ovl $(B)/bbs.lst $(B)/cpm3/cbm.com $(CPMCOM) $(ACCS) $(BBCDEPS) $(B)/config.ini $(B)/desktop.ini $(B3)/help.hlp $(B3)/readme.txt \
	$(foreach f,$(FN1SETS),$(B)/$(f).FN1) tools/mkd64.py
$(B3)/readme.txt: src/help/readme3.txt | $(B3)
	$(PYTHON) -c "import sys; d=open(sys.argv[1],'rb').read().replace(b'\n',b'\r\n'); open(sys.argv[2],'wb').write(d+b'\x1a')" $< $@
$(B3)/help.hlp: src/help/help.hlp src/help/help3.hlp tools/mkhelp3.py $(CFG) | $(B3)
	$(PYTHON) tools/mkhelp3.py $(HELPON) -o SX -o GP -o GSP -o SOL src/help/help.hlp src/help/help3.hlp $@
# CP/M 3's CBM.COM: the same program with an RSX, for CBM MOUNT
$(B3)/cbmrsx0.p $(B3)/cbmrsx100.p: $(B3)/cbmrsx%.p: src/test/cpm/cbmrsx.z80 | $(B3)
	$(ASL) -q -L -OLIST $(B3)/cbmrsx$*.lst -D ORG0=0$*h -o $@ $<
$(B3)/cbmrsx0.bin $(B3)/cbmrsx100.bin: $(B3)/cbmrsx%.bin: $(B3)/cbmrsx%.p
	$(P2BIN) -q -l '$$00' -r '$$$*-$$' $< $@
$(B3)/cbm.com: $(B)/cbm.com $(B3)/cbmrsx0.bin $(B3)/cbmrsx100.bin tools/mkrsx.py tools/mkspr.py
	$(PYTHON) tools/mkrsx.py $@ $(B)/cbm.com $(B3)/cbmrsx0.bin $(B3)/cbmrsx100.bin CBMDISK
$(B3)/cpm3.d81: $(B3)/cpm3.prg $(B3)/loader.bin $(B3)/bios8502.bin $(C3DEPS)
	$(PYTHON) tools/mkd64.py $@ $(C3DISK) $(BBC3FILES) $(CLOCKFILES) $(DRAWFILES3) $(PLOTFILES) --cpmfile 2:GSXPLOT.COM=$(B)/gsxplot.com --cpmfile META.PRL/S=$(B)/meta.prl

# the C disk that starts CP/M 3: C.COM and the compiler are the same files
C3BDS = DIR TYPE ERASE RENAME PIP SHOW SET SETDEF SUBMIT DEVICE
$(B3)/bdsc.d81: $(B3)/cbm.com $(B3)/cpm3.prg $(B3)/loader.bin $(B3)/bios8502.bin $(CDISKDEPS) $(C3CONF)
	$(PYTHON) tools/mkd64.py $@ --boot $(B3)/loader.bin --prg "BIOS8502=$(B3)/bios8502.bin,$(B85_LOAD)" --name "BDS C CPM3" --cpm1581 \
	--shared CPM3.SYS=$(B3)/cpm3.prg $(C3CCP) --cpmfile README.TXT=$(B)/readmec.txt $(CFILES) \
	$(foreach f,$(C3BDS),--cpmfile $(f).COM=$(C3UTIL)/$(f).COM) \
	$(foreach f,vi xdir mode cls reu reboot dump config compile,--cpmfile $(call uc,$(f)).COM=$(B)/$(f).com) --cpmfile CBM.COM=$(B3)/cbm.com \
	--cpmfile 14:CONFIG.INI=$(B)/config.ini $(CSRCS)
# and from cpm3.prg, on a disk of its own in drive 9 (it does not fit the
# spare tracks of a CP/M disk): RUN"CPM",U9
$(B3)/onefile9.d81: $(B)/cpm3.prg tools/mkd64.py
	tail -c +3 $(B)/cpm3.prg > $(B3)/onefile.bin
	$(PYTHON) tools/mkd64.py $@ --name "CPM3 ONE" --prg "CPM=$(B3)/onefile.bin,1C01"
$(B3)/onefile.png: $(B3)/onefile9.d81 $(B3)/bdsctest.d81 tools/vicetest.sh
	cp $(B3)/bdsctest.d81 $(B3)/onefile-run.d81
	printf 'no boot sector' | dd of=$(B3)/onefile-run.d81 conv=notrunc 2>/dev/null
	VICE_OPTS='-drive9type 1581 -9 $(abspath $(B3)/onefile9.d81) -keybuf run"cpm",u9\n' X128=$(X128) tools/vicetest.sh $(B3)/onefile-run.d81 $@ 400000000
	$(PYTHON) tests/check_bdsc.py $(B3)/onefile-run.d81
$(B3)/bdsctest.d81: $(B3)/bdsc.d81 $(B)/cpmimg
	cp $< $@
	printf 'CC HELLO\nCLINK HELLO\nHELLO\nCC SIEVE\nCLINK SIEVE\nSIEVE\nCC OOPS\n' > $(B3)/profile.sub
	$(B)/cpmimg $@ put -t $(B3)/profile.sub
$(B3)/bdsctest.png: $(B3)/bdsctest.d81 tools/vicetest.sh
	X128=$(X128) tools/vicetest.sh $< $@ 300000000
	$(PYTHON) tests/check_bdsc.py $<

# make zpm3: the same disk with ZPM3 (Simeon Cran's Z80 BDOS) for DRI's
# BDOS and ZCCP for its CCP: build/zpm3/zpm3.d81. refs/zpm3, refs/zccp from tools/fetch-refs.sh; its
# terms: passed on only as found, so this image stays local
# Its data buffer must not be in common memory (ALTBNKS): ZPM3 then reads
# with a wild byte count (docs/CPM3BIOS.md). So the BIOS is a page higher.
ZPM3_ORG = F800
.PHONY: zpm3
zpm3: $(B)/zpm3/zpm3.d81
# its sign-on: the same BIOS and CONFIG.COM (which prints it again after a
# new screen mode), with ZPM3's name in the text (same length)
define ZPMSIGN
import re, sys
d = open(sys.argv[1], 'rb').read()
o = b'CP/M 3 for the Commodore 128'
n = b'ZPM3 for the Commodore 128'
assert d.count(o) == 1, 'the sign-on'
d = re.sub(re.escape(o) + rb'([^\0$$]*[\0$$])', lambda m: n + m[1] + bytes(len(o) - len(n)), d)
open(sys.argv[2], 'wb').write(d)
endef
export ZPMSIGN
$(B)/zpm3/config.com: $(B)/config.com
	mkdir -p $(@D)
	$(PYTHON) -c "$$ZPMSIGN" $< $@
$(B)/zpm3/CPM3.SYS: $(B3)/BNKBIOS3.SPR tools/bdos3patch.py refs/zpm3/bnkbdos3.spr refs/zpm3/resbdos3.spr src/bios/gencpm3.dat $(B)/z80run
	mkdir -p $(@D)
	$(PYTHON) -c "$$ZPMSIGN" $< $(@D)/BNKBIOS3.SPR
	sed 's/^ALTBNKS\([AB]\) = N/ALTBNKS\1 = Y/' src/bios/gencpm3.dat > $(@D)/gencpm.txt
	$(call gencpm3,refs/zpm3,$(@D)/gencpm.txt)
$(B)/zpm3/loader.o: src/boot/loader.s src/boot/startcpm.inc $(CFG)
	mkdir -p $(@D)
	$(CA65) -t none -I src/boot -D CPM3=1 -D ZPM3=1 -D B85ORG='$$$(B85_ORG)' -D INITORG='$$$(ZPM3_ORG)' -D ZSYS=0 -o $@ $<
$(B)/zpm3/bios8502.o: src/boot/bios8502.s src/boot/jiffy.s $(B)/drv1581.bin $(CFG)
	mkdir -p $(@D)
	$(CA65) -t none --bin-include-dir $(B) -D DRVCODE=$(DRVCODE) -D CPM3=1 -D ZPM3=1 -D FD81PHYS=$(FD81PHYS) -D LIGHTS=$(LIGHTS) -D LIGHTM=$(LIGHTM) -D JIFFY=$(JIFFY) -D NOBURST=$(NOBURST) -D PRINTER=$(PRINTER) -D RS232=$(RS232) -D VDCTEST=0 -o $@ $<
$(B)/zpm3/bios8502.bin: $(B)/zpm3/bios8502.o src/boot/bios8502.cfg
	$(LD65) -C src/boot/bios8502.cfg -D __JIFORG__='$$3800' -D __B85ORG__='$$$(B85_ORG)' -o $@ $<
$(B)/zpm3/loader.bin: $(B)/zpm3/loader.o src/boot/boot.cfg
	$(LD65) -C src/boot/boot.cfg -o $@ $<
$(B)/zpm3/cpm3.prg: $(B)/zpm3/CPM3.SYS tools/cpm3sys.py
	$(PYTHON) tools/cpm3sys.py $< $@ $(ZPM3_ORG) 8800
# (the disk is full: only the demo people look at)
$(B)/zpm3/zpm3.d81: DEMOS = ckterm
$(B)/zpm3/zpm3.d81: C3NAME = ZPM3
# (full: without SETDEF, as ZPM3 has its own path, PUZZLE.ACC, MINES.ACC; and without BBC BASIC and its samples, the user)
$(B)/zpm3/zpm3.d81: C3FILES := $(filter-out SETDEF,$(C3FILES))
$(B)/zpm3/zpm3.d81: GSXFILES :=
$(B)/zpm3/zpm3.d81: C3OURS := $(filter-out TWWW DUP,$(C3OURS))
$(B)/zpm3/zpm3.d81: ACCNAMES := $(filter-out puzzle mines,$(ACCNAMES))
$(B)/zpm3/zpm3.d81: BBCFILES :=
$(B)/zpm3/zpm3.d81: C3GAMES = $(BLOKIFILE) $(MINESFILE)
$(B)/zpm3/zpm3.d81: C3HELP = $(B)/zpm3/help.hlp
$(B)/zpm3/zpm3.d81: C3README = $(B)/zpm3/readme.txt
$(B)/zpm3/readme.txt: $(B3)/readme.txt
	mkdir -p $(@D)
	LC_ALL=C sed 's/5 BBC BASIC (the command BASIC), //' $< > $@
$(B)/zpm3/help.hlp: src/help/help.hlp src/help/help3.hlp tools/mkhelp3.py $(CFG)
	mkdir -p $(@D)
	$(PYTHON) tools/mkhelp3.py -o SX src/help/help.hlp src/help/help3.hlp $@
$(B)/zpm3/zpm3.d81: C3CONF = $(B)/zpm3/config.com
$(B)/zpm3/zpm3.d81: C3CCP = --cpmfile CCP.COM=refs/zccp/ccp.com \
	--cpmfile ZINSTAL.ZPM=refs/zccp/zinstal.zpm \
	--cpmfile STARTZPM.COM=refs/zccp/startzpm.com \
	$(foreach f,loadseg rsxdir diskinfo,--cpmfile 15:$(call uc,$(f)).COM=refs/zccp/$(f).com) \
	$(foreach f,$(ZTOOLS),--cpmfile 15:$(call uc,$(f)).COM=$(B)/zpm3/$(f).com) \
	--cpmfile 15:TCAP.Z3T=$(B)/zpm3/tcap.z3t \
	$(foreach u,10 14 15,$(foreach f,$(filter-out TCAP.Z3T,$(notdir $(wildcard refs/zutils/u$(u)/*))),--cpmfile $(u):$(call uc,$(f))=refs/zutils/u$(u)/$(f)))
# the Z-System's programs in user 15, their help in 10, settings in 14, as
# on RomWBW's disk: STARTZPM sets the path (this user, A15, A0), loads the
# directory names and our terminal description (tools/mktcap.py)
ZTOOLS = autotog clrhist setz3
$(addprefix $(B)/zpm3/,$(addsuffix .com,$(ZTOOLS))): $(B)/zpm3/%.com: refs/zutils/ZPM3/%.z80
	mkdir -p $(@D)
	(printf '\tcpu z80\n\torg 100h\n'; tr -d '\r\032' < $<) > $(@D)/$*.asm
	$(ASL) -q -o $(@D)/$*.p $(@D)/$*.asm
	$(P2BIN) -q -l '$$00' -r '$$100-$$' $(@D)/$*.p $@
$(B)/zpm3/tcap.z3t: tools/mktcap.py
	mkdir -p $(@D)
	$(PYTHON) tools/mktcap.py $@
$(B)/zpm3/zpm3.d81: $(B)/zpm3/cpm3.prg $(B)/zpm3/loader.bin $(B)/zpm3/bios8502.bin $(B)/zpm3/config.com $(B)/zpm3/help.hlp $(B)/zpm3/readme.txt $(C3DEPS) refs/zccp/ccp.com \
	$(addprefix $(B)/zpm3/,$(addsuffix .com,$(ZTOOLS)) tcap.z3t)
	$(PYTHON) tools/mkd64.py $@ $(C3DISK)

# make desktop: a disk to be used with the mouse, starting in TWDESK (the user, 2026-12-31): build/desktop/desktop.d81.
# On our CP/M 3 since 2027-01-01 (the user; ZPM3 before, which could not be given away); TWDESK is the shell itself (deskccp.inc), DRI's CCP
# for a prompt. User area 0 shows folders, README and SETUP: the rest there has the SYS attribute, which DRI's CCP wants
# anyway to find a program from another area. src/help/configdt.ini, desktpdt.ini: settings, names, icons on the desktop.
DT = $(B)/desktop
DTUTIL = DIR TYPE ERASE RENAME PIP DATE SUBMIT
DTOURS = TWRUN MODE CLS FONT REU REBOOT SOUND XDIR NET SCREEN VI TWDESK OPEN SET SHOW DUP HELP
.PHONY: desktop
# (make desktop DTDISK=...: another file, when VICE has that one)
DTDISK = $(DT)/desktop.d81
desktop: $(DTDISK)
$(DT)/configdt.ini $(DT)/desktpdt.ini $(DT)/readmedt.txt: $(DT)/%: src/help/%
	mkdir -p $(@D)
	$(crlf) $< $@
$(DT)/helpdt.hlp: src/help/help.hlp src/help/help3.hlp tools/mkhelp3.py $(CFG)
	mkdir -p $(@D)
	$(PYTHON) tools/mkhelp3.py -o SX -o GSP -o SOL -o BBC src/help/help.hlp src/help/help3.hlp $@
# its CCP.COM: TWDESK is the shell (deskccp.inc), DRI's CCP comes when a prompt is wanted
# TWDESK.COM, its start, is behind the shell: the BIOS keeps CCP.COM in memory, 4K at most
$(DT)/deskccp.com: src/test/cpm/twrun.z80 src/test/cpm/deskccp.inc $(B)/twdesk.com
	mkdir -p $(@D)
	$(ASL) -q -L -OLIST $(DT)/deskccp.lst -i src/test/cpm -D SHELL=1 -o $(DT)/deskccp.p $<
	$(P2BIN) -q -l '$$00' -r '$$0100-$$' $(DT)/deskccp.p $(DT)/deskccp.bin
	cat $(DT)/deskccp.bin $(B)/twdesk.com > $@
	test `wc -c < $@` -le 4096
$(DTDISK): ACCNAMES += memory
$(DTDISK): $(DT)/deskccp.com $(B3)/cpm3.prg $(B3)/loader.bin $(B3)/bios8502.bin $(C3CONF) $(DT)/helpdt.hlp $(B)/ddc400.prl $(C3DEPS) \
	$(DT)/configdt.ini $(DT)/desktpdt.ini $(DT)/readmedt.txt $(B)/twclock.com $(B)/twclock.scr $(FREEDEPS) $(B)/reuinst.app $(addprefix $(B)/,$(PLOTS7))
	$(PYTHON) tools/mkd64.py $@ --boot $(B3)/loader.bin --prg "BIOS8502=$(B3)/bios8502.bin,$(B85_LOAD)" --name "DESKTOP" --cpm1581 \
	--shared CPM3.SYS=$(B3)/cpm3.prg --cpmfile CCP.COM/S=$(DT)/deskccp.com --cpmfile DRICCP.COM/S=$(C3UTIL)/CCP.COM \
	$(foreach f,$(DTUTIL),--cpmfile $(f).COM/S=$(C3UTIL)/$(f).COM) \
	$(foreach f,$(DTOURS),--cpmfile $(f).COM/S=$(B)/$(shell echo $(f) | tr A-Z a-z).com) --cpmfile CBM.COM/S=$(B3)/cbm.com \
	--cpmfile TWDESK.OVL/S=$(B)/twdesk.ovl --cpmfile CONFIG.COM/S=$(C3CONF) --cpmfile HELP.HLP/S=$(DT)/helpdt.hlp \
	--cpmfile GSX.SYS/S=$(B)/gsx.sys --cpmfile DDC128.PRL/S=$(B)/ddc128.prl $(subst TERM.COM=,TERM.COM/S=,$(TERMFILES)) \
	--cpmfile SETUP.COM=$(B)/setup.com --cpmfile README.TXT=$(DT)/readmedt.txt \
	--cpmfile DDC400.PRL/S=$(B)/ddc400.prl --cpmfile 2:GSXDRAW.COM=$(B)/gsxdraw.com $(FTLFILES) --cpmfile 2:TWWW.COM=$(B)/twww.com $(CLOCKFILES) \
	--cpmfile 3:CPMTRIS.COM=$(B)/cpmtris.com $(BLOKIFILE) $(MINESFILE) $(SOLFILE) --cpmfile 2:GSXPLOT.COM=$(B)/gsxplot.com --cpmfile META.PRL/S=$(B)/meta.prl --cpmfile REUINST.APP=$(B)/reuinst.app --cpmfile 3:GPL3.TXT=$(B)/gpl3.txt \
	$(DATAFILES) $(patsubst BASIC.COM=%,BASIC.COM/S=%,$(BBCFILES)) \
	$(foreach f,$(DEMOS) ckgsx,--cpmfile 6:$(call uc,$(f)).COM=$(B)/$(f).com) \
	$(foreach f,$(DRAWINGS7),--cpmfile 7:$(f).DRW=$(B)/$(f).DRW) \
	$(foreach f,$(PLOTS7),--cpmfile 7:$(call uc,$(f))=$(B)/$(f)) \
	--cpmfile 14:CONFIG.INI=$(DT)/configdt.ini --cpmfile 14:DESKTOP.INI=$(DT)/desktpdt.ini

# Commodore's CP/M 3 built on the host by DRI's tools, against the
# released one: proves the tools for our own CP/M 3 (docs/CPM3BIOS.md)
cpm3ref: $(B)/z80run $(B)/cpmimg
	$(PYTHON) tools/cpm3ref.py $(B)/z80run $(B)/cpmimg $(B)/cpm3ref

# what make can build again goes; films, trials and disks somebody has used stay
KEPT = video kokoro pcdisk-trial line8502 *used*.d81 *user*.d81 *open*.d81
clean:
	@[ ! -d $(B) ] || find $(B) -mindepth 1 -maxdepth 1 $(foreach k,$(KEPT),! -name '$(k)') -exec rm -rf {} +
	@[ ! -d $(B) ] || rmdir $(B) 2> /dev/null || { echo "kept in $(B)/, as make cannot build it again:"; du -sh $(B)/* ; }

distclean: clean
	rm -rf refs tools/bin tools/asl-src

# make print-VAR: show a variable (for scripts and debugging)
print-%:
	@echo $($*)
