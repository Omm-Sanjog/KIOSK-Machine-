"""Estimate minimum material thickness of printed parts by ray-probing inward along face normals.
usage: python3 wallscan.py [name-substrings to include...]"""
import sys, cadquery as cq
from OCP.BRepClass3d import BRepClass3d_SolidClassifier
from OCP.gp import gp_Pnt
from OCP.TopAbs import TopAbs_IN, TopAbs_OUT
from OCP.BRepClass import BRepClass_FaceClassifier
from OCP.gp import gp_Pnt2d
import build as B
def inside(clf, q):
    clf.Perform(gp_Pnt(q.x, q.y, q.z), 1e-6); return clf.State() == TopAbs_IN
def min_thick(shape, n=4):
    comp = cq.Compound.makeCompound([o for o in shape.vals()]) if hasattr(shape, "vals") else shape
    best = (1e9, None, None)
    for so in comp.Solids():
        clf = BRepClass3d_SolidClassifier(so.wrapped)
        for f in so.Faces():
            if f.Area() < 0.5: continue
            u0, u1, v0, v1 = f._uvBounds()
            for i in range(n):
                for j in range(n):
                    u, v = u0 + (i + 0.5) / n * (u1 - u0), v0 + (j + 0.5) / n * (v1 - v0)
                    try:
                        p = f.positionAt(u, v); nn = f.normalAt(p)
                    except Exception: continue
                    if BRepClass_FaceClassifier(f.wrapped, gp_Pnt2d(u, v), 1e-6).State() == TopAbs_OUT: continue
                    sgn = None
                    for sg in (-1, 1):
                        if inside(clf, p + nn * (sg * 0.05)): sgn = sg; break
                    if sgn is None: continue
                    d = 0.05
                    while d < 12:
                        d += 0.1
                        if not inside(clf, p + nn * (sgn * d)): break
                    if d < 12 and d < best[0]: best = (round(d, 2), (round(p.x, 1), round(p.y, 1), round(p.z, 1)), f.geomType())
    return best
if __name__ == "__main__":
    B.build(stage=0)
    inc = sys.argv[1:]
    for nme, dd in B.PRINTED.items():
        if not dd["qty"] or nme.endswith("_token") or (not inc and ('bevel' in nme or 'pinion' in nme)): continue
        if inc and not any(k in nme for k in inc): continue
        t, p, g = min_thick(dd["shape"])
        print(f"{t:6}  {nme:28s} at {p} {g}", flush=True)
