"""
Vada Pav Machine - PUMP STAND V2 for 2x IHC "Double Pipe Micro DC 6-9V" pumps (JT80SL-type)
Drops into the old Kamoer pump-tower spot: same foot, same 4 x M3 holes, same Ø10 wire hole.
Machine coords: mm, Z up, origin = centre of base underside, deck top Z = 137.
"""
import cadquery as cq

ZD = 137.0                                   # deck top (Z_DECK_TOP)
WALL = 5.0
M3 = 3.4
# --- unchanged from the old pump tower ---
FOOT = (-130.0, -76.0, -38.5, 38.5)          # x0, x1, y0, y1 (old foot y +-36, old gussets reached +-39)
HOLES = [(-120.0, -25.0), (-120.0, 25.0), (-97.0, -25.0), (-97.0, 25.0)]
WIRE = (-105.0, 0.0)
# --- new pump (measure yours and edit) ---
P_D = 24.0                                   # body diameter
P_CLR = 0.4                                  # fit clearance
P_LEN = 48.0                                 # body length without the inlet nipple
FRONT_X = -86.0                              # pump head face rests on the front wall here
PY = {"sweet": 21.0, "hot": -21.0}           # sweet pump on the +Y side (sweet jar side), hot on -Y
R = (P_D + P_CLR) / 2                        # 12.2
A = ZD + 29.0                                # pump axis height
SAD = (-126.0, FRONT_X)                      # saddle length along X
TIE_X = (-123.0, -113.0)                     # zip-tie positions (clear of the top outlet nipple)
TIE_W, TIE_T = 4.5, 2.6                      # fits 3.6 mm cable ties
INLET_SLOT = 14.0                            # inlet nipple + silicone tube pass through this U-slot

def box(x0, x1, y0, y1, z0, z1):
    return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))
def zcyl(d, z0, z1, x, y):
    return cq.Workplane("XY").circle(d / 2).extrude(z1 - z0).translate((x, y, z0))
def xcyl(d, x0, x1, y, z):
    return cq.Workplane("YZ").circle(d / 2).extrude(x1 - x0).translate((x0, y, z))

def make_stand():
    s = box(*FOOT, ZD, ZD + WALL)
    for c in PY.values():
        s = s.union(box(*SAD, c - R - WALL, c + R + WALL, ZD + WALL, A))                   # saddle block
        s = s.union(box(FRONT_X, FRONT_X + WALL, c - R - WALL, c + R + WALL, ZD + WALL, A + 7))  # front stop wall
    for c in PY.values():
        s = s.cut(xcyl(2 * R, SAD[0] - 1, FRONT_X, c, A))                                   # body seat
        s = s.cut(box(SAD[0] - 1, FRONT_X, c - 9, c + 9, A - R - 6, A))                   # pocket for the base rail / tie path
        s = s.cut(box(FRONT_X - 1, FRONT_X + WALL + 1, c - INLET_SLOT / 2, c + INLET_SLOT / 2, A - INLET_SLOT / 2, A + 20))
        s = s.cut(xcyl(INLET_SLOT, FRONT_X - 1, FRONT_X + WALL + 1, c, A))
        for tx in TIE_X:
            x0, x1 = tx - TIE_W / 2, tx + TIE_W / 2
            zb = A - R - 6
            s = s.cut(box(x0, x1, c - R - 0.4 - TIE_T, c + R + 0.4 + TIE_T, zb, zb + 2.5))     # tunnel under the pump
            for sy in (-1, 1):
                y0 = c + sy * (R + 0.4); y1 = c + sy * (R + 0.4 + TIE_T)
                s = s.cut(box(x0, x1, min(y0, y1), max(y0, y1), zb, A + 1))                    # vertical tie slots
    for x, y in HOLES:
        s = s.cut(zcyl(M3, ZD - 1, A + 30, x, y))                                           # through, screwdriver access
        s = s.cut(zcyl(6.5, ZD + WALL, A + 30, x, y))                                       # M3 head counterbore
    s = s.cut(zcyl(10.0, ZD - 1, A + 30, *WIRE))                                            # pump wires go down here
    s = s.edges("|Z").edges(cq.selectors.BoxSelector((-200, -60, ZD - 1), (0, 60, ZD + WALL + 1))).fillet(1.0) if False else s
    return s

def pump_dummy(c):
    """JT80SL-type: Ø24 body, inlet nipple on the axis (+X), outlet nipple up near the head."""
    b = xcyl(P_D, FRONT_X - P_LEN, FRONT_X, c, A)
    b = b.union(xcyl(6.8, FRONT_X, FRONT_X + 8, c, A))
    b = b.union(zcyl(7.0, A, A + 21, FRONT_X - 9, c))
    b = b.union(box(FRONT_X - 40, FRONT_X - 6, c - 7, c + 7, A - P_D / 2 - 2.5, A - P_D / 2 + 1))
    return b

if __name__ == "__main__":
    import os
    os.makedirs("out", exist_ok=True)
    st = make_stand()
    cq.exporters.export(st.translate((0, 0, -ZD)), "out/pump_stand_V2.stl", tolerance=0.02, angularTolerance=0.15)
    cq.exporters.export(st, "out/_stand_global.stl", tolerance=0.05)
    for k, c in PY.items():
        cq.exporters.export(pump_dummy(c), f"out/_pump_{k}.stl", tolerance=0.05)
    bb = st.val().BoundingBox()
    print("bbox", round(bb.xmin, 1), round(bb.xmax, 1), round(bb.ymin, 1), round(bb.ymax, 1), round(bb.zmin, 1), round(bb.zmax, 1))
    for k, c in PY.items():
        inter = st.intersect(pump_dummy(c)).val().Volume()
        print(k, "clash vol", round(inter, 2))

def old_tower():
    """Old Kamoer pump tower (V7) for the comparison render."""
    PT_UP = (-88.0, -81.0); PUMP_H = 41.0
    zc = [ZD + WALL + 2 + PUMP_H / 2, ZD + WALL + 2 + PUMP_H / 2 + PUMP_H + 4]
    top = zc[1] + PUMP_H / 2 + 3
    t = box(-130, -76, -36, 36, ZD, ZD + WALL).union(box(*PT_UP, -34, 34, ZD, top))
    for sy in (-1, 1):
        g = cq.Workplane("XZ").polyline([(PT_UP[0], ZD + WALL), (-125, ZD + WALL), (-125, ZD + WALL + 10), (PT_UP[0], top)]).close().extrude(-WALL)
        t = t.union(g.translate((0, 34 if sy > 0 else -34 - WALL, 0)))
    return t
