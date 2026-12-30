import os, math, json, shutil, csv
import cadquery as cq, ezdxf
import build as B
OUT = "/home/claude/cad10/VadaPav_V9"
shutil.rmtree(OUT, ignore_errors=True)
for d in ["CAD_assembly", "STL_3D_print", "STEP_parts", "DXF_laser_cut", "renders"]:
    os.makedirs(f"{OUT}/{d}", exist_ok=True)

# ---------- assembly
A = B.build(stage=3, tt_angle=225)
A.export(f"{OUT}/CAD_assembly/VadaPav_V9_assembly.step")
A.export("/home/claude/vp/v9.glb")
A2 = B.build(stage=5, tt_angle=0, door_open=1.0)
A2.export("/home/claude/vp/v9_deliver.glb")
A = B.build(stage=3, tt_angle=225)
print("assembly ok")

# ---------- printed parts
flip = set()
rows = []
for name, d in B.PRINTED.items():
    sh = d["shape"]
    if any(name.endswith(f) for f in flip):
        bb = sh.val().BoundingBox(); sh = sh.rotate((0, 0, 0), (1, 0, 0), 180)
    bb = sh.val().BoundingBox()
    sh = sh.translate((-(bb.xmin + bb.xmax) / 2, -(bb.ymin + bb.ymax) / 2, -bb.zmin))
    cq.exporters.export(sh, f"{OUT}/STL_3D_print/{name}.stl", tolerance=0.02, angularTolerance=0.1)
    cq.exporters.export(sh, f"{OUT}/STEP_parts/{name}.step")
    bb = sh.val().BoundingBox()
    rows.append(dict(part=name, qty=d["qty"], size_mm=f"{bb.xlen:.0f} x {bb.ylen:.0f} x {bb.zlen:.0f}", fits_P1S=all(v <= 256 for v in (bb.xlen, bb.ylen, bb.zlen)), note=d["note"]))
print("printed", len(rows))

# ---------- laser DXF
def dxf_part(name, L, msp, ox=0, oy=0):
    o = L["outline"]
    cut = dict(layer="CUT")
    if o[0] in ("rect", "rect0"):
        w, h = o[1], o[2]; y0 = 0 if o[0] == "rect0" else -h / 2
        msp.add_lwpolyline([(ox - w / 2, oy + y0), (ox + w / 2, oy + y0), (ox + w / 2, oy + y0 + h), (ox - w / 2, oy + y0 + h)], close=True, dxfattribs=cut)
    elif o[0] == "circle":
        msp.add_circle((ox, oy), o[1] / 2, dxfattribs=cut)
    else:
        msp.add_lwpolyline([(ox + x, oy + y) for x, y in o[1]], close=True, dxfattribs=cut)
    for h in L["holes"]:
        if h[0] == "c": msp.add_circle((ox + h[1], oy + h[2]), h[3] / 2, dxfattribs=cut)
        else:
            x, y, w, hh = h[1], h[2], h[3], h[4]
            msp.add_lwpolyline([(ox + x - w / 2, oy + y - hh / 2), (ox + x + w / 2, oy + y - hh / 2), (ox + x + w / 2, oy + y + hh / 2), (ox + x - w / 2, oy + y + hh / 2)], close=True, dxfattribs=cut)
    for pl in L.get("polys", []):
        msp.add_lwpolyline([(ox + x, oy + y) for x, y in pl], close=True, dxfattribs=cut)
    for txt, x, y, hgt in L["engrave"]:
        msp.add_text(txt, height=hgt, dxfattribs=dict(layer="ENGRAVE", style="ENG")).set_placement((ox + x, oy + y), align=ezdxf.enums.TextEntityAlignment.MIDDLE_CENTER)
def newdoc():
    doc = ezdxf.new("R2010", setup=True); doc.units = ezdxf.units.MM
    doc.layers.add("CUT", color=1); doc.layers.add("ENGRAVE", color=5)
    doc.styles.add("ENG", font="DejaVuSans-Bold.ttf")
    return doc
def extents(L):
    o = L["outline"]
    if o[0] == "rect": return (-o[1] / 2, -o[2] / 2, o[1] / 2, o[2] / 2)
    if o[0] == "rect0": return (-o[1] / 2, 0, o[1] / 2, o[2])
    if o[0] == "circle": return (-o[1] / 2, -o[1] / 2, o[1] / 2, o[1] / 2)
    xs = [p[0] for p in o[1]]; ys = [p[1] for p in o[1]]; return (min(xs), min(ys), max(xs), max(ys))
lrows = []
for name, L in B.LASER.items():
    doc = newdoc(); dxf_part(name, L, doc.modelspace()); doc.saveas(f"{OUT}/DXF_laser_cut/{name}_{L['t']:.0f}mm_x{L['qty']}.dxf")
    e = extents(L); lrows.append(dict(part=name, thickness_mm=L["t"], qty=L["qty"], size_mm=f"{e[2]-e[0]:.1f} x {e[3]-e[1]:.1f}", holes=len(L["holes"]), note=L["note"]))
# nested 5 mm sheet
items = []
for name, L in B.LASER.items():
    if L["t"] != 5: continue
    for q in range(L["qty"]): items.append((name, L))
items.sort(key=lambda it: -(extents(it[1])[3] - extents(it[1])[1]))
doc = newdoc(); msp = doc.modelspace(); GAP = 6; SHEET_W = 920
x = y = 0; rowh = 0; maxx = 0
for name, L in items:
    e = extents(L); w, h = e[2] - e[0], e[3] - e[1]
    if x + w > SHEET_W: x = 0; y += rowh + GAP; rowh = 0
    dxf_part(name, L, msp, x - e[0], y - e[1])
    msp.add_text(name, height=4, dxfattribs=dict(layer="INFO")).set_placement((x + 2, y + 2))
    x += w + GAP; rowh = max(rowh, h); maxx = max(maxx, x)
doc.layers.add("INFO", color=3)
sheet = (maxx - GAP, y + rowh)
doc.saveas(f"{OUT}/DXF_laser_cut/NESTED_all_5mm_parts.dxf")
print("sheet 5mm", sheet)
json.dump(dict(rows=rows, lrows=lrows, sheet=sheet), open("/home/claude/cad10/bom.json", "w"), indent=1)
with open(f"{OUT}/BOM_3D_printed.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["part", "qty", "size_mm", "fits_P1S", "note"]); w.writeheader(); w.writerows(rows)
with open(f"{OUT}/BOM_laser_cut.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["part", "thickness_mm", "qty", "size_mm", "holes", "note"]); w.writeheader(); w.writerows(lrows)
