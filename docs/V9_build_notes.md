> **Final-machine changes since V9** (see `hardware/README.md`): turntable angle comes from the slotted **encoder drum + FC-33** (not the AS5600), the pump tower is replaced by **pump stand V2** (6–9 V pumps), spline hubs are replaced by **hex hubs**, and the door / door frame are replaced by the **V10 gate**.

# Vada Pav Machine — V9 FINAL (built only from the hardware you have)

```
        ___________________________________
       /|   [PAV]            [VADA]       /|
      / |    orange          orange      / |
     /__|___________ deck ______________/  |
     |  |  black corner posts + ledges  |  |
     |  |      ( turntable 15 rpm )     |  |
     |  |  Ø12 rod │ printed bushing    |  |
     |  |  [60 rpm Johnson]─▶ bevel ─▶ AS5600
     |  /  [ orange door ⇕ black frame ]| /
     |_/________________________________|/
          no bearings, no M8, nothing to buy
```

## Folders

| Folder | Contents |
|---|---|
| `1_PRINT/ORANGE` | 24 STL. One file = one print; duplicates are already copied. |
| `1_PRINT/BLACK` | 31 STL. Left/right parts are already mirrored. |
| `2_LASER_CUT` | `ALL_LASER_PARTS_single_sheet.dxf` plus individual DXFs |
| `3_CAD` | STEP assembly and source scripts |
| `4_RENDERS` | Colour and drive views |

## Changes from V8 so it needs nothing new

| V8 needed | V9 uses (from your stock) |
|---|---|
| 2 × 608ZZ spindle bearings + M8 rod + M8 washer | **Ø12 chrome rod, 46 mm** (cut from what's left of your 1 m rod after the 2 × 123 mm pieces), running in a **19 mm printed bushing** in the drive frame. Grease it. |
| 3 × 608ZZ rollers + M8 bolts | **3 printed Ø22 × 6 wheels on M5×16 SHCS**, with an M5 nut trapped in the ear and an M5 washer |
| M3 grub screws on the pinion | **D-bore** (the shaft flat carries the torque) plus an **M3×8 button + washer** into the tapped shaft end. If your shaft is round, file a 0.5 mm flat. |
| Gear hub nut trap | **2 × M4×6 grub in 2 × M4×8 brass inserts** clamp the rod |
| Nuts behind many parts | **M3×6 brass inserts** almost everywhere (75 of your 86) |

**Not used, so still free for your other project:** LMK12UU, 6000ZZ, M10 rod and nut, M4×10, M4×16, M3 nylocs.

## Hardware: every joint and the screw it uses

| Joint | Qty | Hardware from your stock |
|---|---|---|
| Base → 3 lower posts, servo-stand foot, drive frame (8), servo stand (2) | 14 | **M3×15 CSK Phillips**. Countersink the 14 base holes by hand with a 6–8 mm drill bit. |
| Side, front and back walls → post inserts | 25 | 15 × **M3×12 SHCS** + 10 × **M3×20 SHCS**, each with a washer |
| Walls → deck-ledge arm webs | 12 | **M3×16 SHCS** + washer + **M3 nut** |
| Deck → post tops and ledge inserts | 12 | **M3×8 button** |
| Lid → upper posts | 4 | **M3×25 SHCS** + washer |
| PCB → PCB frame → back wall | 4 | **M3×25 SHCS** + washer + nut |
| Door frame → front wall | 4 | **M3×8 button** |
| Servo tabs (pav, vada, door: 4 each) | 12 | **M3×8 button**, self-threads into the Ø2.5 pilots |
| Turntable → gear-hub flange inserts | 4 | **M3×8 button** |
| Pump tower → deck (from below) | 4 | **M3×8 button** |
| Guide tubes → deck | 2 | **M3×8 button** |
| Partition channels → side walls | 4 | **M3×8 button** |
| Gearbox → motor face plate | 2 | **M3×8 button**, reaches 3 mm into the gearbox |
| Pinion → shaft end | 1 | **M3×8 button** + washer |
| Dispenser bodies → deck (from below) | 6 | **M3×10 CSK hex** + washer |
| Jar rings → deck | 6 | **M3×15 CSK** + nut under the deck |
| Pumps → pump tower | 4 | **M3×15 CSK** + washer + nut |
| Spline hubs → servo output | 2 | **M3×15 CSK** |
| Gear hub → Ø12 rod | 2 | **M4×6 grub** in **M4×8 brass insert** |
| Roller wheels | 3 | **M5×16 SHCS** + **M5 nut** + **M5 washer** |

| Item | Used | You have | Left |
|---|---|---|---|
| M3×8 button | 45 | 50 | 5 |
| M3×10 CSK hex | 6 | 30 | 24 |
| M3×12 SHCS | 15 | 15 | 0 |
| M3×15 CSK Phillips | 26 | 100 | 74 |
| M3×16 SHCS | 12 | 15 | 3 |
| M3×20 SHCS | 10 | 10 | 0 |
| M3×25 SHCS | 8 | 10 | 2 |
| M3 nuts | 26 | 150 | 124 |
| M3 washers | 56 | 100 | 44 |
| M3×6 brass inserts | 75 | 86 | 11 |
| M4×8 brass inserts | 2 | 20 | 18 |
| M4×6 grub | 2 | 20 | 18 |
| M5×16 / nut / washer | 3 / 3 / 3 | 5 / 20 / 10 | — |
| Ø12 rod | 46 mm | ~754 mm spare (after your 2 × 123) | ~705 mm |

Two things aren't on your hardware list: superglue for the AS5600 magnet on the rod end, and a little grease or oil for the bushing and wheels. The servos, pumps, motor, AS5600 and PCB all come with their own screws or are electronics. The hall sensor and turntable index magnets are now **optional**: the AS5600 alone gives the absolute turntable angle.

## Assembly order

1. **Press inserts.** Use a soldering iron at about 220 °C, with the insert flush to the surface.
2. **Drive frame.**
   - Grease the bushing and slide the rod in from the top.
   - Glue the magnet on the bottom end.
   - Slide the AS5600 into its pocket.
   - Bolt the motor face to the plate and zip-tie both cradles.
   - Fit the pinion, then the gear hub with its 2 grubs. Leave about 1.5 mm between the hub and the tower top.
3. **Wheels on.** Then screw the drive frame, lower posts and servo stand to the base from underneath.
4. **Walls.** Fit the side, front and back walls, then the door frame and door, then the partition.
5. **Deck.** Fit the deck, then the guides, dispensers, jars and pump tower.
6. **Top.** Fit the upper posts, then the lid.

## Laser-cut parts (no change in thickness)

| Sheet | Parts |
|---|---|
| 12 mm | base |
| 5 mm | walls, lid, deck, partition, turntable, pav disc |
| 8 mm | vada disc |

The deck DXF has 2 new M3 holes for the guide ears.
