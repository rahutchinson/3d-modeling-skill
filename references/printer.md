# Printer & Materials — Creality K1 SE

> This file is specific to the author's printer. If you fork this skill,
> replace the Machine and Materials sections with your own numbers and
> start your own lab notebook — but keep the format: one entry per
> empirical finding, newest first, with part, date, and verdict. The
> measured entries below are left in as worked examples; they are PETG
> on a K1 SE with a 0.4 mm nozzle and may not transfer to your setup.

## Machine

- Build volume: **220 × 220 × 250 mm**, 0.4 mm nozzle, enclosed, CoreXY.
- When sizing parts, state the margin to the bed explicitly (e.g. "2×2
  bin clears by 45 / 38 / 45 mm") — parts near the envelope are a design
  smell; leave real margin.

## Materials

- **PETG / ASA** for anything cold or load-bearing (freezer parts:
  PLA goes brittle in the cold). [measured context: freezer-organizer]
- PLA: fine for jigs, gauges, indoor fixtures. TODO: note preferred
  brands/profiles once the user supplies them.

## Lab notebook — measured values

The most valuable section of this skill. One entry per empirical
finding. Newest first. Format: value, part/coupon, date, verdict.

- **Crush-rib socket for a Ø23 pole, ribs to Ø22.6 (0.2 mm crush per
  side), in two 25 mm bands: WORKS.** Xmas tree stand hub: a Ø24 bore
  printed vertically, 6 half-round ribs (r 1.2) with 45° ends, one band at
  the mouth and one at the bottom of a 120 mm socket. Four legs on 30 mm
  vertical dovetails (8 mm neck, 45° flanks, 0.2 mm per face, with a 45°
  heel stop) drop into the hub. All PETG, printed as they stand, no
  support. User verdict: "it worked great". This is the second confirmation
  of the 0.2 mm/side dovetail (after by-door-hooks). **Rule: for a deep
  press fit, grip in two short bands, not over the full length.** The
  gauge set was designed but not reported as printed, so 22.6 is a good
  value rather than the best of a sweep. [measured, 2026-12-07,
  xmas-tree-stand]

- **An arm 2–3× stronger than what it hangs from is plastic that can't be
  used.** Camera swing mount rev H → I: bar 20 → 14 wide, upright 30 → 20.4
  wide and 10 → 8 thick, sized to a 30 N pull at the camera. Sliced (4
  walls, 30% gyroid) 80.5 g / 9.6 h → 66.1 g / 7.9 h. Slots in the 14 mm
  bar would have saved nothing. **Not printed yet: log the result, and
  whether it feels stiff enough.** [design, 2026-11-27, camera-swing-mount]

- **A solid tray on solid legs: too much plastic, needed support, WARPED.**
  Kettle scale stand rev C (from a paperloop sketch): 182 × 182 mm, a 4 mm
  solid floor and 8 mm lip on two solid 10 × 182 × 38 mm legs. 299 cm³,
  a 162 mm tunnel ceiling printed on support, 4 h 17 m on the K1 SE in
  PETG. One run cancelled at 54%, the next finished and warped. User
  verdict: "way too much filament ... hard and long to print and failed
  because of warping", and it took three revisions that only added
  fillets. Rebuilt as rev D: a lip-and-45°-seat ring on four corner legs,
  printed rim-down. 57 cm³ (−81%), sliced ~65 g / ~1.5 h, no support.
  **Rev D is NOT PRINTED YET: log its result here.**
  **Rule: model the structure (edge to rest on, points to stand on), not
  the envelope (tray, walls). Run `printcheck` before handing anything
  over. See `lean-structure.md`.** [measured, 2026-11-24, kettle-scale-stand]

- **Large hollow PETG fittings: model a constant-thickness shell, not a
  solid body with a cavity cut out. CONFIRMED.** The rainwater double
  return was first a solid stadium with a hemisphere dome around a 45°
  plenum: 1048 cm³, mostly infill, cancelled at 75% after ~9 h for using
  too much filament. Redesigned so the outside follows the cavity:
  - a 4 mm hip roof parallel to the inner 45° roof
  - 5 mm socket walls
  - the web between sockets hollowed into a pocket open to the bed, with
    a 45° stepped roof (offset 0.5 mm per 0.5 mm up) as built-in support

  Result: 394 cm³ (−62%), 7 h 07 m, no supports. Two printed, verdict
  "fantastic". **Rule: when a part only has to enclose a flow path, offset
  the cavity by the wall instead of hulling the outside. Hollow any solid
  web from the bed with a stepped 45° roof.** The user does not care how
  these parts look. [measured, 2026-11-11/12, rainwater-collection]

- **Print-in-place in PETG, 0.4 mm gaps: WORKED.** This is the
  cabinet-lock rotor, printed inside its stator, door face down. All gaps
  at rest were at least 0.4 mm:
  - radial on vertical walls
  - 0.8 mm vertical between the parallel 45° lip and shoulder faces
  - every downward face over the other part at 45°

  The only support was a tree under the finger. User verdict: "it worked".
  [measured, 2026-10-13, cabinet-lock]
- **A knob screw clamping a printed post through a door: 0.5 mm proud is
  NOT ENOUGH.** On the cabinet lock, the pinion's post stuck 0.5 mm out
  past a 20 mm door. Tightening the knob still clamped the door, and the
  pinion wouldn't turn.
  - Likely causes: the knob base is dished, or the door finish and
    thickness vary.
  - Now 1.0 mm (unverified). The proud length is also the part's axial
    float, so design clearance for it.

  [measured, 2026-10-13, cabinet-lock]
- **Slip-over clamp slack, 0.6 mm total across a 27 mm span: CONFIRMED
  GOOD.** This is a PETG C-clamp (3 mm walls) that hooks over a monitor's
  top edge. It was printed on its side with all walls vertical and no support.
  User verdict on the 15 mm coupon: "perfect". This is a good starting
  value for friction-free hook-over clamps on rigid objects. It is a third
  kind of fit, different from finger joints (0.15/side) and stacking pockets
  (0.8). [measured, 2026-09, magtag-monitor-mount]
- **Drop-in pocket for a 7" display (165 × 101 glass + PCB), 0.4 mm per
  side: TOO TIGHT.** This is a 16 mm deep pocket in a frame printed
  rear-down, with the pocket walls vertical. User verdict: "a little too
  tight". Caveat: the 165 mm width was a placeholder (too long for the
  calipers), so part of the interference may be dimensional, not
  clearance. Now 0.7/side, unverified. Long perimeter fits around a
  rigid panel want more than the 0.6 total that worked for the clamp.
  [measured, 2026-12-04, seven-screen-holder]
