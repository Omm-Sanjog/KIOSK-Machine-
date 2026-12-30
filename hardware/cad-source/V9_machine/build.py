"""
Vada Pav Machine V7 (PRODUCTION) — parametric CadQuery model
mm, Z up, front = -Y, origin = centre of base underside.

Production rules applied in V7
  * Every printed wall / plate / rib / rim / boss >= 5 mm.  Only exceptions: gear, rack and spline TEETH
    (set by the module) and the 4 servo-tab pilot holes (OT5325M tab hole is 4.75 mm from its case).
  * Merged prints: DRIVE FRAME (spindle tower + motor saddles + 3 roller posts + spokes) = 1 print,
    DOOR FRAME (both guides) = 1 print, PUMP TOWER (both pumps) = 1 print, dispenser BODY = 1 print each.
  * Every part fits a 256 x 256 x 256 bed (Bambu P1S).
"""
import math
import cadquery as cq
import cq_gears
import dispenser as DM

# ============================================================== PARAMETERS
WALL = 5.0
BOX, T_BASE, T_ACR = 300.0, 12.0, 5.0
Z_WALL0, Z_LID = T_BASE, 295.0
H_WALL = Z_LID - Z_WALL0
IN = BOX / 2 - T_ACR                     # 145

# --- drive motor (TT555-class, MEASURE and edit) ---
# Indian Hobby Center 60 rpm "Grade A Johnson" side-shaft gear motor (37 mm gearbox, shaft offset)
GB_D, GB_L = 37.0, 25.0                  # gearbox Ø / length (MEASURE length)
MOT_D, MOT_L, MOT_TAIL = 28.5, 38.0, 6.0 # 63 mm body total
SHAFT_D, SHAFT_L = 6.0, 30.0             # output shaft Ø6 x 30, M3 tapped end
SHAFT_OFF = 7.0                          # output shaft offset from gearbox axis (MEASURE)
BOSS_D, BOSS_H = 12.0, 5.0
GB_PCD = 31.0                            # 6 x M3 on Ø31 around the gearbox axis (37 mm class)
GB_F = 56.0                              # gearbox face, motor-local x (from spindle axis)
MP_T = 8.0                               # motor face-plate thickness
SHAFT_Z = 37.0
MOTOR_DIR = 315.0

# --- bevel pair ---
BEV_M, BEV_GEAR, BEV_PIN, BEV_FW = 1.5, 48, 12, 10.0
_pair = cq_gears.BevelGearPair(module=BEV_M, gear_teeth=BEV_GEAR, pinion_teeth=BEV_PIN, face_width=BEV_FW, backlash=0.15, clearance=0.15)
CONE_H = float(_pair.gear.cone_h)
Z_GEAR_TOP = SHAFT_Z + CONE_H            # 47.8 library back face
GEAR_BACK = 3.0                          # extra backing so the gear web is >= 5.9

# --- spindle: Ø12 chrome rod (cut 46 mm from your 1 m rod) running in the printed tower bushing ---
Z_POCKET = 17.0                          # AS5600 pocket 12..17
Z_BRG_LO, Z_BRG_UP = 22.0, 34.0          # bearing bottoms (7 thick) -> ledge 29..34 (5 mm)
Z_TOWER_TOP = 41.0
Z_WASHER = Z_TOWER_TOP + 1.6             # 1.6 mm running gap under the gear hub
ROD_D, ROD_Z0, ROD_Z1 = 12.0, 18.1, Z_TOWER_TOP + 23.0   # rod 46 mm long, magnet glued on its bottom end
BUSH_Z0 = 22.0                           # printed plain bushing z 22..41 (19 mm)

Z_TT = 65.0
TT_RPM = 60.0 * 12 / 48                 # 15 rpm turntable
ZP = Z_TT + T_ACR                        # 70
TT_D = 186.0
Z_DECK = ZP + 62.0                       # 132
Z_DECK_TOP = Z_DECK + T_ACR              # 137
PLATE_FLOOR, PLATE_RIM_H = 5.0, 13.0
STACK_MAX = ZP + PLATE_FLOOR + 24.0      # 99
GUIDE_BOT = STACK_MAX + 4.0              # 103

R_PATH = 56.0
STOPS = {"deliver": 0, "pav": 45, "vada": 135, "sweet": 225, "hot": 315}
ROLL_R, ROLL_ANG = 80.0, (45.0, 165.0, 255.0)
ROLL_ZC = Z_TT - 11.0                    # printed Ø22 wheel on an M5x16 bolt (wheel top = turntable underside)
WHEEL_D, WHEEL_W = 22.0, 6.0
FRAME_T = 6.0                            # drive-frame floor plate

# --- door (rack & pinion, slides DOWN) ---
OPEN = dict(x0=-95, x1=95, z0=ZP + 5, z1=ZP + 55)          # 190 x 50
DOOR_W2 = 103.125
DOOR_PITCH_X = 105.0
DOOR_H = 62.0
DOOR_Z_CLOSED = ZP - 1.0
PIN_M, PIN_Z = 1.5, 24
PIN_R = PIN_M * PIN_Z / 2
TRAVEL = math.pi * PIN_R
PIN_X = DOOR_PITCH_X + PIN_R             # 123
PIN_ZC = DOOR_Z_CLOSED + 3.0             # 72
DOOR_Y0, DOOR_Y1 = -140.0, -135.0
DSERVO_FACE_Y = -131.0
DF_COL = (107.0, 121.5)                  # door-frame side column x range
DF_SCREW_X, DF_SCREW_Z = 114.25, (25.0, 104.0)
DS_HOLES = [(110.0, -111.0), (136.0, -111.0)]                # door servo stand -> base

# --- electronics ---
PART_Y = 97.0
PCB_W, PCB_H, PCB_INSET, PCB_Z0, PCB_SO = 150.0, 100.0, 4.0, 22.0, 6.0

STATIONS = [
    dict(key="pav", var="pav", phi=45, color=(0.94, 0.66, 0.20)),
    dict(key="vada", var="vada", phi=135, color=(0.91, 0.42, 0.17)),
    dict(key="sweet", var="liquid", phi=225, color=(0.45, 0.20, 0.10), sy=1),
    dict(key="hot", var="liquid", phi=315, color=(0.25, 0.60, 0.29), sy=-1),
]
for st in STATIONS:
    if st["var"] == "liquid":
        st.update(dict(pocket=10.0, d=0.0, T=1.5, ID=0.0)); continue
    st.update(DM.VARIANTS[st["var"]])
    st["guide_id"] = st["pocket"] + 2.0
    st["guide_od"] = st["guide_id"] + 2 * WALL

C_ACR = (0.80, 0.90, 0.97, 0.25); C_BLACK = (0.07, 0.07, 0.08, 1); C_WHITE = (0.95, 0.95, 0.93, 1)
C_GREY = (0.30, 0.32, 0.36, 1); C_PETG = (0.90, 0.96, 1.0, 0.45); C_SERVO = (0.93, 0.45, 0.08, 1)
C_METAL = (0.72, 0.74, 0.77, 1); C_PCB = (0.11, 0.31, 0.72, 1); C_DARK = (0.12, 0.12, 0.14, 1)
C_GEAR = (0.20, 0.55, 0.85, 1)

def deg(a): return math.radians(a)
def sdir(phi): return (math.sin(deg(phi)), -math.cos(deg(phi)))
def C_of(st):
    dx, dy = sdir(st["phi"]); return (dx * (R_PATH + DM.RHO), dy * (R_PATH + DM.RHO))
def loc2glob(st, x, y):
    th = deg(st["phi"] - 90); c, s = math.cos(th), math.sin(th); cx, cy = C_of(st)
    return (cx + x * c - y * s, cy + x * s + y * c)
def rot2(x, y, a):
    c, s = math.cos(deg(a)), math.sin(deg(a)); return (x * c - y * s, x * s + y * c)
def radial(x, y, phi):        # radial-local (x outward along sdir(phi)) -> global
    return rot2(x, y, phi - 90)

def box(x0, x1, y0, y1, z0, z1):
    return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))
