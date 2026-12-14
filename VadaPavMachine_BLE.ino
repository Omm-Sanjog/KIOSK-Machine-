/*
  ============================================================================================
   VADA PAV MACHINE - FINAL FIRMWARE (ESP32 DevKit, 30-pin)
  ============================================================================================
   - BLUETOOTH LE  : customers order from the web dashboard (hosted on Vercel, Web Bluetooth)
                     service 6e7a0001-..., COMMAND (write) + STATUS (read/notify)
   - Wi-Fi AP      : (optional, ENABLE_WIFI_AP) admin landing page + /cal calibration page
   - /cal page     : every timing / angle / speed / encoder value, saved to flash
   - Turntable     : L298N + Johnson 60 rpm worm motor, FC-33 slot sensor on the printed encoder drum
                     (71 windows, 5 deg pitch, one missing window = HOME mark, 2.5 deg per edge)
   - Dispensers    : PAV + VADA disc servos, DOOR servo (rack + pinion)
   - Sauces        : 2-channel relay -> SWEET + HOT Kamoer pumps
   - NeoPixel lamp, buzzer, front START button

   Tools -> Partition Scheme -> "Huge APP (3MB No OTA/1MB SPIFFS)"   (Wi-Fi + BLE do not fit the default 1.2 MB)
   Libraries (Arduino Library Manager):
     * ESP32Servo         (Kevin Harrington / John K. Bennett)
     * Adafruit NeoPixel  (Adafruit)
   Board: "ESP32 Dev Module" (esp32 by Espressif, core 2.0.x or 3.x)

   Every pin is defined in the PIN MAP below - change any of them to match your wiring.
  ============================================================================================
*/
#include <WiFi.h>
#include <WebServer.h>
#include <DNSServer.h>
#include <Preferences.h>
#include <ESP32Servo.h>
#include <Adafruit_NeoPixel.h>
#include <BLEDevice.h>
#include <BLEServer.h>
#include <BLEUtils.h>
#include <BLE2902.h>

// ============================================================================================
//  BLUETOOTH + WI-FI SWITCHES
// ============================================================================================
#define ENABLE_WIFI_AP   1                     // 1 = keep the Wi-Fi admin/calibration pages, 0 = Bluetooth only
#define BLE_NAME         "VadaPav-Machine"     // name shown in the dashboard's device picker
#define BLE_SERVICE_UUID "6e7a0001-5a1e-4c2b-9b7d-7661646170a1"
#define BLE_CMD_UUID     "6e7a0002-5a1e-4c2b-9b7d-7661646170a1"   // write:  O,<sweet>,<hot>,<topBun>  |  S (stop)  |  P (picked up)
#define BLE_STATUS_UUID  "6e7a0003-5a1e-4c2b-9b7d-7661646170a1"   // read + notify: compact JSON status

// ============================================================================================
//  PIN MAP  (edit freely)            PCB connector            notes
// ============================================================================================
#define PIN_SERVO_PAV      13   // Servo-1  (D13)         PAV dispenser disc servo
#define PIN_SERVO_VADA      5   // Servo-2  (D5)          VADA dispenser disc servo
#define PIN_SERVO_DOOR      4   // Servo-3  (D4)          gate / door servo (rack + pinion)
#define PIN_ENCODER        19   // Servo-4  (D19)         FC-33 DO  (signal + GND only! VCC -> 3V3 pad)
#define PIN_START_BTN      14   // Servo-5  (D14)         front 16 mm push button to GND (signal + GND only)
#define PIN_SPARE_SERVO_6  12   // Servo-6  (D12)         spare - D12 is a boot strap: never pull it HIGH at boot
#define PIN_SPARE_SERVO_7   2   // Servo-7  (D2)          spare servo
#define PIN_SPARE_SERVO_8  22   // Servo-8  (D22)         spare servo
#define PIN_SPARE_SERVO_9  21   // Servo-9  (D21)         spare servo

#define PIN_MOTOR_ENA      25   // D25 pad -> L298N ENA   (remove the ENA jumper on the L298N)
#define PIN_MOTOR_IN1      26   // D26 pad -> L298N IN1
#define PIN_MOTOR_IN2      27   // D27 pad -> L298N IN2
#define PIN_RELAY_SWEET    33   // D33 pad -> relay IN1   SWEET chutney pump
#define PIN_RELAY_HOT      18   // D18 pad -> relay IN2   HOT (green) chutney pump
#define PIN_NEOPIXEL       32   // "LED" 3-pin header (D32)  12-LED NeoPixel ring
#define PIN_BUZZER         23   // on-board buzzer (D23)
// free for later: D15, D34 (input only), D35 (input only), UART header RX2=16 / TX2=17

#define NEOPIXEL_COUNT     12

// ============================================================================================
//  WI-FI
// ============================================================================================
const char* AP_SSID = "VadaPav-Machine";
const char* AP_PASS = "vadapav123";          // 8+ chars, or "" for an open network
IPAddress   AP_IP(192, 168, 4, 1);

