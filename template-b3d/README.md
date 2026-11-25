# <Project name>

One paragraph: what it is, where it lives, what it has to fit.

## Design

- Interfaces: what touches this part, and what it rests on.
- Load path: where the material has to be, and why nowhere else.
- Form style: soft / facet / skeletal (the skill's `form-language.md`).
- Orientation: tray floor-down, lid top-down; no support anywhere.
- The lid derives its outline from the tray's dimensions (`cad/params.py`),
  so a corner-radius change moves both sides of the fit together.
- `lid_clear` is UNVERIFIED until the gauge says otherwise.

## Source and outputs

build123d (OCCT B-rep). `cad/params.py` holds every number, `cad/parts.py`
the geometry, `cad/build.py` the targets, and `cad/check.py` the fits. Each
part is written as `step/<part>.step` (slice this) and `stl/<part>.stl`.
Needs `b3dpy`: `~/.claude/skills/3d-modeling/tools/b3d/install.sh`.

## Parts

| part | outer (mm) | print time | mass |
|------|------------|------------|------|
| tray | 83.2 × 53.2 × 31.2 | — | — |
| lid  | 87.0 × 57.0 × 9.2 | — | — |

Bed margin for the largest part: 137 / 167 mm (220 × 220 bed).

## Workflow

1. Measure, edit `cad/params.py`, replace every ⚠ PLACEHOLDER.
2. `make coupon gauge`, then print the coupon plus the five gauges, no support.
3. Pick the gauge that drops on under its own weight with minimal play; set
   `lid_clear`, retag it MEASURED, log the result in the skill's `printer.md`.
4. `make check` (the side gap it reports should be `lid_clear`), then `make`.
5. `make budget SLICE=1`: no flags, and copy the grams and hours into the table above. Then print.

`make view` opens the live viewer; share parts as `http://localhost:8765/#tray`.

## Open items

- [ ] inner_w / inner_d / inner_h are placeholders
- [ ] lid_clear unverified

## History

- v1: initial. (Keep rejected approaches here with the reason they lost.)