def cyl(d, z0, z1, x=0, y=0):
    return cq.Workplane("XY").circle(d / 2).extrude(z1 - z0).translate((x, y, z0))
def tube(di, do, z0, z1, x=0, y=0):
    return cq.Workplane("XY").circle(do / 2).circle(di / 2).extrude(z1 - z0).translate((x, y, z0))
def ycyl(d, y0, y1, x, z):
    return cq.Workplane("XZ").circle(d / 2).extrude(-(y1 - y0)).translate((x, y0, z))
def xcyl(d, x0, x1, y, z):
    return cq.Workplane("YZ").circle(d / 2).extrude(x1 - x0).translate((x0, y, z))

# --- liquid chutney (jar -> Kamoer NKP-DC-S08D -> nozzle) ---
JAR_ID, JAR_H, JAR_FLOOR = 60.0, 62.0, WALL
JAR_OD = JAR_ID + 2 * WALL                                         # 70
JAR_X, JAR_Y = -98.0, 95.0
RING_ID, RING_OD, RING_TAB_R = JAR_OD + 0.6, JAR_OD + 0.6 + 2 * WALL, JAR_OD / 2 + 0.3 + WALL + 4.0
RING_ANG = (0.0, 120.0, 240.0)
PUMP_W, PUMP_H, PUMP_HEAD_D, PUMP_MOT_D, PUMP_MOT_L = 55.0, 41.0, 30.0, 24.0, 37.0
PUMP_PX = -78.0                                                    # pump mounting-plate front face x
PT_UP = (-88.0, -81.0)                                             # pump-tower upright x range (7 thick)
PT_FOOT = (-130.0, -76.0, -36.0, 36.0)
PUMP_ZC = {"hot": Z_DECK_TOP + 6 + 2 + PUMP_H / 2, "sweet": Z_DECK_TOP + 6 + 2 + PUMP_H / 2 + PUMP_H + 4}
PT_TOP = PUMP_ZC["sweet"] + PUMP_H / 2 + 3
PT_HOLES = [(-120.0, -25.0), (-120.0, 25.0), (-97.0, -25.0), (-97.0, 25.0)]
PT_WIRE = (-105.0, 0.0)
NOZ_OD, NOZ_BORE, NOZ_TIP = 14.6, 4.6, GUIDE_BOT
def B_of(st):
    dx, dy = sdir(st["phi"]); return (dx * R_PATH, dy * R_PATH)
def ring_tabs(sy):
    return [(JAR_X + RING_TAB_R * math.cos(deg(a)), sy * (JAR_Y + RING_TAB_R * math.sin(deg(a)))) for a in RING_ANG]

GUIDE_EAR = 37.0                          # guide ear insert sits 37 mm beyond the drop hole -> outside the disc
# ============================================================== LASER PARTS
LASER = {}
def laser(name, t, outline, holes, qty=1, engrave=None, note=""):
    LASER[name] = dict(t=t, outline=outline, holes=holes, qty=qty, engrave=engrave or [], note=note)
M3 = 3.4

# --- corner posts (replace the 12 corner blocks + 8 deck brackets) ---
CB = 22.0
CB_C = IN - CB / 2                       # 134
CB_ROT = {(1, 1): 0, (-1, 1): 90, (-1, -1): 180, (1, -1): 270}
UP_Z0 = 156.0                            # upper post starts above the dispenser roofs
ARM_WEB, ARM_DEEP, ARM_LEDGE, ARM_H = 8.0, 19.0, 6.0, 20.0
def wall_of(sx, sy, face):
    """which wall a local face (+x 'x' / +y 'y') of corner (sx,sy) lies on"""
    r = CB_ROT[(sx, sy)]
    n = rot2(1, 0, r) if face == "x" else rot2(0, 1, r)
    if abs(n[0]) > 0.5: return "side_R" if n[0] > 0 else "side_L"
    return "back" if n[1] > 0 else "front"
ARM_LEN = {"front": 37.0, "back": 50.0, "side_L": 95.0, "side_R": 95.0}      # measured from the corner
def arm_stations(L):
    """along-wall local coords (0 = corner end at +11) of arm wall/deck holes beyond the column"""
    if L <= 40: return [11 - (22 + (L - 22) / 2)]
    if L <= 60: return [11 - 36.0]
    return [-22.0, -60.0]
# local feature definitions: (face, lateral, z)
LP_COL = [("x", 3.0, 40.0), ("y", 3.0, 70.0), ("x", 3.0, 100.0)]
FR = (1, -1)                              # front-right: door servo + pinion live here -> short column + stand foot
FR_COL_Z0 = 95.0
FR_COL = [("x", 3.0, 104.0), ("y", 3.0, 116.0)]
FR_FOOT_Z1 = 40.0
FR_FOOT = [("x", 3.0, 20.0), ("y", 3.0, 31.0)]
def lp_feats(c): return FR_COL + FR_FOOT if c == FR else LP_COL
UP_COL = [("x", 3.0, 180.0), ("y", 3.0, 215.0), ("x", 3.0, 250.0)]
V_LOCAL = (-3.5, -3.5)
def cb_global(sx, sy, lx, ly):
    gx, gy = rot2(lx, ly, CB_ROT[(sx, sy)]); return (gx + sx * CB_C, gy + sy * CB_C)
def _wall_u(gx, gy, w): return gx if w in ("front", "back") else gy
def corner_holes():
    walls = {"front": [], "back": [], "side_L": [], "side_R": []}; deck = []
    for (sx, sy) in CB_ROT:
        for face, lat, z in lp_feats((sx, sy)) + UP_COL:
            lx, ly = (CB / 2, lat) if face == "x" else (lat, CB / 2)
            w = wall_of(sx, sy, face); gx, gy = cb_global(sx, sy, lx, ly)
            walls[w].append((_wall_u(gx, gy, w), z))
        for face in ("x", "y"):
            w = wall_of(sx, sy, face)
            for t in arm_stations(ARM_LEN[w]):
                pts = [((CB / 2, t, "w") if face == "x" else (t, CB / 2, "w"))]
                if t == arm_stations(ARM_LEN[w])[0]: pts.append(((CB / 2 - 12, t, "d") if face == "x" else (t, CB / 2 - 12, "d")))
                for (lx, ly, kind) in pts:
                    gx, gy = cb_global(sx, sy, lx, ly)
                    if kind == "w": walls[w].append((_wall_u(gx, gy, w), Z_DECK - 12.0))
                    else: deck.append((gx, gy))
        deck.append(cb_global(sx, sy, *V_LOCAL))
    return walls, deck
CWH, CORNER_DECK_HOLES = corner_holes()
CB_VHOLES = [cb_global(sx, sy, *V_LOCAL) for (sx, sy) in CB_ROT]

def wall_common(which):
    return [("c", u, z - Z_WALL0, M3) for u, z in CWH[which]]

# ---------------- drive frame hole pattern (global) ----------------
def motor_frame(x, y):
    return rot2(x, y, MOTOR_DIR - 90)
R_GBFACE = GB_F
X_SAD_GB = GB_F + 12.5                  # gearbox V-cradle
X_SAD_MOT = GB_F + GB_L + 22.0          # motor-can V-cradle
ARM_X1 = GB_F + GB_L + MOT_L + 12.0
TOWER_HOLES = [sdir(a) for a in (45.0, 165.0, 285.0)]
TOWER_HOLES = [(24 * x, 24 * y) for x, y in TOWER_HOLES]
POCKET_PHI = 105.0
ARM_HOLES = [motor_frame(87.0, -SHAFT_OFF - 31.0), motor_frame(ARM_X1 - 9.0, -SHAFT_OFF + 31.0)]
HALL_LOCAL = (84.0, 19.5)                                   # roller-post radial-local position of the hall sensor
ROLL_HOLES = [radial(ROLL_R, -14.0, a) for a in ROLL_ANG]
FRAME_HOLES = TOWER_HOLES + ARM_HOLES + ROLL_HOLES

