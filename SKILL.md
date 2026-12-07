---
name: 3d-modeling
description: >
  3D modeling / 3D printing skill for functional parametric parts, written
  as build123d Python that outputs STEP (the default for new work) or in
  OpenSCAD (existing projects), printed on an FDM machine. Use whenever
  working on parametric models, 3D-printable parts, STEP or STL generation,
  build123d or OpenSCAD code, print tolerances/clearances, coupons/gauges,
  porting a .scad project to STEP, or the scadview live viewer.
  Triggers: "build123d", "step file", ".step", "openscad", ".scad",
  "3d print", "STL", "bin", "bracket", "clearance", "tolerance", "coupon",
  "gauge print", "design a part", "scadview", "make view".
---

# 3D Modeling (build123d → STEP, or OpenSCAD; FDM printing)

The user designs functional, parametric, 3D-printable parts and prints them
on an FDM printer (see `references/printer.md` for which one).

**Engine.** New parts are build123d Python (OCCT B-rep) that writes **STEP**
plus STL: exact geometry, exact booleans with no `eps`, and measured
clearances in the checks (`references/build123d.md`). Existing OpenSCAD
projects stay in OpenSCAD unless the user asks to port one (see "Porting"
below). A project's `scadview.json` says which engine it uses
(`"engine": "build123d"`; absent means OpenSCAD).
This skill encodes conventions, measured printer data, and a design
language. **Empirical data from the user's own prints outranks general
rules of thumb — check `references/printer.md` before quoting a generic
clearance number.**

## References — read the ones relevant to the task

- `references/printer.md` — printer envelope, materials, and the **lab
  notebook of measured values** (clearances, bridging results). The
  ground truth. Update it whenever a print result confirms or refutes a
  number.
- `references/build123d.md` — **the default engine.** Scaffold
  (cad/params.py, parts.py, build.py, check.py), the OpenSCAD→build123d
  translation table, the STEP gotchas (offset curves, mirror validity), and
  verification (STEP round trip, exact interference with distances, stldiff).
- `references/openscad.md` — (OpenSCAD projects) project scaffold (params.scad / Makefile /
  parts/ / lib/), coding conventions, module design, libraries
  (BOSL2 etc.), parametric patterns.
- `references/openscad-geometry.md` — CSG strategy (2D-first, epsilon
  overshoot, cutter modules) and fillet/chamfer technique by edge type.
- `references/openscad-verification.md` — preview-vs-render, manifold
  errors, assert/echo guard rails, debug modifiers, cross-sections,
  interference/ray/assembly-path checks, render performance.
- `references/lean-structure.md` — **read before modelling anything new.**
  Design from interfaces and load path, not the envelope: only the
  material the job needs, support designed out, warp, and the
  `printcheck` gate. The worked example is `3d-prints/kettle-scale-stand`.
- `references/form-language.md` — how a part gets to look designed, not
  like stacked primitives: eight rules, and the default look, a blend
  of three styles: **curves in plan (soft), 45° chamfers in elevation
  (facet), open in the middle (skeletal)**. Plus the `form.py` helpers
  and `styleboard/` (`#blend` is the reference).
- `references/design-for-printing.md` — orientation, bridging, walls,
  joints, clearances: the physics of what prints well on this machine.
- `references/design-language.md` — the user's recurring design motifs
  (modular cell grids, flat-rim stacking, parametric families). Start
  new designs from this vocabulary, not generic defaults.
- `references/test-first.md` — the coupon/gauge methodology: never
  commit a multi-hour print to an unverified fit.
- `tools/scadview/README.md` — the live viewer: config, deep links, API.
- `tools/scadserver/README.md` — the render server: `OPENSCAD=rscad make`
  sends every openscad call to another machine and writes the outputs back.
- `tools/git/design-commit` — commits a project to `design/<project>`
  without touching the shared checkout; `--merge` sends it to main once printed.
- `tools/printlog/README.md` — the shared print history: what has been
  printed, failed, or never printed, across every project and machine.
- `tools/b3d/` — `install.sh` (the shared build123d venv, `b3dpy`, and the
  render box setup: `--remote HOST`), `b3dpy.py` (runs jobs there),
  `stldiff.py`: the mesh-boolean diff of two STLs, and `printcheck.py`:
  the print budget (plastic, support, bridges, bed contact; `--slice` for
  real grams and hours).
- `styleboard/` — one bracket in each form language, for choosing a style.
- `template-b3d/` — the starter project for new work (build123d, STEP).
- `template/` — the OpenSCAD starter (params.scad, Makefile, parts/, lib/,
  scadview.json), for OpenSCAD projects.

## Core workflow for a new part or project

