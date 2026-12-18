# CP/M 2.2 for the Commodore 128 - build
#
#   make tools     build/install the toolchain (tools/bootstrap.sh)
#   make refs      fetch the reference sources into refs/ (pinned commits)
#   make           lint + smoke test image
#   make cpm22     DRI CCP and BDOS at this system's addresses (needs refs)
#   make run       boot the smoke test image in VICE (x128)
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

.PHONY: all tools refs lint smoke vdctest cpm22 run run-vdctest run-kbdtest shots check-image test clean distclean

all: lint smoke vdctest

tools:
	tools/bootstrap.sh

refs:
	tools/fetch-refs.sh

$(B):
	mkdir -p $(B)

# --- BIOS: assemble the modules with stubs (syntax/symbol/size check) ---
lint: $(B)/lint.p

$(B)/lint.p: src/bios/lint.z80 src/bios/diskdefs.z80 src/bios/reuebr.z80 src/bios/vdc.z80 src/bios/kbd.z80 config.mk | $(B)
	$(ASL) -q -L -OLIST $(B)/lint.lst -i src/bios -D BIOSORG=0$(BIOS_ORG)h,INITORG=0$(INIT_ORG)h,CCPORG=0$(CCP_ORG)h,VDCATTR=$(VDCATTR),NHDPART=$(NHDPART) -o $@ $<
	@echo "lint OK: $(B)/lint.lst"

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

run-kbdtest: $(B)/kbdtest.d81
	$(X128) -80col -drive8type 1581 -8 $(abspath $<)

# --- unattended runs: boot each image in x128 in the background (no
# focus), save its screen as build/*.png (tools/vicetest.sh)
SHOTS := $(B)/smoke.png $(B)/vdctest.png $(B)/vdctest-attr.png
shots: $(SHOTS)

$(B)/%.png: $(B)/%.d81 tools/vicetest.sh
	X128=$(X128) tools/vicetest.sh $< $@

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