base_holes = [("c", x, y, M3) for x, y in CB_VHOLES]
base_holes += [("c", x, y, M3) for x, y in FRAME_HOLES]
base_holes += [("c", x, y, M3) for x, y in DS_HOLES]
base_holes += [("c", 0, 0, 10.0)]
laser("base_12mm", T_BASE, ("rect", BOX, BOX), base_holes, note="12 mm. Countersink all M3 holes from below.")

GUIDE_SCREWS = [(sx * DF_SCREW_X, z) for sx in (-1, 1) for z in DF_SCREW_Z]
front = wall_common("front")
front.append(("r", 0, (OPEN["z0"] + OPEN["z1"]) / 2 - Z_WALL0, OPEN["x1"] - OPEN["x0"], OPEN["z1"] - OPEN["z0"]))
front += [("c", x, z - Z_WALL0, M3) for x, z in GUIDE_SCREWS]
front += [("c", 0, 175 - Z_WALL0, 16.0), ("c", 0, 155 - Z_WALL0, 5.0)]
laser("wall_front", T_ACR, ("rect0", BOX, H_WALL), front,
      engrave=[("VADA PAV MACHINE", 0, 255 - Z_WALL0, 14), ("ORDER", 0, 192 - Z_WALL0, 6)],
      note="Seen from front. Door opening 190 x 50.")
back = wall_common("back")
pcx = [-PCB_W / 2 + PCB_INSET, PCB_W / 2 - PCB_INSET]; pcz = [PCB_Z0 + PCB_INSET, PCB_Z0 + PCB_H - PCB_INSET]
back += [("c", x, z - Z_WALL0, M3) for x in pcx for z in pcz]
back += [("c", -115, 50 - Z_WALL0, 11.0), ("c", -115, 80 - Z_WALL0, 12.0)]
back += [("r", -60 + i * 24, 135 - Z_WALL0 + 10, 8, 26) for i in range(6)]
laser("wall_back", T_ACR, ("rect0", BOX, H_WALL), back, note="u = global X. PCB standoffs, DC jack, switch, vents.")
for _w in ("side_L", "side_R"):
    side = wall_common(_w)
    side += [("c", PART_Y + 2.5, z - Z_WALL0, M3) for z in (40, 95)]
    side += [("r", -60 + i * 20, 60 - Z_WALL0, 6, 36) for i in range(4)]
    laser(f"wall_{_w}", T_ACR, ("rect0", 2 * IN, H_WALL), side,
          note="u = global Y (back to the right when seen from OUTSIDE the right wall / INSIDE the left wall). Engrave L/R.")

lid_holes = [("c", x, y, M3) for x, y in CB_VHOLES]
for st in STATIONS:
    if st["var"] != "liquid": lid_holes.append(("c", *loc2glob(st, DM.RHO, 0), st["ID"] + 1.0))
laser("lid", T_ACR, ("rect", BOX, BOX), lid_holes, note="Refill ports for pav / vada. Lift the lid to refill the chutney jars.")

DECK = 2 * (IN - 0.5)
sd = []
sd += [("c", x, y, M3) for x, y in CORNER_DECK_HOLES]
for st in STATIONS:
    if st["var"] == "liquid":
        sd.append(("c", *B_of(st), NOZ_OD + 0.4))
        sd += [("c", x, y, M3) for x, y in ring_tabs(st["sy"])]
        continue
    sd.append(("c", *loc2glob(st, -DM.RHO, 0), st["guide_od"] + 0.3))
    sd.append(("c", *loc2glob(st, -DM.RHO - GUIDE_EAR, 0), M3))
    for lx, ly in st["posts"]: sd.append(("c", *loc2glob(st, lx, ly), M3))
    sd.append(("c", *loc2glob(st, 25, st["disc_r"] + 11), 12.0))          # servo cable
    sd.append(("c", *loc2glob(st, 0, 0), 12.0))                           # hub-screw relief
sd += [("c", x, y, M3) for x, y in PT_HOLES] + [("c", *PT_WIRE, 10.0)]
laser("deck_station", T_ACR, ("rect", DECK, DECK), sd, note="Dispenser discs slide on this acrylic top face.")

for _v in ("pav", "vada"):
    _vv = DM.VARIANTS[_v]
    laser(f"disc_{_v}", _vv["d"], ("circle", 2 * _vv["disc_r"]), DM.disc_holes(_vv), qty=1,
          note=f"Metering disc {_v}: {_vv['d']:.0f} mm acrylic (token {_vv['T']:.0f} mm). Hex hole = hub drive. Small hole = 0 deg mark.", engrave=[])
    LASER[f"disc_{_v}"]["holes"] = [h for h in DM.disc_holes(_vv) if h[0] == "c"]
    LASER[f"disc_{_v}"]["polys"] = [h[1] for h in DM.disc_holes(_vv) if h[0] == "poly"]
PART_W = 2 * (IN - 5.5)
PART_H = Z_DECK - T_BASE
laser("partition", T_ACR, ("rect0", PART_W, PART_H), [("c", 0, 20, 16.0), ("c", -127, PART_H - 15, 12.0), ("c", 127, PART_H - 15, 12.0), ("c", 70, 20, 12.0)],
      note="Electronics compartment wall (slides into the two printed channels).")

tt_holes = [("c", 0, 0, 16.0)] + [("c", 18 * math.cos(deg(a)), 18 * math.sin(deg(a)), M3) for a in (45, 135, 225, 315)]
tt_holes.append(("c", 0, -R_PATH, 20.6))
# --- hall index: magnets in the turntable, A3144 hall sensor on the 45-deg roller post ---
HALL_R = math.hypot(*HALL_LOCAL)
HALL_PHI = ROLL_ANG[0] + math.degrees(math.atan2(HALL_LOCAL[1], HALL_LOCAL[0]))
MAG_ANGLES = [HALL_PHI - th for th in (0, 45, 135, 225, 315)] + [HALL_PHI - 8.0]   # extra magnet = HOME double pulse
MAGNETS = [(HALL_R * sdir(m)[0], HALL_R * sdir(m)[1]) for m in MAG_ANGLES]
tt_holes += [("c", x, y, 6.1) for x, y in MAGNETS]
laser("turntable", T_ACR, ("circle", TT_D), tt_holes, note="Bolts to the bevel-gear hub. Plate locator at front. 6 x Ø6.1 = index magnets (6x3 N52, glue flush with the UNDERSIDE, same pole down).")

# ============================================================== 3D HELPERS
def laser_solid(name):
    L = LASER[name]; t = L["t"]; o = L["outline"]
    if o[0] == "rect": s = cq.Workplane("XY").rect(o[1], o[2]).extrude(t)
    elif o[0] == "rect0": s = cq.Workplane("XY").rect(o[1], o[2]).extrude(t).translate((0, o[2] / 2, 0))
    elif o[0] == "circle": s = cq.Workplane("XY").circle(o[1] / 2).extrude(t)
    else: s = cq.Workplane("XY").polyline(o[1]).close().extrude(t)
    for h in L["holes"]:
        if h[0] == "c": s = s.cut(cyl(h[3], -1, t + 1, h[1], h[2]))
        else: s = s.cut(cq.Workplane("XY").rect(h[3], h[4]).extrude(t + 2).translate((h[1], h[2], -1)))
    for pl in L.get("polys", []):
        s = s.cut(cq.Workplane("XY").polyline(pl).close().extrude(t + 2).translate((0, 0, -1)))
    return s
def place_front(s, y0): return s.rotate((0, 0, 0), (1, 0, 0), 90).translate((0, y0, Z_WALL0))
def place_side(s, x0): return s.rotate((0, 0, 0), (1, 0, 0), 90).rotate((0, 0, 0), (0, 0, 1), 90).translate((x0, 0, Z_WALL0))
def to_station(shape, st, z=Z_DECK_TOP):
    cx, cy = C_of(st)
    return shape.rotate((0, 0, 0), (0, 0, 1), st["phi"] - 90).translate((cx, cy, z))
def to_motor(shape):
    return shape.rotate((0, 0, 0), (0, 0, 1), MOTOR_DIR - 90)

