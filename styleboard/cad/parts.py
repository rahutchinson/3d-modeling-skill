"""One bracket, four ways. Same job, same holes, same print orientation (flat
on the bed, no support): a pivot hub on an arm, a two-bolt pad, and an
upright tab with a gusset. Only the form language changes.

  naive     what we were making: a box, a cylinder, a box, a wedge
  soft      arcs and tangents, blended roots, rounded crowns
  facet     one chamfer family, clipped corners, straight tapers
  skeletal  soft outline, but only the load path: rim, web, ribs, windows
  blend     all three: soft in plan, facet in elevation, skeletal inside
"""
import math
from build123d import (Align, Axis, Box, Circle, Cylinder, Plane, Pos, Rectangle, Rot,
                       extrude, fillet, make_face, Polyline)
import form
from form import MIN

L = 95.0          # hub centre to pad centre
HUB_R, HUB_H, BORE = 16.0, 14.0, 5.2
PAD_W, PAD_L = 44.0, 26.0
T = 5.0           # plate
HOLE, HOLE_Y = 2.2, 13.0
TAB_W, TAB_H, TAB_T = 36.0, 30.0, 4.0
TAB_X = L + PAD_L / 2 - TAB_T / 2
GUS = 14.0
LAND = HUB_R + 5.5      # plate radius under the hub: the boss root lands on it, with a margin


def holes(z1):
    c = Pos(0, 0, -1) * Cylinder(BORE, z1 + 2, align=MIN)
    for y in (-HOLE_Y, HOLE_Y):
        c += Pos(L - 12, y, -1) * Cylinder(HOLE, T + 2, align=MIN)
    return c


def naive(p=None):
    x0, x1 = -HUB_R - 2, L + PAD_L / 2
    body = Pos((x0 + x1) / 2, 0, 0) * Box(x1 - x0, PAD_W, T, align=MIN)
    body += Cylinder(HUB_R, HUB_H, align=MIN)
    body += Pos(TAB_X, 0, 0) * Box(TAB_T, TAB_W, TAB_H, align=MIN)
    wedge = make_face(Polyline((0, 0), (-GUS, 0), (0, GUS), close=True))
    body += Pos(TAB_X - TAB_T / 2, 0, T) * extrude(Plane.XZ * wedge, 2, both=True)
    return body - holes(HUB_H)


def _tab(style, r):
    """The upright tab, drawn in its own plane (YZ) so its outline can curve."""
    if style == "soft":
        f = form.rrect(TAB_W, 2 * TAB_H, r)                 # only the top half shows
    else:
        f = form.clipped(TAB_W, 2 * TAB_H, r)
    f = f & (Pos(0, TAB_H / 2) * Rectangle(TAB_W, TAB_H).face())
    return Pos(TAB_X, 0, 0) * extrude(Plane.YZ * f, TAB_T / 2, both=True)


def soft(p=None):
    # plan view: one outline wrapped around the hub and the pad's corners
    out = form.hull2d((0, 0, LAND), (L, -PAD_W / 2 + 8, 8), (L, PAD_W / 2 - 8, 8),
                      (L + PAD_L / 2 - 8, -PAD_W / 2 + 8, 8), (L + PAD_L / 2 - 8, PAD_W / 2 - 8, 8))
    body = form.slab(out, T, bed=0.6, top=1.5, style="soft")
    body += form.boss(HUB_R, HUB_H - T, root=4, top=2, style="soft", z0=T)
    tab = _tab("soft", 10)
    tab = form.soft(tab, [e for e in tab.edges() if e.center().Z > T + 1 and abs(e.center().X - (TAB_X - TAB_T / 2)) < 0.01], 1.2)
    body += tab
    for y in (-TAB_W / 2 + 5, TAB_W / 2 - 5):
        body += Pos(TAB_X - TAB_T / 2, y, T) * Rot(0, 0, 180) * form.gusset(GUS, TAB_H * 0.6, 3, "soft")
    return body - holes(HUB_H)


def facet(p=None):
    c = 6
    pts = [(-LAND + c, -LAND), (HUB_R, -LAND), (L - PAD_L / 2, -PAD_W / 2), (L + PAD_L / 2 - c, -PAD_W / 2),
           (L + PAD_L / 2, -PAD_W / 2 + c)]
    pts += [(x, -y) for x, y in reversed(pts)] + [(-LAND, LAND - c), (-LAND, -LAND + c)]
    out = make_face(Polyline(*pts, close=True))
    body = form.slab(out, T, bed=0.6, top=1.2, style="facet")
    body += form.boss(HUB_R, HUB_H - T, root=3, top=1.6, style="facet", z0=T)
    body += _tab("facet", 8)
    for y in (-TAB_W / 2 + 5, TAB_W / 2 - 5):
        body += Pos(TAB_X - TAB_T / 2, y, T) * Rot(0, 0, 180) * form.gusset(GUS, GUS, 3, "facet")
    return body - holes(HUB_H)


