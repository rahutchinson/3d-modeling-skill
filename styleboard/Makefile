# Styleboard: one bracket in each form language (../references/form-language.md).
#   make        -> step/ + stl/ for every style
#   make view   -> http://localhost:8779/#soft  (also #naive #facet #skeletal #blend)
#   make budget -> printcheck on every style
PY    ?= b3dpy
SKILL ?= $(HOME)/.claude/skills/3d-modeling
all:
	$(PY) cad/build.py
view:
	python3 $(SKILL)/tools/scadview/scadview.py
budget: all
	$(PY) $(SKILL)/tools/b3d/printcheck.py step/*.step
clean:
	rm -rf step stl .scadview-cache
.PHONY: all view budget clean