PRINTED = {}
def printed(name, shape, qty=1, color=C_WHITE, note=""):
    PRINTED[name] = dict(shape=shape, qty=qty, color=color, note=note); return shape

# ============================================================== DRIVE
def bevel_parts():
    g = _pair.gear.build(); p = _pair.pinion.build()
    loc_p = None
    for ch in _pair.assemble().children:
        if "pinion" in ch.name.lower(): loc_p = ch.loc
    p = cq.Workplane("XY").add(p.moved(loc_p)); g = cq.Workplane("XY").add(g)
    g = g.mirror("XY").rotate((0, 0, 0), (0, 0, 1), 180).translate((0, 0, Z_GEAR_TOP))
    p = p.mirror("XY").rotate((0, 0, 0), (0, 0, 1), 180).translate((0, 0, Z_GEAR_TOP))
    return g, p

def make_gear_hub():
    """48T bevel + backing + Ø30 hub + Ø56 x 6 turntable flange. ONE print.
    Clamps the Ø12 rod with 2 x M4x6 grubs in M4 brass inserts; turntable screws into 4 M3 inserts."""
    g, _ = bevel_parts()
    part = g.union(cyl(68, Z_GEAR_TOP - 0.3, Z_GEAR_TOP + GEAR_BACK))
    part = part.union(cyl(51, Z_WASHER, Z_GEAR_TOP))
    part = part.union(cyl(30, Z_GEAR_TOP, Z_TT)).union(cyl(56, Z_TT - 6, Z_TT))
    part = part.cut(cyl(ROD_D + 0.1, Z_WASHER - 1, Z_TT + 1))
    zi = Z_GEAR_TOP + GEAR_BACK + 4.5
    part = part.cut(xcyl(5.6, 5.5, 16, 0, zi)).cut(ycyl(5.6, 5.5, 16, 0, zi))      # M4 inserts (radial)
    for a_ in (45, 135, 225, 315):
        part = part.cut(cyl(4.2, Z_TT - 7, Z_TT + 1, 18 * math.cos(deg(a_)), 18 * math.sin(deg(a_))))
    return part

def make_pinion():
    """12T bevel on the Ø6 output shaft: D-bore carries the torque, M3x8 button + washer into the tapped shaft end holds it."""
    _, p = bevel_parts()
    pin = p.union(xcyl(20, 36.4, GB_F - MP_T - 1.0, 0, SHAFT_Z))
    shaft = xcyl(SHAFT_D + 0.15, 20.0, 60.0, 0, SHAFT_Z).cut(box(19, 61, -5, 5, SHAFT_Z + SHAFT_D / 2 - 0.5 + 0.08, SHAFT_Z + 5))
    pin = pin.cut(shaft)                       # D-bore (0.5 mm flat). File a flat if your shaft is round.
    return pin

def motor_model():
    """gearbox axis at motor-local y = -SHAFT_OFF, output shaft on y = 0, both at SHAFT_Z"""
    x0, oy = GB_F, -SHAFT_OFF
    gb = xcyl(GB_D, x0, x0 + GB_L, oy, SHAFT_Z)
    can = xcyl(MOT_D, x0 + GB_L, x0 + GB_L + MOT_L, oy, SHAFT_Z)
    tail = xcyl(10, x0 + GB_L + MOT_L, x0 + GB_L + MOT_L + MOT_TAIL, oy, SHAFT_Z)
    boss = xcyl(BOSS_D, x0 - BOSS_H, x0, 0, SHAFT_Z)
    sh = xcyl(SHAFT_D, x0 - SHAFT_L, x0, 0, SHAFT_Z).cut(box(x0 - SHAFT_L - 1, x0 + 1, -5, 5, SHAFT_Z + SHAFT_D / 2 - 0.5, SHAFT_Z + 5))
    return gb.union(can).union(tail).union(boss).union(sh)

CAN_OFFSET = -SHAFT_OFF
def saddle(xc, D, oy, half=None):
    """V-cradle for a Ø D cylinder whose axis is at (oy, SHAFT_Z). Flat floor at the cylinder bottom, zip-tie groove under."""
    ap = SHAFT_Z - (D / 2) * math.sqrt(2)
    zf = SHAFT_Z - D / 2
    yf = zf - ap
    yi = 26.0 if D > 33 else 20.0
    yo = half or yi + 10.0
    prof = [(-yo, T_BASE), (yo, T_BASE), (yo, 41), (yi, 41), (yi, ap + yi), (yf, zf), (-yf, zf), (-yi, ap + yi), (-yi, 41), (-yo, 41)]
    s_ = cq.Workplane("YZ").polyline([(y + oy, z) for y, z in prof]).close().extrude(16).translate((xc - 8, 0, 0))
    return s_.cut(box(xc - 3, xc + 3, oy - 50, oy + 50, T_BASE - 1, T_BASE + 1.8))

GB_SLOT_C = (105.0, 225.0)   # +-15 deg arcs: catch a screw hole whichever 30-deg clocking the 6-hole face has
def gb_slot_solids(x0, x1, w=3.4):
    """4 arc slots (+-15 deg, 3.4 wide) on the Ø31 PCD, away from the shaft -> fits either 30-deg clocking of the 6-hole face"""
    out = []
    r0, r1, rc = GB_PCD / 2 - w / 2, GB_PCD / 2 + w / 2, GB_PCD / 2
    for c in GB_SLOT_C:
        angs = [deg(c - 15 + k) for k in range(0, 31, 2)]
        pts = [(-SHAFT_OFF + r1 * math.cos(t), SHAFT_Z + r1 * math.sin(t)) for t in angs] + \
              [(-SHAFT_OFF + r0 * math.cos(t), SHAFT_Z + r0 * math.sin(t)) for t in reversed(angs)]
        sl = cq.Workplane("YZ").polyline(pts).close().extrude(x1 - x0).translate((x0, 0, 0))
        for t in (angs[0], angs[-1]):
            sl = sl.union(xcyl(w, x0, x1, -SHAFT_OFF + rc * math.cos(t), SHAFT_Z + rc * math.sin(t)))
        out.append(sl)
    return out
def motor_block():
    """motor-local: 8 mm face plate (gearbox bolts to it) + gearbox V-cradle + can V-cradle"""
    oy = -SHAFT_OFF
    yl, yh = oy - 26.0, oy + 24.0
    m = box(GB_F - MP_T, GB_F, yl, yh, T_BASE, SHAFT_Z + 24.0)
    m = m.union(box(GB_F - MP_T, GB_F + 4, yl, yh, T_BASE, SHAFT_Z - GB_D / 2 - 0.2))       # toe
    m = m.cut(xcyl(BOSS_D + 3.0, GB_F - MP_T - 1, GB_F + 1, 0, SHAFT_Z))                       # boss / shaft clearance
    for sl in gb_slot_solids(GB_F - MP_T - 1, GB_F + 1): m = m.cut(sl)
    for sl in gb_slot_solids(GB_F - MP_T - 1, GB_F - MP_T + 3.0, w=7.0): m = m.cut(sl)       # head recess -> 5 mm under the head
    m = m.union(saddle(X_SAD_GB, GB_D, oy)).union(saddle(X_SAD_MOT, MOT_D, oy))
    return m

def roller_post_local(a, hall=False):
    """radial-local post at ROLL_R: one 9 mm ear outboard of the wheel. Printed Ø22x6 wheel spins on an M5x16 bolt,
    washer between wheel and ear, M5 nut trapped in the ear's outer face."""
    zc, top = ROLL_ZC, Z_TT - 1.0
    e0 = ROLL_R + WHEEL_W / 2 + 1.1                                                     # ear inner face
    p = box(ROLL_R - 12, ROLL_R + 14, -22, 22, T_BASE, T_BASE + FRAME_T)                # bolt pad
    p = p.union(box(e0, e0 + 9, -9.5, 9.5, T_BASE, top))
    p = p.cut(xcyl(5.4, e0 - 1, e0 + 10, 0, zc))
    p = p.cut(cq.Workplane("YZ").polygon(6, 8.3 / math.cos(deg(30))).extrude(4.2).translate((e0 + 9 - 4.0, 0, zc)))
    if hall:
        hx, hy = HALL_LOCAL
        blk = box(hx - 8, hx + 8, 12.0, hy + 7.5, T_BASE, ROLL_ZC + 9.5)
        blk = blk.cut(box(hx - 2.6, hx + 2.6, hy - 2.2, hy + 2.2, ROLL_ZC + 7.5, ROLL_ZC + 10.5))
        blk = blk.cut(cyl(4.0, T_BASE + 18, ROLL_ZC + 9.5, hx, hy))
        blk = blk.cut(xcyl(4.0, hx, hx + 9, hy, T_BASE + 20))
        p = p.union(blk)
    return p.rotate((0, 0, 0), (0, 0, 1), a - 90)
