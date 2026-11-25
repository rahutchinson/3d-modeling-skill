"""Form helpers: the difference between "a box with a cylinder on it" and a
part that looks designed. See references/form-language.md for when to use
which. Everything here is print-safe by construction: curvature goes in the
XY plane (free on an FDM printer), bed edges get 45° chamfers, and blends are
built into the primitive instead of filleted on after a boolean (which is
where OCCT fillets fail).

Copy this file with the template; parts.py imports from it.
"""
import math
from build123d import (Align, Axis, Circle, Face, Kind, Part, Plane, Pos, Rectangle,
                       RectangleRounded, Rot, Wire, chamfer, extrude, fillet, loft,
                       make_hull, offset, revolve)

MIN = (Align.CENTER, Align.CENTER, Align.MIN)


# --- 2D outlines: draw the plan view from arcs and tangents, never from bare rectangles ----
def hull2d(*circles):
    """Convex outline wrapped around circles given as (x, y, r): a tapered arm
    is two of them, a mounting plate is one per hole. Exact arcs and tangent
    lines, so the outline has no corners at all."""
    edges = [e for x, y, r in circles for e in (Pos(x, y) * Circle(r)).edges()]
    return make_hull(edges).face() if len(circles) > 1 else (Pos(*circles[0][:2]) * Circle(circles[0][2])).face()


def arm2d(r0, r1, length):
    """A tapered arm along +X: big end r0 at the origin, small end r1 at length."""
    return hull2d((0, 0, r0), (length, 0, r1))


def rrect(w, d, r):
    """Rounded rectangle with the radius clamped so it always builds. A radius
    of half the short side is a stadium."""
    r = min(r, w / 2 - 1e-3, d / 2 - 1e-3)
    return RectangleRounded(w, d, r).face() if r > 0.05 else Rectangle(w, d).face()


def clipped(w, d, c):
    """Rectangle with 45° clipped corners: the faceted style's rounded rectangle."""
    c = min(c, w / 2 - 1e-3, d / 2 - 1e-3)
    x, y = w / 2, d / 2
    pts = [(x - c, -y), (x, -y + c), (x, y - c), (x - c, y), (-x + c, y), (-x, y - c), (-x, -y + c), (-x + c, -y)]
    return Face(Wire.make_polygon(pts, close=True))


def inset(face, d):
    """Offset an outline inward by d (outward if negative), keeping arcs
    concentric: the inner wall of a shell, or a window that follows the
    outline at a constant border. Lines and arcs only (no splines; see
    build123d.md, offset curves)."""
    for kind in (Kind.ARC, Kind.INTERSECTION):
        try:
            out = offset(face, -d, kind=kind)
            if out.faces():
                return out.face()
        except Exception:
            pass
    raise ValueError(f"inset by {d:g} leaves nothing (or the outline is not lines and arcs)")


# --- edges ---------------------------------------------------------------------------
def _try(op, shape, edges, size, floor):
    edges = list(edges)
    while edges and size >= floor:
        try:
            out = op(edges, size)
            if out.is_valid and len(out.solids()) == len(shape.solids()):
                return out
        except Exception:
            pass
        size *= 0.7
    return shape


def soft(shape, edges, r, floor=0.3):
    """fillet() that steps the radius down instead of failing; returns the
    shape untouched if nothing down to `floor` builds."""
    return _try(fillet, shape, edges, r, floor)


def crisp(shape, edges, c, floor=0.3):
    """chamfer() with the same fallback."""
    return _try(chamfer, shape, edges, c, floor)


def bed_edges(shape):
    return shape.edges().group_by(Axis.Z)[0]


def top_edges(shape):
    return shape.edges().group_by(Axis.Z)[-1]


