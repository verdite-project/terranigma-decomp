# Use a build directory of your own: make BUILD=build/<name>
PYTHON ?= python
BUILD  ?= build/default

.PHONY: all setup build check trace lint moved moved-rot moved-pad sample milestone clean

all: build

setup:
	$(PYTHON) tools/setup.py

build:
	$(PYTHON) tools/build.py --build-dir $(BUILD)

# after a change of the seeds
trace:
	$(PYTHON) tools/dis/trace.py
	$(PYTHON) tools/dis/reloc.py

lint:
	$(PYTHON) tools/lint.py

# the toolkit is the pinned commit, unmodified, the code map is what the seeds give, no entry of the
# database was dropped, the tools do what their own tests say, and the ROM is the original's
check:
	$(PYTHON) tools/check.py --build-dir $(BUILD)

# (parts that do not depend on each other run side by side; logs in $(BUILD)/check)

# both moved ROMs side by side: the same game with every file at another address, and with bytes inserted
moved:
	$(PYTHON) tools/build.py --build-dir $(BUILD) --moved

moved-rot:
	$(PYTHON) tools/build.py --build-dir $(BUILD)-rot --shift rotate

moved-pad:
	$(PYTHON) tools/build.py --build-dir $(BUILD)-pad --shift pad=16,data=16

# jobs on the original and on three moved ROMs: does each do the same things in the same order? (docs/emulator-runs.md)
WORKERS ?= 8
VERDICT = $(PYTHON) tools/emu/joblists/verdict.py --moved $(BUILD)-moved --workers $(WORKERS) \
	--layout rot=rotate --layout pad=pad=16,data=16 --layout shf=shuffle=1 \
	--known tools/emu/joblists/stray_bytes.txt --apart C5:FB8A --explained tools/emu/joblists/explained.txt

# [emulator] sample in game.toml, for every day
sample:
	$(VERDICT)

# the long list, before a milestone
milestone:
	$(VERDICT) --jobs tools/emu/joblists/milestone.txt

clean:
	$(PYTHON) tools/build.py --build-dir $(BUILD) --clean -q