def make_roller_wheel():
    return cyl(WHEEL_D, 0, WHEEL_W).cut(cyl(5.4, -1, WHEEL_W + 1))

def make_drive_frame():
    """ONE PRINT: spindle tower (Ø12 rod bushing) + 8 mm motor face-plate with 2 V-cradles + 3 roller ears + spokes."""
    f = cyl(64, T_BASE, 22.0).union(cyl(34, T_BASE, Z_TOWER_TOP))
    for k, a in enumerate(ROLL_ANG):
        f = f.union(box(28, ROLL_R, -10, 10, T_BASE, T_BASE + FRAME_T).rotate((0, 0, 0), (0, 0, 1), a - 90))
        f = f.union(roller_post_local(a, hall=(k == 0)))
    arm = box(28, ARM_X1, -SHAFT_OFF - 40, -SHAFT_OFF + 40, T_BASE, T_BASE + FRAME_T)
    arm = arm.union(motor_block())
    f = f.union(to_motor(arm))
    f = f.cut(cyl(23.0, T_BASE - 1, BUSH_Z0))                                       # magnet / AS5600 cavity
    f = f.cut(cyl(ROD_D + 0.25, BUSH_Z0 - 1, Z_TOWER_TOP + 1))                      # 19 mm plain bushing for the Ø12 rod
    f = f.cut(box(-12.5, 40, -12.5, 12.5, T_BASE - 1, Z_POCKET).rotate((0, 0, 0), (0, 0, 1), POCKET_PHI - 90))
    for x, y in FRAME_HOLES: f = f.cut(cyl(4.2, T_BASE - 1, (22.5 if math.hypot(x, y) < 30 else T_BASE + 6.5), x, y))    # M3x6 brass inserts, M3x15 CSK from under the base
    return f

def bearing608(z0): return tube(8, 22, z0, z0 + 7)

# ============================================================== DOOR
def door_outline():
    p = math.pi * PIN_M; ht = p / 4 - PIN_M * math.tan(deg(20)) - 0.12; hr = p / 4 + 1.25 * PIN_M * math.tan(deg(20)) - 0.12
    tip = DOOR_PITCH_X + PIN_M; root = DOOR_PITCH_X - 1.25 * PIN_M
    z_contact = PIN_ZC - DOOR_Z_CLOSED
    pts = [(-DOOR_W2 - 1.875, 0), (root, 0)]
    c = z_contact + p / 2 - p * math.ceil((z_contact + p / 2) / p)
    while c < DOOR_H:
        if c - hr > 0.2 and c + hr < DOOR_H - 0.2:
            pts += [(root, c - hr), (tip, c - ht), (tip, c + ht), (root, c + hr)]
        c += p
    pts += [(root, DOOR_H), (-DOOR_W2 - 1.875, DOOR_H)]
    return pts
def make_door():
    return cq.Workplane("XZ").polyline(door_outline()).close().extrude(-(DOOR_Y1 - DOOR_Y0)).translate((0, DOOR_Y0, 0))
def make_door_pinion():
    g = cq_gears.SpurGear(module=PIN_M, teeth_number=PIN_Z, width=DOOR_Y1 - DOOR_Y0, backlash=0.1, clearance=0.1).build()
    g = cq.Workplane("XY").add(g).cut(cyl(M3, -1, 10))
    for k in range(4):
        a = deg(45 + 90 * k); g = g.cut(cyl(2.2, -1, 10, 9.0 * math.cos(a), 9.0 * math.sin(a)))
    return g

def make_door_frame():
    """ONE PRINT: back plate (U, open at the top) + both side columns + both front lips. Door slides in from the top."""
    z0, z1, zc = T_BASE + 0.5, 111.9, 111.9
    yb0, yb1 = -IN, DOOR_Y0                     # back plate (between wall and door)
    yl0, yl1 = DOOR_Y1 + 0.4, DOOR_Y1 + 0.4 + WALL    # lips
    X = DF_COL[1]
    f = box(-X, X, yb0, yb1, z0, z1)
    f = f.cut(box(OPEN["x0"], OPEN["x1"], yb0 - 1, yb1 + 1, OPEN["z0"], z1 + 1))
    for s in (-1, 1):
        col = box(DF_COL[0], DF_COL[1], yb0, yl1, z0, z1)
        lip = box(96.0, DF_COL[0], yl0, yl1, z0, z1)
        part = col.union(lip)
        if s > 0:
            w0, w1 = PIN_ZC - 32.0, PIN_ZC + PIN_R + 4.5
            part = part.cut(box(DOOR_PITCH_X - 2.1, X + 1, yb1, yl1 + 1, w0, w1))           # pinion window
        if s < 0: part = part.mirror("YZ")
        f = f.union(part)
    for x, z in GUIDE_SCREWS: f = f.cut(ycyl(4.2, yb0 - 1, yb0 + 8, x, z))                 # M3 heat-set inserts
    return f

def make_door_servo_stand():
    yb = DSERVO_FACE_Y + 14.0
    zc = PIN_ZC
    s = box(PIN_X - 16, PIN_X + 16, yb, yb + 6, zc - 43, zc + 22)
    s = s.cut(box(PIN_X - 10.4, PIN_X + 10.4, yb - 1, yb + 7, zc - 30.4, zc + 10.4))
    for zz in (zc - 10 + 24.75, zc - 10 - 24.75):
        for xx in (-5, 5): s = s.cut(ycyl(2.5, yb - 1, yb + 7, PIN_X + xx, zz))
    s = s.union(box(102, 144, -124, -103, T_BASE, zc - 43))
    foot = box(-CB / 2, CB / 2, -CB / 2, CB / 2, T_BASE, FR_FOOT_Z1)
    foot = _post_holes(foot, FR_FOOT, [(T_BASE - 1, T_BASE + 7)])
    s = s.union(foot.rotate((0, 0, 0), (0, 0, 1), CB_ROT[FR]).translate((CB_C, -CB_C, 0)))
    for x, y in DS_HOLES: s = s.cut(cyl(4.2, T_BASE - 1, T_BASE + 8, x, y))
    return s
def servo_door():
    b = box(-10, 10, 0, 40.5, -30, 10).union(box(-10, 10, 11.5, 14, -37.5, 17.5)).union(ycyl(24, -4, 0, 0, 0))
    return b.translate((PIN_X, DSERVO_FACE_Y, PIN_ZC))

# ============================================================== MISC PRINTED
def _post_holes(b, feats, vz):
    """M3x6 brass insert at the face (Ø4.2 x 6.5) + Ø3.2 clearance to 16 deep -> M3x12..M3x20 through a 5 mm wall"""
    for face, lat, z in feats:
        if face == "x": b = b.cut(xcyl(4.2, CB / 2 - 6.5, CB / 2 + 1, lat, z)).cut(xcyl(3.2, CB / 2 - 16, CB / 2, lat, z))
        else: b = b.cut(ycyl(4.2, CB / 2 - 6.5, CB / 2 + 1, lat, z)).cut(ycyl(3.2, CB / 2 - 16, CB / 2, lat, z))
    for z0, z1 in vz: b = b.cut(cyl(4.2, z0, z1, *V_LOCAL))
    return b