def skeletal(p=None):
    out = form.hull2d((0, 0, LAND), (L, -PAD_W / 2 + 8, 8), (L, PAD_W / 2 - 8, 8),
                      (L + PAD_L / 2 - 8, -PAD_W / 2 + 8, 8), (L + PAD_L / 2 - 8, PAD_W / 2 - 8, 8))
    web_t, rim = 1.6, 3.2
    body = form.slab(out, web_t, bed=0.4, top=0, style="none")                     # thin web
    body += extrude(out - form.inset(out, rim), T)                                 # rim flange
    body += Cylinder(LAND, T, align=MIN)                       # land under the hub
    body += Pos(L + 2, 0, 0) * extrude(form.rrect(PAD_L - 4 + 8, PAD_W, 8), T)    # land under the bolts
    body = body & extrude(out, HUB_H)
    body += Pos(L / 2, 0, 0) * Box(L, rim, T, align=MIN)                           # spine
    body += form.boss(HUB_R - 3, HUB_H - T, root=3, top=1.5, style="soft", z0=T)
    # windows through the web either side of the spine, following the outline
    x0, x1 = LAND + 3, L - 21                                   # between the hub land and the bolt land
    for sy in (-1, 1):
        half = Pos((x0 + x1) / 2, sy * (rim / 2 + 3 + PAD_W / 2)) * Rectangle(x1 - x0, PAD_W).face()
        body -= Pos(0, 0, -1) * extrude(form.window(out, rim + 3, r=2.5, keep=half), web_t + 2)
    tab = _tab("soft", 10)
    body += tab
    for y in (-TAB_W / 2 + 5, TAB_W / 2 - 5):
        body += Pos(TAB_X - TAB_T / 2, y, T) * Rot(0, 0, 180) * form.gusset(GUS, TAB_H * 0.6, 2.4, "soft")
    return body - holes(HUB_H)


def blend(p=None):
    """All three at once, each where it belongs:
    - plan view (XY) is soft: one outline of arcs and tangents, round windows
    - elevation (Z) is facet: 45° chamfers on every edge, cone roots, straight gussets
    - the inside is skeletal: rim, spine and lands only; the rest is open"""
    out = form.hull2d((0, 0, LAND), (L, -PAD_W / 2 + 8, 8), (L, PAD_W / 2 - 8, 8),
                      (L + PAD_L / 2 - 8, -PAD_W / 2 + 8, 8), (L + PAD_L / 2 - 8, PAD_W / 2 - 8, 8))
    rim, spine = 4.0, 4.0
    body = form.slab(out, T, bed=0.6, top=1.2, style="facet")
    x0, x1 = LAND + 2, L - 21                                  # between the hub land and the bolt land
    for sy in (-1, 1):
        half = Pos((x0 + x1) / 2, sy * (spine / 2 + PAD_W / 2)) * Rectangle(x1 - x0, PAD_W).face()
        win = form.window(out, rim, r=3, keep=half)
        body -= Pos(0, 0, -1) * extrude(win, T + 2)
    # chamfer the window rims too, so the frame reads as one faceted bar all the way round
    inner_top = [e for e in body.edges().group_by(Axis.Z)[-1]
                 if x0 - 1 < e.center().X < x1 + 1 and abs(e.center().Y) < PAD_W / 2 - rim + 0.5]
    body = form.crisp(body, inner_top, 0.8)
    body += form.boss(HUB_R, HUB_H - T, root=3, top=1.6, style="facet", z0=T)
    tab = _tab("soft", 10)                                     # its outline is its own plan view: round
    face_edges = [e for e in tab.edges() if e.center().Z > T + 1 and abs(e.center().X - (TAB_X - TAB_T / 2)) < 0.01]
    body += form.crisp(tab, face_edges, 1.0)
    for y in (-TAB_W / 2 + 5, TAB_W / 2 - 5):
        body += Pos(TAB_X - TAB_T / 2, y, T) * Rot(0, 0, 180) * form.gusset(GUS, GUS, 3, "facet")
    return body - holes(HUB_H)


STYLES = {"naive": naive, "soft": soft, "facet": facet, "skeletal": skeletal, "blend": blend}
