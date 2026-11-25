"""Geometry. Every part is a function of the params namespace p and returns
a build123d Part in print orientation (z = 0 on the bed). Booleans are exact
B-rep: no eps overshoot needed, coincident faces are fine."""
from build123d import (Align, Axis, Plane, Pos, RectangleRounded, Text,
                       chamfer, extrude, mirror)

FONT = "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"
TEXT_SCALE = 1 / 0.72      # OpenSCAD text(size=s) == build123d font_size s/0.72


def chamfered_prism(w, d, r, h, c):
    """Rounded prism on the bed with a 45° chamfer on the bed edge
    (self-supporting, unlike a downward fillet, and it eats elephant foot)."""
    body = extrude(RectangleRounded(w, d, r), h)
    return chamfer(body.edges().group_by(Axis.Z)[0], min(c, h / 2))


def tray(p):
    """Open-top box, floor on the bed, no support."""
    h = p.part_h or p.outer_h
    body = chamfered_prism(p.outer_w, p.outer_d, p.corner_r, h, p.bottom_chamfer)
    cavity = Pos(0, 0, p.floor_t) * extrude(RectangleRounded(p.inner_w, p.inner_d, p.corner_r - p.wall), h)
    return body - cavity


def lid(p, h=None):
    """Slips over the tray. Top face on the bed, so the chamfer lands on the
    lid's visible top edge. No support. h = skirt height (the gauge is short)."""
    h = p.lid_h if h is None else h
    body = chamfered_prism(p.lid_outer_w, p.lid_outer_d, p.corner_r + p.lid_clear + p.wall,
                           p.lid_top_t + h, p.bottom_chamfer)
    cavity = Pos(0, 0, p.lid_top_t) * extrude(
        RectangleRounded(p.lid_inner_w, p.lid_inner_d, p.corner_r + p.lid_clear), h)
    part = body - cavity
    if p.label:   # engraved into the bed face (a recess in layers 1-2), mirrored to read from below
        t = mirror(Text(p.label, font_size=5 * TEXT_SCALE, font_path=FONT,
                        align=(Align.CENTER, Align.CENTER)), Plane.YZ)
        part -= extrude(t, 2 * 0.2)
    return part


def gauge(p):
    """Lid-fit gauge: a 6 mm lid at one lid_clear, labelled with it."""
    return lid(p, h=6)