def _arm(face, L):
    """arm along the local x-face (face='x', runs toward -y) or y-face (runs toward -x); profile = web + ledge"""
    z1 = Z_DECK
    if face == "x":
        a_ = box(CB / 2 - ARM_WEB, CB / 2, CB / 2 - L, -CB / 2 + 0.01, z1 - ARM_H, z1).union(box(CB / 2 - ARM_DEEP, CB / 2, CB / 2 - L, -CB / 2 + 0.01, z1 - ARM_LEDGE, z1))
        for k, t in enumerate(arm_stations(L)):
            a_ = a_.cut(xcyl(M3, CB / 2 - ARM_WEB - 1, CB / 2 + 1, t, z1 - 12.0))
            if k == 0: a_ = a_.cut(cyl(4.2, z1 - ARM_LEDGE - 1, z1 + 1, CB / 2 - 12, t))
    else:
        a_ = box(CB / 2 - L, -CB / 2 + 0.01, CB / 2 - ARM_WEB, CB / 2, z1 - ARM_H, z1).union(box(CB / 2 - L, -CB / 2 + 0.01, CB / 2 - ARM_DEEP, CB / 2, z1 - ARM_LEDGE, z1))
        for k, t in enumerate(arm_stations(L)):
            a_ = a_.cut(ycyl(M3, CB / 2 - ARM_WEB - 1, CB / 2 + 1, t, z1 - 12.0))
            if k == 0: a_ = a_.cut(cyl(4.2, z1 - ARM_LEDGE - 1, z1 + 1, t, CB / 2 - 12))
    return a_
def make_lower_post(sx, sy):
    """ONE PRINT per corner: 22 x 22 column base->deck + two deck-ledge arms along the walls (replaces block + brackets)."""
    fr = (sx, sy) == FR
    b = box(-CB / 2, CB / 2, -CB / 2, CB / 2, FR_COL_Z0 if fr else T_BASE, Z_DECK)
    b = b.union(_arm("x", ARM_LEN[wall_of(sx, sy, "x")])).union(_arm("y", ARM_LEN[wall_of(sx, sy, "y")]))
    b = _post_holes(b, FR_COL if fr else LP_COL, [(Z_DECK - 8, Z_DECK + 1)] + ([] if fr else [(T_BASE - 1, T_BASE + 7)]))
    g = b.rotate((0, 0, 0), (0, 0, 1), CB_ROT[(sx, sy)]).translate((sx * CB_C, sy * CB_C, 0))
    if sy > 0: g = g.cut(box(-139.8, 139.8, PART_Y - 0.5, PART_Y + T_ACR + 0.5, Z_DECK - ARM_H - 1, Z_DECK + 1))   # partition notch
    return g
def make_upper_post(sx, sy):
    b = box(-CB / 2, CB / 2, -CB / 2, CB / 2, UP_Z0, Z_LID)
    b = _post_holes(b, UP_COL, [(Z_LID - 6.5, Z_LID + 1)]).cut(cyl(3.2, Z_LID - 22, Z_LID, *V_LOCAL))
    return b.rotate((0, 0, 0), (0, 0, 1), CB_ROT[(sx, sy)]).translate((sx * CB_C, sy * CB_C, 0))
def make_pcb_frame():
    """ONE PRINT: 4 x Ø14 standoffs joined by a 10 x 6 rectangular frame (sits between PCB and back wall)."""
    y0, y1 = IN - PCB_SO, IN
    f = cq.Workplane("XY")
    xs, zs = pcx, pcz
    f = box(xs[0] - 5, xs[1] + 5, y0, y1, zs[0] - 5, zs[0] + 5).union(box(xs[0] - 5, xs[1] + 5, y0, y1, zs[1] - 5, zs[1] + 5))
    f = f.union(box(xs[0] - 5, xs[0] + 5, y0, y1, zs[0], zs[1])).union(box(xs[1] - 5, xs[1] + 5, y0, y1, zs[0], zs[1]))
    for x in xs:
        for z in zs:
            f = f.union(ycyl(14, y0, y1, x, z)).cut(ycyl(M3, y0 - 1, y1 + 1, x, z))
    return f
def make_partition_channel():
    c = box(-IN, -IN + 12, PART_Y - 6, PART_Y + T_ACR + 6, T_BASE, 110)
    c = c.cut(box(-IN + 5, -IN + 13, PART_Y - 0.3, PART_Y + T_ACR + 0.3, T_BASE - 1, 111))
    for z in (40, 95): c = c.cut(xcyl(2.5, -IN - 1, -IN + 7, PART_Y + 2.5, z))
    return c
def make_guide(st):
    """guide tube with 6 mm flange under the deck + ear (M3 insert): M3x8 button from the deck top locks it in."""
    gi, go = st["guide_id"], st["guide_od"]
    g = tube(gi, go, GUIDE_BOT, Z_DECK_TOP).union(tube(gi, go + 10, Z_DECK - 6, Z_DECK))
    g = g.union(box(-GUIDE_EAR - 8, -go / 2, -8, 8, Z_DECK - 6, Z_DECK)).union(cyl(16, Z_DECK - 6, Z_DECK, -GUIDE_EAR, 0))
    return g.cut(cyl(gi, Z_DECK - 7, Z_DECK + 1)).cut(cyl(4.2, Z_DECK - 7, Z_DECK + 1, -GUIDE_EAR, 0))
def make_cap(st):
    """flush plug: sits on the magazine rim, top flush with the lid."""
    ID = st["ID"]; zt = DM.TUBE_TOP + Z_DECK_TOP          # 294
    c = cyl(ID + 0.5, zt + 0.2 - Z_LID, T_ACR).union(cyl(ID - 0.6, zt - 7 - Z_LID, zt + 0.2 - Z_LID))
    return c.cut(box(-12, 12, -3, 3, T_ACR - 3, T_ACR + 1))                       # finger grip slot
def make_plate():
    r_in, r_out = 24.0, 29.0
    p = cq.Workplane("XZ").polyline([(0, 0), (r_out, 0), (r_out, PLATE_RIM_H), (r_in, PLATE_RIM_H), (r_in, PLATE_FLOOR), (0, PLATE_FLOOR)]).close().revolve(360, (0, 0, 0), (0, 1, 0))
    return p.union(cyl(20, -T_ACR, 0))
def ot5325m_down():
    body = box(-10, 10, -10, 30, 0, 40.5).union(box(-10, 10, -17.5, 37.5, 11.5, 14.0))
    return body.union(cyl(5.2, -4.0, 0))
def pcb_placeholder():
    y0 = IN - PCB_SO - 1.6
    p = box(-PCB_W / 2, PCB_W / 2, y0, y0 + 1.6, PCB_Z0, PCB_Z0 + PCB_H)
    for x, z in [(-50, 50), (-50, 80), (10, 95), (35, 95), (60, 40)]:
        p = p.union(cq.Workplane("XZ").circle(8).extrude(30).translate((x, y0, z)))
    return p.union(box(-20, 35, y0 - 12, y0, 40, 68))
def make_pcb_standoff():
    return cyl(14, 0, PCB_SO).cut(cyl(M3, -1, PCB_SO + 1))

# ---------------- liquid chutney parts ----------------
def make_jar():
    return cyl(JAR_OD, 0, JAR_H).cut(cyl(JAR_ID, JAR_FLOOR, JAR_H + 1))
def make_jar_lid():
    """press-in lid: 5 mm top + 5 mm-wall spigot. Lift off to refill."""
    l = cyl(JAR_OD, 0, WALL).union(tube(JAR_ID - 0.6 - 2 * WALL, JAR_ID - 0.6, -6, 0))
    l = l.cut(cyl(5.2, -1, WALL + 1, -12, 0)).cut(cyl(2.0, -1, WALL + 1, 12, 0))
    return l
