```
  _   _               _
 | | | | __ _ _ __ __| |_      ____ _ _ __ ___
 | |_| |/ _` | '__/ _` \ \ /\ / / _` | '__/ _ \
 |  _  | (_| | | | (_| |\ V  V / (_| | | |  __/
 |_| |_|\__,_|_|  \__,_| \_/\_/ \__,_|_|  \___|   print · cut · build
```

**Final machine = V9 structure + V10 gate + Dec 2026 upgrades** (hex hubs, pump stand V2, gate-servo stand V2,
spindle lock ring, encoder drum, top lamp V2). Superseded parts are left out.

Printer: **Bambu Lab P1S** · PETG · walls ≥ 5 mm · one file = one print (duplicates are already separate files).

## 🖨️ 3D print — `print/`

### ORANGE
| File | Size (mm) | What it is |
|---|---|---|
| `cap_pav.stl` | 47 × 47 × 13 | Refill cap (lid) |
| `cap_vada.stl` | 39 × 39 × 13 | Refill cap (lid) |
| `chutney_jar_01.stl` | 70 × 70 × 62 | Chutney jar |
| `chutney_jar_02.stl` | 70 × 70 × 62 | Chutney jar |
| `chutney_nozzle_01.stl` | 27 × 27 × 39 | Chutney nozzle (push into deck) |
| `chutney_nozzle_02.stl` | 27 × 27 × 39 | Chutney nozzle |
| `gate_door_with_carriage.stl` | 229 × 62 × 64 | **V10 gate** door + LMK12UU shelf — front face down, no supports |
| `guide_tube_pav.stl` | 79 × 67 × 34 | Drop guide under the pav hopper |
| `guide_tube_vada.stl` | 75 × 59 × 34 | Drop guide under the vada hopper |
| `pav_dispenser_BODY.stl` | 115 × 189 × 157 | Pav hopper body (one print) |
| `pav_token_01…06.stl` | 44 × 44 × 6 | Demo food tokens (6 files) |
| `plate.stl` | 58 × 58 × 18 | Serving plate on the turntable |
| `vada_dispenser_BODY.stl` | 111 × 181 × 157 | Vada hopper body (one print) |
| `vada_token_01…06.stl` | 36 × 36 × 9 | Demo food tokens (6 files) |

### BLACK
| File | Size (mm) | What it is |
|---|---|---|
| `bevel_gear_48T_hub.stl` | 73 × 73 × 22 | Turntable gear + hub (100 % infill on teeth) |
| `bevel_pinion_12T.stl` | 21 × 21 × 21 | Motor pinion, D-bore |
| `chutney_jar_lid_01.stl` | 70 × 70 × 11 | Jar lid |
| `chutney_jar_lid_02.stl` | 70 × 70 × 11 | Jar lid |
| `chutney_jar_ring_HOT_front.stl` | 94 × 95 × 8 | Jar locating ring |
| `chutney_jar_ring_SWEET_back.stl` | 94 × 95 × 8 | Jar locating ring |
| `corner_post_lower/upper_FL/FR/BL/BR.stl` | 50 × 95 × 120 | Corner posts (8 files) |
| `door_pinion_24T.stl` | 39 × 39 × 5 | Gate pinion on the gate servo |
| `door_servo_stand_V2.stl` | 44 × 53 × 84 | **Gate servo stand V2** (gussets) |
| `drive_frame.stl` | 210 × 212 × 52 | Drive frame: spindle bushing + motor cradles |
| `encoder_wheel.stl` | 141 × 141 × 14 | Slotted encoder drum (71 windows + 1 missing = HOME) |
| `gate_rack_guide_RIGHT.stl` | 26 × 99 × 16 | **V10 gate** right rack guide |
| `gate_rod_tower_LEFT.stl` | 32 × 100 × 58 | **V10 gate** left rod tower (Ø12 × 112 rod) |
| `partition_channel_LEFT.stl` | 12 × 17 × 98 | Partition channel |
| `partition_channel_RIGHT.stl` | 12 × 17 × 98 | Partition channel |
| `pav_hex_hub_clr0.1.stl` | 18 × 21 × 12 | Pav servo → disc hex hub (try clr0.0 / 0.2 if needed), 100 % infill |
| `pcb_frame.stl` | 156 × 6 × 106 | PCB frame on the back wall |
| `pump_stand_V2.stl` | 54 × 77 × 36 | Holds both 6–9 V pumps (replaces pump tower) |
| `roller_wheel_01…03.stl` | 22 × 22 × 6 | Turntable support wheels (3 files) |
| `spindle_lock_ring.stl` | 22 × 22 × 5 | Stops the turntable rod lifting |
| `vada_hex_hub_clr0.1.stl` | 18 × 21 × 15 | Vada servo → disc hex hub, 100 % infill |

`pav_hex_hub` / `vada_hex_hub` also come in `clr0.0` and `clr0.2` — print only the one that fits your servo spline.

### WHITE
| File | Size (mm) | What it is |
|---|---|---|
| `top_lamp_body_V2.stl` | 95 × 95 × 28 | **Top lamp body** for the Ø68/54 ring + 5 mm diffuser — white PETG, top face down |

### ANY COLOUR
| File | Size (mm) | What it is |
|---|---|---|
| `vada_disc_8mm_PRINT.stl` | 134 × 133 × 8 | **Vada metering disc**, 8 mm (instead of 8 mm acrylic) — 100 % infill, bed side down |

## ✂️ Laser cut — `laser/`
Cut at **1:1, units mm, no kerf offset**.

| File | Material | Size (mm) | Qty |
|---|---|---|---|
| `12mm/base_12mm_x1.dxf` | 12 mm acrylic | 300 × 300 | 1 |
| `5mm/wall_front_5mm_x1.dxf` | 5 mm clear | 300 × 283 | 1 |
| `5mm/wall_back_5mm_x1.dxf` | 5 mm clear | 300 × 283 | 1 |
| `5mm/wall_side_L_5mm_x1.dxf` | 5 mm clear | 290 × 283 | 1 |
| `5mm/wall_side_R_5mm_x1.dxf` | 5 mm clear | 290 × 283 | 1 |
| `5mm/lid_5mm_x1.dxf` | 5 mm clear | 300 × 300 | 1 (V10 lid) |
| `5mm/deck_station_5mm_x1.dxf` | 5 mm clear | 296 × 293 | 1 |
| `5mm/partition_5mm_x1.dxf` | 5 mm clear | 279 × 120 | 1 |
| `5mm/turntable_5mm_x1.dxf` | 5 mm clear | Ø186 | 1 |
| `5mm/disc_pav_5mm_x1.dxf` | 5 mm clear | Ø141.5 | 1 |
| `5mm/top_lamp_diffuser_5mm_opal_x1.dxf` | 5 mm **opal** | Ø84 | 1 |
| `8mm_optional/disc_vada_8mm_x1.dxf` | 8 mm clear | Ø133.5 | 1 — *or print `vada_disc_8mm_PRINT.stl`* |
| `sheets/NESTED_all_5mm_parts_V9.dxf` | all 5 mm parts nested on one sheet | 901 × 781 | — |
| `sheets/ALL_LASER_PARTS_single_sheet_V9.dxf` | every laser part on one drawing | 1522 × 811 | — |

The two `sheets/` files are from V9: they contain the V9 lid (no lamp holes) and not the lamp diffuser.
For the final machine cut the individual files above.

**Top lamp V2:** the new lamp body is Ø95, bigger than the V10 lamp base. Hold it on the lid centre and
use it as a template to drill 3 × Ø3.4 holes, then fit 3 × M3×12 self-tapping screws.

## 🔩 Hardware
The full screw list and assembly order for the structure are in [`../docs/V9_build_notes.md`](../docs/V9_build_notes.md).
The gate parts and their hardware are in [`../docs/V10_gate_notes.md`](../docs/V10_gate_notes.md). Changes since then:

| Part | Hardware |
|---|---|
| Hex hub → servo | 1 × M3 centre screw from below the deck |
| Pump stand V2 → deck | 4 × M3×12 from below + nut in the counterbore (same holes as the old pump tower) · 2 zip-ties per pump |
| Top lamp V2 | 3 × M3×12 self-tapping through the lid · 3 × M3×10 self-tapping for the diffuser |
| Gate servo stand V2 / spindle lock ring | same screws as the parts they replace |

## 📐 CAD — `cad-source/` and `step/`
| Path | Contents |
|---|---|
| `cad-source/V9_machine/` | CadQuery source of the V9 machine (`build.py`, `dispenser.py`, export / check scripts) |
| `cad-source/parts/` | Scripts for the Dec 2026 parts: `hub_hex.py`, `pump_stand.py`, `lamp.py` (+ `dispenser.py` they import) |
| `step/VadaPav_V9_assembly.step` | Full V9 assembly |
| `step/VadaPav_V10_door_closed.step` | Assembly with the V10 gate |
| `step/gate_*.step` | V10 gate parts |

## ⚠️ Not in this repo
- **FC-33 sensor clamp** (holds the slot sensor around the encoder drum). It wasn't in your Downloads folder.
  Add `encoder_FC33_clamp.stl` to `print/BLACK/` if you have it.
- Purchased parts: servos, motor, pumps, bearings (LMK12UU), Ø12 rods, screws, electronics.
