"""<Project name>: one line on what this is and who/what it is for.

Single source of truth. Units: mm, degrees. Measure once, edit BASE, `make`.
Frame of reference (every part): z = 0 on the print bed, XY centred.
Provenance on every real-world number: MEASURED / PLACEHOLDER / UNVERIFIED.

Any value, base or derived, can be overridden for one build
(`build.py --set lid_clear=0.4 lid`); everything derived after it is
recomputed from the override.
"""
from types import SimpleNamespace

BED = (220, 220, 250)    # ⚠ PLACEHOLDER: your build volume
nozzle, layer_h = 0.4, 0.2

BASE = dict(
    # --- Tray interior: MEASURE THESE ---------------------------------------
    inner_w=80,          # ⚠ PLACEHOLDER: the thing that has to fit inside
    inner_d=50,          # ⚠ PLACEHOLDER
    inner_h=30,          # ⚠ PLACEHOLDER
    wall=1.6,            # 4 perimeters; tune stiffness here first
    floor_t=1.2,         # 6 layers
    corner_r=4,          # vertical-edge radius; the lid derives its own
    bottom_chamfer=0.8,  # 45°, absorbs elephant foot so outer dims stay honest
    # --- Lid fit: UNVERIFIED, the gauge decides -----------------------------------
    lid_clear=0.3,       # ⚠ UNVERIFIED per side: `make gauge` sweeps 0.2..0.6
    lid_h=8,             # skirt height
    lid_top_t=1.2,
    # --- build switches ---------------------------------------------------------
    part_h=None,         # tray height override: 15 = the coupon slice
    label="",            # engraved in the lid's bed face (gauges)
)


def make(**over):
    p = SimpleNamespace(**{**BASE, **{k: v for k, v in over.items() if k in BASE}})
    derived = set()

    def D(name, value):
        derived.add(name)
        setattr(p, name, over.get(name, value))

    D("outer_w", p.inner_w + 2 * p.wall)
    D("outer_d", p.inner_d + 2 * p.wall)
    D("outer_h", p.inner_h + p.floor_t)
    D("lid_inner_w", p.outer_w + 2 * p.lid_clear)
    D("lid_inner_d", p.outer_d + 2 * p.lid_clear)
    D("lid_outer_w", p.lid_inner_w + 2 * p.wall)
    D("lid_outer_d", p.lid_inner_d + 2 * p.wall)
    D("lid_outer_h", p.lid_top_t + p.lid_h)
    unknown = set(over) - set(BASE) - derived
    if unknown:
        raise KeyError(f"unknown param(s): {', '.join(sorted(unknown))}")
    return p


def coerce(text):
    if text in ("true", "false"):
        return text == "true"
    for t in (int, float):
        try:
            return t(text)
        except ValueError:
            pass
    return text.strip('"')


# --- guard rails: one list per part; check() raises with every failure ------------
def rails(p):
    h = p.part_h or p.outer_h
    return {
        "tray": [
            (p.outer_w <= BED[0] and p.outer_d <= BED[1] and h <= BED[2], f"tray exceeds bed: {p.outer_w} x {p.outer_d} x {h}"),
            (p.wall >= 2 * nozzle, "wall thinner than 2 perimeters"),
            (p.corner_r > p.wall, "corner_r must exceed wall or the inner corner goes sharp"),
        ],
        "lid": [
            (p.lid_outer_w <= BED[0] and p.lid_outer_d <= BED[1], f"lid exceeds bed: {p.lid_outer_w} x {p.lid_outer_d}"),
        ],
    }


class RailError(AssertionError):
    pass


def check(p, part):
    bad = [msg for ok, msg in rails(p).get(part, []) if not ok]
    if bad:
        raise RailError(f"{part}: " + "; ".join(bad))


def report(p):
    """What the part prints alongside every build (the old echo() lines)."""
    return "\n".join([
        f"tray outer {p.outer_w:g} x {p.outer_d:g} x {p.part_h or p.outer_h:g}   bed margin {BED[0] - p.outer_w:g} / {BED[1] - p.outer_d:g}",
        f"lid outer {p.lid_outer_w:g} x {p.lid_outer_d:g} x {p.lid_outer_h:g}   clearance/side {p.lid_clear:g}",
    ])
