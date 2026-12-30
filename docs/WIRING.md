```
 __        ___      _
 \ \      / (_)_ __(_)_ __   __ _
  \ \ /\ / /| | '__| | '_ \ / _` |
   \ V  V / | | |  | | | | | (_| |
    \_/\_/  |_|_|  |_|_| |_|\__, |   final firmware pin map
                            |___/
```

```
 12 V PSU ──┬──► L298N 12V ──► turntable motor (OUT1/OUT2)
            ├──► buck → ~7.5 V ──► relay COM ─NO─► pumps (+)      pumps (−) → GND
            └──► buck → 5 V ──► ESP32 VIN, relay VCC/JD-VCC, NeoPixel ring
 6 V supply ───► servo + (all 3 servos)
 ALL GROUNDS TIED TOGETHER
```

| ESP32 GPIO | Goes to | Notes |
|---|---|---|
| 2  | L298N **ENA** | remove the ENA jumper · unplug if upload fails (boot pin) |
| 22 | L298N **IN1** | |
| 21 | L298N **IN2** | swap motor wires or set *Reverse motor* in the app if it runs backwards |
| 19 | FC-33 **DO** | FC-33 VCC → **3V3**, GND → GND |
| 13 | **PAV** servo signal | 0° = load, 180° = drop (editable) |
| 4  | **VADA** servo signal | 0° = load, 180° = drop (editable) |
| 5  | **GATE** servo signal | 0° = closed, 180° = open (editable) |
| 26 | Relay **IN1** → SWEET pump | |
| 27 | Relay **IN2** → HOT pump | set *Relay active-LOW* 1/0 in the app to match your module |
| 32 | NeoPixel **DIN** (16 LEDs) | 330 Ω in series; up to ~1 A at full white |

### Rules that prevent damage
1. Every ground is common (12 V, 6 V, buck outputs, L298N, relay, ESP32).
2. Servos never run from the ESP32's 5 V — use the separate 6 V supply (2–3 A).
3. The micro pumps are **6–9 V** — never switch 12 V into them.
4. The pumps are not self-priming and do not seal when off: keep the jar level above the
   pump and add a one-way valve (or an anti-siphon loop) in each outlet line.