1. Read `lean-structure.md`, `form-language.md`, `design-language.md` and
   `printer.md` first.
2. **Design before geometry** (`lean-structure.md`): list the interfaces,
   draw the load path, pick the print orientation that needs no support,
   and estimate the plastic. The form style is the blend unless the
   project says otherwise. Write those few lines at
   the top of `parts.py` or in the README. A part modelled as its envelope
   (a tray, a block, a wall) instead of its structure is the failure this
   step prevents.
3. Scaffold per `build123d.md`: copy `template-b3d/` as the starting
   point (run `tools/b3d/install.sh` once if `b3dpy` isn't on PATH).
   `cad/params.py` is the single source of truth. Every real-world
   measurement lives there, annotated MEASURED / PLACEHOLDER. Build shapes
   with `cad/form.py`, not bare `Box` + `Cylinder`.
4. Any fit, joint, or clearance that matters → design a coupon or gauge
   sweep per `test-first.md` **before** the full part.
5. Verify per `build123d.md` (or `openscad-verification.md`). A part isn't
   done until it builds, its guard rails pass, its STEP round-trips, and
   (for mating parts) the interference checks run with a positive control.
   Quote the measured gaps they report, not just "clear".
6. **Budget gate:** `make budget` (`printcheck`). No SUPPORT, BRIDGE, WARP,
   THICK or HEAVY flag you can't justify in a sentence. Then look at it
   against the `form-language.md` checklist.
7. Hand over with the numbers: plastic (cm³, grams), hours, orientation,
   "no support", the style used, and what you assumed. Ask only about
   function the user alone knows. Wall thickness, radii, orientation and
   how to print it are yours to decide and state. **The first version
   should already be lean, support-free and styled**: "use less plastic"
   and "make it smoother" must never need a revision.
8. After the user reports print results, record them in `printer.md`
   (measured section) — that's how this skill gets smarter — **and** in
   the print history with `printlog log` (see below).
   Then merge the design branch (next section).

## Git: design on a branch, merge to main when printed

The user's rule (2026-12-06): **every design change is committed to a
branch, and goes to main only once it has been printed.** In `3d-prints`
the branch is `design/<project>`.

- **Commit with `tools/git/design-commit <project-dir> "<message>"`**, after
  each version that builds and passes its checks and budget. Don't wait to
  be asked. Never `git switch` or `git checkout` in the `3d-prints` checkout:
  other sessions edit other projects in that same working tree, and
  switching would carry their uncommitted files onto your branch (or yours
  onto theirs). The tool builds the commit with a private index, so HEAD,
  the shared index and everyone else's files stay as they were. No
  worktrees either: they get left behind unmerged.
- **When it is printed, run `tools/git/design-commit --merge <project-dir>`.**
  It merges `design/<project>` into main (`--no-ff`), pushes main, and
  deletes the branch. "Printed" means the user says so, or `printlog status`
  shows a part `printed`. Merge then, not when a print starts. A failed print
  stays on the branch until the fix prints. Before merging, check
  `git log origin/main..main`: the push sends every other session's
  unpushed commits on main too, so tell the user what else went out.
- A gauge or coupon print counts as printed only for the gauges. The
  project merges when its real parts print.
- Hand-off mentions the branch: "committed to `design/<project>`; it goes
  to main when you print it."

## The tablet sketch flow has its own copy of these rules

Paperloop's Sketch-to-CAD (`~/code/paper-loop`) does not load this skill.
Its design rules are a condensed copy in `sketchSystem`,
`internal/vision/prompts.go` ("Designing the part" and the support
self-check). The kettle stand came from there. When `lean-structure.md` or
`form-language.md` changes in substance, change that prompt too, run
`go test -short ./...`, and redeploy to the Optiplex.

## Porting an OpenSCAD project to STEP

Only when asked. Piloted on `3d-prints/cabinet-lock` (v6), which is the
worked example to read.

1. `printlog status` first, and note which parts have been printed.
2. Render reference STLs of **every** target and gauge variant. Prefer the
   committed `stl/` files, and render with `--rscad-engine=2021` when one
   is missing (the nightly engine has dropped geometry; see
   `openscad-verification.md`).
3. Port params (each `-D`-able derived value goes through `D()`), then the
   parts, then the guard rails, then the check suite with its controls.
4. Prove equality: `build.py --stl-tol 0.001 --out <scratch>` and
   `stldiff ref.stl new.stl` for every target. Explain every piece over
   ~1 mm³. Faceting, `eps` slivers, true fillets, and text centring are the
   expected ones. Write what changed into the project's README history.
5. Swap the Makefile and scadview.json, then `git rm` the `.scad` sources
   (git history keeps them). Regenerated STLs change their sha256, so
   printlog shows printed parts as `changed`: tell the user that the
   geometry is equivalent and what stldiff measured.

## Where renders run

build123d projects need nothing special: `b3dpy` and `stldiff` run on the
render box by themselves when one is configured (`references/build123d.md`,
"Where it runs"), so don't call the venv's python directly. Use
`B3D_LOCAL=1` only when a job needs a file that isn't mirrored. For OpenSCAD: if `rscad` is on PATH (see `tools/scadserver/`), put every openscad call
through it: `OPENSCAD=rscad make`, `OPENSCAD=rscad ./tools/check.sh`,
`OPENSCAD=rscad make view`. It ships the project to the render server
and writes the outputs back, so this machine never runs OpenSCAD. The
server's default engine is a current nightly with the Manifold backend
(renders that take CGAL 30+ s finish in well under a second). Pass
`--rscad-engine=2021` (or `RSCAD_ENGINE=2021`) when the legacy CGAL
summary is needed, e.g. the `Volumes:` count for a fused-parts check, and
for any reference render you're going to compare against: on 2026-11-20 the
nightly engine dropped ~15 mm³ of the cabinet-lock drill jig's top layer,
reproducibly, while 2021 and the committed STL agreed.
If the server is down, rscad runs a local openscad and says so.

## Print history

If `printlog` is on PATH (see `tools/printlog/`), it is the shared record of
what has actually been printed. It is one server, so every machine and
session sees the same history.

- **Before suggesting a print, or when picking up a project**, run
  `printlog status` in it. That shows which parts were never printed,
  which were printed but have changed since (`changed`), and which failed.
  Don't tell the user to print something they already printed unless it
  is `changed` or `failed`.
- **Prints run on a watched printer (the K1 SE, the A1 mini) log
  themselves.** A start is logged as `printing`, and the end becomes
  `printed` or `failed`. So when the user reports a result, look for that
  entry first (`printlog list`, or `printlog printers` for what's running)
  and add their verdict with `printlog edit <id> --verdict "..."` instead
  of logging a second one. If an auto entry landed under `unmatched` or
  the wrong part, move it with `--set-project/--part`. Name sliced files
  after the part (`<part>.3mf`, `<part>_PETG.gcode`) so the match works.
- **For anything the printers didn't see** (a print from elsewhere, a plan,
  an old print), log it with the part names from `stl/`:
  `printlog log <part>... --status printed|failed|printing|planned`.
  Add `--verdict "<their words>"`, `--material`, `--notes`, and
  `--date YYYY-MM-DD` if it wasn't today. For a gauge, log the variant
  they kept as printed and add `--param` for the value. A result that
  teaches something also goes in `printer.md`; the two complement each
  other.
- **"What have I printed?" / "what's left?"**: `printlog todo --all`,
  `printlog list --all`, or the history page at the server's `/`.
- Correct a wrong entry with `printlog edit <id>` instead of logging a
  second one.

## Showing the user a part: viewer links, not renders

Every project runs `tools/scadview` (`make view` in the template). It
re-renders from the live `.scad` on every request, has sliders for the
whitelisted params, and shows derived values via a probe of params.scad.

- It works for both engines. A build123d project's `scadview.json` has
  `"engine": "build123d"`, and scadview renders through `cad/build.py`.
- After changing a part, make sure the viewer is running (background
  `make view`) and hand over a **deep link**:
  `http://localhost:<port>/#<target>`. Target names come from
  `/api/targets`; the port is in the project's `scadview.json`.
- Do **not** render PNGs for the user. A PNG is one frozen camera angle
  chosen by you; a link lets them orbit, zoom, and move the sliders, and
  it stays current. Fall back to an image only when the viewer genuinely
  cannot run — and say that is why. Never send both.
- When adding a part, add its target to `scadview.json`; when adding a
  tunable dimension, add it to the `params` list so it gets a slider.
- The STEP file is the print file. Tell the user to slice `step/<part>.step`
  (Orca, Bambu Studio and Creality Print import it), keeping the slicer
  project's name as the part name so printlog still matches it.

## Inbox distillation (on demand only)

`inbox/` is where the user dumps raw research: reddit threads, articles,
photos of failed prints, loose notes. Do **not** read it during normal
design work. When the user asks to "distill the inbox" (or similar):

1. Read everything in `inbox/`.
2. Extract durable, actionable rules; discard anecdotes that don't
   generalize to the user's printer / materials / functional-parts context.
3. Merge each rule into the correct reference file. Mark provenance:
   `[measured]` (the user's prints), `[community]` (external), `[rule of
   thumb]` (general FDM knowledge). On conflict, measured wins.
4. Ask before deleting the processed inbox files; default is to delete.
