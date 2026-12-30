"""
Vada Pav Machine V7 (production) — DISPENSER MODULE  (pav / vada)
Rule: every printed wall, plate, rib or rim >= 5 mm (gear/spline teeth excepted).

Parts per station:  BODY (1 print) + DISC (laser-cut acrylic) + HUB (1 print) + OT5325M servo
Origin = servo axis C on the deck top. +X: C -> magazine A.  Drop hole B at -X.
"""
import math
import cadquery as cq

WALL = 5.0          # minimum printed thickness
RHO = 43.0          # C->A = C->B
GAP = 1.5           # magazine edge above disc top (token sticks up 1.0)
ROOF_T = 5.0
FACE_CLR = 1.0      # servo output face above roof top
TUBE_TOP = 157.0    # magazine top above deck top (deck top 137 + 157 = 294)
M3 = 3.4
HUB_D, HEX_AF = 28.0, 18.0

VARIANTS = {
    "pav":  dict(D=44.0, T=6.0, d=5.0, color=(0.94, 0.66, 0.20)),
    "vada": dict(D=36.0, T=9.0, d=8.0, color=(0.91, 0.42, 0.17)),
}
for k, v in VARIANTS.items():
    v["pocket"] = v["D"] + 1.5
    v["ID"] = v["D"] + 2.5
    v["OD"] = v["ID"] + 2 * WALL
    v["disc_r"] = RHO + v["pocket"] / 2 + 5.0
    v["z_roof0"] = v["d"] + GAP
    v["z_roof1"] = v["z_roof0"] + ROOF_T
    v["z_face"] = v["z_roof1"] + FACE_CLR
    v["posts"] = [(RHO + v["OD"] / 2 + 13.0, 0.0), (0.0, v["disc_r"] + 13.0), (0.0, -(v["disc_r"] + 13.0))]

def box(x0, x1, y0, y1, z0, z1):
    return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))
def cyl(d, z0, z1, x=0, y=0):
    return cq.Workplane("XY").circle(d / 2).extrude(z1 - z0).translate((x, y, z0))

def body(v):
    """ONE PRINT: 3 legs + 5 mm roof + 5 mm-wall magazine + servo cradle."""
    r0, r1, A, OD, ID = v["z_roof0"], v["z_roof1"], RHO, v["OD"], v["ID"]
    zt = v["z_face"] + 11.5               # servo tab underside
    P = v["posts"]
    roof = (cyl(OD + 10, r0, r1, A, 0)
            .union(box(-16, A, -16, 16, r0, r1))
            .union(box(-17, 17, -24, 44, r0, r1))
            .union(box(A, P[0][0], -9, 9, r0, r1))
            .union(box(-9, 9, P[2][1], P[1][1], r0, r1)))
    b = roof
    for x, y in P:
        b = b.union(cyl(16, 0, r1, x, y)).union(cyl(22, 0, 5, x, y)).cut(cyl(M3, -1, r1 + 1, x, y))
    # magazine: 5 mm wall, bore through the roof -> its bottom edge = roof underside
    b = b.union(cyl(OD, r1, TUBE_TOP, A, 0)).cut(cyl(ID, r0 - 1, TUBE_TOP + 1, A, 0))
    b = b.cut(cq.Workplane("XY").circle(ID / 2).workplane(offset=5).circle(ID / 2 + 2).loft().translate((A, 0, TUBE_TOP - 5)))
    # servo cradle: two 24 mm wide pads under the tabs (servo long axis +Y, shaft 10 mm from -Y end)
    for ya, yb_, yh in ((-21.0, -10.3, -14.75), (30.3, 41.0, 34.75)):
        pad = box(-12, 12, ya, yb_, r1, zt)
        pad = pad.cut(cyl(HUB_D + 2, r1 - 1, r1 + 1.5))                     # clear the spinning hub
        for x in (-5, 5): pad = pad.cut(cyl(2.8, zt - 12, zt + 1, x, yh))    # M3 self-tapping
        b = b.union(pad)
    b = b.cut(cyl(HUB_D + 1.5, r0 - 1, r1 + 1))                              # hub passes through the roof
    return b

def disc_holes(v):
    """laser-cut: pocket + hex drive hole + 0-deg mark"""
    a = HEX_AF + 0.2; r = a / math.sqrt(3)
    hexpts = [(r * math.cos(math.radians(30 + 60 * i)), r * math.sin(math.radians(30 + 60 * i))) for i in range(6)]
    return [("c", RHO, 0, v["pocket"]), ("poly", hexpts), ("c", v["disc_r"] - 8, 0, 3.0)]
def disc(v):
    d = v["d"]; s = cyl(2 * v["disc_r"], 0, d)
    for h in disc_holes(v):
        if h[0] == "c": s = s.cut(cyl(h[3], -1, d + 1, h[1], h[2]))
        else: s = s.cut(cq.Workplane("XY").polyline(h[1]).close().extrude(d + 2).translate((0, 0, -1)))
    return s

def hub_height(v): return v["z_face"] - 0.5 - v["d"]
def spline_hub(v, clr=0.1):
    """ONE PRINT: Ø28 hub + hex spigot that drives the disc + 25T servo-spline socket. One M3 from below clamps it all."""
    H = hub_height(v); depth = 4.0; d = v["d"]
    h = cyl(HUB_D, 0, H).union(cq.Workplane("XY").polygon(6, HEX_AF / math.cos(math.radians(30))).extrude(d).translate((0, 0, -d)))
    pts = []
    for i in range(50):
        a = 2 * math.pi * i / 50; r = (2.95 if i % 2 == 0 else 2.62) + clr
        pts.append((r * math.cos(a), r * math.sin(a)))
    h = h.cut(cq.Workplane("XY").polyline(pts).close().extrude(depth + 1).translate((0, 0, H - depth)))
    h = h.cut(cyl(3.4, -d - 1, H)).cut(cyl(6.5, -d - 1, -d + 3.2))          # M3 centre screw, head counterbore
    return h

def servo(v):
    zf = v["z_face"]
    return box(-10, 10, -10, 30, zf, zf + 40.5).union(box(-10, 10, -17.5, 37.5, zf + 11.5, zf + 14)).union(cyl(5.2, zf - 4.0, zf))

def token(key, v):
    if key == "pav":
        return cq.Workplane("XY").circle(v["D"] / 2).extrude(v["T"]).edges().fillet(1.6)
    return cq.Workplane("XY").circle(v["D"] / 2).extrude(v["T"]).edges().fillet(3.2)
