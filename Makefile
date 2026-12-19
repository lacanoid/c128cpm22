# CP/M 2.2 for the Commodore 128 - build
#
#   make tools     build/install the toolchain (tools/bootstrap.sh)
#   make refs      fetch the reference sources into refs/ (pinned commits)
#   make           BIOS, system disk, smoke and console/keyboard test images
#   make system    the bootable CP/M disk: build/cpm22.d81 (needs refs)
#   make cpm22     DRI CCP and BDOS at this system's addresses (needs refs)
#   make run       boot the smoke test image in VICE (x128)
#   make run-system    boot CP/M (build/cpm22.d81)
#   make run-vdctest   boot the VDC console test (build/vdctest.d81)
#   make shots     boot the test images unattended, in the background,
#                  and save their screens as build/*.png
#   make test      host-side tests (Python, standard library only)
#   make clean     remove build/
#
# Tools can be overridden: make ASL=/opt/asl/bin/asl X128=/Applications/...

include config.mk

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

.PHONY: speed all tools refs lint system smoke vdctest cpm22 run run-system run-vdctest run-kbdtest shots check-image test clean distclean

all: lint system smoke vdctest

tools:
	tools/bootstrap.sh

refs:
	tools/fetch-refs.sh

$(B):
	mkdir -p $(B)

