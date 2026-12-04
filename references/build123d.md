# build123d → STEP: the default engine for new parts

Parts are Python on the OCCT B-rep kernel ([build123d](https://build123d.readthedocs.io)),
written as **STEP** (exact geometry) plus STL. OpenSCAD (`openscad.md`) is
for the projects that are still in it. Piloted on `3d-prints/cabinet-lock`
(v6, 2026-11-20): every part was ported and proven equal to its OpenSCAD
STL by mesh booleans, and `make check` went from ~12 min to ~20 s.

## Why STEP instead of an OpenSCAD mesh

- **Exact geometry out.** Cylinders, cones, tori, involute splines. The
  slicer (Orca, Bambu Studio, Creality Print all import STEP) tessellates
  at its own resolution. Any CAD tool can measure or modify the part. No
  `$fn`/`$fa`/`$fs`.
- **Exact booleans, so no `eps`.** Coincident faces fuse cleanly. OpenSCAD's
  `+ eps` overshoots leave real 0.01 mm slivers in the output (the
  cabinet-lock rotor cap stood 0.01 mm into the finger over a Ø31 disc).
- **Measured clearances.** `a.distance_to(b)` is the exact minimum gap, so
  an interference check says "empty, gap 0.070 mm" rather than just "empty".
  That's how the cabinet lock's 0.07 mm worst-case gear mesh turned up.
- **True fillets and chamfers on any edge**: `fillet(edges, r)`. No hull
  of offset slices, no minkowski.
- **Fast.** The heaviest part (gear + revolves + text) builds in about 2 s,
  and 84 exact interference checks run in about 20 s on 8 cores.
- **Named multi-body files.** A print-in-place latch is one STEP with two
  named parts (`stator`, `rotor`), not an anonymous two-shell STL.

## Toolchain

`tools/b3d/install.sh` sets up one shared venv (Python 3.13, since OCP
wheels lag new Pythons) at `~/.local/share/3d-modeling/b3d-venv` and puts
two wrappers on PATH:

- `b3dpy` is that python. Makefiles call `b3dpy cad/build.py`.
- `stldiff A.stl B.stl` gives the volume of A−B and B−A by mesh boolean
  (manifold3d), with the pieces located. It proves a port or a refactor
  moved no material.

**Where it runs.** With a render box set (`install.sh --remote HOST`, kept in
`~/.config/b3d/remote`), `b3dpy` and `stldiff` run there and this machine
stays idle. The command line doesn't change. Per call, `b3dpy` rsyncs the
project around the current directory, plus every path named in the arguments
or written as an absolute path in the script, to a mirror on the render box.
It runs python in the `b3d-worker` container (the same package versions as
the venv, with the mirror mounted at the same absolute paths), then copies
back the files the job wrote. Overhead is about 0.3 s a call. What to know:

- Outputs are byte-identical to a local run. The 84-check suite takes ~16 s
  there.
- A job only sees mirrored files. A script that reaches a path it never
  names (a `../sibling` import, a path built at run time) fails with a
  missing-file error and a hint. Rerun that one with `B3D_LOCAL=1`, or name
  the path in the arguments.
- `B3D_VERBOSE=1` lists what was mirrored and the time per step.
- Killing `b3dpy` kills the remote job. `B3D_TIMEOUT` (default 1800 s)
  bounds a job on the render box.
- stdin isn't forwarded, except a script on stdin (`b3dpy - <<EOF`).
- If the render box can't be reached, `b3dpy` runs locally and says so.
  `pip`, `venv` and the REPL always run locally.
- After upgrading the venv, re-run `install.sh`: it rebuilds the worker
  image from the venv's `pip freeze`.

`rscad` is the separate path for OpenSCAD projects.

## Project scaffold (copy `template-b3d/`)

```
Makefile          make / gauges / check / report / view, each a one-liner over cad/
scadview.json     "engine": "build123d", targets by name, sliders, probe
cad/params.py     BASE dict (tagged MEASURED / PLACEHOLDER / UNVERIFIED),
                  make(**over) -> namespace with derived values, rails(), report()
cad/parts.py      geometry: one function per part, f(p) -> Part, print orientation
cad/form.py       form helpers (form-language.md): hull2d/arm2d outlines, inset,
                  slab (broken edges), boss/gusset (blend built in), window, round2d
cad/build.py      target registry -> step/<name>.step + stl/<name>.stl;
                  viewer contract (--stl FILE TARGET, --probe a,b); STEP round-trip check
cad/check.py      interference suite: exact common volume / min distance, with controls
step/  stl/       outputs (committed in 3d-prints, like stl/ always was)
```

Conventions, mapped from the OpenSCAD ones:

| OpenSCAD habit | build123d form |
|---|---|
| `params.scad` + `-D k=v` | `params.make(**over)`. Every derived value goes through `D("name", expr)`, so a derived value can be overridden too, and everything computed after it sees the override (exactly OpenSCAD's `-D` semantics, which check controls rely on: `frame_z0=3`). |
| `assert(...)` in each lib | `rails(p)` returns `{part: [(ok, msg)]}`, and `check(p, part)` raises with **every** failing rail at once. `build.py` runs the part's group before building it. |
| `echo(str(...))` | `report(p)`: printed by `build.py --report` and shown in the viewer's bar. |
| Makefile pattern rule per gauge | the `T` target registry in `build.py`: `name -> (fn, rail group, overrides, note)`; gauge sweeps are a loop; `GROUPS` are the make targets. |
| `handed(s) children()` | `handed(p, shape)`: mirror on `Plane.YZ`, then `fix()` if invalid (see gotchas). |
| `module x()` reading globals | `def x(p)`: parts take the namespace, never module-level state. |
| `for_print` translate/rotate | a `*_print(p)` wrapper: `Pos(...) * Rot(180, 0, 0) * part(p)`. |

## OpenSCAD → build123d translation

| OpenSCAD | build123d (algebra mode) | note |
|---|---|---|
| `cylinder(r, h)` at z0 | `Pos(x, y, z0) * Cylinder(r, h, align=(C, C, MIN))` | write `cyl(r, z0, z1, x, y)` and `cone(r0, r1, z0, z1)` helpers |
| `rotate_extrude() polygon(rz)` | `revolve(Plane.XZ * Face(Wire.make_polygon(pts, close=True)), Axis.Z, angle)` | Plane.XZ maps local (x, y) to global (x, z); start angle: `Rot(0, 0, a0) *` |
| `linear_extrude(h) 2d` | `Pos(0, 0, z0) * extrude(face, h)` | |
| `hull()` of 2D circles | `make_hull(edges).face()` | exact tangent lines; it returns a Sketch, so take `.face()` |
| `hull()` of offset slices (chamfer + rounded top) | `extrude`, then `chamfer(edges().group_by(Axis.Z)[0], c)`, then `fillet(edges().group_by(Axis.Z)[-1], r)` | a true fillet; OpenSCAD's 15° facets sit up to ~1 mm³ inside it |
| `hull()` of a polygon and a point | `Solid(Shell([base face] + triangle faces))` | a pyramid from explicit faces |
| `offset(delta=-d)` on lines and arcs | `offset(face, -d, kind=Kind.INTERSECTION)` | fine for lines and circles; **not** for splines (see gotchas) |
| `mirror([1,0,0])` | `mirror(shape, Plane.YZ)` | validate after |
| `text(t, size=s, halign/valign="center")` | `Text(t, font_size=s / 0.72, font_path=LiberationSans, align=(CENTER, CENTER))` | OpenSCAD's size is 0.72 em. build123d centres the ink, OpenSCAD the advance width (≤0.2 mm apart). |
| `difference/union/intersection` | `a - b`, `a + b`, `a & b` | exact; drop every `eps` |
| two parts in one STL | `Compound(children=[a, b], label=...)`, each child a `.solid()` with a `.label` | `children=` is what makes named STEP parts; a plain `Compound([..])` of nested compounds reports volume 0 |

## Gotchas, all hit in the two ports (cabinet-lock, rainwater-collection)

- **Offset curves don't survive STEP.** `offset()` on a face with splines
  (a gear) makes `Geom_OffsetCurve` edges. `export_step` writes them
  without complaint, but `import_step` reads **no solid**. A slicer would
  silently drop that part, and it happened to both gears. Fix: build insets
  analytically (an involute inset by d is the same involute turned by
  d/r_b: `gear2d(..., inset=d)`), or convert that face with
  `BRepBuilderAPI_NurbsConvert`. `build.py` re-imports every STEP it writes
  and fails on any lost solid, so this can't reach a printer.
- **Mirror can invalidate faces.** Mirroring the rotor left two many-edged
  planar gear faces failing BRepCheck. `shape.fix()` (ShapeFix) repairs
  them. `handed()` checks `is_valid` and fixes.
- **The volume integral wobbles on tori.** A filleted body re-read from
  STEP reports ~0.01% less volume while its mesh matches to 0.02 mm³. So
  compare round trips at 0.05% plus an exact solid count, never with `==`.
- **Touching isn't overlapping.** `a & b` of touching solids has zero
  volume. Call any common under 1e-4 mm³ "empty", and `distance_to` reports
  0.000 for touching parts (a thrust face resting on a rim, for example).
- **A cutter that ends on a surface it grazes leaves slivers.** A tilted
  cone ending exactly at a bore's radius crosses that bore within 0.03 mm:
  OCCT keeps the sliver ledge, the STL comes out non-manifold, and the next
  boolean returned an invalid solid (rainwater double return, 1.34° sockets).
  OpenSCAD hid this in the mesh. Run the cutter 1 mm on into space that is
  already cut away, and have `build.py` refuse to write when
  `shape.is_valid` is false.
- **`Rot(a, b, c)` is not OpenSCAD's `rotate([a, b, c])`.** OpenSCAD turns
  about X, then world Y, then world Z. Compose single-axis turns:
  `Rot(0, 0, c) * Rot(0, b, 0) * Rot(a, 0, 0)`.
- **`hull()` of offset shapes hides `eps`.** `hull(cylinder, cone starting
  eps low)` shows up in stldiff as a skin of about a third of area × eps. A
  hull of two stacked cones is a stadium with a hip roof: build it as two
  cones plus a prism.
- **`hull()` of a square and a circle** (a hopper flare) is four triangles
  and four oblique-cone corners. Each corner is a ruled face from the
  square's vertex to a quarter arc: `BRepOffsetAPI_ThruSections(False, True)`
  with `AddVertex` then `AddWire`. Sew the ten faces: `Solid(Shell(faces))`.
- **2D `fillet()` on a face cut from another face fillets the parent.**
  `fillet((big & box).vertices(), r)` returned the whole of `big`, rounded:
  the vertices of a boolean or offset result still belong to the outline
  they came from. A window cut 2.6 mm deep took the entire plate with it,
  and only `printcheck`'s bridge flag showed it (styleboard, 2026-11-24).
  Use `form.round2d(face, r)`, which rebuilds the face from its own wire
  first. After any 2D fillet, check the result's bounding box or area.
- **A chamfer bigger than a plan corner's radius fails the whole loop.**
  Top-edge chamfer 1.5 on a prism whose vertical corners were filleted
  r 1.0: "Failed creating a chamfer". The chamfer insets the arc to a
  negative radius. Keep plan radii above the edge chamfer. A `try` that
  falls back silently hides this, so check the volume changed.
- **Some failures are segfaults, not exceptions** (exit 245, nothing to
  catch): `offset()` of a `make_hull` face built from a circle and a line,
  and a large-radius fillet (r 40) on a 4° corner. Run the suspect line
  under `python -X faulthandler` to find it. Draw the smaller outline
  directly instead of offsetting, and leave very shallow corners alone.
- **Unite outlines in 2D, extrude once.** A hull extruded and then united
  with a box (sharing a face) left a seam that chamfers failed on. And a
  hull that ends on a circle the same width as the strip it joins is a
  tangent join that broke the STEP round trip: end the hull on a `Line`.
- **A loft between two rounded rectangles with unrelated radii is steeper
  than 45° at the corners.** Loft between an outline and its `offset`
  (`form.inset`) and the slope is the same all the way round.
- **Text needs a font path.** Use `/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf`
  (OpenSCAD's default face). Fontconfig prints a harmless warning on
  import, which `b3dpy` filters out. The worker image installs
  `fonts-liberation` at the same path.
- **Python 3.14 has no OCP wheels yet.** The shared venv is 3.13.
- **`export_stl` tolerance is RELATIVE, and lofts come out faceted.** It
  meshes with deflection = tolerance x the face size. Cylinders and cones
  are saved by the angular tolerance, but a lofted (`BSPLINE`) face is not:
  the rainwater collector's 140 mm funnel exported as flat facets 0.28 mm
  off the surface at "0.01 mm", and that is what the viewer showed. The STEP
  was smooth all along. For a shape with spline faces, mesh it yourself with
  `BRepMesh_IncrementalMesh(shape.wrapped, tol, False, ang, True)` and write
  it with `StlAPI_Writer`. Shapes with no spline faces can keep
  `export_stl`. [measured 2026-11-30]

  ```python
  from OCP.BRepMesh import BRepMesh_IncrementalMesh
  from OCP.BRepTools import BRepTools
  from OCP.StlAPI import StlAPI_Writer

  def write_stl(shape, path, tol=0.01):
      ang = min(0.1, tol * 10)
      if not any(f.geom_type == GeomType.BSPLINE for f in shape.faces()):
          export_stl(shape, str(path), tolerance=tol, angular_tolerance=ang)
          return
      BRepTools.Clean_s(shape.wrapped)
      BRepMesh_IncrementalMesh(shape.wrapped, tol, False, ang, True)
      w = StlAPI_Writer()
      w.ASCIIMode = False
      if not w.Write(shape.wrapped, str(path)):
          raise SystemExit(f"{path}: STL write failed")
  ```

## Verification

1. **Guard rails** run before every build and in every check (`params.rails`).
2. **STEP round trip**, automatic in `build.py`: same solid count, volumes
   within 0.05%, and `is_valid`.
3. **Interference** (`cad/check.py`): exact common volume per pair, with
   `distance_to` for the closest approach. Every must-be-empty check keeps
   its positive control (`openscad-verification.md`'s principle holds).
   Parts are built once per param set (`lru_cache`), and placements are
   transforms. Run the pairs in a `ProcessPoolExecutor`.
4. **Porting from OpenSCAD**: build the target with `--stl-tol 0.001`,
   then `stldiff` it against the committed OpenSCAD STL. Expect A−B and
   B−A of a few mm³ on a 30 cm³ part (OpenSCAD's faceting and `eps`
   slivers). Locate anything bigger with the per-piece output: the pilot
   found a real 15 mm³ loss this way, though in the *OpenSCAD* reference
   (see `openscad-verification.md`, nightly engine).
5. **Print budget**: `make budget` runs `tools/b3d/printcheck.py` on the
   STEP in its print orientation: plastic, mean section, bed contact,
   overhang past 45°, flat ceilings and their spans. It catches modelling
   bugs too (an unintended ceiling is usually a cut that went wrong).
6. **Look at it**: `make view` (scadview's build123d engine) and a deep
   link, the same as always.

## The viewer with build123d

`scadview.json` gets `"engine": "build123d"` and `"build": "cad/build.py"`.
Targets are build target names (`{"name": "latch_right"}`), and
`defines` become `--set k=v`. scadview calls `build.py --stl FILE TARGET`
to render (stdout goes in the bar) and `build.py --probe a,b` for derived
values. A probe that trips a guard rail returns the rail's message. Watch
mode re-renders on any `.py` save. Expect ~1–3 s per render: most of it is
importing OCCT, plus the part's own build time.
