#!/usr/bin/env python3
"""Print budget for a part in its print orientation (z = 0 on the bed): how
much plastic, how much of it is structure, what needs support, and how it
sits on the bed. Run it before calling a design done, and quote its numbers.

  printcheck step/part.step [more.stl ...]
  printcheck --slice step/part.step       also slice with OrcaSlicer: real grams and hours
  printcheck --max-g 80 --strict ...      exit 1 on any flag (for `make budget`)

What it flags (thresholds are flags to look at, not laws; see
references/lean-structure.md for what to do about each):
  SUPPORT   downward faces steeper than --limit (45°) that aren't on the bed
  BRIDGE    flat ceilings spanning more than --bridge (25 mm measured ok)
  WARP      bed contact that is a big solid slab, a long solid strip under a lot
            of plastic, or long with sharp corners
  THICK     mean section over --thick (6 mm): mostly infill, not structure
  HEAVY     estimate over --max-g

The mass estimate assumes 1.2 mm of skin on every surface and --infill of
the rest; --slice replaces it with the slicer's number.
"""
import argparse, json, math, shutil, struct, subprocess, sys, tempfile
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
SKIN = 1.2          # mm: 4 walls are 1.6, top/bottom ~1.0


def read_tris(path):
    if str(path).lower().endswith((".step", ".stp")):
        from build123d import import_step
        V, T = import_step(str(path)).tessellate(0.02, 0.1)
        return np.array([[v.X, v.Y, v.Z] for v in V], dtype=float)[np.array(T)]
    data = open(path, "rb").read()
    if data[:5] == b"solid" and b"facet" in data[:400]:
        v = [list(map(float, l.split()[1:4])) for l in data.decode(errors="replace").splitlines()
             if l.strip().startswith("vertex")]
        return np.array(v, dtype=float).reshape(-1, 3, 3)
    n = struct.unpack("<I", data[80:84])[0]
    rec = np.frombuffer(data[84:84 + 50 * n], dtype=np.dtype([("n", "<3f4"), ("v", "<9f4"), ("a", "<u2")]))
    return rec["v"].astype(float).reshape(-1, 3, 3)


def islands(tris):
    """Group triangles that share vertices; returns a label per triangle."""
    keys = np.round(tris.reshape(-1, 3), 3)
    _, inv = np.unique(keys, axis=0, return_inverse=True)
    inv = inv.reshape(-1, 3)
    parent = np.arange(inv.max() + 1)

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    for a, b, c in inv:
        ra, rb, rc = find(a), find(b), find(c)
        parent[rb] = ra
        parent[rc] = ra
    return np.array([find(a) for a in inv[:, 0]])


def min_width(pts):
    """Narrowest extent of a 2D point set over all directions (a bridge spans
    its ceiling's narrow way)."""
    best = math.inf
    for deg in range(0, 180, 5):
        d = np.array([math.cos(math.radians(deg)), math.sin(math.radians(deg))])
        s = pts @ d
        best = min(best, s.max() - s.min())
    return best


def sharp_corners(tris, lab, l):
    """Count convex bed-contact corners sharper than ~R1 for one island: the
    outline's boundary vertices where the edge direction turns > 60° at once."""
    t = tris[lab == l][:, :, :2]
    edges = {}
    for tri in np.round(t, 3):
        for i in range(3):
            a, b = tuple(tri[i]), tuple(tri[(i + 1) % 3])
            k = (a, b) if a < b else (b, a)
            edges[k] = edges.get(k, 0) + 1
    nbr = {}
    for (a, b), n in edges.items():
        if n == 1:
            nbr.setdefault(a, []).append(b)
            nbr.setdefault(b, []).append(a)
    n = 0
    for v, ns in nbr.items():
        if len(ns) != 2:
            continue
        d1 = np.subtract(v, ns[0]); d2 = np.subtract(ns[1], v)
        l1, l2 = np.linalg.norm(d1), np.linalg.norm(d2)
        if l1 < 1e-6 or l2 < 1e-6:
            continue
        turn = math.degrees(math.acos(np.clip(d1 @ d2 / (l1 * l2), -1, 1)))
        if turn > 60 and min(l1, l2) > 2.0:      # two real straight edges meeting
            n += 1
    return n


