```
   ___          _              ___                _     _                         _
  / _ \ _ __ __| | ___ _ __   |   \ __ _ ___| |__ | |__  ___  __ _ _ __ __| |
 | | | | '__/ _` |/ _ \ '__|  | |) / _` (_-<| '_ \| '_ \/ _ \/ _` | '__/ _` |
 | |_| | | | (_| |  __/ |     |___/\__,_/__/|_.__/|_.__/\___/\__,_|_|  \__,_|
  \___/|_|  \__,_|\___|_|          Vada Pav Machine · Web Bluetooth
```
Static site (no build step). Deploy by pushing this folder to your GitHub repo — Vercel redeploys automatically and the URL / QR code stay the same.

- **After connecting:** the **Check home position** screen opens every time — Find home, nudge ±2.5°, *Set this as home*, then *Home is correct — continue*. (Also reachable later via **🏠 Adjust home position** under the order page.)
- **Customers:** Connect → choose chutneys → Order now → pick up.
- Every button shows the machine's reply as a pop-up (done / busy / locked / error).
- **Owner:** after connecting, tap **⚙️ Machine settings** at the bottom, enter the PIN (firmware `ADMIN_PIN`).
  - Live position, Home, Jog ±2.5°, Go to angle, Stop
  - Station positions: **Go** / **Set here** for each station, or type angles
  - Test parts: droppers, pumps, gate, full test order
  - All settings (timings, servo angles, speed, encoder, light, relay logic) → **Apply & save**

Browsers: Chrome on Android / laptop. iPhone needs the **Bluefy** browser.

### Deploying from this repo
In Vercel → Project → Settings → **Root Directory** = `dashboard`. (If you keep the dashboard in its
own repo, just copy these files there.) The live URL and the QR posters don't change.