// ============================================================================================
//  CALIBRATION (defaults - everything here is editable on the /cal page and saved to flash)
// ============================================================================================
struct Cal {
  // servos (degrees, 0..180 mapped onto servoMinUs..servoMaxUs)
  int  servoMinUs = 500, servoMaxUs = 2500;
  int  pavLoad = 0,   pavDrop = 180;
  int  vadaLoad = 0,  vadaDrop = 180;
  int  doorClosed = 0, doorOpen = 180;
  int  dropDwellMs = 700;         // time at DROP before going back to LOAD
  int  servoMoveMs = 600;         // time allowed for a 180 deg move
  int  doorMoveMs = 900;
  // pumps
  int  sweetMs = 1500, hotMs = 1200;
  bool relayActiveLow = true;     // most 2-ch relay boards switch ON with a LOW input
  // turntable
  int  pwmFast = 210, pwmSlow = 120;   // 0..255
  int  slowEdges = 4;             // slow down this many edges (x2.5 deg) before the target
  int  brakeMs = 60;
  bool motorReverse = false;      // swap if the table turns the wrong way
  bool encLightIsHigh = false;    // FC-33: window (light) = LOW, bar (blocked) = HIGH
  int  homeEdge = 11;             // edge number given to the HOME mark (forward)
  int  deliverEdge = 0;           // taught on /cal
  int  offPav = 18, offVada = 54, offSweet = 90, offHot = 126;   // edges after DELIVER (45/135/225/315 deg)
  int  moveTimeoutMs = 8000;
  // order
  bool useSweet = true, useHot = true, topBun = true;
  int  pickupMs = 10000;          // door stays open this long (or press START)
  int  settleMs = 250;            // pause after each turntable stop
  // ui
  int  lampBright = 90;
  bool buzzerOn = true;
} cal;
const Cal CAL_DEFAULT;

// ============================================================================================
//  GLOBALS
// ============================================================================================
WebServer   server(80);
DNSServer   dns;
Preferences prefs;
Servo sPav, sVada, sDoor;
ESP32PWM motorPwm;
Adafruit_NeoPixel ring(NEOPIXEL_COUNT, PIN_NEOPIXEL, NEO_GRB + NEO_KHZ800);

enum Station { ST_DELIVER = 0, ST_PAV, ST_VADA, ST_SWEET, ST_HOT, ST_N };
const char* ST_NAME[ST_N] = {"DELIVER", "PAV", "VADA", "SWEET", "HOT"};
#define N_POS 144                 // 360 / 2.5

// ---- encoder (ISR) ----
volatile int16_t  encPos = -1;    // region index 0..143, -1 = not homed
volatile bool     encHomed = false;
volatile bool     encFwd = true;
volatile uint32_t encT = 0, encLastLight = 0, encEdges = 0;
volatile bool     encMarkSeen = false;

bool isLight() { return (digitalRead(PIN_ENCODER) == HIGH) == cal.encLightIsHigh; }

void IRAM_ATTR onEncoder() {
  uint32_t now = micros(), dt = now - encT;
  if (dt < 3000) return;                                     // glitch filter
  encT = now; encEdges++;
  bool light = (digitalRead(PIN_ENCODER) == HIGH) == cal.encLightIsHigh;
  if (light) {                                               // a dark stretch just ended
    if (encLastLight && dt * 2 > encLastLight * 5) {         // > 2.5x the last window = missing window (HOME mark)
      int hp = encFwd ? cal.homeEdge : cal.homeEdge - 4;
      hp = (hp + N_POS) % N_POS;
      encMarkSeen = true;
      if (!encHomed) { encPos = hp; encHomed = true; return; }
      int pred = (encPos + (encFwd ? 3 : -3) + N_POS) % N_POS;
      int err = abs(pred - hp); if (err > N_POS / 2) err = N_POS - err;
      if (err <= 1) { encPos = hp; return; }                 // genuine mark -> re-sync every turn
    }
  } else encLastLight = dt;
  if (encPos >= 0) encPos = (encPos + (encFwd ? 1 : -1) + N_POS) % N_POS;
}

// ---- motor ----
void motorRun(int pwm, bool fwd) {
  encFwd = fwd;
  bool a = fwd ^ cal.motorReverse;
  digitalWrite(PIN_MOTOR_IN1, a ? HIGH : LOW);
  digitalWrite(PIN_MOTOR_IN2, a ? LOW : HIGH);
  motorPwm.writeScaled(constrain(pwm, 0, 255) / 255.0);
}
void motorBrake() {
  digitalWrite(PIN_MOTOR_IN1, HIGH); digitalWrite(PIN_MOTOR_IN2, HIGH);   // L298N short brake
  motorPwm.writeScaled(1.0);
}
void motorFree() { motorPwm.writeScaled(0); digitalWrite(PIN_MOTOR_IN1, LOW); digitalWrite(PIN_MOTOR_IN2, LOW); }

// ---- relays / buzzer ----
void relay(int pin, bool on) { digitalWrite(pin, (on ^ cal.relayActiveLow) ? HIGH : LOW); }
uint32_t buzzUntil = 0;
void beep(int ms) { if (!cal.buzzerOn) return; digitalWrite(PIN_BUZZER, HIGH); buzzUntil = millis() + ms; }

// ---- servos ----
void servoWrite(Servo& s, int deg) { s.writeMicroseconds(map(constrain(deg, 0, 180), 0, 180, cal.servoMinUs, cal.servoMaxUs)); }