def make_jar_ring():
    r = tube(RING_ID, RING_OD, 0, 8)
    for a in RING_ANG:
        x, y = RING_TAB_R * math.cos(deg(a)), RING_TAB_R * math.sin(deg(a))
        r = r.union(cyl(18, 0, 6, x, y)).union(box(-9, 9, 0, RING_TAB_R, 0, 6).rotate((0, 0, 0), (0, 0, 1), a - 90))
        r = r.cut(cyl(M3, -1, 7, x, y)).cut(cq.Workplane('XY').circle(1.7).workplane(offset=1.8).circle(3.5).loft().translate((x, y, 6 - 1.8))).cut(cyl(7.0, 6, 7, x, y))
    return r.cut(cyl(RING_ID, -1, 9))
def pump_model():
    """Kamoer NKP-DC-S08D (approx.): origin = front face of the mounting plate, head +X, motor -X."""
    plate = box(-3, 0, -PUMP_W / 2, PUMP_W / 2, -PUMP_H / 2, PUMP_H / 2)
    head = xcyl(38, 0, PUMP_HEAD_D - 4, 0, 0).union(box(0, 6, -PUMP_W / 2 + 4, PUMP_W / 2 - 4, -PUMP_H / 2 + 2, PUMP_H / 2 - 2))
    mot = xcyl(PUMP_MOT_D, -3 - PUMP_MOT_L, -3, 0, 0)
    return plate.union(head).union(mot)
def make_pump_tower():
    """ONE PRINT: both Kamoer pumps stacked (hot below, sweet above) on one upright + foot + 2 gussets."""
    zd = Z_DECK_TOP
    t = box(*PT_FOOT[:2], *PT_FOOT[2:], zd, zd + 6.0)
    t = t.union(box(*PT_UP, -34, 34, zd, PT_TOP))
    for sy in (-1, 1):
        g = cq.Workplane("XZ").polyline([(PT_UP[0], zd + 6), (PT_FOOT[0] + 5, zd + 6), (PT_FOOT[0] + 5, zd + 16), (PT_UP[0], PT_TOP)]).close().extrude(-WALL)
        t = t.union(g.translate((0, 34 if sy > 0 else -34 - WALL, 0)))
    for zc in PUMP_ZC.values():
        t = t.cut(xcyl(PUMP_MOT_D + 2, PT_UP[0] - 1, PT_UP[1] + 1, 0, zc))
        for sy in (-1, 1):
            t = t.cut(box(PT_UP[0] - 1, PT_UP[1] + 1, sy * 22.5 - 1.7, sy * 22.5 + 1.7, zc - 6, zc + 6))
    for x, y in PT_HOLES: t = t.cut(cyl(4.2, zd - 1, zd + 6.5, x, y))
    return t.cut(cyl(10, zd - 1, zd + 7, *PT_WIRE))
def make_nozzle():
    n = tube(NOZ_BORE, NOZ_OD, NOZ_TIP + 5, Z_DECK_TOP).union(tube(NOZ_BORE, NOZ_OD + 12, Z_DECK_TOP, Z_DECK_TOP + WALL))
    return n.union(cyl(NOZ_OD, NOZ_TIP, NOZ_TIP + 5).cut(cyl(1.6, NOZ_TIP - 1, NOZ_TIP + 6)))

