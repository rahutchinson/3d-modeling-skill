#!/usr/bin/env python3
"""Interference checks: exact B-rep intersections. An `empty` pair reports
its closest approach (minimum distance); a `hit` reports the overlap volume.
Every must-be-empty check has a control that must collide, so a placement
bug can't read as a pass."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import params, parts  # noqa: E402
from build123d import Pos, Rot  # noqa: E402

HIT_MM3 = 1e-4


def seated_lid(p, lift=0.0):
    """The lid flipped onto the tray, resting on its rim (+ lift)."""
    return Pos(0, 0, p.outer_h + p.lid_top_t + lift) * Rot(180, 0, 0) * parts.lid(p)


def pair(over, lift=0.0):
    p = params.make(**over)
    return parts.tray(p), seated_lid(p, lift)


CHECKS = [   # name, expect, overrides, lid lift
    ("lid_seated", "empty", {}, 0.0),        # rests on the rim: gap 0 (touching) is right
    ("lid_hover_side_gap", "empty", {}, 1.0),   # lifted 1 mm: the gap reported is the side clearance
    ("lid_on_tray_control", "hit", {"lid_inner_w": 80}, 0.0),   # control: lid bore narrower than the tray
]


def main():
    fail = 0
    for name, expect, over, lift in CHECKS:
        a, b = pair(over, lift)
        common = a & b
        v = sum(s.volume for s in common.solids()) if common else 0.0
        got = "hit" if v > HIT_MM3 else "empty"
        what = f"gap {a.distance_to(b):.3f} mm" if got == "empty" else f"{v:.3g} mm³"
        ok = got == expect
        fail += not ok
        print(f"{'ok' if ok else 'FAIL':6} {name:24} {got}, {what}" + ("" if ok else f"  (expected {expect})"))
    sys.exit(1 if fail else 0)


if __name__ == "__main__":
    main()
