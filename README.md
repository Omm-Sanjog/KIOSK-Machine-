<div align="center">

```
 __     __        _         ____               __  __            _     _
 \ \   / /_ _  __| | __ _  |  _ \ __ ___   __ |  \/  | __ _  ___| |__ (_)_ __   ___
  \ \ / / _` |/ _` |/ _` | | |_) / _` \ \ / / | |\/| |/ _` |/ __| '_ \| | '_ \ / _ \
   \ V / (_| | (_| | (_| | |  __/ (_| |\ V /  | |  | | (_| | (__| | | | | | | |  __/
    \_/ \__,_|\__,_|\__,_| |_|   \__,_| \_/   |_|  |_|\__,_|\___|_| |_|_|_| |_|\___|
```

### 🍔 Scan · Order · Watch a robot build your vada pav

<img src="docs/images/machine_3-4_view.png" alt="Vada Pav Machine" width="720">

![ESP32](https://img.shields.io/badge/ESP32-Arduino-E7352C?logo=espressif&logoColor=white)
![Bluetooth LE](https://img.shields.io/badge/Bluetooth-LE-0082FC?logo=bluetooth&logoColor=white)
![Web Bluetooth](https://img.shields.io/badge/Dashboard-Web%20Bluetooth-ea580c)
![Vercel](https://img.shields.io/badge/Hosted%20on-Vercel-000000?logo=vercel&logoColor=white)
![3D printed](https://img.shields.io/badge/Body-3D%20printed%20%2B%20acrylic-ff6a00)
![CadQuery](https://img.shields.io/badge/CAD-CadQuery-2f6db5)

**[▶ Order dashboard](https://kiosk-machine-vadapav-dashboard.vercel.app/)** ·
**[Wiring](docs/WIRING.md)** ·
**[Firmware](firmware/VadaPavMachine_FINAL/README.md)** ·
**[Hardware](hardware/README.md)** ·
**[Docs](docs/README.md)**

</div>

---

## ✨ What is it?

A **1-ft cube, fully automatic vada pav vending machine** (scale model).
A customer scans the QR code on the front, orders from their phone over **Bluetooth**,
and the machine drops a pav, adds the chutneys they picked, drops a vada, closes it with a
top pav and serves it through the gate — no app install, no Wi-Fi, no server.

| | |
|---|---|
| 📱 **Phone ordering** | Web Bluetooth dashboard — scan the QR, connect, pick chutneys, order |
| 🔄 **Self-homing turntable** | DC motor + printed slotted encoder drum + FC-33 sensor (2.5° steps, missing-window HOME) |
| 🫓 **Servo hoppers** | Metering-disc dispensers for pav and vada |
| 🌶️ **Two chutney pumps** | Sweet tamarind and spicy green, timed by relays |
| 🚪 **Servo gate** | Stays closed while cooking, opens when it's ready |
| 🚦 **Status light** | 16-LED ring — red while making, green when ready, amber on error |
| ⚙️ **Wireless calibration** | PIN-locked *Machine settings* page: jog, teach stations, test every part, tune every parameter |
| 🏠 **Home check** | Every connection starts by confirming the turntable's home position |

---

## 📸 Gallery

<table>
  <tr>
    <td align="center"><img src="docs/images/machine_front.png" alt="Front view" width="400"><br><b>Front</b> — QR poster, hoppers, gate</td>
    <td align="center"><img src="docs/images/machine_side.png" alt="Side view" width="400"><br><b>Side</b> — pumps, top light, turntable &amp; encoder</td>
  </tr>
  <tr>
    <td align="center"><img src="docs/dashboard_home_check.png" alt="Home check" width="260"><br><b>Dashboard</b> — home check after connecting</td>
    <td align="center"><img src="hardware/renders/dispenser_view_1.png" alt="Hopper" width="400"><br><b>Hopper</b> — pav / vada dispenser</td>
  </tr>
</table>

---

## 🔁 How an order works

```
  📱 Scan QR ──► 🔵 Connect (Bluetooth) ──► 🏠 Check home ──► 🧾 Pick chutneys ──► Order
                                                                                    │
        ┌───────────────────────────────────────────────────────────────────────────┘
        ▼
   🔴 LIGHT RED + 🚪 GATE CLOSED
   HOME ─► PAV ─► HOT ─► SWEET ─► VADA ─► PAV (top) ─► DELIVER ─► HOME
           (turntable stops 7 s at each station — the action happens during the stop)
   🟢 LIGHT GREEN + 🚪 GATE OPEN  ──►  "It's ready!" on the phone
```

Turning off a chutney or the top pav in the app simply skips that station.

```
            ┌───────────────── 1 ft cube ─────────────────┐
            │      ( PAV )                ( VADA )         │   NeoPixel top light
            │        │  servo hopper        │  servo hopper│   red   = making
            │   ┌────▼──────────────────────▼────┐         │   green = ready
            │   │        rotating turntable      │  GATE   │   amber = error
            │   │  (FC-33 + slotted encoder drum)│  servo  │
            │   └──▲──────────▲──────────────▲───┘         │
            │   HOT pump   SWEET pump     DELIVER          │
            └──────────────────────────────────────────────┘
                 ESP32 · L298N · 2-ch relay · BLE + Serial
```

---

## 🚀 Quick start

1. **Wire it** → [`docs/WIRING.md`](docs/WIRING.md)
2. **Flash the firmware** → [`firmware/VadaPavMachine_FINAL/`](firmware/VadaPavMachine_FINAL/README.md)
   Board *ESP32 Dev Module* · Partition *Huge APP* · Libraries *ESP32Servo* + *Adafruit NeoPixel*
3. **Deploy the dashboard** → [`dashboard/`](dashboard/README.md) on Vercel (Root Directory = `dashboard`)
4. **Connect & calibrate** — check the home position, then open **⚙️ Machine settings**
   (default PIN `1234` — change `ADMIN_PIN` in the firmware) and teach each station.
5. **Print the QR poster** from [`docs/qr/`](docs/qr) and stick it on the machine.

---

## 🧰 Hardware

| Part | Role |
|---|---|
| ESP32 Dev Module | Main controller (BLE + Serial) |
| L298N + Johnson 60 rpm DC motor | Turntable drive |
| FC-33 slot sensor + printed encoder drum | Position feedback — 144 edges/rev (2.5°), missing window = HOME |
| 3 × 25 kg servos | Pav hopper · vada hopper · gate |
| 2 × 6–9 V micro pumps | Sweet & spicy chutney (fed from a ~7.5 V buck) |
| 2-channel 5 V opto relay | Pump switching |
| 16-LED WS2812B ring + opal acrylic diffuser | Status top light |
| Clear acrylic panels + PETG prints | Enclosure, deck and mechanisms |

**Pin map:** motor ENA 2 · IN1 22 · IN2 21 · encoder 19 · pav servo 13 · vada servo 4 ·
gate servo 5 · sweet relay 26 · hot relay 27 · light 32 → full details in [`docs/WIRING.md`](docs/WIRING.md).

---

## 📁 Repository layout

```
VadaPav-Machine/
├── firmware/
│   ├── VadaPavMachine_FINAL/        final ESP32 firmware
│   └── tools/turntable_station_setup/   serial tool to find station angles
├── dashboard/                       Web Bluetooth ordering + Machine settings (Vercel)
├── hardware/
│   ├── print/  ORANGE · BLACK · WHITE · ANY_COLOUR     60 STL files, one file = one print
│   ├── laser/  12mm · 5mm · 8mm_optional · sheets       every acrylic plate as DXF
│   ├── cad-source/                  CadQuery source (V9 machine + new parts)
│   ├── step/                        STEP assemblies (V9, V10 gate)
│   └── renders/
└── docs/
    ├── images/                      photos of the finished machine
    ├── WIRING.md
    ├── V9_build_notes.md            screw list + assembly order
    ├── V10_gate_notes.md            gate V2 parts
    ├── *_Assembly_Guide.pdf         hopper + gate V2 guides
    ├── hopper-steps/                step-by-step images
    └── qr/                          "Scan to Order" posters
```

---

## 📱 Browser support

| Device | Use |
|---|---|
| Android | **Chrome** |
| Laptop | **Chrome** or **Edge** |
| iPhone / iPad | **Bluefy** browser (Safari doesn't support Web Bluetooth) |

---

## 🏗️ Build it yourself

| | |
|---|---|
| 🖨️ **3D print** | 60 STL files sorted by colour → [`hardware/print/`](hardware/README.md#️-3d-print--print) |
| ✂️ **Laser cut** | 12 mm base + 5 mm walls, lid, deck, partition, turntable, pav disc, lamp diffuser → [`hardware/laser/`](hardware/README.md#️-laser-cut--laser) |
| 🔩 **Assemble** | [`docs/V9_build_notes.md`](docs/V9_build_notes.md) · [hopper guide](docs/VadaPav_Hopper_Assembly_Guide.pdf) · [gate guide](docs/VadaPav_GateV2_Assembly_Guide.pdf) |
| ⚡ **Wire** | [`docs/WIRING.md`](docs/WIRING.md) |

---

<div align="center">

Made with 🧡 by **[Omm Sanjog Barik](https://github.com/Omm-Sanjog)** · MegaHertz Robotics

</div>
