```
 __     __        _         ____               __  __            _     _
 \ \   / /_ _  __| | __ _  |  _ \ __ ___   __ |  \/  | __ _  ___| |__ (_)_ __   ___
  \ \ / / _` |/ _` |/ _` | | |_) / _` \ \ / / | |\/| |/ _` |/ __| '_ \| | '_ \ / _ \
   \ V / (_| | (_| | (_| | |  __/ (_| |\ V /  | |  | | (_| | (__| | | | | | | |  __/
    \_/ \__,_|\__,_|\__,_| |_|   \__,_| \_/   |_|  |_|\__,_|\___|_| |_|_|_| |_|\___|

        scan ─► order on your phone ─► robot builds your vada pav ─► gate opens
```

A scale-model vending machine that assembles a **vada pav** automatically.
Customers scan a QR code, order over **Bluetooth** from a web dashboard, and the
machine drops a pav, adds chutneys, drops a vada, closes it with a top pav and
serves it through a gate.

```
            ┌───────────────── 1 ft cube ─────────────────┐
            │      ( PAV )                ( VADA )         │   NeoPixel top light
            │        │  servo hopper        │  servo hopper│   red  = making
            │   ┌────▼──────────────────────▼────┐         │   green = ready
            │   │        rotating turntable      │  GATE   │
            │   │  (FC-33 + slotted encoder drum)│  servo  │
            │   └──▲──────────▲──────────────▲───┘         │
            │   HOT pump   SWEET pump     DELIVER          │
            └──────────────────────────────────────────────┘
                 ESP32 · L298N · 2-ch relay · BLE + Serial
```

## Order flow
```
LIGHT RED + GATE CLOSED
HOME ─► PAV ─► HOT ─► SWEET ─► VADA ─► PAV(top) ─► DELIVER ─► HOME
        (turntable stops 7 s at each station; the action happens during the stop)
LIGHT GREEN + GATE OPEN
```

## Repository layout
| Folder | What's inside |
|---|---|
| `firmware/VadaPavMachine_FINAL/` | Final ESP32 firmware (BLE ordering, PIN-protected settings, auto-homing turntable) |
| `firmware/tools/turntable_station_setup/` | Serial-only sketch to find and save station angles |
| `dashboard/` | Web Bluetooth ordering + **Machine settings** site (deploy on Vercel) |
| `hardware/print/` | STL files to 3D-print (latest versions only) |
| `hardware/laser/` | DXF files to laser-cut |
| `hardware/cad-source/` | CadQuery scripts that generate the parts |
| `hardware/renders/` | Renders of the parts |
| `docs/` | Wiring, assembly guides (PDF), QR "Scan to Order" posters, dashboard screenshots |

## Quick start
1. **Wire it** → [`docs/WIRING.md`](docs/WIRING.md)
2. **Flash the firmware** → [`firmware/VadaPavMachine_FINAL/README.md`](firmware/VadaPavMachine_FINAL/README.md)
   (board *ESP32 Dev Module*, partition *Huge APP*, libraries *ESP32Servo* + *Adafruit NeoPixel*)
3. **Deploy the dashboard** → [`dashboard/README.md`](dashboard/README.md)
4. Open the dashboard, connect, **check the home position**, then calibrate stations in
   **⚙️ Machine settings** (default PIN `1234` — change `ADMIN_PIN` in the firmware).
5. Print the QR poster from `docs/qr/` and stick it on the machine.

## Hardware summary
| Part | Notes |
|---|---|
| ESP32 Dev Module | main controller |
| L298N + Johnson 60 rpm DC motor | turntable |
| FC-33 slot sensor + printed encoder drum | 144 edges/rev (2.5°), one missing window = HOME |
| 3 × 25 kg servo (ProRange / OT5325M size) | pav hopper, vada hopper, gate |
| 2 × "Double Pipe" micro pump 6–9 V | sweet + hot chutney (feed from a ~7.5 V buck, **not 12 V**) |
| 2-ch 5 V opto relay module | pumps |
| 16-LED WS2812B ring | top light |
| Acrylic 5 mm | pav metering disc, lamp diffuser (opal) |

## Status of the files
Everything here is the latest version. The main machine structure STLs from the V9/V10 CAD
(base, deck, turntable, hopper bodies, gate V2 parts, encoder drum, FC-33 clamp) go in
`hardware/print/machine-V9/` — see the README there.

---
Made by **Omm Sanjog Barik** · MegaHertz Robotics
