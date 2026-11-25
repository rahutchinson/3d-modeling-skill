# <Project name>: one line on what this is.
#   make          -> every part: step/<part>.step (slice this) + stl/<part>.stl
#   make coupon   -> PRINT FIRST: 15 mm tray slice with every functional feature
#   make gauge    -> lid gauges sweeping lid_clear; print with the coupon, no support
#   make check    -> interference checks (exact; clearances reported)
#   make budget   -> print budget: plastic, support, bridges, bed contact (SLICE=1: grams, hours)
#   make view     -> scadview at http://localhost:8765 (targets in scadview.json)
#   make report   -> derived numbers
#
# Material: PETG. Everything prints as built; no support anywhere.
# b3dpy: ~/.claude/skills/3d-modeling/tools/b3d/install.sh

PY    ?= b3dpy
BUILD := $(PY) cad/build.py
SKILL ?= $(HOME)/.claude/skills/3d-modeling

all:
	$(BUILD) all
coupon gauge:
	$(BUILD) $@
check:
	$(PY) cad/check.py
budget: all
	$(PY) $(SKILL)/tools/b3d/printcheck.py $(if $(SLICE),--slice) step/*.step
report:
	$(BUILD) --report
view:
	python3 $(SKILL)/tools/scadview/scadview.py
clean:
	rm -rf step stl .scadview-cache

.PHONY: all coupon gauge check budget report view clean
