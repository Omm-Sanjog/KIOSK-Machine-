# Vada Pav Machine: Bluetooth ordering dashboard

```
   phone (Chrome / Bluefy)                         machine
  +----------------------+     Bluetooth LE     +-------------+
  |  vercel.app page     | <------------------> |   ESP32     |
  |  [ Order now ]       |  write  O,1,1,1      |  turntable  |
  |  ██████░░░ 60%       |  notify {"s":1,..}   |  servos     |
  +----------------------+                      +-------------+
```

This is a static site with no build step and no server: `index.html`, `style.css` and `app.js`. The phone talks straight to the ESP32 using **Web Bluetooth**.

## Deploy to Vercel
**Option A: GitHub (recommended)**
1. Push this folder to a GitHub repo, for example `vadapav-dashboard`.
2. On vercel.com: **Add New → Project → Import** the repo.
   - Framework preset: **Other**.
   - Build command: none. Output directory: `.` (root).
3. Click **Deploy**. You get `https://<name>.vercel.app`, and HTTPS is required for Web Bluetooth.

**Option B: CLI**
```bash
npm i -g vercel
cd vadapav-dashboard
vercel --prod
```

## Which phones work
| Device | Browser |
|---|---|
| Android | **Chrome** ✅ |
| iPhone / iPad | Safari and Chrome on iOS ❌ (Apple blocks Web Bluetooth). Use the free **Bluefy** browser app ✅ |
| Windows / Mac / ChromeOS | Chrome or Edge ✅ |

## Bluetooth protocol
Keep these in sync with the firmware.

| UUID | Type | Data |
|---|---|---|
| `6e7a0001-5a1e-4c2b-9b7d-7661646170a1` | service | |
| `6e7a0002-…` | write | `O,<sweet>,<hot>,<topPav>` order (e.g. `O,1,0,1`) · `S` stop · `P` picked up (close door) · `C` clear error |
| `6e7a0003-…` | read + notify | `{"s":1,"p":45,"t":"Pumping SWEET","n":12,"w":"111","e":""}` |

`s` (state): 0 = ready · 1 = making · 2 = pick up now · 3 = error · 4 = starting.
`p` = progress %, `t` = step text, `n` = orders served, `w` = recipe of the current order, `e` = error text.