// ============================================================================================
//  LAMP
// ============================================================================================
enum Lamp { L_IDLE, L_BUSY, L_READY, L_DOOR, L_ERROR, L_PARTY };
Lamp lamp = L_IDLE; uint32_t lampT0 = 0, lampLast = 0;
void lampSet(Lamp m) { if (m != lamp) { lamp = m; lampT0 = millis(); } }
uint8_t tri(uint32_t t, uint16_t p) { uint16_t q = t % p; uint32_t v = (q < p / 2) ? q * 510UL / p : (p - q) * 510UL / p; return ring.gamma8(v > 255 ? 255 : v); }
void lampUpdate() {
  uint32_t now = millis(); if (now - lampLast < 25) return; lampLast = now;
  uint32_t t = now - lampT0; ring.setBrightness(cal.lampBright);
  for (int i = 0; i < NEOPIXEL_COUNT; i++) {
    uint32_t c = 0;
    switch (lamp) {
      case L_IDLE:  c = ring.gamma32(ring.ColorHSV(t * 12 + i * 65536UL / NEOPIXEL_COUNT)); break;
      case L_BUSY: { int h = (t / 70) % NEOPIXEL_COUNT, d = (h - i + NEOPIXEL_COUNT) % NEOPIXEL_COUNT;
                     uint8_t v = d == 0 ? 255 : d == 1 ? 120 : d == 2 ? 50 : d == 3 ? 15 : 0; c = ring.Color(v, v * 45 / 100, 0); } break;
      case L_READY: { uint8_t v = tri(t, 1800); c = ring.Color(0, v, v / 6); } break;
      case L_DOOR:  c = ((t / 150) % 2) ? ring.Color(255, 255, 255) : ring.Color(255, 120, 0); break;
      case L_ERROR: c = ((t / 300) % 2) ? ring.Color(255, 0, 0) : 0; break;
      case L_PARTY: c = ring.ColorHSV((t * 40 + i * 9000) & 0xFFFF); break;
    }
    ring.setPixelColor(i, c);
  }
  ring.show();
}

// ============================================================================================
//  TURNTABLE MOVES (non-blocking)
// ============================================================================================
enum MoveState { MV_IDLE, MV_HOMING, MV_MOVING, MV_DONE, MV_FAIL };
MoveState mv = MV_IDLE; int mvTarget = 0; bool mvFwd = true; uint32_t mvT0 = 0, mvBrakeT = 0; bool mvBraking = false;
String lastError = "";

int stationEdge(int st) {
  int off[ST_N] = {0, cal.offPav, cal.offVada, cal.offSweet, cal.offHot};
  return (cal.deliverEdge + off[st]) % N_POS;
}
int curStation() {                                         // station we are sitting on, or -1
  if (!encHomed || mv == MV_MOVING || mv == MV_HOMING) return -1;
  for (int s = 0; s < ST_N; s++) { int e = stationEdge(s); if (encPos == e || encPos == (e - 1 + N_POS) % N_POS) return s; }
  return -1;
}
void startHoming() { encHomed = false; encPos = -1; encLastLight = 0; encMarkSeen = false; mv = MV_HOMING; mvT0 = millis(); motorRun(cal.pwmFast, true); }
void startMove(int st) {
  if (!encHomed) { startHoming(); mvTarget = stationEdge(st); return; }
  int e = stationEdge(st);
  int fwd = (e - encPos + N_POS) % N_POS;                   // forward: stop when region == e
  int rev = (encPos - (e - 1) + N_POS) % N_POS;             // reverse: stop when region == e-1
  if (fwd == 0 || rev == 0) { mv = MV_DONE; return; }
  mvFwd = fwd <= rev; mvTarget = mvFwd ? e : (e - 1 + N_POS) % N_POS;
  mv = MV_MOVING; mvT0 = millis(); mvBraking = false; motorRun(cal.pwmFast, mvFwd);
}
int  pendingStation = -1;
void moveTo(int st) { pendingStation = st; startMove(st); }
void moveUpdate() {
  uint32_t now = millis();
  if (mvBraking) { if (now - mvBrakeT >= (uint32_t)cal.brakeMs) { motorFree(); mvBraking = false; } }
  if (mv == MV_HOMING) {
    if (encHomed) { mv = MV_IDLE; if (pendingStation >= 0) startMove(pendingStation); else { motorBrake(); mvBraking = true; mvBrakeT = now; mv = MV_DONE; } }
    else if (now - mvT0 > (uint32_t)cal.moveTimeoutMs) { motorBrake(); mvBraking = true; mvBrakeT = now; mv = MV_FAIL; lastError = "HOME mark not found - check FC-33 / drum"; }
    return;
  }
  if (mv != MV_MOVING) return;
  int d = mvFwd ? (mvTarget - encPos + N_POS) % N_POS : (encPos - mvTarget + N_POS) % N_POS;
  if (d == 0) { motorBrake(); mvBraking = true; mvBrakeT = now; mv = MV_DONE; return; }
  if (d <= cal.slowEdges) motorRun(cal.pwmSlow, mvFwd);
  if (now - mvT0 > (uint32_t)cal.moveTimeoutMs) { motorBrake(); mvBraking = true; mvBrakeT = now; mv = MV_FAIL; encHomed = false; lastError = "Turntable move timed out - re-homing next time"; }
}
void jogEdge(bool fwd) {                                    // one edge, blocking (calibration only)
  int16_t p0 = encPos; uint32_t e0 = encEdges, t = millis();
  motorRun(cal.pwmSlow, fwd);
  while (encEdges == e0 && millis() - t < 1500) { delay(1); }
  motorBrake(); delay(cal.brakeMs); motorFree(); (void)p0;
}

// ============================================================================================
//  ORDER SEQUENCER (non-blocking)
// ============================================================================================
enum OpType { OP_DOOR_CLOSE, OP_MOVE, OP_SERVO_DISPENSE, OP_PUMP, OP_DOOR_OPEN, OP_WAIT_PICKUP, OP_END };
struct Op { OpType t; int a; };
Op ops[16]; int nOps = 0, opIdx = -1, opPhase = 0; uint32_t opT = 0;
bool running = false, isTest = false; String stepText = "Idle"; int ordersDone = 0;
bool doorIsOpen = false;

