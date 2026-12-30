"""
Vada Pav Machine - TOP LAMP V2: printed body + white (opal) acrylic diffuser.
WS2812B ring OD 68 / ID 54 mm. Hangs under the lid centre, above the turntable.
Lamp coords: Z=0 = lid underside, Z down = negative.
"""
import math, cadquery as cq
WALL = 5.0
OD = 95.0                 # body outer diameter
CAV_D = 70.0              # inner light chamber
TOP_T = 5.0               # plate against the lid
CAV_H = 18.0              # LED -> diffuser distance (bigger = softer light)
DIF_T = 5.0               # opal acrylic (5 mm)
DIF_D = 84.0              # diffuser diameter (sits in a rebate)
REB_D = DIF_D + 0.6
RING_OD, RING_ID, RING_T = 68.0, 54.0, 1.6
R_TOP_SCREW, R_DIF_SCREW = 42.0, 38.5   # both in the 12 mm wall band (r 25..37)
H = TOP_T + CAV_H + DIF_T
def cyl(d, z0, z1, x=0, y=0): return cq.Workplane("XY").circle(d / 2).extrude(z1 - z0).translate((x, y, z0))
def box(x0, x1, y0, y1, z0, z1): return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))
def pol(r, a): return (r * math.cos(math.radians(a)), r * math.sin(math.radians(a)))

def body():
    b = cyl(OD, -H, 0)
    b = b.cut(cyl(CAV_D, -H - 1, -TOP_T))                                    # light chamber
    b = b.cut(cyl(REB_D, -H - 1, -H + DIF_T))                                # diffuser rebate (diffuser sits flush)
    b = b.edges(cq.selectors.BoxSelector((-60, -60, -H - 0.1), (60, 60, -H + 0.1))).chamfer(1.0)
    # ring seat on the chamber ceiling: shallow pocket + centre locating boss through the ring ID
    b = b.cut(cyl(RING_OD + 0.6, -TOP_T - 0.1, -TOP_T + 1.2))
    b = b.union(cyl(RING_ID - 0.6, -TOP_T - 3.0, -TOP_T + 1.2))
    # cable: hole through the ceiling at the ring's pad radius, then a groove in the top face out to the rim
    rp = (RING_OD + RING_ID) / 4                                              # 15 mm, under the 3 pads
    b = b.cut(cyl(6.0, -TOP_T - 1, 1, rp, 0))
    b = b.cut(box(rp, OD / 2 + 1, -3.5, 3.5, -3.0, 1))
    # 3 screws up through the lid (M3 x 12 self-tapping, pilot 2.8) and 3 for the diffuser, 60 deg apart
    for a in (60, 180, 300):
        x, y = pol(R_TOP_SCREW, a); b = b.cut(cyl(2.8, -12, 1, x, y))
        x, y = pol(R_DIF_SCREW, a + 60); b = b.cut(cyl(2.8, -H + DIF_T - 9, -H + DIF_T + 1, x, y))
    return b

def diffuser():
    d = cyl(DIF_D, 0, DIF_T)
    for a in (120, 240, 0):
        x, y = pol(R_DIF_SCREW, a); d = d.cut(cyl(3.4, -1, DIF_T + 1, x, y))
    return d

def ring():
    return cyl(RING_OD, 0, RING_T).cut(cyl(RING_ID, -1, 3))

if __name__ == "__main__":
    b = body(); d = diffuser()
    # print orientation: top plate down
    cq.exporters.export(b.rotate((0, 0, 0), (1, 0, 0), 180), "out/top_lamp_body_V2.stl", tolerance=0.02, angularTolerance=0.1)
    cq.exporters.export(d, "out/top_lamp_diffuser_3mm_opal.dxf") if False else None
    cq.exporters.export(cq.Workplane("XY").add(d.faces("<Z").val()).section() if False else d.section(1.5), "out/top_lamp_diffuser_3mm_opal.dxf")
    # assembly pieces for renders (lamp coords)
    cq.exporters.export(b, "out/_body.stl", tolerance=0.05)
    cq.exporters.export(d.translate((0, 0, -H)), "out/_diff.stl", tolerance=0.05)
    cq.exporters.export(ring().translate((0, 0, -TOP_T - RING_T + 1.2)), "out/_ring.stl", tolerance=0.05)
    lid = box(-120, 120, -120, 120, 0, 5)
    for a in (60, 180, 300):
        x, y = pol(R_TOP_SCREW, a); lid = lid.cut(cyl(3.4, -1, 6, x, y))
    cq.exporters.export(lid, "out/_lid.stl", tolerance=0.1)
    scr = None
    for a in (60, 180, 300):
        x, y = pol(R_TOP_SCREW, a); s = cyl(5.5, 5, 7, x, y).union(cyl(3, -12, 5, x, y)); scr = s if scr is None else scr.union(s)
    cq.exporters.export(scr, "out/_topscrews.stl", tolerance=0.05)
    scr = None
    for a in (120, 240, 0):
        x, y = pol(R_DIF_SCREW, a); s = cyl(5.5, -H - 2, -H, x, y).union(cyl(3, -H, -H + DIF_T + 8, x, y)); scr = s if scr is None else scr.union(s)
    cq.exporters.export(scr, "out/_difscrews.stl", tolerance=0.05)
    print("height", H, "min wall", (OD - CAV_D) / 2, "rebate wall", (OD - REB_D) / 2)
    # clash: chamber vs diffuser screws
    for a in (120, 240, 0):
        x, y = pol(R_DIF_SCREW, a); print("dif screw edge r", round(R_DIF_SCREW - 1.4, 1), "> cavity r", CAV_D / 2)
        break
