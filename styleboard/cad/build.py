#!/usr/bin/env python3
"""Styleboard: the same bracket in each form language (references/form-language.md).

  build.py                 every style -> step/ + stl/
  build.py --list
Viewer contract: build.py --stl FILE TARGET ; build.py --probe a,b
"""
import argparse, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import parts  # noqa: E402
from build123d import export_step, export_stl  # noqa: E402

NOTE = {"naive": "what to stop making: stacked primitives, bare edges",
        "soft": "arcs and tangents, blended roots, rounded crowns",
        "facet": "one chamfer family, clipped corners, straight tapers",
        "skeletal": "only the load path: rim, spine, ribs, windows",
        "blend": "soft in plan, facet in elevation, skeletal inside"}


def line(name, s):
    return f"{name}: {NOTE[name]}   {s.volume / 1000:.1f} cm³ ({s.volume / parts.naive().volume * 100:.0f}% of naive)"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("targets", nargs="*")
    ap.add_argument("--set", action="append", default=[])
    ap.add_argument("--stl")
    ap.add_argument("--probe")
    ap.add_argument("--stl-tol", type=float, default=0.01)
    ap.add_argument("--list", action="store_true")
    a = ap.parse_args()
    if a.probe is not None:
        print("PROBE {}")
        return
    if a.list:
        for n, t in NOTE.items():
            print(f"{n:10} {t}")
        return
    if a.stl:
        s = parts.STYLES[a.targets[0]]()
        export_stl(s, a.stl, tolerance=a.stl_tol, angular_tolerance=min(0.1, a.stl_tol * 10))
        print(line(a.targets[0], s))
        return
    root = HERE.parent
    for n in a.targets or list(parts.STYLES):
        s = parts.STYLES[n]()
        if not s.is_valid or len(s.solids()) != 1:
            sys.exit(f"{n}: invalid")
        for d in ("step", "stl"):
            (root / d).mkdir(exist_ok=True)
        export_step(s, str(root / "step" / f"{n}.step"))
        export_stl(s, str(root / "stl" / f"{n}.stl"), tolerance=0.01, angular_tolerance=0.1)
        print(line(n, s))


if __name__ == "__main__":
    main()
