"""Spline hub - HEX ONLY (no round head). AF 18 hex from the deck up to the servo face, 25T socket on top, M3 centre screw from below."""
import math, cadquery as cq, dispenser as DM
from dispenser import cyl, box
AF = 18.0
def hexhub(v, clr):
    L = DM.hub_height(v) + v["d"]                      # deck top -> 0.5 mm under the servo face
    h = cq.Workplane("XY").polygon(6, AF / math.cos(math.radians(30))).extrude(L).rotate((0,0,0),(0,0,1),30)  # corners at 30+60i, same as the disc hole
    h = h.edges("|Z").fillet(0.6)
    pts = [(((2.95 if i % 2 == 0 else 2.62) + clr) * math.cos(2 * math.pi * i / 50), ((2.95 if i % 2 == 0 else 2.62) + clr) * math.sin(2 * math.pi * i / 50)) for i in range(50)]
    h = h.cut(cq.Workplane("XY").polyline(pts).close().extrude(5).translate((0, 0, L - 4)))
    h = h.cut(cyl(3.4, -1, L)).cut(cyl(6.5, -1, 3.2))
    h = h.faces(">Z").edges("not %CIRCLE").chamfer(0.5) if False else h
    return h
import os; os.makedirs("hubhex", exist_ok=True)
for k, v in DM.VARIANTS.items():
    for c in (0.0, 0.1, 0.2):
        cq.exporters.export(hexhub(v, c), f"hubhex/{k}_hex_hub_clr{c:.1f}.stl", tolerance=0.02, angularTolerance=0.1)
    hb = hexhub(v, 0.1)
    body = DM.body(v); disc = DM.disc(v); sv = DM.servo(v)
    print(k, "len", round(DM.hub_height(v) + v["d"], 1),
          "| clash body", round(body.intersect(hb).val().Volume(), 3),
          "| clash disc", round(disc.intersect(hb).val().Volume(), 3),
          "| clash servo case", round(sv.cut(cyl(5.2, -10, v["z_face"])).intersect(hb).val().Volume(), 3),
          "| top", DM.hub_height(v) + v["d"], "servo face", v["z_face"])
    cq.exporters.export(hb, f"out/{k}_hexhub.stl", tolerance=0.02)