# --- BIOS (src/bios/bios.z80): resident part + cold-boot part ---------
BIOSSRC := $(wildcard src/bios/*.z80)
lint: $(B)/bios.p

$(B)/bios.p: $(BIOSSRC) config.mk | $(B)
	$(ASL) -q -L -OLIST $(B)/bios.lst -i src/bios -D BIOSORG=0$(BIOS_ORG)h,INITORG=0$(INIT_ORG)h,CCPORG=0$(CCP_ORG)h,BDOSORG=0$(BDOS_ORG)h,VDCATTR=$(VDCATTR),NHDPART=$(NHDPART) -o $@ src/bios/bios.z80
	@echo "lint OK: $(B)/bios.lst"

# --- the system disk: loader + BIOS8502 boot sectors, CPM22.SYS -------
# CPM22.SYS = cold-boot part (INIT_ORG..INIT_END), CCP, BDOS, resident BIOS
system: $(B)/cpm22.d81 $(B)/cpmtest.d81 $(B)/cpmrun.d81 $(B)/utiltest.d81

$(B)/bios-init.bin: $(B)/bios.p
	$(P2BIN) -l '$$00' -r '$$$(INIT_ORG)-$$$(INIT_END)' $< $@

$(B)/bios-res.bin: $(B)/bios.p
	$(P2BIN) -l '$$00' -r '$$$(BIOS_ORG)-$$' $< $@

$(B)/cpm22.sys: $(B)/bios-init.bin $(B)/ccp.bin $(B)/bdos.bin $(B)/bios-res.bin
	cat $^ > $@

$(B)/loader.o: src/boot/loader.s src/boot/startcpm.inc config.mk | $(B)
	$(CA65) -t none -I src/boot -D B85ORG='$$$(B85_ORG)' -D INITORG='$$$(INIT_ORG)' -l $(B)/loader.lst -o $@ $<

# CPM: the same as a program, LOAD"CPM",8 and RUN (src/boot/cpmprg.s)
$(B)/cpmprg.o: src/boot/cpmprg.s src/boot/startcpm.inc $(B)/bios8502.bin config.mk | $(B)
	$(CA65) -t none -I src/boot --bin-include-dir $(B) -D B85ORG='$$$(B85_ORG)' -D INITORG='$$$(INIT_ORG)' -l $(B)/cpmprg.lst -o $@ $<

$(B)/cpmprg.bin: $(B)/cpmprg.o src/boot/cpmprg.cfg
	$(LD65) -C src/boot/cpmprg.cfg -o $@ $<

$(B)/loader.bin: $(B)/loader.o src/boot/boot.cfg
	$(LD65) -C src/boot/boot.cfg -o $@ $<

$(B)/bios8502.o: src/boot/bios8502.s config.mk | $(B)
	$(CA65) -t none -l $(B)/bios8502.lst -o $@ $<

$(B)/bios8502.bin: $(B)/bios8502.o src/boot/bios8502.cfg config.mk
	$(LD65) -C src/boot/bios8502.cfg -D __B85ORG__='$$$(B85_ORG)' -o $@ $<

# DRI's CP/M 2.2 programs for the system disk (make refs: refs/cpm22bin)
DRIBIN  := refs/cpm22bin
DRIUTIL := PIP.COM STAT.COM ED.COM ASM.COM LOAD.COM DDT.COM SUBMIT.COM \
	   XSUB.COM DUMP.COM
# (not the zip's DUMP.ASM: a record of it is lost, all E5h; SAMPLE.ASM
# is the ASM example instead)

# CP/M test programs (src/test/cpm/*.z80), assembled at 0100h
CPMCOM := $(B)/hello.com $(B)/wrtest.com $(B)/speed.com $(B)/help.com
$(B)/%.cp: src/test/cpm/%.z80 | $(B)
	$(ASL) -q -L -OLIST $(B)/$*.lst -o $@ $<

$(B)/%.com: $(B)/%.cp
	$(P2BIN) -l '$$00' -r '$$0100-$$' $< $@

SYSFILES = --prg "CPM=$(B)/cpmprg.bin,1C01" \
	--prg "CPM22.SYS=$(B)/cpm22.sys,$(INIT_ORG)" --cpm1581 \
	--cpmfile HELLO.COM=$(B)/hello.com --cpmfile WRTEST.COM=$(B)/wrtest.com \
	--cpmfile SPEED.COM=$(B)/speed.com \
	--cpmfile HELP.COM=$(B)/help.com --cpmfile HELP.HLP=src/help/help.hlp \
	--cpmfile SAMPLE.ASM=src/help/sample.asm \
	$(foreach f,$(DRIUTIL),--cpmfile $(f)=$(DRIBIN)/$(f))
SYSDISK = --boot $(B)/loader.bin --extra $(B)/bios8502.bin $(SYSFILES)
SYSDEPS = src/help/help.hlp src/help/sample.asm $(addprefix $(DRIBIN)/,$(DRIUTIL)) $(B)/loader.bin $(B)/bios8502.bin $(B)/cpmprg.bin $(B)/cpm22.sys $(CPMCOM) tools/mkd64.py

# the system disk: a CP/M 2.2 1581 disk (docs/STORAGE.md "1581")
$(B)/cpm22.d81: $(SYSDEPS)
	$(PYTHON) tools/mkd64.py $@ $(SYSDISK) --name "CPM22"

# cpmtest.d81: the system disk plus test files and a $$$.SUB that the
# CCP runs at boot; `make shots` boots a copy (cpmtest-run.d81, which
# VICE writes to) and tests/check_cpmtest.py checks what was written
CPMTEST = --cpmfile TEST.TXT=src/test/cpm/test.txt \
	  --cpmfile FAR.TXT=src/test/cpm/far.txt@380 \
	  --sub DIR --sub "TYPE TEST.TXT" --sub "TYPE FAR.TXT" --sub HELLO \
	  --sub WRTEST --sub "SAVE 1 X.COM" --sub "REN Y.COM=X.COM" --sub DIR \
	  --sub "ERA Y.COM" --sub DIR
$(B)/cpmtest.d81: $(SYSDEPS) src/test/cpm/test.txt src/test/cpm/far.txt
	$(PYTHON) tools/mkd64.py $@ $(SYSDISK) --name "CPM22 TEST" $(CPMTEST)

# utiltest.d81: HELP and DRI's programs, checked by tests/check_utiltest.py
$(B)/utiltest.d81: $(SYSDEPS)
	$(PYTHON) tools/mkd64.py $@ $(SYSDISK) --name "CPM22 UTIL" \
	  --sub HELP --sub "HELP PIP" --sub STAT --sub "PIP X.TXT=HELP.HLP[V]" \
	  --sub "ASM SAMPLE" --sub "LOAD SAMPLE" --sub SAMPLE

$(B)/utiltest.png: $(B)/utiltest.d81 tools/vicetest.sh
	cp $< $(B)/utiltest-run.d81
	X128=$(X128) tools/vicetest.sh $(B)/utiltest-run.d81 $@ 200000000
	$(PYTHON) tests/check_utiltest.py $(B)/utiltest-run.d81

# cpmrun.d81: the same without a boot sector, started by RUN"CPM"
$(B)/cpmrun.d81: $(SYSDEPS) src/test/cpm/test.txt src/test/cpm/far.txt
	$(PYTHON) tools/mkd64.py $@ $(SYSFILES) --name "CPM22 RUN" $(CPMTEST)

# --- smoke test: 8502 boot sector + Z80 code, as a bootable .d81 (1581) ---
smoke: $(B)/smoke.d81

$(B)/z80hello.p: src/test/z80hello.z80 | $(B)
	$(ASL) -q -L -OLIST $(B)/z80hello.lst -o $@ $<

$(B)/z80hello.bin: $(B)/z80hello.p
	$(P2BIN) -l '$$00' -r '$$-$$' $< $@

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

$(B)/vdctest.p: src/test/vdctest.z80 src/bios/vdc.z80 config.mk | $(B)
	$(ASL) -q -L -OLIST $(B)/vdctest.lst -i src/bios -D VDCATTR=$(VDCATTR) -o $@ $<

$(B)/vdctest-attr.p: src/test/vdctest.z80 src/bios/vdc.z80 | $(B)
	$(ASL) -q -L -OLIST $(B)/vdctest-attr.lst -i src/bios -D VDCATTR=1 -o $@ $<

# kbdtest.d81: the keyboard driver test (src/test/kbdtest.z80), echoes
# keys; its boot sector (src/boot/kbdboot.s) reads CAPS LOCK for it
$(B)/kbdtest.p: src/test/kbdtest.z80 src/bios/vdc.z80 src/bios/kbd.z80 config.mk | $(B)
	$(ASL) -q -L -OLIST $(B)/kbdtest.lst -i src/bios -D VDCATTR=$(VDCATTR) -o $@ $<

$(B)/kbdtest.bin: $(B)/kbdtest.p
	$(P2BIN) -l '$$00' -r '$$-$$' $< $@

$(B)/kbdboot.o: src/boot/kbdboot.s | $(B)
	$(CA65) -t none -l $(B)/kbdboot.lst -o $@ $<

$(B)/kbdboot.bin: $(B)/kbdboot.o src/boot/boot.cfg
	$(LD65) -C src/boot/boot.cfg -o $@ $<

$(B)/kbdtest.d81: $(B)/kbdboot.bin $(B)/kbdtest.bin tools/mkd64.py
	$(PYTHON) tools/mkd64.py $@ --boot $(B)/kbdboot.bin --extra $(B)/kbdtest.bin --name "CPM22 KBDTEST"

$(VDCTESTS:.d81=.bin): $(B)/%.bin: $(B)/%.p
	$(P2BIN) -l '$$00' -r '$$-$$' $< $@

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
SHOTS := $(B)/cpmtest.png $(B)/cpmrun.png $(B)/utiltest.png $(B)/cpm22.png $(B)/smoke.png $(B)/vdctest.png $(B)/vdctest-attr.png
# with a JiffyDOS 1581 too, if its ROM is in roms/ (not in git: the ROM
# is not ours to publish)
JIFFY1581 := roms/JiffyDOS_1581.bin
ifneq ($(wildcard $(JIFFY1581)),)
SHOTS += $(B)/cpmtest-jiffy.png
endif
shots: $(SHOTS)

$(B)/%.png: $(B)/%.d81 tools/vicetest.sh
	X128=$(X128) tools/vicetest.sh $< $@

# make speed: console output speed, SPEED.COM (src/test/cpm/speed.z80)
# at boot, on this CP/M (build/speed.png) and, if Commodore's CP/M 3
# boot disk of 28 May 87 is in disks/ (git-ignored; zimmers.net
# pub/cpm/sys/c128/system/28may87-1.d64.gz), on CP/M 3 in 80 columns
# (build/cpm3speed.png). The result is the last line on each screen.
CPM3DISK := disks/28may87-1.d64
speed: $(B)/speed.png $(if $(wildcard $(CPM3DISK)),$(B)/cpm3speed.png)

$(B)/speed.d81: $(SYSDEPS)
	$(PYTHON) tools/mkd64.py $@ $(SYSDISK) --name "CPM22 SPEED" --sub SPEED

$(B)/speed.png: $(B)/speed.d81 tools/vicetest.sh
	X128=$(X128) tools/vicetest.sh $< $@ 100000000

$(B)/cpm3speed.d64: $(CPM3DISK) $(B)/speed.com tools/cpm3d64.py
	cp $(CPM3DISK) $@
	printf 'SPEED\r\n' > $(B)/profile.sub
	$(PYTHON) tools/cpm3d64.py $@ put SPEED.COM $(B)/speed.com
	$(PYTHON) tools/cpm3d64.py $@ put PROFILE.SUB $(B)/profile.sub

$(B)/cpm3speed.png: $(B)/cpm3speed.d64 tools/vicetest.sh
	cp $< $(B)/cpm3speed-run.d64
	VICE_OPTS="-drive8type 1541" X128=$(X128) tools/vicetest.sh $(B)/cpm3speed-run.d64 $@ 400000000

# RUN"CPM" from BASIC, typed by VICE once BASIC is up
$(B)/cpmrun.png: $(B)/cpmrun.d81 tools/vicetest.sh
	cp $< $(B)/cpmrun-run.d81
	VICE_OPTS='-keybuf run"cpm"\n' X128=$(X128) tools/vicetest.sh $(B)/cpmrun-run.d81 $@ 400000000
	$(PYTHON) tests/check_cpmtest.py $(B)/cpmrun-run.d81

# the CCP writes to the test disk: boot a copy, and give it time
$(B)/cpmtest.png: $(B)/cpmtest.d81 tools/vicetest.sh
	cp $< $(B)/cpmtest-run.d81
	X128=$(X128) tools/vicetest.sh $(B)/cpmtest-run.d81 $@ 400000000
	$(PYTHON) tests/check_cpmtest.py $(B)/cpmtest-run.d81

# the same test with a JiffyDOS 1581 (below), if its ROM is in roms/
$(B)/cpmtest-jiffy.png: $(B)/cpmtest.d81 tools/vicetest.sh
	cp $< $(B)/cpmtest-jiffy.d81
	VICE_OPTS="-dos1581 $(abspath $(JIFFY1581))" X128=$(X128) tools/vicetest.sh $(B)/cpmtest-jiffy.d81 $@ 400000000
	$(PYTHON) tests/check_cpmtest.py $(B)/cpmtest-jiffy.d81

# --- DRI CP/M 2.2 CCP and BDOS (sources from refs/cpm22) ---------------
cpm22: $(B)/ccp.bin $(B)/bdos.bin

refs/cpm22/ccp.asm refs/cpm22/bdos.asm:
	tools/fetch-refs.sh

# this asl does not take the sources' dotted ".cpu 8080": copy them with
# a plain "cpu 8080" (the only change)
$(B)/%.asm: refs/cpm22/%.asm | $(B)
	sed -e 's/^[[:space:]]*\.cpu[[:space:]]/	cpu	/' $< > $@

$(B)/ccp.p: $(B)/ccp.asm config.mk
	$(ASL) -q -L -OLIST $(B)/ccp.lst -D origin=0$(CCP_ORG)h -o $@ $<

$(B)/ccp.bin: $(B)/ccp.p
	$(P2BIN) -l '$$00' -r '$$$(CCP_ORG)-$$$(CCP_END)' $< $@

$(B)/bdos.p: $(B)/bdos.asm config.mk
	$(ASL) -q -L -OLIST $(B)/bdos.lst -D origin=0$(BDOS_ORG)h -o $@ $<

$(B)/bdos.bin: $(B)/bdos.p
	$(P2BIN) -l '$$00' -r '$$$(BDOS_ORG)-$$$(BDOS_END)' $< $@

# --- running and checking ----------------------------------------------
run: $(B)/smoke.d81
	$(X128) -80col -drive8type 1581 -8 $(abspath $<)

check-image: $(B)/smoke.d81
	$(C1541) -attach $< -dir

test:
	$(PYTHON) -m unittest discover -s tests -v

clean:
	rm -rf $(B)

distclean: clean
	rm -rf refs tools/bin tools/asl-src

# make print-VAR: show a variable (for scripts and debugging)
print-%:
	@echo $($*)