- **Finger-joint clearance, flat-printed panels**: 0.30 mm per side is
  **too loose** — visible play at the corner on the freezer v5 1×1.
  That number was inherited from a v3 guess and never validated. Now
  0.15 mm/side (≈ 0.375 × nozzle, the community "snug" figure), which
  is *unconfirmed* — reprint before trusting.
  **Rule: interlocking joints want far less clearance than large
  perimeter-length mating faces. Don't reuse a stacking-fit number
  (0.8 mm) for a finger/tooth joint — they're two different problems.**
  [measured, 2026-08]
- **Stacking pocket printed flat = a real cantilever**: flat-printing a
  wall panel puts the pocket's lateral locating face at Z = notch_w
  (2.4 mm), so one layer starts ~4 mm out over air, anchored along its
  full length. Printed **with** support: "rough but usable" — it seats,
  but the face is textured. Upright (v4) this same feature was an easy
  radial step, so this is a cost flat printing *added*.
  **Open: whether it can be made support-free.** A 45° self-supporting
  ramp is geometrically possible but trades away pocket engagement
  (the groove must stay ≥ lip-thickness deep for its full depth, so
  ramping it shallow shortens the usable engagement) — needs a gauge
  print of both profiles before choosing. [measured, 2026-08]
- **Elephant foot no longer reaches the pocket when flat-printed**:
  upright, the pocket sat in the first 4 mm of print height, exactly
  where first-layer squish pushes material *into* the groove — a stated
  reason `pocket_slop` needed its own generous knob. Flat, that face is
  2.4 mm up and unaffected by first-layer squish, so the original
  justification for a large `pocket_slop` is **weaker in v5 than it was
  in v4**. 0.8 mm may now be more clearance than needed; worth a
  re-gauge. [inference from measured orientation change, 2026-08]
- **Stacking pocket clearance (`pocket_slop`) = 0.8 mm: CONFIRMED
  GOOD.** User verdict on the printed test: "the .8 work great."
  Supersedes the earlier confounded 0.4 mm result (those coupons had
  support in the groove, whose residue reads as "too tight" — that's
  where the never-support-a-fit-tested-pocket rule came from).
  Caveat: confirmed in the **upright** v4 orientation; v5 prints this
  face flat with support, which is a different surface. [measured, 2026-07]
- **Perforated faces print flat — CONFIRMED.** v4 freezer bins put a
  honeycomb in upright walls, which slices as a horizontal bridge over
  every hole all the way around the perimeter loop; printed rough and
  failed. v5 prints the same panels flat, turning every hole into a
  straight through-cut: **"much better"** on the 1×1, honeycomb and
  handle openings clean. The orientation rule is now measured on both
  sides of the experiment, not just the failure.
  **Rule: perforated/honeycomb faces get printed flat on the bed, not
  upright.** [measured, 2026-07 failure / 2026-08 confirmation]

- **45° dovetail slide fit at 0.2 mm/side (normal to every face) — WORKS.**
  by-door-hooks: a 10→18 mm, 4 mm tall dovetail mount and a channel cut
  0.2 mm bigger (offset of every face), both printed back-on-the-bed in
  PETG, channel flanks as 45° overhangs and a ~19 mm ceiling bridge.
  User verdict: "I used the shaker and they work ok." Gauges for
  0.15–0.35 exist but weren't needed. [measured, 2026-11]

## TODO (fill from real prints)

- Kettle stand rev D: does a 2.4 mm ring with R14 corners stay flat at
  179 mm? Does the kettle base sit well on a 45° seat?
- `printcheck --slice` hours against real prints (one point so far: 4.7 h
  estimated, 4 h 17 m real).

- First-layer / elephant-foot compensation that works on this bed.
- Hole diameter shrinkage (design Ø vs measured Ø) for PETG.
- Threaded-insert pocket sizes that work.
- Minimum wall count / thickness where PETG bins stop feeling flexy
  (freezer project tuning order was: `wall`, then `hex_gap`, then
  `face_border`).