def analyse(path, a):
    tris = read_tris(path)
    v0, v1, v2 = tris[:, 0], tris[:, 1], tris[:, 2]
    cr = np.cross(v1 - v0, v2 - v0)
    area = np.linalg.norm(cr, axis=1) / 2
    ok = area > 1e-9
    tris, cr, area = tris[ok], cr[ok], area[ok]
    nz = cr[:, 2] / (2 * area)
    zc = tris[:, :, 2].mean(1)
    lo, hi = tris.reshape(-1, 3).min(0), tris.reshape(-1, 3).max(0)
    vol = abs(np.einsum("ij,ij->i", tris[:, 0], np.cross(tris[:, 1], tris[:, 2])).sum()) / 6
    A = area.sum()
    size = hi - lo
    r = dict(file=str(path), volume_cm3=vol / 1000, area_cm2=A / 100, bbox=[round(float(s), 1) for s in size],
             z_min=float(lo[2]), flags=[])
    skin = min(vol, A * SKIN)
    r["est_g"] = a.density * (skin + a.infill * (vol - skin)) / 1000
    r["solid_g"] = a.density * vol / 1000
    r["mean_section"] = 2 * vol / A          # a plate of thickness t has 2V/A = t
    r["fill"] = vol / max(float(np.prod(size)), 1e-9)

    # --- bed contact ------------------------------------------------------
    bed = (nz < -0.999) & (np.abs(zc - lo[2]) < 0.02)
    r["bed_cm2"] = area[bed].sum() / 100
    r["bed_islands"] = []
    if bed.any():
        bt = tris[bed]
        lab = islands(bt)
        ba = area[bed]
        for l in np.unique(lab):
            pts = bt[lab == l].reshape(-1, 3)[:, :2]
            span = float(np.linalg.norm(pts.max(0) - pts.min(0)))
            ext = pts.max(0) - pts.min(0)
            isl = dict(cm2=float(ba[lab == l].sum() / 100), span=span, ext=[float(ext[0]), float(ext[1])],
                       sharp=sharp_corners(bt, lab, l))
            # how solid the contact is: its area against its own bounding box
            isl["solid"] = isl["cm2"] * 100 / max(ext[0] * ext[1], 1e-9)
            r["bed_islands"].append(isl)
        r["bed_islands"].sort(key=lambda i: -i["cm2"])
        big = r["bed_islands"][0]
        if big["cm2"] > a.warp_cm2 and big["solid"] > 0.5 and max(big["ext"]) > a.warp_span:
            r["flags"].append(f"WARP: a solid {big['ext'][0]:.0f} x {big['ext'][1]:.0f} mm slab on the bed "
                              f"({big['cm2']:.0f} cm²). Open it into a frame or ribs, or stand it on an edge.")
        elif max(big["ext"]) > a.warp_span and min(big["ext"]) >= 8 and big["solid"] > 0.5 and vol > 100e3:
            r["flags"].append(f"WARP: a solid {big['ext'][0]:.0f} x {big['ext'][1]:.0f} mm strip on the bed under "
                              f"{vol / 1000:.0f} cm³ of plastic. Long solid members pull their ends up: thin them to "
                              f"walls, break them into corner legs, and cut the mass above.")
        elif max(big["ext"]) > a.warp_span and big["sharp"]:
            r["flags"].append(f"WARP: {max(big['ext']):.0f} mm of bed contact with {big['sharp']} sharp corner(s). "
                              f"Round the bed outline (R ≥ 5) so the corners can't peel.")
    else:
        r["flags"].append(f"no flat face on the bed (lowest point z = {lo[2]:.2f}): is this the print orientation?")

    # --- overhangs and bridges -----------------------------------------------
    thresh = -math.sin(math.radians(a.limit + 2))        # +2° tessellation slack
    down = (nz < thresh) & ~bed & (zc > lo[2] + 0.02)
    flat = down & (nz < -0.999)
    slope = down & ~flat
    r["support_cm2"] = area[slope].sum() / 100
    if area[slope].sum() > a.support_mm2:
        zs = zc[slope]
        r["flags"].append(f"SUPPORT: {area[slope].sum():.0f} mm² of overhang past {a.limit:g}° "
                          f"(z {zs.min():.1f}–{zs.max():.1f}). Chamfer it to 45°, or turn the part.")
    r["bridges"] = []
    if flat.any():
        ft = tris[flat]
        fa = area[flat]
        lab = islands(ft)
        for l in np.unique(lab):
            ar = fa[lab == l].sum()
            if ar < 2.0:
                continue
            pts = ft[lab == l].reshape(-1, 3)
            r["bridges"].append(dict(z=float(pts[:, 2].mean()), mm2=float(ar), span=float(min_width(pts[:, :2]))))
        r["bridges"].sort(key=lambda b: -b["span"])
        for b in r["bridges"]:
            if b["span"] > a.bridge:
                r["flags"].append(f"BRIDGE: flat ceiling at z {b['z']:.1f} spans {b['span']:.0f} mm ({b['mm2']:.0f} mm²). "
                                  f"Over {a.bridge:g} mm it needs support: arch it at 45°, or turn the part.")
    if r["mean_section"] > a.thick:
        r["flags"].append(f"THICK: mean section {r['mean_section']:.1f} mm, so most of this is infill. "
                          f"Shell it, rib it, or cut windows; put thickness only on the load path.")
    if a.max_g and r["est_g"] > a.max_g:
        r["flags"].append(f"HEAVY: ~{r['est_g']:.0f} g against a {a.max_g:g} g budget.")
    return r