bool ordSweet = true, ordHot = true, ordTop = true;     // recipe of the current order
void buildOrder() {
  nOps = 0;
  ops[nOps++] = {OP_DOOR_CLOSE, 0};
  ops[nOps++] = {OP_MOVE, ST_PAV};   ops[nOps++] = {OP_SERVO_DISPENSE, ST_PAV};
  ops[nOps++] = {OP_MOVE, ST_VADA};  ops[nOps++] = {OP_SERVO_DISPENSE, ST_VADA};
  if (ordSweet) { ops[nOps++] = {OP_MOVE, ST_SWEET}; ops[nOps++] = {OP_PUMP, ST_SWEET}; }
  if (ordHot)   { ops[nOps++] = {OP_MOVE, ST_HOT};   ops[nOps++] = {OP_PUMP, ST_HOT}; }
  if (ordTop)   { ops[nOps++] = {OP_MOVE, ST_PAV};   ops[nOps++] = {OP_SERVO_DISPENSE, ST_PAV}; }
  ops[nOps++] = {OP_MOVE, ST_DELIVER};
  ops[nOps++] = {OP_DOOR_OPEN, 0};
  ops[nOps++] = {OP_WAIT_PICKUP, 0};
  ops[nOps++] = {OP_DOOR_CLOSE, 0};
  ops[nOps++] = {OP_END, 0};
}
void startOrderWith(bool sw, bool ho, bool tp);
void startOrder() { startOrderWith(cal.useSweet, cal.useHot, cal.topBun); }
void startOrderWith(bool sw, bool ho, bool tp) { if (running) return; ordSweet = sw; ordHot = ho; ordTop = tp; isTest = false; buildOrder(); opIdx = 0; opPhase = 0; running = true; lastError = ""; lampSet(L_BUSY); beep(80); }
void abortOrder(const String& why) {
  running = false; opIdx = -1; motorBrake(); delay(cal.brakeMs); motorFree(); relay(PIN_RELAY_SWEET, false); relay(PIN_RELAY_HOT, false);
  mv = MV_IDLE; lastError = why; stepText = "Stopped: " + why; lampSet(L_ERROR); beep(400);
}
bool btnPressed = false;
void orderUpdate() {
  if (!running) return;
  Op& o = ops[opIdx]; uint32_t now = millis();
  auto next = [&]() { opIdx++; opPhase = 0; opT = now; };
  switch (o.t) {
    case OP_DOOR_CLOSE:
      if (opPhase == 0) { stepText = "Closing door"; servoWrite(sDoor, cal.doorClosed); opT = now; opPhase = 1; }
      else if (now - opT > (uint32_t)cal.doorMoveMs) { doorIsOpen = false; next(); }
      break;
    case OP_DOOR_OPEN:
      if (opPhase == 0) { stepText = "Opening door"; servoWrite(sDoor, cal.doorOpen); opT = now; opPhase = 1; lampSet(L_DOOR); beep(200); }
      else if (now - opT > (uint32_t)cal.doorMoveMs) { doorIsOpen = true; next(); }
      break;
    case OP_MOVE:
      if (doorIsOpen) { abortOrder("door open - not turning"); return; }
      if (opPhase == 0) { stepText = String("Turning to ") + ST_NAME[o.a]; moveTo(o.a); opPhase = 1; }
      else if (opPhase == 1) {
        if (mv == MV_DONE) { opPhase = 2; opT = now; }
        else if (mv == MV_FAIL) { abortOrder(lastError); return; }
      } else if (now - opT > (uint32_t)cal.settleMs) next();
      break;
    case OP_SERVO_DISPENSE: {
      Servo& s = (o.a == ST_PAV) ? sPav : sVada;
      int ld = (o.a == ST_PAV) ? cal.pavLoad : cal.vadaLoad, dr = (o.a == ST_PAV) ? cal.pavDrop : cal.vadaDrop;
      if (opPhase == 0) { stepText = String("Dispensing ") + ST_NAME[o.a]; servoWrite(s, dr); opT = now; opPhase = 1; }
      else if (opPhase == 1 && now - opT > (uint32_t)(cal.servoMoveMs + cal.dropDwellMs)) { servoWrite(s, ld); opT = now; opPhase = 2; }
      else if (opPhase == 2 && now - opT > (uint32_t)cal.servoMoveMs) next();
      break; }
    case OP_PUMP: {
      int pin = (o.a == ST_SWEET) ? PIN_RELAY_SWEET : PIN_RELAY_HOT; int ms = (o.a == ST_SWEET) ? cal.sweetMs : cal.hotMs;
      if (opPhase == 0) { stepText = String("Pumping ") + ST_NAME[o.a]; relay(pin, true); opT = now; opPhase = 1; }
      else if (now - opT > (uint32_t)ms) { relay(pin, false); next(); }
      break; }
    case OP_WAIT_PICKUP:
      if (opPhase == 0) { stepText = "Ready - take your vada pav!"; opT = now; opPhase = 1; btnPressed = false; beep(150); }
      else if (now - opT > (uint32_t)cal.pickupMs || btnPressed) { btnPressed = false; next(); }
      break;
    case OP_END:
      running = false; if (!isTest) { ordersDone++; stepText = "Done - ready for next order"; lampSet(L_READY); beep(60); } else stepText = "Test done"; break;
  }
}

// ============================================================================================
//  SETTINGS (flash)
// ============================================================================================
#define CAL_FIELDS(X) \
  X(servoMinUs) X(servoMaxUs) X(pavLoad) X(pavDrop) X(vadaLoad) X(vadaDrop) X(doorClosed) X(doorOpen) \
  X(dropDwellMs) X(servoMoveMs) X(doorMoveMs) X(sweetMs) X(hotMs) X(pwmFast) X(pwmSlow) X(slowEdges) \
  X(brakeMs) X(homeEdge) X(deliverEdge) X(offPav) X(offVada) X(offSweet) X(offHot) X(moveTimeoutMs) \
  X(pickupMs) X(settleMs) X(lampBright)
#define CAL_BOOLS(X) X(relayActiveLow) X(motorReverse) X(encLightIsHigh) X(useSweet) X(useHot) X(topBun) X(buzzerOn)

