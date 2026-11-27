# Lean structure: only the material the job needs

Read this before modelling anything new. It exists because of the kettle
scale stand (2026-11-24): a part whose whole job is "hold a kettle base
38 mm up" came out as 299 cm³ of solid slab and solid legs, needed support
under a 162 mm ceiling, took 4 h 17 m, warped, and went through three
revisions that only added fillets. Rebuilt from the load path it is 57 cm³,
~1.5 h, no support (`3d-prints/kettle-scale-stand`, the worked example).

The failure was not a wrong dimension. It was modelling the *envelope* of
the thing (a tray, two walls) instead of the *structure* (an edge to rest
on, four points to stand on).

## The order to design in

Do these in order, in your head or in the README, before any geometry.

1. **Interfaces.** List only the surfaces that touch something: what rests
   on the part, what it rests on, what must pass through or past it. For the
   stand: the kettle base's bottom edge, the counter, a 130 × 33 tunnel, a
   cord. Everything else in the part is optional and has to earn its place.
2. **Load path.** Draw the straight line each load takes from where it
   enters to where it leaves. Put material on those lines and nowhere else.
   A rigid object needs holding at its edge or at three or four points, not
   a floor under all of it. A load going straight down needs legs, not
   walls.
3. **Print orientation, before the shape is fixed.** Choose it so nothing
   needs support, then shape the part to suit it (see "Designing support
   out"). Try the part upside down and on its side before accepting any
   bridge or support. **A print problem is a design problem: never hand it
   to the user as a question** ("should I print it upside down with
   supports?"). Solve it, and say what you did.
4. **Section.** Give each member the thinnest section that carries its load
   (table below), and stiffen with shape, not thickness: an L, a T, a rim, a
   corrugation, a curve.
5. **Budget.** Estimate the plastic before modelling ("a ring and four legs:
   about 60 cm³"). Then run `printcheck` and compare.

## Sections that are enough (PETG, 0.4 nozzle)

Starting points, [rule of thumb] until a print says otherwise. Thicker
needs a reason written next to the param.

| Member | Section |
|---|---|
| Wall, lip, skirt that only locates something | 1.6–2.4 mm (4–6 perimeters) |
| Leg or post in compression, under ~5 kg | 2.4–3.2 mm wall, wrapped into an L or a curve |
| Plate that spans and carries a hand-scale load | 2–3 mm with a rim or ribs, not 4–5 solid |
| Rib | 1.6–2.4 mm thick, 3–5× that tall |
| Boss around a screw | hole + 2–3 mm wall |
| Anything over 5 mm thick | must be a named load path (a pivot post, a bolted joint) |

A solid section thicker than its walls plus top and bottom skins is mostly
infill. It costs time and warp force and adds little: stiffness comes from
where the perimeters are, so moving the same plastic outward into a rim is
both lighter and stiffer.

## Size to the weakest link

Nothing needs to be stronger than what it hangs from. Write down a design
load, find the weakest thing in the chain (often tape, a screw in
particleboard, a magnet), and size every member to that, with the members
in order: each one a little stronger than the one it hangs from, never
several times stronger. The camera swing mount (2026-11-27) hung from a
Ø50 tape pad, yet its upright was 2.3× stronger than its bar, and its bar
far stronger than the tape. Sizing to a stated 30 N pull took it from
80.5 g to 66.1 g with every fit check still passing. Put the design load
in `params.py` and a guard rail on the section modulus, so the number is
explicit and can be argued with.

**Windows only save plastic in wide faces.** A member under about 20 mm
wide, sliced with 4 walls, is already all perimeter: cutting a slot in it
makes two rails with *more* perimeter, and it comes out heavier and
weaker. On narrow members the saving is in the section (width × depth),
not in holes. Check with `printcheck --slice`, not with the cm³ figure.

## Moves, in the order to reach for them

- **Open the middle.** A floor under a rigid object becomes a ring or a
  frame. A wall that only locates becomes a few tabs.
- **Corners, not runs.** Legs and supports go at the corners, wrapped round
  them, and the runs between are open.
- **Merge features that sit side by side.** A lip and a ledge became one
  ring whose 45° face is both the seat and the lip's buttress.
- **Follow the cavity.** When a part encloses something, offset that
  something by the wall. Never cut a cavity out of a solid block (the
  rainwater double return, `printer.md`: 1048 → 394 cm³).
- **Taper to the lightly loaded end.** Arms, legs and ribs narrow away from
  the load. It saves plastic and it looks intended.
- **Windows.** Any face over ~40 mm across that is not a sealing or bearing
  surface gets an opening with round corners (`form.window`), with the
  frame left on the load path.

## Designing support out

| Problem as first drawn | Fix |
|---|---|
| Flat ceiling over a gap (table, tunnel, shelf) | Print it upside down so the ceiling is on the bed and the gap opens upward. |
| Ledge or lip sticking out sideways | Make its underside a 45° corbel off the wall. Or flip so it is on the bed. |
| Ledge that must be flat (a seat) | Ask whether 45° will do: an edge seats on a chamfer and self-centres. If not, bridge it in short tabs (≤ 25 mm) between solid ends. |
| Hole through a vertical wall | Teardrop it, or give it a 45° peaked roof. Under ~6 mm it bridges as it is. |
| Opening in a vertical wall | Leave it open to the top of the print, or arch it at 45°. |
| Roof over a pocket | Step it at 45° (the rainwater pocket). |
| Nothing fits one orientation | Split into parts that each print flat, and count the cost. |

Bridges up to about 25 mm are measured fine (`design-for-printing.md`).
Longer ones are support, and support is a design failure unless you say why
it could not be avoided.

## Warp (PETG on the K1 SE)

The stand warped. What pulls a corner off the bed is the shrinkage of the
solid plastic above it, over its length, so:

- Keep long solid members off the bed and out of the first 10 mm: two solid
  10 × 182 mm strips with a 182 mm slab above them was the worst case.
- Bed contact should be thin (wall-width lines), or broken up, not a slab.
  Over about 100 cm² of solid contact, or over ~120 mm long, open it into a
  frame.
- **Round the bed outline**: R ≥ 5 on every bed corner, more on big parts
  (R14 on the 179 mm stand). Sharp corners are where the peel starts.
- Chamfer the bed edge 0.6 mm (elephant foot) rather than leaving it sharp.
- Less plastic above means less pull. The lean design is also the flat one.

[measured failure 2026-11-24; the fixes are rule of thumb until the rebuilt
stand prints. Record the result in `printer.md`.]

## The gate: `printcheck`

```
b3dpy ~/.claude/skills/3d-modeling/tools/b3d/printcheck.py step/<part>.step
b3dpy .../printcheck.py --slice step/<part>.step     # + real grams and hours (OrcaSlicer CLI)
make budget                                           # in a template project
```

It reads the part in its print orientation and reports plastic, mean
section, bed contact, overhang past 45°, and flat ceilings with their span.
It flags SUPPORT, BRIDGE, WARP, THICK and HEAVY. **A part is not done while
it has a flag you cannot justify in one sentence**, and the numbers go in
the hand-off: "57 cm³, ~65 g, ~1.5 h, no support". Rev C of the stand
flags SUPPORT and BRIDGE (143 mm); the rebuild is clean.

`--slice` uses a generic K1 SE PETG profile (4 walls, 15% gyroid). It put
rev C at 4.7 h against a real 4 h 17 m, so treat its hours as ±15%.

## Fewer revisions

Three revisions of the stand were spent on things the first one should have
had. Before showing a first version:

- It is already lean (this file) and already styled (`form-language.md`).
  "Make it smoother" and "use less plastic" should never be a revision.
- It already prints without support, in a stated orientation.
- Questions are only about **function** the user alone knows (does a cord
  come out the back? does the base have feet?). Anything about wall
  thickness, radii, orientation or how to print it is yours to decide,
  state, and move on.
- Say what you assumed about how the mating object sits (the 45° seat
  assumes the kettle base can rest on its edge). That is the one kind of
  assumption that sinks a design.