# ============================================================== ASSEMBLY
def rotT0(s_, a): return s_.rotate((0, 0, 0), (0, 0, 1), a)
def build(stage=2, tt_angle=135.0, discs=None, door_open=0.0):
    discs = discs or {}
    PRINTED.clear()
    A = cq.Assembly(name="VadaPav_V9")
    def add(shape, name, color): A.add(shape, name=name, color=cq.Color(*color))
    add(laser_solid("base_12mm"), "LC_base_12mm", C_BLACK)
    add(place_front(laser_solid("wall_front"), -IN), "LC_wall_front", C_ACR)
    add(place_front(laser_solid("wall_back"), BOX / 2), "LC_wall_back", C_ACR)
    add(place_side(laser_solid("wall_side_R"), IN), "LC_wall_right", C_ACR)
    add(place_side(laser_solid("wall_side_L"), -BOX / 2), "LC_wall_left", C_ACR)
    add(laser_solid("lid").translate((0, 0, Z_LID)), "LC_lid", C_ACR)
    add(laser_solid("deck_station").translate((0, 0, Z_DECK)), "LC_deck_station", C_ACR)
    add(place_front(laser_solid("partition"), PART_Y + T_ACR), "LC_partition", (0.85, 0.88, 0.92, 0.6))

    for (sx, sy) in CB_ROT:
        tag = ("F" if sy < 0 else "B") + ("R" if sx > 0 else "L")
        lp = make_lower_post(sx, sy); up = make_upper_post(sx, sy)
        printed(f"corner_post_lower_{tag}", lp, 1, C_GREY, "Column + deck-ledge arms. 5 walls, 40% gyroid. M3 heat-set inserts.")
        printed(f"corner_post_upper_{tag}", up, 1, C_GREY, "22 x 22 x 139. M3 heat-set inserts.")
        add(lp, f"P_corner_post_lower_{tag}", C_GREY); add(up, f"P_corner_post_upper_{tag}", C_GREY)
    printed("partition_channel", make_partition_channel(), 2, C_GREY, "Mirror one copy in the slicer.")
    add(make_partition_channel(), "P_partition_channel_L", C_GREY); add(make_partition_channel().mirror("YZ"), "P_partition_channel_R", C_GREY)
    add(pcb_placeholder(), "BUY_custom_PCB_placeholder", C_PCB)
    pf = printed("pcb_frame", make_pcb_frame(), 1, C_GREY, "ONE print: 4 standoffs on a frame. M3 through + nuts.")
    add(pf, "P_pcb_frame", C_GREY)

    # ---- turntable drive ----
    rotT = lambda s: s.rotate((0, 0, 0), (0, 0, 1), tt_angle)
    fr = printed("drive_frame", make_drive_frame(), 1, C_GREY,
                 "ONE print: spindle tower + motor face-plate + V-cradles + 3 roller posts + hall-sensor block. 5 walls, 50% gyroid.")
    add(fr, "P_drive_frame", C_GREY)
    hx, hy = radial(*HALL_LOCAL, ROLL_ANG[0]); top = ROLL_ZC + 9.5
    add(box(-2.0, 2.0, -1.5, 1.5, top - 1.6, top - 0.1).translate((hx, hy, 0)), "OPT_A3144_hall", C_DARK)
    for k, (mx, my) in enumerate(MAGNETS):
        add(rotT0(cyl(6, Z_TT, Z_TT + 3, mx, my), tt_angle), f"OPT_index_magnet_{k}", (0.6, 0.1, 0.1, 1))
    ab = box(-11.5, 11.5, -11.5, 11.5, T_BASE, T_BASE + 1.6).union(box(-2.5, 2.5, -2.5, 2.5, T_BASE + 1.6, T_BASE + 2.6))
    add(ab.rotate((0, 0, 0), (0, 0, 1), POCKET_PHI - 90), "BUY_AS5600_board", (0.1, 0.5, 0.3, 1))
    add(rotT(cyl(ROD_D, ROD_Z0, ROD_Z1)), "HW_12mm_chrome_rod_46mm", C_METAL)
    add(rotT(cyl(6, 15.6, 18.1)), "BUY_magnet_6x2_diametric", (0.6, 0.1, 0.1, 1))
    gh = make_gear_hub()
    printed("bevel_gear_48T_hub", gh, 1, C_GEAR, "m1.5 48T bevel + hub + flange. Print flange-down, 100% infill on the teeth (or 6 walls).")
    add(rotT(gh), "P_bevel_gear_48T_hub", C_GEAR)
    printed("roller_wheel", make_roller_wheel(), 3, C_GREY, "Ø22 x 6 wheel on M5x16. 100% infill. A drop of oil.")
    pn = make_pinion()
    printed("bevel_pinion_12T", pn, 1, C_GEAR, "m1.5 12T bevel, Ø6 bore: 2 x M3 grub (90 deg) + M3 screw + washer into the shaft end. 100% infill.")
    add(to_motor(pn), "P_bevel_pinion_12T", C_GEAR)
    add(to_motor(motor_model()), "BUY_Johnson_37mm_60rpm_gearmotor", C_DARK)
    for k, a in enumerate(ROLL_ANG):
        wh = make_roller_wheel().rotate((0, 0, 0), (0, 1, 0), 90).translate((ROLL_R - WHEEL_W / 2, 0, ROLL_ZC))
        add(wh.rotate((0, 0, 0), (0, 0, 1), a - 90), f"P_roller_wheel_{k}", C_GREY)
        add(xcyl(5, ROLL_R - WHEEL_W / 2 - 3, ROLL_R + WHEEL_W / 2 + 1.1 + 9, 0, ROLL_ZC).rotate((0, 0, 0), (0, 0, 1), a - 90), f"HW_M5x16_axle_{k}", C_METAL)
    add(rotT(laser_solid("turntable").translate((0, 0, Z_TT))), "LC_turntable", C_WHITE)
    printed("plate", make_plate(), 2, C_WHITE, "Serving plate, 5 mm floor + 5 mm rim.")
    add(rotT(make_plate().translate((0, -R_PATH, ZP))), "P_plate", C_WHITE)
    seq = ["pav", "vada", "sweet", "hot", "pav"]; z = ZP + PLATE_FLOOR
    for k in range(stage):
        st = next(s for s in STATIONS if s["key"] == seq[k])
        if st["var"] == "liquid":
            blob = cyl(24 - 6 * (seq[k] == "hot"), 0, 1.2).translate((3 * (seq[k] == "hot"), -R_PATH + 2, z + 0.6 * (seq[k] == "hot")))
            add(rotT(blob), f"FOOD_plate_{k}_{seq[k]}", st["color"]); z += 1.2 + 0.6 * (seq[k] == "hot"); continue
        add(rotT(DM.token(st["var"], st).translate((0, -R_PATH, z))), f"FOOD_plate_{k}", st["color"]); z += st["T"]

    # ---- dispensers ----
    for st in STATIONS:
        key, col, v = st["key"], st["color"], st["var"]
        if v == "liquid":
            sy = st["sy"]
            if key == "sweet":
                printed("chutney_jar", make_jar(), 2, (0.9, 0.96, 1.0), "Food-safe PETG, 5 mm wall/floor. ~160 ml usable.")
                printed("chutney_jar_lid", make_jar_lid().rotate((0, 0, 0), (1, 0, 0), 180), 2, C_WHITE, "Press-in lid: dip tube + vent.")
                printed("chutney_jar_ring", make_jar_ring(), 2, C_GREY, "Locates the jar on the deck. Mirror one copy.")
                printed("chutney_nozzle", make_nozzle().rotate((0, 0, 0), (1, 0, 0), 180), 2, col, "Push into deck hole from above; tube runs through.")
            jx, jy = JAR_X, sy * JAR_Y
            add((make_jar_ring() if sy > 0 else make_jar_ring().mirror("XZ")).translate((jx, jy, Z_DECK_TOP)), f"P_{key}_jar_ring", C_GREY)
            add(make_jar().translate((jx, jy, Z_DECK_TOP)), f"P_{key}_jar", C_PETG)
            add(cyl(JAR_ID - 0.5, JAR_FLOOR, JAR_H * 0.75).cut(cyl(5.2, 0, JAR_H, -12, 0)).translate((jx, jy, Z_DECK_TOP)), f"FOOD_{key}_liquid", col)
            add(make_jar_lid().translate((jx, jy, Z_DECK_TOP + JAR_H)), f"P_{key}_jar_lid", C_WHITE)
            add(tube(3.0, 5.0, Z_DECK_TOP + JAR_FLOOR + 2, Z_DECK_TOP + JAR_H + 12, jx - 12, jy), f"BUY_{key}_dip_tube", (0.95, 0.9, 0.8, 1))
            add(pump_model().translate((PUMP_PX, 0, PUMP_ZC[key])), f"BUY_{key}_Kamoer_NKP_pump", (0.15, 0.35, 0.75, 1))
            bx, by = B_of(st)
            add(make_nozzle().translate((bx, by, 0)), f"P_{key}_nozzle", col)
            add(cyl(4.0, Z_DECK_TOP + WALL, Z_DECK_TOP + 30, bx, by), f"BUY_{key}_tube_to_nozzle", (0.95, 0.9, 0.8, 1))
            continue
        ang = discs.get(key, 0.0)
        printed(f"{v}_dispenser_BODY", DM.body(st), 1, col, "ONE print. Print upright (feet down); tree supports under the roof only.")
        for c_ in (0.0, 0.1, 0.2):
            printed(f"spline_hub_{v}_clr{c_:.1f}", DM.spline_hub(st, c_), 1 if c_ == 0.1 else 0, C_GREY,
                    "Ø27 hub with hex drive + 25T socket. Print the 3 clearances, keep the snug one.")
        printed(f"{v}_token", DM.token(v, st), {"pav": 50, "vada": 25}[v], col, "Food tokens.")
        add(to_station(DM.body(st), st), f"P_{key}_BODY", col)
        add(to_station(DM.disc(st).rotate((0, 0, 0), (0, 0, 1), ang), st), f"LC_{key}_disc", (0.93, 0.95, 0.97, 1))
        add(to_station(DM.spline_hub(st).rotate((0, 0, 0), (0, 0, 1), ang).translate((0, 0, st["d"])), st), f"P_{key}_spline_hub", C_GREY)
        add(to_station(ot5325m_down().translate((0, 0, st["z_face"])), st), f"BUY_servo_{key}", C_SERVO)
        gd = make_guide(st); printed(f"guide_tube_{v}", gd, 1, col, "Push up into deck hole from below.")
        add(to_station(gd.translate((-DM.RHO, 0, -Z_DECK_TOP)), st), f"P_{key}_guide", col)
        cp = make_cap(st); printed(f"cap_{v}", cp, 1, col, "Flush refill plug.")
        add(to_station(cp.translate((DM.RHO, 0, 0)), st, Z_LID), f"P_{key}_cap", col)
        tk = DM.token(v, st); z = 0.0; n = 0
        if ang < 1: add(to_station(tk.translate((DM.RHO, 0, 0)), st), f"FOOD_{key}_pocket", col); z = st["T"]
        else: z = st["d"]
        while z + st["T"] < DM.TUBE_TOP - 10:
            add(to_station(tk.translate((DM.RHO, 0, z)), st), f"FOOD_{key}_{n}", col); z += st["T"]; n += 1
        st["capacity"] = n + 1
    pt = printed("pump_tower", make_pump_tower(), 1, C_GREY, "ONE print: holds both Kamoer pumps (hot lower, sweet upper).")
    add(pt, "P_pump_tower", C_GREY)

    # ---- door ----
    dz = DOOR_Z_CLOSED - TRAVEL * door_open
    printed("door_with_rack", make_door(), 1, C_WHITE, "5 mm. Print flat. Rack teeth on the right edge.")
    add(make_door().translate((0, 0, dz)), "P_door_with_rack", (0.85, 0.9, 0.95, 1))
    printed("door_pinion_24T", make_door_pinion(), 1, C_GREY, "m1.5 24T, screws to the OT5325M round horn.")
    add(make_door_pinion().rotate((0, 0, 0), (0, 0, 1), -door_open * 180.0).rotate((0, 0, 0), (1, 0, 0), 90).translate((PIN_X, DOOR_Y1, PIN_ZC)), "P_door_pinion_24T", C_GREY)
    add(servo_door(), "BUY_servo_door", C_SERVO)
    printed("door_frame", make_door_frame(), 1, C_GREY, "ONE print (both guides). Print lying on its back plate.")
    add(make_door_frame(), "P_door_frame", C_GREY)
    printed("door_servo_stand", make_door_servo_stand(), 1, C_GREY, "Bolts to the base (2 heat-set inserts).")
    add(make_door_servo_stand(), "P_door_servo_stand", C_GREY)
    add(cq.Workplane("XZ").circle(9).extrude(2).translate((0, -150, 175)), "BUY_button_16mm", (0.85, 0.12, 0.15, 1))
    add(cq.Workplane("XZ").circle(7.8).extrude(-30).translate((0, -150, 175)), "BUY_button_body", C_DARK)
    return A
