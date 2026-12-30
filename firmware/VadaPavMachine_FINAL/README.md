```
 __     __        _         ____               __  __            _     _
 \ \   / /_ _  __| | __ _  |  _ \ __ ___   __ |  \/  | __ _  ___| |__ (_)_ __   ___
  \ \ / / _` |/ _` |/ _` | | |_) / _` \ \ / / | |\/| |/ _` |/ __| '_ \| | '_ \ / _ \
   \ V / (_| | (_| | (_| | |  __/ (_| |\ V /  | |  | | (_| | (__| | | | | | | |  __/
    \_/ \__,_|\__,_|\__,_| |_|   \__,_| \_/   |_|  |_|\__,_|\___|_| |_|_|_| |_|\___|
                         FINAL FIRMWARE  ·  ESP32  ·  BLE + Serial
```

## Order flow
```
 LIGHT RED + GATE CLOSED
 HOME ─► PAV ─► HOT ─► SWEET ─► VADA ─► PAV(top) ─► DELIVER ─► HOME
        (stops "Stop time" at every station, action happens during the stop)
 LIGHT GREEN + GATE OPEN
```
Customer options (sweet / hot / top pav) skip those stations.

## Pins
| Part | GPIO |
|---|---|
| L298N ENA / IN1 / IN2 | 2 / 22 / 21 (remove ENA jumper) |
| FC-33 encoder DO | 19 (VCC → 3V3) |
| Pav servo / Vada servo / Gate servo | 13 / 4 / 5 |
| Sweet pump relay / Hot pump relay | 26 / 27 |
| NeoPixel ring (16) | 32 |

## Arduino IDE
- Board **ESP32 Dev Module**, Partition Scheme **Huge APP (3MB No OTA/1MB SPIFFS)**
- Libraries: **ESP32Servo**, **Adafruit NeoPixel**
- Admin PIN for the dashboard: `ADMIN_PIN` near the top (default `1234`) — change it!
- `HOME_ADJUST_NEEDS_PIN false` lets the home-check screen (Home / Jog / Set as home) work without the PIN. Set `true` to lock it too.

## Light colours
| Colour | Meaning |
|---|---|
| Blue | booting |
| Red | homing / making an order |
| Green | ready / order done |
| Amber | stopped or error (press "OK, try again" in the app or send `C`) |

## Commands (Serial Monitor 115200 "Newline", or the dashboard)
| Command | Does |
|---|---|
| `start` or `O,1,1,1` | make a vada pav (sweet, hot, top) |
| `s` | stop |
| `C` | clear an error |
| `home` | find HOME |
| `go,90` | go to 90° |
| `gost,pav` | go to a station |
| `jog,1` / `jog,-1` | move one step (2.5°) |
| `teach,pav` | save the current position as that station |
| `teach,home` | save the current position as the home / rest spot |
| `drop,pav` `drop,vada` `pump,sweet` `pump,hot` `gate,1` `gate,0` | test parts |
| `set,stop,7000` then `save` | change any setting |
| `list` | print all settings |
| `defaults` | factory settings |

All settings are stored in flash. On first boot it imports the stations you saved with the setup sketch.
