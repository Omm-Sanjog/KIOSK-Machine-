> **Note:** the gate parts below are final. The NeoPixel lamp in this kit (`led_base` + `led_dome`, 12-LED ring) was replaced by **top lamp V2** (Ø68/54 ring, printed body + 5 mm opal acrylic diffuser) — see `hardware/README.md`.

# VadaPav V10 — Gate V2 + NeoPixel ceiling lamp (retrofit kit)

```
        ___________________________________________ LID (5 mm)
       |            [==LAMP BASE==]                 |
       |              \  ring   /                   |
       |               \_dome__/   ~ rainbow ~      |
       |                                            |
       |  ROD  ||                                   |
       |  [LMK]||====== DOOR (orange) =======[rack]o| <- 24T pinion
       |       ||                             |    |  + OT5325M (same)
       |  foot ##                          guide   |
       |____________________________________________|
         LEFT: rod + linear bearing      RIGHT: rack guide
                (new)                      (0.75 mm play)
```

Only the gate and the lamp change. Everything else in V9 stays as it is.

## Why the old gate jammed
The old door ran in a tight U-channel and was driven from the right side only. The left edge dragged and twisted.

In V2:
- **Left side:** an LMK12UU linear bearing on a Ø12 rod carries the door. The bearing sits on a shelf that is part of the door print.
- **Right side:** the rack runs in an open guide with **0.75 mm play** on each side.

The servo now only has to move the door. It no longer fights friction.

## What to print (Bambu P1S)
| Folder | Part | Size (mm) | Notes |
|---|---|---|---|
| ORANGE | `gate_door_with_carriage` | 229 × 62 × 64 | Print front face down (as exported). 5 walls, 40 % gyroid, supports **off**. |
| BLACK | `gate_rod_tower_LEFT` | 33 × 100 × 58 | Print wall face down. 5 walls, 40 % infill. |
| BLACK | `gate_rack_guide_RIGHT` | 26 × 99 × 16 | Print wall face down. |
| BLACK | `led_base` | Ø78 × 8 | Print lid face down. |
| WHITE / natural PETG | `led_dome` | Ø78 × 35 | Print flange down, 2 walls, 15 % infill, no top layers needed. |

The dome is 2 mm thick on purpose. It is a light diffuser and the only part that breaks the 5 mm wall rule. Natural (translucent) PETG gives the best colour glow. White PLA also works.

## Hardware: all from your stock
| Qty | Item | Where it goes |
|---|---|---|
| 1 | LMK12UU | Gate carriage |
| 1 | Ø12 chrome rod, **cut 112 mm** (from your ~705 mm spare) | Left rod. Deburr the ends. |
| 4 | M4×8 brass insert + M4×10 SHCS | LMK flange → door shelf (screws go in from below) |
| 4 | M3×6 brass insert | 2 in the rod tower, 2 in the rack guide |
| 4 | M3×8 button | Tower and guide → existing front-wall holes (reuse the 4 from the old door frame) |
| 5 | M3×6 brass insert | Lamp base (2 for the lid, 3 for the dome) |
| 2 | M3×8 button | Through the lid into the lamp base |
| 3 | M3×10 CSK hex | Dome → base |
| 1 | 330 Ω resistor, 470 µF cap, 3-core wire | Lamp |

Inserts used: 9 more M3 (you have 11 spare) and 4 more M4 (you have 18 spare).

## ⚠ Measure before printing
- **LMK12UU flange:** the model assumes a **42 mm square flange with a 32 mm hole pitch**. If yours differs, send me the numbers and I'll move the 4 insert holes.
- **NeoPixel ring:** the model assumes **OD 37 / ID 23 mm** (the common 12-LED ring). The pocket is Ø37.6.

## Retrofit steps
1. Remove the front wall. Unscrew the old **door frame** and lift out the old door. Keep the 4 M3×8 screws.
2. Set the heat inserts: 4 × M4 in the door shelf, 2 × M3 in each new tower/guide, 5 × M3 in the lamp base.
3. Bolt the **LMK12UU** under the door shelf, flange up, with 4 × M4×10.
4. Push the 112 mm rod into the **rod tower foot** (18 mm socket; tap it in). Slide the door's bearing down onto the rod.
5. Place the tower on the left and the **rack guide** on the right. Refit the front wall. Screw both parts in through the old frame holes (M3×8 buttons).
6. Before you mesh the pinion, set the servo to the **closed** position. Then lower the door until the rack engages. Run it open and closed by hand first: it should drop under its own weight.
7. Lamp:
   - Drill **2 × Ø3.4 mm in the lid at ±27 mm left/right of the lid centre**. Use `DXF/lid_DRILL_TEMPLATE_1to1.dxf`; `lid_5mm_V10_with_lamp_holes.dxf` is for any future recut.
   - Fit the ring in the base pocket with the LEDs facing down. Run the wire out of the groove.
   - Screw the base under the lid and the dome onto the base.
8. Route the lamp wire along the lid underside to the back bay. Connect 5 V, GND and DIN through the 330 Ω resistor to a free GPIO.

## Firmware
`firmware/VadaPav_Lamp/VadaPav_Lamp.ino` uses the Adafruit NeoPixel library and is non-blocking.

| Mode | Effect | Call it when |
|---|---|---|
| `LAMP_IDLE` | slow rainbow | waiting for an order |
| `LAMP_DISPENSING` | amber comet spinner | turntable / dispensers running |
| `LAMP_READY` | green breathe | food ready |
| `LAMP_DOOR` | white/orange flash → green | gate opening |
| `LAMP_ERROR` | red blink | fault |
| `LAMP_PARTY` | demo cycle of 4 effects | showing off |

Test it on its own: flash the sketch and send `0`–`5` over Serial at 115200 baud. Send `+` / `-` for brightness.

## Verified in CAD
- **0 clashes** with the door closed, half-open and fully open, at 3 turntable angles.
- At **80 % open** there is a tiny 24 mm³ tooth overlap between the rack and the pinion. It is identical in V9, and V9 runs. It comes from the simplified tooth shape in CAD, not from the real gear.
- **Wall thickness:**
  - All structural parts are ≥ 5 mm.
  - The rack-guide back rail is 4.25 mm, but it is backed by the acrylic wall.
  - The door plate (5 mm) and its rack teeth are unchanged from V9.
  - The dome is 2 mm (diffuser).