def slice_orca(path, tris_path=None):
    """Real grams and hours from OrcaSlicer's CLI (K1 SE, 0.2 mm, 4 walls, 15% gyroid, PETG)."""
    exe = shutil.which("orca-slicer")
    if not exe:
        return None
    cfg = HERE / "slicer"
    with tempfile.TemporaryDirectory() as out:
        src = Path(path)
        if src.suffix.lower() in (".step", ".stp"):      # the CLI wants a mesh
            from build123d import import_step, export_stl
            stl = Path(out) / (src.stem + ".stl")
            export_stl(import_step(str(src)), str(stl), tolerance=0.02, angular_tolerance=0.2)
            src = stl
        r = subprocess.run([exe, "--load-settings", f"{cfg / 'machine.json'};{cfg / 'process.json'}",
                            "--load-filaments", str(cfg / "filament.json"), "--slice", "0",
                            "--export-statistics", "--outputdir", out, str(src)],
                           capture_output=True, text=True, timeout=900)
        st = Path(out) / "plate_1.statistics.json"
        if not st.exists():
            return dict(error=(r.stdout + r.stderr)[-300:].strip())
        s = json.loads(st.read_text())["summary"]
    return dict(g=s["weight"], h=s["time"] / 3600)


def show(r, a):
    x, y, z = r["bbox"]
    print(f"{Path(r['file']).name}")
    print(f"  size      {x:g} x {y:g} x {z:g} mm   bed margin {a.bed[0] - x:g} / {a.bed[1] - y:g}")
    line = f"  plastic   {r['volume_cm3']:.1f} cm³ solid   ~{r['est_g']:.0f} g at {a.infill * 100:g}% infill"
    if r.get("sliced") and "g" in r["sliced"]:
        line += f"   SLICED {r['sliced']['g']:.0f} g, {r['sliced']['h']:.1f} h"
    elif r.get("sliced"):
        line += f"   (slice failed: {r['sliced']['error'][:80]})"
    elif a.slice:
        line += "   (no orca-slicer on this machine: rerun with B3D_LOCAL=1)"
    print(line)
    print(f"  section   mean {r['mean_section']:.1f} mm   fills {r['fill'] * 100:.0f}% of its bounding box")
    if r["bed_islands"]:
        big = r["bed_islands"][0]
        print(f"  bed       {r['bed_cm2']:.1f} cm² in {len(r['bed_islands'])} patch(es); largest "
              f"{big['ext'][0]:.0f} x {big['ext'][1]:.0f} mm, {big['solid'] * 100:.0f}% solid, {big['sharp']} sharp corner(s)")
    br = [b for b in r["bridges"] if b["span"] > 1]
    print(f"  overhang  {r['support_cm2'] * 100:.0f} mm² past {a.limit:g}°   "
          + (f"{len(br)} flat ceiling(s), longest span {br[0]['span']:.0f} mm" if br else "no flat ceilings"))
    for f in r["flags"]:
        print(f"  ⚠ {f}")
    if not r["flags"]:
        print("  ok: no support, no long bridge, no warp or thick-section flag")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="+")
    ap.add_argument("--slice", action="store_true", help="slice with orca-slicer for real grams and hours")
    ap.add_argument("--density", type=float, default=1.27, help="g/cm³ (PETG 1.27, PLA 1.24, ASA 1.07)")
    ap.add_argument("--infill", type=float, default=0.15)
    ap.add_argument("--limit", type=float, default=45, help="overhang limit, degrees from vertical")
    ap.add_argument("--bridge", type=float, default=25, help="longest flat bridge that needs no support, mm")
    ap.add_argument("--support-mm2", type=float, default=5, help="overhang area tolerated before flagging")
    ap.add_argument("--thick", type=float, default=6, help="mean section (2V/A) flagged as mostly infill, mm")
    ap.add_argument("--warp-cm2", type=float, default=100)
    ap.add_argument("--warp-span", type=float, default=120)
    ap.add_argument("--max-g", type=float, default=0, help="mass budget in grams (0 = none)")
    ap.add_argument("--bed", type=lambda s: [float(v) for v in s.split("x")], default=[220, 220])
    ap.add_argument("--strict", action="store_true", help="exit 1 if anything is flagged")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    out, bad = [], False
    for f in a.files:
        r = analyse(f, a)
        if a.slice:
            r["sliced"] = slice_orca(f)
            if r["sliced"] and "g" in r["sliced"] and a.max_g and r["sliced"]["g"] > a.max_g:
                r["flags"] = [x for x in r["flags"] if not x.startswith("HEAVY")]
                r["flags"].append(f"HEAVY: sliced {r['sliced']['g']:.0f} g against a {a.max_g:g} g budget.")
        out.append(r)
        bad |= bool(r["flags"])
        if not a.json:
            show(r, a)
    if a.json:
        print(json.dumps(out, indent=1))
    sys.exit(1 if a.strict and bad else 0)


if __name__ == "__main__":
    main()
