```
  _   _               _
 | | | | __ _ _ __ __| |_      ____ _ _ __ ___
 | |_| |/ _` | '__/ _` \ \ /\ / / _` | '__/ _ \
 |  _  | (_| | | | (_| |\ V  V / (_| | | |  __/
 |_| |_|\__,_|_|  \__,_| \_/\_/ \__,_|_|  \___|   print · cut · build
```

Printer used: **Bambu Lab P1S**. PETG unless noted. Single-piece parts, walls ≥ 5 mm.

## 3D print (`print/`)
| File | Qty | Settings / notes |
|---|---|---|
| `hopper/pav_hex_hub_clr0.1.stl` | 1 | 100 % infill, flat side down. Try `clr0.0` / `clr0.2` if the spline fit is wrong |
| `hopper/vada_hex_hub_clr0.1.stl` | 1 | same as above |
| `hopper/vada_disc_8mm_PRINT.stl` | 1 | VADA metering disc (8 mm), 100 % infill, smooth plate or ironing, bed side down on the deck |
| `pump/pump_stand_V2.stl` | 1 | holds both 6–9 V pumps, same 4×M3 footprint as the old pump tower, 2 zip-ties per pump |
| `lamp/top_lamp_body_V2.stl` | 1 | **white** PETG, top face down, for the Ø68/54 mm ring + 5 mm diffuser |
| `fixes/door_servo_stand_V2.stl` | 1 | stronger gate-servo stand with gussets |
| `fixes/spindle_lock_ring.stl` | 1 | stops the turntable rod lifting |
| `machine-V9/…` | – | main structure — see that folder's README |

## Laser cut (`laser/`)
| File | Material |
|---|---|
| `pav_disc_5mm_acrylic.dxf` | 5 mm clear/white acrylic, 1:1 mm, no kerf offset |
| `top_lamp_diffuser_5mm_opal.dxf` | 5 mm **opal** (milky white) acrylic |

## Screws
- Hopper legs: 3 × M3 bolt + nut + washer per hopper · servo tabs: 4 × M3×10 self-tapping · hub centre screw: M3 from below
- Lamp: 3 × M3×12 self-tapping through the lid, 3 × M3×10 for the diffuser
- Pump stand: 4 × M3 into the old pump-tower holes

## CAD source (`cad-source/`)
CadQuery scripts: `dispenser.py` (hopper), `hub_hex.py`, `pump_stand.py`, `lamp.py`.
`machine_build_V7_reference.py` is the older V7 full-machine model, kept for reference only.
