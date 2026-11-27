# Form language: parts that look designed

Functional parts still get looked at. The camera swing mount (2026-11-24)
worked on paper and looked like what it was: a cylinder, a box, another
box, a wedge. This file is how to stop doing that without spending
filament or print quality on it.

`template-b3d/cad/form.py` has the helpers named below. `styleboard/` is
one bracket built five ways (`make view` there, port 8779: `#naive`,
`#soft`, `#facet`, `#skeletal`, and `#blend`, the default).

## Rules that hold in every style

These are what separates "designed" from "extruded shapes". None of them
costs support, and most cost no plastic.

1. **Draw the plan view as one outline, from arcs and tangents.** Not a
   rectangle with a circle stuck on. Wrap the features (`form.hull2d` round
   the hub and the bolt pads, `form.arm2d` for an arm), so the hub *is* the
   end of the arm. A bare `Box` as the body of a visible part is a smell.
2. **Put the curvature in XY.** An FDM printer draws plan-view curves
   perfectly and for free, and stair-steps curves in Z. So the outline
   carries the shape, and the print orientation is chosen so the part's
   signature profile lies on the bed. Up the Z axis, use straight walls, 45°
   chamfers, and small radii.
3. **Blend every junction.** Where two volumes meet, there is a transition:
   a root radius or cone on a boss (`form.boss`), a swept or straight
   gusset under a wall (`form.gusset`), a loft between two sections
   (`form.taper`). Nothing just butts. This is also where parts crack, so
   it is strength, not decoration.
4. **Break every edge.** Bed edge: 45° chamfer, 0.6 mm (it eats elephant
   foot and reads as a shadow line). Top edge: the style's fillet or
   chamfer. Vertical edges: the outline's radius. `form.slab` does all
   three. No edge a hand touches is left at 90°.
5. **One family of sizes.** Pick radii from a doubling series and reuse
   them (1.5 / 3 / 6 / 12, or 2 / 4 / 8 / 16). Inner radius = outer radius −
   wall, so offset walls stay concentric (`form.inset`, never a second
   rounded rectangle with a guessed radius). One chamfer size per part, two
   at most.
6. **Taper toward the free end.** Arms, legs, ribs and tabs narrow away
   from the load. Parallel-sided members read as stock material.
7. **Keep the skin continuous.** Features sit flush with the outline or
   inside it. A leg is the outer wall carried on (the kettle stand's legs),
   not a block added beside it.
8. **Openings have round corners** and follow the outline at a constant
   border (`form.window`). Holes line up on shared axes.

## Print rules that shape the form

- Downward-facing rounding is always a **chamfer** (45° holds; a fillet
  starts horizontal). Upward-facing can be either.
- A top fillet over ~3 mm on a shallow top face shows layer steps. Keep top
  fillets ≤ 2–3 mm, or use a chamfer.
- Concave roots (boss, gusset) rest on what is below them, so they always
  print.
- Build the blend into the primitive (`form.boss`, `form.gusset`), or round
  the 2D outline before extruding. Filleting after a boolean is where OCCT
  fails. When you must, `form.soft` / `form.crisp` step the size down
  instead of failing.

## The styles

The default is all three blended (see "Default: the blend" below). These
are the ingredients, and each can be used pure when a project calls for it.

### Soft

Arcs and tangents. Outlines are hulls and big-radius rounded rectangles
(corner radius ≥ a quarter of the short side; half of it makes a stadium).
Bosses have concave root radii and rounded crowns. Top edges are filleted
1.5–2 mm. Gussets are concave sweeps.
*Reads as:* a consumer product. Friendly, good next to household things.
*Use for:* anything that lives in view in the house, anything handled,
anything near a child.
*Cost:* none in plastic. Top fillets show faint layer steps.

### Facet

One 45° chamfer family and clipped corners. Outlines are polygons with
straight tapers. Bosses have cone roots and chamfered crowns. Gussets are
straight.
*Reads as:* machined tooling. Crisp, technical.
*Use for:* shop and rack parts, jigs, things next to metal hardware.
*Cost:* none. It is the most print-true style, because every surface is at
an angle the printer holds exactly. Clipped bed corners still want a small
radius on big parts, for warp.

### Skeletal

The soft outline, with only the load path left inside it: a rim, a spine,
ribs, round-cornered windows, lands under bosses and bolts.
*Reads as:* a cast or aerospace bracket. The structure is the look.
*Use for:* big parts, arms and frames, anything where filament and print
time matter. It is `lean-structure.md` made visible.
*Cost:* about 30% less plastic on the styleboard bracket (26 vs 37 cm³).
More perimeter, so not always faster on small parts.

### Naive (don't)

Stacked primitives, bare edges, parallel sides. It is on the styleboard as
the before picture. `printcheck` flags its four sharp bed corners.

## Default: the blend

The user's choice (2026-11-24): "blur soft facet and skeletal all
together". The three are not alternatives. Each owns one direction of the
part, which is also where the printer is good at it:

| Where | Which | What that means |
|---|---|---|
| **Plan view (XY)** | soft | One outline of arcs and tangents (`hull2d`, `rrect`). Round-cornered windows. Radii from one series. The printer draws these perfectly. |
| **Elevation (Z)** | facet | Every edge up the print is a 45° chamfer: bed edge 0.6, top edges ~1.2, window rims ~0.8. Bosses get cone roots and chamfered crowns. Gussets and tapers are straight. No fillets in Z, so no layer stair-steps and nothing that needs support. |
| **Inside** | skeletal | Only the load path stays: rim, spine, lands under bosses and bolts. Everything else is open (`form.window`), per `lean-structure.md`. |

One line to remember it: **curves in plan, chamfers in elevation, open in
the middle.** `styleboard/` target `blend` is the reference (29 cm³ against
the naive bracket's 38). The kettle stand rev D is the same language at
full size: a rounded-square ring, 45° seat and bed chamfers, four legs and
nothing between them.

In code: `form.slab(outline, h, style="facet")`, `form.boss(...,
style="facet")`, `form.gusset(..., "facet")`, `form.window(outline, border,
r=...)`, then `form.crisp` on the window rims. A feature that stands up
from the bed (a tab, an upright) is drawn in *its own* plane with the same
soft outline, and its edges are chamfered.

"Open in the middle" applies to faces, not to bars: a narrow arm or post
stays solid (`lean-structure.md`, "Windows only save plastic in wide
faces"). On those, the blend is the outline (the hub runs tangent into the
arm) and the chamfers.

The pure styles above stay available when a project asks for one (a solid
sealing face can't be skeletal; a hidden jig can be plain facet).

Parts nobody sees (the rainwater fittings: "the user does not care how
these parts look") skip the style and keep only rules 3 and 4, which are
strength and fit.

## Checklist before showing a part

- No visible body is a bare box or a bare cylinder standing on a box.
- Every junction has a blend. Every edge is broken.
- Radii come from one series. Inner walls are offsets of outer ones.
- Blend check: curves only in plan, 45° chamfers up the print, and no
  face over ~40 mm left solid without a reason.
- The signature curve is in the XY plane of the print.
- It still passes `printcheck` (the style must never add support).
