#!/usr/bin/env python3
"""Compare two meshes exactly: volumes, bounding boxes, and the volume of
A-B and B-A by mesh boolean (manifold3d). Used to prove a port (OpenSCAD ->
build123d) or a refactor didn't move any material.

  stldiff.py old.stl new.stl [--tol 0.5]     exit 1 if |A-B| or |B-A| > tol mm³

A-B is material only in A (the old part had it, the new one doesn't).
Expect small numbers from faceting: OpenSCAD polygons sit inside true
circles, so a port to exact B-rep shows up as a thin B-A skin.
"""
import argparse, struct, sys
import numpy as np
import manifold3d as m3


def read_stl(path):
    data = open(path, "rb").read()
    if data[:5] == b"solid" and b"facet" in data[:400]:
        v = [list(map(float, l.split()[1:4])) for l in data.decode(errors="replace").splitlines() if l.strip().startswith("vertex")]
        tris = np.array(v, dtype=np.float64).reshape(-1, 3, 3)
    else:
        n = struct.unpack("<I", data[80:84])[0]
        rec = np.frombuffer(data[84:84 + 50 * n], dtype=np.dtype([("n", "<3f4"), ("v", "<9f4"), ("a", "<u2")]))
        tris = rec["v"].astype(np.float64).reshape(-1, 3, 3)
    return tris


def to_manifold(tris):
    pts = tris.reshape(-1, 3)
    uniq, inv = np.unique(np.round(pts, 5), axis=0, return_inverse=True)
    faces = inv.reshape(-1, 3).astype(np.uint32)
    faces = faces[(faces[:, 0] != faces[:, 1]) & (faces[:, 1] != faces[:, 2]) & (faces[:, 0] != faces[:, 2])]
    mesh = m3.Mesh(vert_properties=uniq.astype(np.float32), tri_verts=faces)
    mesh.merge()
    man = m3.Manifold(mesh)
    if man.status() != m3.Error.NoError:
        raise SystemExit(f"not a manifold mesh: {man.status()}")
    return man


def stats(man):
    lo, hi = np.array(man.bounding_box()[:3]), np.array(man.bounding_box()[3:])
    return man.volume(), lo, hi


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("a"); ap.add_argument("b")
    ap.add_argument("--tol", type=float, default=0.5, help="mm³ allowed in each of A-B, B-A")
    ap.add_argument("--quiet", action="store_true")
    x = ap.parse_args()
    A, B = to_manifold(read_stl(x.a)), to_manifold(read_stl(x.b))
    va, la, ha = stats(A); vb, lb, hb = stats(B)
    amb, bma = (A - B).volume(), (B - A).volume()
    ok = amb <= x.tol and bma <= x.tol
    print(f"{'ok  ' if ok else 'DIFF'} vol A {va:9.2f}  B {vb:9.2f} ({(vb - va) / va * 100:+.2f}%)   A-B {amb:7.3f}  B-A {bma:7.3f} mm³"
          f"   bbox Δ {np.abs(la - lb).max():.3f}/{np.abs(ha - hb).max():.3f}")
    if not x.quiet and not ok:
        for name, man in (("A-B", A - B), ("B-A", B - A)):
            for piece in sorted(man.decompose(), key=lambda m: -m.volume())[:4]:
                bb = piece.bounding_box()
                print(f"     {name} piece {piece.volume():8.3f} mm³ at x {bb[0]:.1f}..{bb[3]:.1f}  y {bb[1]:.1f}..{bb[4]:.1f}  z {bb[2]:.1f}..{bb[5]:.1f}")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
