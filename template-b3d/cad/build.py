#!/usr/bin/env python3
"""Build parts to STEP (exact geometry, slice it directly) and STL.

  build.py                     every part (default group "all")
  build.py coupon gauge        targets or groups
  build.py --list | --report
  build.py --set lid_clear=0.4 --out /tmp/x lid

Viewer contract (scadview "engine": "build123d"):
  build.py --stl FILE [--set k=v]... TARGET
  build.py --probe a,b [--set k=v]...  ->  PROBE {json}  or  ERROR: <rails>
"""
import argparse, json, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import params, parts  # noqa: E402
from build123d import export_step, export_stl, import_step  # noqa: E402

# name -> (part function, rail group, overrides, note)
T = {
    "tray":   (parts.tray, "tray", {}, "floor down, no support"),
    "lid":    (parts.lid, "lid", {}, "top down, no support"),
    "coupon": (parts.tray, "tray", dict(part_h=15), "PRINT FIRST: 15 mm tray slice with every functional feature"),
}
GAUGE_CLEARS = (0.2, 0.3, 0.4, 0.5, 0.6)
for c in GAUGE_CLEARS:   # one variable per sweep; pick by feel, set lid_clear, log it in printer.md
    T[f"gauge_{c}"] = (parts.gauge, "lid", dict(lid_clear=c, label=str(c)), f"lid gauge, clearance {c}")
GROUPS = {"all": ["tray", "lid"], "gauge": [f"gauge_{c}" for c in GAUGE_CLEARS]}


def build(name, sets=None):
    fn, group, over, _ = T[name]
    p = params.make(**{**over, **(sets or {})})
    params.check(p, group)
    return fn(p)


def roundtrip(shape, f):
    """Re-read the STEP: some OCCT geometry (offset curves) writes fine but
    imports as nothing, and a slicer would silently drop it."""
    back = import_step(str(f))
    want = sorted(s.volume for s in shape.solids())
    got = sorted(s.volume for s in back.solids())
    if len(want) != len(got) or any(abs(a - b) > 5e-4 * a for a, b in zip(want, got)) or not back.is_valid:
        f.rename(f.with_suffix(".step.bad"))
        raise SystemExit(f"{f}: STEP round trip lost geometry ({len(want)} solids -> {len(got)}); left as {f.name}.bad")


def write(shape, name, out, step=True, stl=True, tol=0.01):
    files = []
    if step:
        f = Path(out) / "step" / f"{name}.step"
        f.parent.mkdir(parents=True, exist_ok=True)
        export_step(shape, str(f))
        roundtrip(shape, f)
        files.append(f)
    if stl:
        f = Path(out) / "stl" / f"{name}.stl"
        f.parent.mkdir(parents=True, exist_ok=True)
        export_stl(shape, str(f), tolerance=tol, angular_tolerance=min(0.1, tol * 10))
        files.append(f)
    return files


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("targets", nargs="*")
    ap.add_argument("--set", action="append", default=[], metavar="K=V")
    ap.add_argument("--out", default=str(HERE.parent))
    ap.add_argument("--no-stl", action="store_true")
    ap.add_argument("--no-step", action="store_true")
    ap.add_argument("--stl-tol", type=float, default=0.01, help="mm chordal (0.001 for stldiff)")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--report", action="store_true")
    ap.add_argument("--stl", metavar="FILE")
    ap.add_argument("--probe", metavar="A,B")
    a = ap.parse_args()
    sets = {k: params.coerce(v) for k, v in (kv.split("=", 1) for kv in a.set)}
    if a.list:
        for g, ns in GROUPS.items():
            print(f"{g:16} {' '.join(ns)}")
        for n, (*_, note) in T.items():
            print(f"{n:16} {note}")
        return
    if a.report:
        print(params.report(params.make(**sets)))
        return
    if a.probe is not None:
        p = params.make(**sets)
        bad = [m for rs in params.rails(p).values() for ok, m in rs if not ok]
        if bad:
            print("ERROR: " + "; ".join(bad))
            return
        print("PROBE " + json.dumps({k: getattr(p, k) for k in a.probe.split(",")
                                     if isinstance(getattr(p, k, None), (int, float))}))
        return
    if a.stl:
        shape = build(a.targets[0], sets)
        export_stl(shape, a.stl, tolerance=a.stl_tol, angular_tolerance=min(0.1, a.stl_tol * 10))
        print(params.report(params.make(**{**T[a.targets[0]][2], **sets})))
        return
    names = [n for t in (a.targets or ["all"]) for n in GROUPS.get(t, [t])]
    for n in dict.fromkeys(names):
        if n not in T:
            sys.exit(f"unknown target {n!r} (--list)")
        t0 = time.time()
        shape = build(n, sets)
        files = write(shape, n, a.out, not a.no_step, not a.no_stl, a.stl_tol)
        print(f"{n:14} {shape.volume:10.1f} mm³ {time.time() - t0:4.1f}s  " + "  ".join(str(f.relative_to(a.out)) for f in files))


if __name__ == "__main__":
    main()
