# Vada Pav Machine firmware: Bluetooth ordering + Wi-Fi calibration

```
   [ Vercel dashboard ] --BLE--> ESP32 <--Wi-Fi AP-- [ you: /cal page ]
        customers                 |                     setup / tuning
                                  +--> turntable, servos, pumps, lamp
```

## Arduino IDE settings
- Board: **ESP32 Dev Module** (esp32 by Espressif, core 2.0.x or 3.x)
- **Tools → Partition Scheme → "Huge APP (3MB No OTA/1MB SPIFFS)"**. Wi-Fi and Bluetooth together don't fit the default partition.
- Libraries: **ESP32Servo** and **Adafruit NeoPixel**. Bluetooth (`BLEDevice.h`) is built into the ESP32 core.

## Switches at the top of the sketch
| Define | Meaning |
|---|---|
| `ENABLE_WIFI_AP 1` | Keep the Wi-Fi admin page (`VadaPav-Machine` → 192.168.4.1) and the **/cal** calibration page. Set it to `0` for Bluetooth only. |
| `BLE_NAME` | The name customers pick in the dashboard |
| `BLE_*_UUID` | Must match `app.js` in the dashboard |

The pin map and wiring are the same as before: see the pin block at the top of the `.ino`. The FC-33 is powered from **3V3**, and only signal + GND come from the servo header.

## How ordering works
1. A customer opens the Vercel page, taps **Connect**, picks **VadaPav-Machine**, chooses the chutneys and taps **Order now**.
2. The ESP32 runs the order and sends progress about 3 times a second.
3. When it's done, the gate opens and the phone shows **"It's ready!"** and vibrates.
4. The customer taps **I've got it**, or presses the front button, or waits for the timeout. The gate then closes.

Only one order runs at a time. While the machine is busy, other phones see the progress and the Order button is not shown.