void loadCal()  { prefs.begin("vpcal", true);
#define LI(n) cal.n = prefs.getInt(#n, cal.n);
#define LB(n) cal.n = prefs.getBool(#n, cal.n);
  CAL_FIELDS(LI) CAL_BOOLS(LB) prefs.end(); }
void saveCal()  { prefs.begin("vpcal", false);
#define SI(n) prefs.putInt(#n, cal.n);
#define SB(n) prefs.putBool(#n, cal.n);
  CAL_FIELDS(SI) CAL_BOOLS(SB) prefs.end(); }
String calJson() { String j = "{";
#define JI(n) j += "\"" #n "\":" + String(cal.n) + ",";
#define JB(n) j += "\"" #n "\":" + String(cal.n ? "true" : "false") + ",";
  CAL_FIELDS(JI) CAL_BOOLS(JB) j.remove(j.length() - 1); return j + "}"; }
void calFromArgs() {
#define AI(n) if (server.hasArg(#n)) cal.n = server.arg(#n).toInt();
#define AB(n) if (server.hasArg(#n)) cal.n = server.arg(#n) == "1" || server.arg(#n) == "true";
  CAL_FIELDS(AI) CAL_BOOLS(AB) }

// ============================================================================================
//  WEB PAGES
// ============================================================================================
const char CSS[] PROGMEM = R"CSS(
*{box-sizing:border-box}body{margin:0;font-family:-apple-system,Segoe UI,Roboto,sans-serif;background:#14161a;color:#f1f1f1}
header{padding:16px 18px;background:linear-gradient(135deg,#f2780c,#c2410c);color:#fff}header h1{margin:0;font-size:22px}header p{margin:2px 0 0;opacity:.9;font-size:13px}
main{padding:14px;max-width:760px;margin:auto}.card{background:#1f2228;border-radius:14px;padding:14px;margin-bottom:14px}
h2{font-size:15px;margin:0 0 10px;color:#ffb36b;text-transform:uppercase;letter-spacing:.06em}
.big{width:100%;padding:22px;font-size:22px;font-weight:700;border:0;border-radius:14px;background:#22c55e;color:#06210f}
.big:disabled{background:#3a3f47;color:#888}button{padding:11px 12px;border:0;border-radius:10px;background:#2f343c;color:#fff;font-size:14px;margin:3px}
button.o{background:#f2780c}button.r{background:#dc2626}.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(140px,1fr));gap:6px}
.kv{display:grid;grid-template-columns:1fr 1fr;gap:4px 10px;font-size:14px}.kv b{color:#aab}.err{color:#f87171}
a{color:#ffb36b}label{display:flex;justify-content:space-between;align-items:center;font-size:14px;padding:6px 0;border-bottom:1px solid #2a2e35}
input[type=number]{width:96px;padding:7px;border-radius:8px;border:1px solid #444;background:#111;color:#fff;font-size:15px}
input[type=checkbox]{width:22px;height:22px}.hint{font-size:12px;color:#99a}.sec{margin-top:10px}
)CSS";

const char INDEX_HTML[] PROGMEM = R"HTML(<!doctype html><html><head><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>Vada Pav Machine</title><link rel=stylesheet href=/s.css></head><body>
<header><h1>🍔 Vada Pav Machine</h1><p>Tap ORDER and wait at the gate</p></header><main>
<div class=card><button class=big id=ob onclick="api('/order')">ORDER VADA PAV</button>
<div class=sec style="display:flex;gap:6px"><button class=r style="flex:1" onclick="api('/stop')">STOP</button><button style="flex:1" onclick="api('/home')">Home turntable</button></div></div>
<div class=card><h2>Status</h2><div class=kv>
<b>Step</b><span id=step>-</span><b>Turntable</b><span id=pos>-</span><b>At station</b><span id=st>-</span>
<b>Door</b><span id=door>-</span><b>Orders served</b><span id=n>-</span><b>Encoder edges</b><span id=ed>-</span></div><div id=er class=err></div></div>
<div class=card><h2>Turntable</h2><div class=grid>
<button onclick="api('/goto?s=0')">→ DELIVER</button><button onclick="api('/goto?s=1')">→ PAV</button><button onclick="api('/goto?s=2')">→ VADA</button><button onclick="api('/goto?s=3')">→ SWEET</button><button onclick="api('/goto?s=4')">→ HOT</button></div></div>
<div class=card><h2>Test actions</h2><div class=grid>
<button class=o onclick="api('/test?a=pav')">Drop PAV</button><button class=o onclick="api('/test?a=vada')">Drop VADA</button>
<button class=o onclick="api('/test?a=sweet')">Pump SWEET</button><button class=o onclick="api('/test?a=hot')">Pump HOT</button>
<button onclick="api('/test?a=open')">Door OPEN</button><button onclick="api('/test?a=close')">Door CLOSE</button>
<button onclick="api('/test?a=party')">Lamp party</button><button onclick="api('/test?a=beep')">Beep</button></div></div>
<div class=card><a href=/cal>⚙ Calibration &amp; settings →</a></div></main>
<script>
function api(u){fetch(u).then(r=>r.text()).then(t=>{if(t!='ok')alert(t)})}
function tick(){fetch('/status').then(r=>r.json()).then(s=>{step.textContent=s.step;pos.textContent=s.homed?(s.deg.toFixed(1)+'°  (edge '+s.pos+')'):'not homed';
st.textContent=s.station;door.textContent=s.door?'OPEN':'closed';n.textContent=s.orders;ed.textContent=s.edges;er.textContent=s.error;ob.disabled=s.running;ob.textContent=s.running?'MAKING…':'ORDER VADA PAV'}).catch(()=>{})}
setInterval(tick,700);tick();</script></body></html>)HTML";

const char CAL_HTML[] PROGMEM = R"HTML(<!doctype html><html><head><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>Calibration</title><link rel=stylesheet href=/s.css></head><body>
<header><h1>⚙ Calibration</h1><p>Change a value → it is applied at once. Press SAVE to keep it after power-off.</p></header><main>
<div class=card><h2>Encoder / turntable position</h2><div class=kv><b>Edge</b><span id=pos>-</span><b>Homed</b><span id=hm>-</span><b>Sensor</b><span id=lt>-</span><b>Edges counted</b><span id=ed>-</span></div>
<div class=sec><button onclick="api('/home')">Find HOME</button><button onclick="api('/jog?d=1')">Jog +1 edge</button><button onclick="api('/jog?d=-1')">Jog −1 edge</button><button class=o onclick="api('/teach')">Save here as DELIVER</button></div>
<p class=hint>Teach: press Find HOME, jog until the plate is centred at the gate (DELIVER), then "Save here as DELIVER". 1 edge = 2.5°.</p></div>
<form id=f></form>
<div class=card><button class=o onclick="save()">SAVE TO FLASH</button><button onclick="api('/defaults');setTimeout(load,300)">Factory defaults</button><a href=/ style="margin-left:10px">← Back</a></div></main>
<script>
const G=[['Dispenser servos',[['servoMinUs','Servo pulse at 0° (µs)'],['servoMaxUs','Servo pulse at 180° (µs)'],['pavLoad','PAV disc LOAD angle','tp'],['pavDrop','PAV disc DROP angle','tp'],['vadaLoad','VADA disc LOAD angle','tv'],['vadaDrop','VADA disc DROP angle','tv'],['dropDwellMs','Wait at DROP (ms)'],['servoMoveMs','Time for a servo move (ms)']]],
['Door',[['doorClosed','Door CLOSED angle','td'],['doorOpen','Door OPEN angle','td'],['doorMoveMs','Door move time (ms)'],['pickupMs','Door stays open (ms)']]],
['Sauce pumps',[['sweetMs','SWEET pump time (ms)'],['hotMs','HOT pump time (ms)'],['relayActiveLow','Relay switches ON with LOW']]],
['Turntable motor',[['pwmFast','Fast speed (0-255)'],['pwmSlow','Slow approach speed (0-255)'],['slowEdges','Slow down for last N edges'],['brakeMs','Brake time (ms)'],['settleMs','Pause after each stop (ms)'],['moveTimeoutMs','Move timeout (ms)'],['motorReverse','Reverse motor direction'],['encLightIsHigh','Sensor: window reads HIGH'],['homeEdge','HOME mark edge number']]],
['Stations (edges after DELIVER, 1 = 2.5°)',[['deliverEdge','DELIVER edge (taught)'],['offPav','PAV'],['offVada','VADA'],['offSweet','SWEET'],['offHot','HOT']]],
['Order recipe',[['useSweet','Add SWEET chutney'],['useHot','Add HOT chutney'],['topBun','Top PAV on top']]],
['Lamp & sound',[['lampBright','Lamp brightness (0-255)'],['buzzerOn','Buzzer on']]]];
function api(u){return fetch(u).then(r=>r.text()).then(t=>{if(t!='ok')alert(t)})}
function load(){fetch('/cal.json').then(r=>r.json()).then(c=>{let h='';for(const [g,fs] of G){h+='<div class=card><h2>'+g+'</h2>';for(const [k,l,t] of fs){const b=typeof c[k]=='boolean';
h+='<label>'+l+'<span>'+(b?'<input type=checkbox id='+k+(c[k]?' checked':'')+' onchange="set(\''+k+'\')">':'<input type=number id='+k+' value='+c[k]+' onchange="set(\''+k+'\')">')+
(t?' <button type=button onclick="tst(\''+k+'\')">Test</button>':'')+'</span></label>'}h+='</div>'}f.innerHTML=h})}
function val(k){const e=document.getElementById(k);return e.type=='checkbox'?(e.checked?1:0):e.value}
function set(k){fetch('/set?'+k+'='+val(k))}
function tst(k){set(k);fetch('/servo?k='+k)}
function save(){fetch('/save').then(()=>alert('Saved'))}
function tick(){fetch('/status').then(r=>r.json()).then(s=>{pos.textContent=s.pos+'  ('+s.deg.toFixed(1)+'°)';hm.textContent=s.homed?'yes':'no';lt.textContent=s.light?'window (light)':'bar (blocked)';ed.textContent=s.edges})}
load();setInterval(tick,500);</script></body></html>)HTML";

void sendOk() { server.send(200, "text/plain", "ok"); }
void redirectPortal() { server.sendHeader("Location", String("http://") + AP_IP.toString() + "/", true); server.send(302, "text/plain", ""); }
String statusJson() {
  int st = curStation();
  String j = "{\"step\":\"" + stepText + "\",\"running\":" + (running ? "true" : "false");
  j += ",\"homed\":" + String(encHomed ? "true" : "false") + ",\"pos\":" + String(encPos) + ",\"deg\":" + String(encPos < 0 ? 0 : ((encPos - cal.deliverEdge + N_POS) % N_POS) * 2.5f);
  j += ",\"station\":\"" + String(st < 0 ? "-" : ST_NAME[st]) + "\",\"door\":" + (doorIsOpen ? "true" : "false");
  j += ",\"orders\":" + String(ordersDone) + ",\"edges\":" + String(encEdges) + ",\"light\":" + (isLight() ? "true" : "false");
  j += ",\"error\":\"" + lastError + "\"}";
  return j;
}
bool busy() { if (running) { server.send(200, "text/plain", "Busy - an order is running"); return true; } return false; }

void setupWeb() {
  server.on("/", [] { server.send_P(200, "text/html; charset=utf-8", INDEX_HTML); });
  server.on("/cal", [] { server.send_P(200, "text/html; charset=utf-8", CAL_HTML); });
  server.on("/s.css", [] { server.send_P(200, "text/css", CSS); });
  server.on("/status", [] { server.send(200, "application/json", statusJson()); });
  server.on("/cal.json", [] { server.send(200, "application/json", calJson()); });
  server.on("/order", [] { if (busy()) return; startOrder(); sendOk(); });
  server.on("/stop", [] { abortOrder("stopped by user"); sendOk(); });
  server.on("/home", [] { if (busy()) return; pendingStation = -1; startHoming(); sendOk(); });
  server.on("/goto", [] { if (busy()) return; if (doorIsOpen) { server.send(200, "text/plain", "Close the door first"); return; } moveTo(constrain(server.arg("s").toInt(), 0, ST_N - 1)); sendOk(); });
  server.on("/jog", [] { if (busy()) return; jogEdge(server.arg("d").toInt() > 0); sendOk(); });
  server.on("/teach", [] { if (!encHomed) { server.send(200, "text/plain", "Find HOME first"); return; } cal.deliverEdge = encPos; saveCal(); sendOk(); });
  server.on("/set", [] { calFromArgs(); sendOk(); });
  server.on("/save", [] { saveCal(); beep(60); sendOk(); });
  server.on("/defaults", [] { cal = CAL_DEFAULT; saveCal(); sendOk(); });
  server.on("/servo", [] {                                  // live test of the angle just edited
    String k = server.arg("k");
    if (k == "pavLoad" || k == "pavDrop") servoWrite(sPav, k == "pavLoad" ? cal.pavLoad : cal.pavDrop);
    if (k == "vadaLoad" || k == "vadaDrop") servoWrite(sVada, k == "vadaLoad" ? cal.vadaLoad : cal.vadaDrop);
    if (k == "doorClosed" || k == "doorOpen") { servoWrite(sDoor, k == "doorOpen" ? cal.doorOpen : cal.doorClosed); doorIsOpen = (k == "doorOpen"); }
    sendOk(); });
  server.on("/test", [] {
    if (busy()) return; String a = server.arg("a");
    if (a == "pav" || a == "vada") { nOps = 0; ops[nOps++] = {OP_SERVO_DISPENSE, a == "pav" ? ST_PAV : ST_VADA}; ops[nOps++] = {OP_END, 0}; opIdx = 0; opPhase = 0; running = true; isTest = true; }
    else if (a == "sweet" || a == "hot") { nOps = 0; ops[nOps++] = {OP_PUMP, a == "sweet" ? ST_SWEET : ST_HOT}; ops[nOps++] = {OP_END, 0}; opIdx = 0; opPhase = 0; running = true; isTest = true; }
    else if (a == "open") { servoWrite(sDoor, cal.doorOpen); doorIsOpen = true; lampSet(L_DOOR); }
    else if (a == "close") { servoWrite(sDoor, cal.doorClosed); doorIsOpen = false; lampSet(L_IDLE); }
    else if (a == "party") lampSet(lamp == L_PARTY ? L_IDLE : L_PARTY);
    else if (a == "beep") { bool b = cal.buzzerOn; cal.buzzerOn = true; beep(150); cal.buzzerOn = b; }
    sendOk(); });
  // captive-portal probes from iOS / Android / Windows -> landing page
  const char* probes[] = {"/generate_204", "/gen_204", "/hotspot-detect.html", "/library/test/success.html", "/connecttest.txt", "/ncsi.txt", "/redirect", "/canonical.html", "/success.txt"};
  for (auto p : probes) server.on(p, redirectPortal);
  server.onNotFound(redirectPortal);
  server.begin();
}

// ============================================================================================
//  SETUP / LOOP
// ============================================================================================

// ============================================================================================
//  BLUETOOTH LE (customer ordering)
// ============================================================================================
BLECharacteristic* bleStatus = nullptr;
volatile bool bleConnected = false;
String bleCmd = ""; volatile bool bleCmdNew = false;     // handled in loop(), never inside the BLE task
uint32_t bleLastNotify = 0; String bleLastJson = "";

// s: 0 ready, 1 making, 2 pick up now, 3 error, 4 starting/homing
String bleStatusJson() {
  int st = 0;
  if (running) st = (ops[opIdx].t == OP_WAIT_PICKUP || (ops[opIdx].t == OP_DOOR_OPEN)) ? 2 : 1;
  else if (lastError.length()) st = 3;
  else if (mv == MV_HOMING || mv == MV_MOVING) st = 4;
  int pct = running && nOps > 1 ? (opIdx * 100) / (nOps - 1) : (st == 0 ? 0 : 0);
  String t = stepText; t.replace("\"", "'"); if (t.length() > 40) t = t.substring(0, 40);
  String e = lastError; e.replace("\"", "'"); if (e.length() > 40) e = e.substring(0, 40);
  return "{\"s\":" + String(st) + ",\"p\":" + String(pct) + ",\"t\":\"" + t + "\",\"n\":" + String(ordersDone) +
         ",\"w\":" + String(ordSweet) + String(ordHot) + String(ordTop) + ",\"e\":\"" + e + "\"}";
}
class SrvCb : public BLEServerCallbacks {
  void onConnect(BLEServer*) override { bleConnected = true; }
  void onDisconnect(BLEServer* s) override { bleConnected = false; s->getAdvertising()->start(); }   // advertise again
};
class CmdCb : public BLECharacteristicCallbacks {
  void onWrite(BLECharacteristic* c) override { auto v = c->getValue(); bleCmd = String(v.c_str()); bleCmdNew = true; }
};
void setupBLE() {
  BLEDevice::init(BLE_NAME);
  BLEDevice::setMTU(247);
  BLEServer* srv = BLEDevice::createServer(); srv->setCallbacks(new SrvCb());
  BLEService* svc = srv->createService(BLE_SERVICE_UUID);
  BLECharacteristic* cmd = svc->createCharacteristic(BLE_CMD_UUID, BLECharacteristic::PROPERTY_WRITE | BLECharacteristic::PROPERTY_WRITE_NR);
  cmd->setCallbacks(new CmdCb());
  bleStatus = svc->createCharacteristic(BLE_STATUS_UUID, BLECharacteristic::PROPERTY_READ | BLECharacteristic::PROPERTY_NOTIFY);
  bleStatus->addDescriptor(new BLE2902());
  bleStatus->setValue(bleStatusJson().c_str());
  svc->start();
  BLEAdvertising* adv = BLEDevice::getAdvertising();
  adv->addServiceUUID(BLE_SERVICE_UUID); adv->setScanResponse(true);
  BLEDevice::startAdvertising();
}
void bleUpdate() {
  if (bleCmdNew) {
    bleCmdNew = false; String c = bleCmd; c.trim();
    if (c.startsWith("O")) {                                 // O,<sweet>,<hot>,<topBun>   e.g. O,1,0,1
      bool sw = cal.useSweet, ho = cal.useHot, tp = cal.topBun;
      int a = c.indexOf(','), b = c.indexOf(',', a + 1), d = c.indexOf(',', b + 1);
      if (a > 0 && b > a && d > b) { sw = c.substring(a + 1, b).toInt(); ho = c.substring(b + 1, d).toInt(); tp = c.substring(d + 1).toInt(); }
      if (!running) { lastError = ""; startOrderWith(sw, ho, tp); }
    } else if (c == "S") abortOrder("stopped from the app");
    else if (c == "P") btnPressed = true;                    // "I picked it up" -> close the door now
    else if (c == "C") { lastError = ""; if (!running) { stepText = "Ready"; lampSet(L_IDLE); } }
  }
  if (!bleStatus) return;
  uint32_t now = millis();
  if (now - bleLastNotify < 300) return;
  bleLastNotify = now;
  String j = bleStatusJson();
  if (j != bleLastJson || now % 3000 < 300) {
    bleLastJson = j; bleStatus->setValue(j.c_str());
    if (bleConnected) bleStatus->notify();
  }
}

void setup() {
  Serial.begin(115200);
  loadCal();
  pinMode(PIN_MOTOR_IN1, OUTPUT); pinMode(PIN_MOTOR_IN2, OUTPUT);
  pinMode(PIN_RELAY_SWEET, OUTPUT); pinMode(PIN_RELAY_HOT, OUTPUT);
  relay(PIN_RELAY_SWEET, false); relay(PIN_RELAY_HOT, false);
  pinMode(PIN_BUZZER, OUTPUT); digitalWrite(PIN_BUZZER, LOW);
  pinMode(PIN_START_BTN, INPUT_PULLUP);
  pinMode(PIN_ENCODER, INPUT);                               // FC-33 has its own pull-up
  ESP32PWM::allocateTimer(0); ESP32PWM::allocateTimer(1); ESP32PWM::allocateTimer(2); ESP32PWM::allocateTimer(3);
  sPav.setPeriodHertz(50);  sPav.attach(PIN_SERVO_PAV, 500, 2500);
  sVada.setPeriodHertz(50); sVada.attach(PIN_SERVO_VADA, 500, 2500);
  sDoor.setPeriodHertz(50); sDoor.attach(PIN_SERVO_DOOR, 500, 2500);
  servoWrite(sPav, cal.pavLoad); servoWrite(sVada, cal.vadaLoad); servoWrite(sDoor, cal.doorClosed);
  motorPwm.attachPin(PIN_MOTOR_ENA, 1000, 8); motorFree();
  ring.begin(); ring.clear(); ring.show();
  attachInterrupt(digitalPinToInterrupt(PIN_ENCODER), onEncoder, CHANGE);

#if ENABLE_WIFI_AP
  WiFi.mode(WIFI_AP);
  WiFi.softAPConfig(AP_IP, AP_IP, IPAddress(255, 255, 255, 0));
  WiFi.softAP(AP_SSID, AP_PASS);
  dns.setErrorReplyCode(DNSReplyCode::NoError);
  dns.start(53, "*", AP_IP);
  setupWeb();
  Serial.printf("AP \"%s\"  ->  http://%s\n", AP_SSID, AP_IP.toString().c_str());
#endif
  setupBLE();
  Serial.printf("BLE \"%s\" advertising\n", BLE_NAME);

  beep(100); stepText = "Homing turntable";
  pendingStation = ST_DELIVER; startHoming();               // power-up: find HOME, park at DELIVER
}

uint32_t btnT = 0; bool btnLast = false;
void loop() {
#if ENABLE_WIFI_AP
  dns.processNextRequest();
  server.handleClient();
#endif
  bleUpdate();
  moveUpdate();
  orderUpdate();
  lampUpdate();
  if (buzzUntil && millis() > buzzUntil) { digitalWrite(PIN_BUZZER, LOW); buzzUntil = 0; }
  // START button: order when idle, "picked up" while the door is open
  bool b = digitalRead(PIN_START_BTN) == LOW;
  if (b && !btnLast && millis() - btnT > 250) { btnT = millis(); if (running) btnPressed = true; else startOrder(); }
  btnLast = b;
  if (!running && mv == MV_DONE && stepText == "Homing turntable") { stepText = "Ready"; lampSet(L_IDLE); }
  if (!running && mv == MV_FAIL && lamp != L_ERROR) lampSet(L_ERROR);
}