def slab(outline, h, bed=0.6, top=1.5, style="soft", z0=0.0):
    """Extrude an outline into a finished body: 45° chamfer on the bed edge
    (elephant foot, and it reads as a shadow line), and the top edge broken
    in the style's way: "soft" = fillet, "facet" = chamfer, "none"."""
    body = extrude(outline, h)
    if bed:
        body = crisp(body, bed_edges(body), min(bed, h / 3))
    if top and style == "soft":
        body = soft(body, top_edges(body), min(top, h / 2 - 0.1))
    elif top and style == "facet":
        body = crisp(body, top_edges(body), min(top, h / 2 - 0.1))
    return Pos(0, 0, z0) * body if z0 else body


# --- blends built into the primitive ---------------------------------------------------
def boss(r, h, root=3.0, top=1.0, style="soft", z0=0.0, bore=0.0):
    """A boss with its transition built in. Unite it with the plate it stands
    on (z0 = the plate's top face): the root is already blended, so there is
    nothing to fillet after the boolean. soft = concave root radius and a
    rounded crown, facet = 45° root cone and a chamfered crown. A root is
    always printable (it rests on the plate)."""
    root, top = min(root, h - top - 0.1), min(top, r - bore - 0.4)
    if style == "soft":
        k = 8                                    # root arc as k chords -> revolve stays analytic-ish and robust
        arc = [(r + root * (1 - math.sin(math.radians(90 * i / k))), root * (1 - math.cos(math.radians(90 * i / k))))
               for i in range(k + 1)]            # (r+root, 0) -> (r, root)
        crown = [(r - top * (1 - math.cos(math.radians(90 * i / k))), h - top * (1 - math.sin(math.radians(90 * i / k))))
                 for i in range(k + 1)]          # (r, h-top) -> (r-top, h)
    elif style == "facet":
        arc, crown = [(r + root, 0), (r, root)], [(r, h - top), (r - top, h)]
    else:
        arc, crown = [(r, 0)], [(r, h)]
    pts = [(bore, 0)] + arc + crown + [(bore, h)]
    body = revolve(Plane.XZ * Face(Wire.make_polygon(pts, close=True)), Axis.Z, 360)
    return Pos(0, 0, z0) * body


def taper(outline0, outline1, h, z0=0.0):
    """Loft between two outlines h apart: a wall that leans, a leg that
    narrows, a flare. Keep the lean within 45° if the wide end is on top."""
    return loft([Plane.XY.offset(z0) * outline0, Plane.XY.offset(z0 + h) * outline1])


def gusset(length, height, t, style="soft"):
    """A rib in the XZ plane, t thick (centred on y = 0), filling the corner
    between a floor (z = 0) and a wall at x = 0. soft = concave sweep (a
    quarter ellipse cut away), facet = straight 45°-ish hypotenuse. Print it
    with its plane vertical, or lying in XY."""
    if style == "soft":
        k = 10
        pts = [(0, 0), (length, 0)] + [
            (length * (1 - math.sin(math.radians(90 * i / k))), height * (1 - math.cos(math.radians(90 * i / k))))
            for i in range(1, k + 1)]
    else:
        pts = [(0, 0), (length, 0), (0, height)]
    return extrude(Plane.XZ * Face(Wire.make_polygon(pts, close=True)), t / 2, both=True)


def round2d(face, r):
    """Round every corner of a 2D outline. Use this, not fillet(face.vertices(), r),
    on any face that came out of a boolean or an offset: those vertices still
    belong to the parent outline, and fillet() quietly returns the PARENT,
    rounded (a window cut became the whole plate). Rebuilding the face from its
    own wire detaches it. The radius steps down until it fits."""
    own = Face(Wire(face.outer_wire().edges()))
    while r >= 0.3:
        try:
            out = fillet(own.vertices(), r)
            if abs(out.area - own.area) < 0.25 * own.area:
                return out.face()
        except Exception:
            pass
        r *= 0.7
    return own


def window(outline, border, r=None, keep=None):
    """The lightening cut for a face: the outline inset by `border` (so the
    window follows the outline at a constant frame width), optionally limited
    to the region `keep`, corners round (a sharp window corner starts cracks
    and looks cheap)."""
    w = inset(outline, border)
    if keep is not None:
        w = (w & keep).face()
    return w if r is None else round2d(w, r)
