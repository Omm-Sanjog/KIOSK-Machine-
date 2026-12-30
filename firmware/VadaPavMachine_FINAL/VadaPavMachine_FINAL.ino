/*
  ============================================================================
   VADA PAV MACHINE  —  FINAL FIRMWARE  (ESP32, Bluetooth LE + Serial)
  ============================================================================

     ___________________________________
    |   ( )  PAV      ( )  VADA         |      Order flow
    |    |             |                |      ----------
    |  [====== turntable ======]  GATE  |      LIGHT RED + GATE CLOSED
    |    HOT   SWEET   DELIVER          |      HOME -> PAV -> HOT -> SWEET -> VADA
    |___________________________________|           -> PAV(top) -> DELIVER -> HOME
                                                   (stop STOP_MS at every station)
                                                   LIGHT GREEN + GATE OPEN

   - Customers order from the web dashboard (Web Bluetooth).
   - The dashboard's "Machine settings" page (PIN protected) can change EVERY
     parameter below, teach station positions, jog the turntable and test parts.
   - Every setting is saved in flash (Preferences) and survives power-off.
   - The same commands also work from the Serial Monitor (115200, "Newline").

   Arduino IDE
     Board              : ESP32 Dev Module
     Partition Scheme   : "Huge APP (3MB No OTA/1MB SPIFFS)"   <- needed for BLE
     Libraries          : ESP32Servo (Kevin Harrington, 3.x), Adafruit NeoPixel
     ESP32 core         : 3.x (2.x also works)
  ============================================================================
*/
#include <Preferences.h>
#include <ESP32Servo.h>
#include <Adafruit_NeoPixel.h>
#include <BLEDevice.h>
#include <BLEServer.h>
#include <BLEUtils.h>
#include <BLE2902.h>

// =============================== PINS (edit to suit) ========================
#define ENA_PIN        2     // L298N ENA (remove the ENA jumper)
#define IN1_PIN        22    // L298N IN1
#define IN2_PIN        21    // L298N IN2
#define ENC_PIN        19    // FC-33 DO   (FC-33 VCC -> 3V3)
#define PAV_SERVO_PIN  13
#define VADA_SERVO_PIN 4
#define GATE_SERVO_PIN 5
#define RELAY_SWEET    26
#define RELAY_HOT      27
#define LED_PIN        32    // NeoPixel DIN (330 ohm in series)
#define LED_COUNT      16

// =============================== BLE / ADMIN ================================
#define BLE_NAME         "VadaPav-Machine"
#define ADMIN_PIN        "1234"     // PIN for the dashboard's "Machine settings"
#define BLE_SERVICE_UUID "6e7a0001-5a1e-4c2b-9b7d-7661646170a1"
#define BLE_CMD_UUID     "6e7a0002-5a1e-4c2b-9b7d-7661646170a1"   // write
#define BLE_STATUS_UUID  "6e7a0003-5a1e-4c2b-9b7d-7661646170a1"   // read + notify (status JSON)
#define BLE_CONFIG_UUID  "6e7a0004-5a1e-4c2b-9b7d-7661646170a1"   // read + notify (settings JSON)
#define HOME_ON_BOOT     true                                       // find HOME at power-on
#define HOME_ADJUST_NEEDS_PIN false   // false = anyone connected can Home / Jog / "Set as home" (the home-check screen)

// =============================== FIXED ======================================
#define PWM_RES      8
#define EDGES_REV    144          // 72 window slots x 2 edges
#define DEG_PER_EDGE 2.5
#define MIN_SAMPLES  8
#define MOVE_TIMEOUT 25000

// =============================== SETTINGS (all editable from the dashboard) =
struct Cfg {
  // turntable
  int duty, kick, kickms, lead, brake, freq, deb, hgap, hwin, mrev;
  // stations (edges from HOME, 1 edge = 2.5 deg)
  int pav, vada, sweet, hot, deliver;
  // timings (ms, pickup in s)
  int stop, drop, sweetms, hotms, gatems, pickup;
  // servo angles
  int pavL, pavD, vadaL, vadaD, gateC, gateO;
  // light / relays
  int bright, rlow;
  // home / rest position (edges from the encoder HOME mark)
  int homep;
};
const Cfg DEFAULTS = {
  85, 200, 120, 0, 150, 1000, 1500, 22, 4, 0,     // duty kick kickms lead brake freq deb hgap(x10) hwin mrev
  96, 57, 126, 20, 72,                            // pav vada sweet hot deliver (edges)
  7000, 1000, 2000, 2000, 800, 0,                 // stop drop sweetms hotms gatems pickup(s, 0 = wait for "picked up")
  0, 180, 0, 180, 0, 180,                         // pavL pavD vadaL vadaD gateC gateO
  255, 1,                                         // bright rlow(relay active-LOW)
  0                                               // homep: rest position (edges)
};
Cfg cfg = DEFAULTS;

struct Param { const char* key; int* v; int mn, mx; };
Param PARAMS[] = {
  {"duty", &cfg.duty, 30, 255}, {"kick", &cfg.kick, 0, 255}, {"kickms", &cfg.kickms, 0, 1000},
  {"lead", &cfg.lead, 0, 10}, {"brake", &cfg.brake, 0, 1000}, {"freq", &cfg.freq, 50, 20000},
  {"deb", &cfg.deb, 200, 20000}, {"hgap", &cfg.hgap, 15, 40}, {"hwin", &cfg.hwin, 1, 20}, {"mrev", &cfg.mrev, 0, 1},
  {"pav", &cfg.pav, 0, 143}, {"vada", &cfg.vada, 0, 143}, {"sweet", &cfg.sweet, 0, 143},
  {"hot", &cfg.hot, 0, 143}, {"deliver", &cfg.deliver, 0, 143},
  {"stop", &cfg.stop, 0, 60000}, {"drop", &cfg.drop, 100, 10000}, {"sweetms", &cfg.sweetms, 0, 20000},
  {"hotms", &cfg.hotms, 0, 20000}, {"gatems", &cfg.gatems, 0, 5000}, {"pickup", &cfg.pickup, 0, 600},
  {"pavL", &cfg.pavL, 0, 180}, {"pavD", &cfg.pavD, 0, 180}, {"vadaL", &cfg.vadaL, 0, 180},
  {"vadaD", &cfg.vadaD, 0, 180}, {"gateC", &cfg.gateC, 0, 180}, {"gateO", &cfg.gateO, 0, 180},
  {"bright", &cfg.bright, 0, 255}, {"rlow", &cfg.rlow, 0, 1},
  {"homep", &cfg.homep, 0, 143},
};
const int NPARAMS = sizeof(PARAMS) / sizeof(PARAMS[0]);

enum { ST_PAV = 0, ST_VADA, ST_SWEET, ST_HOT, ST_DELIVER, ST_HOME };
const char* ST_NAMES[] = { "pav", "vada", "sweet", "hot", "deliver", "home" };
int* stationRef(int st) {
  switch (st) { case ST_PAV: return &cfg.pav; case ST_VADA: return &cfg.vada; case ST_SWEET: return &cfg.sweet;
                case ST_HOT: return &cfg.hot; case ST_DELIVER: return &cfg.deliver; case ST_HOME: return &cfg.homep;
                default: return nullptr; }
}
int stationEdges(int st) { int* r = stationRef(st); return r ? *r : 0; }
int stationIndex(String n) { n.toLowerCase(); for (int i = 0; i < 6; i++) if (n == ST_NAMES[i]) return i; return -1; }

// =============================== OBJECTS ====================================
Preferences prefs;
Servo pavServo, vadaServo, gateServo;
ESP32PWM motorPwm;
Adafruit_NeoPixel ring(LED_COUNT, LED_PIN, NEO_GRB + NEO_KHZ800);
BLECharacteristic *bleStatus = nullptr, *bleConfig = nullptr;
volatile bool bleConnected = false;
bool bleAuthed = false;

// machine status (sent to the dashboard)
enum { S_READY = 0, S_MAKING = 1, S_PICKUP = 2, S_ERROR = 3, S_BUSY = 4 };
int    stState = S_BUSY, stProgress = 0;
String stText = "Starting", stErr = "", stOpts = "111";
uint32_t served = 0;
bool   busy = false, stopRequested = false;
uint32_t pickupSince = 0;
bool   gateIsOpen = true;
uint32_t curColor = 0;

// =============================== LIGHT / RELAYS / SERVOS ====================
void light(uint8_t r, uint8_t g, uint8_t b) { curColor = ring.Color(r, g, b); ring.fill(curColor); ring.show(); }
void lightRed()   { light(255, 0, 0); }
void lightGreen() { light(0, 255, 0); }
void lightAmber() { light(255, 120, 0); }
void lightBlue()  { light(0, 60, 255); }

void relay(int pin, bool on) { digitalWrite(pin, (on ^ (cfg.rlow != 0)) ? HIGH : LOW); }
void pumpsOff() { relay(RELAY_SWEET, false); relay(RELAY_HOT, false); }

void gateOpen()  { gateServo.write(cfg.gateO); gateIsOpen = true; }
void gateClose() { gateServo.write(cfg.gateC); gateIsOpen = false; }
void servosHome() { pavServo.write(cfg.pavL); vadaServo.write(cfg.vadaL); }

// =============================== MOTOR PWM ==================================
void pwmWrite(int d) { motorPwm.write(d); }
void attachMotorPwm() { motorPwm.attachPin(ENA_PIN, cfg.freq, PWM_RES); pwmWrite(0); }
void reattachMotorPwm() { motorPwm.detachPin(ENA_PIN); attachMotorPwm(); }

// =============================== ENCODER ISR ================================
volatile uint32_t edgeCount = 0, lastEdgeUs = 0, avgGapUs = 0, debUs = 1500, gapX10 = 22;
volatile uint16_t samples = 0;
volatile bool homeFlag = false, countEnable = false;

void IRAM_ATTR onEdge() {
  uint32_t now = micros(), gap = now - lastEdgeUs;
  if (gap < debUs) return;
  lastEdgeUs = now;
  if (!countEnable) return;
  edgeCount++;
  if (samples >= MIN_SAMPLES && gap * 10 > avgGapUs * gapX10) { homeFlag = true; return; }
  avgGapUs = (avgGapUs == 0) ? gap : (avgGapUs * 7 + gap) / 8;
  if (samples < 1000) samples++;
}

// =============================== POSITION ===================================
int32_t posEdges = 0;  bool homed = false;
uint32_t prevEdgeCount = 0;
bool running = false, fwd = true;  uint32_t runSince = 0;

int wrapE(int32_t e) { return ((e % EDGES_REV) + EDGES_REV) % EDGES_REV; }
int signedE(int32_t e) { int w = wrapE(e); return w > EDGES_REV / 2 ? w - EDGES_REV : w; }

void updatePos() {
  uint32_t ec = edgeCount;
  int32_t d = ec - prevEdgeCount;
  if (d) { posEdges += fwd ? d : -d; prevEdgeCount = ec; }
  if (homeFlag) {
    homeFlag = false;
    if (!(running && fwd && millis() - runSince > 800)) return;
    if (!homed) { posEdges = 0; homed = true; }
    else if (abs(signedE(posEdges)) <= cfg.hwin) {
      int dft = signedE(posEdges);
      if (dft) Serial.printf("   (HOME re-sync, corrected %d edges)\n", dft);
      posEdges = 0;
    } else {
      Serial.printf("   (false HOME ignored at %.1f deg)\n", wrapE(posEdges) * DEG_PER_EDGE);
    }
  }
}

// =============================== COMMAND INPUT ==============================
struct CmdMsg { char t[120]; uint8_t src; };   // src: 0 serial, 1 BLE
QueueHandle_t cmdQ;

void pushCmd(const String& s, uint8_t src) {
  CmdMsg m; memset(&m, 0, sizeof(m));
  strncpy(m.t, s.c_str(), sizeof(m.t) - 1); m.src = src;
  xQueueSend(cmdQ, &m, 0);
}
void handleCmd(String c, uint8_t src);     // below
String lastMsg = ""; uint16_t msgId = 0;
void pushStatus(bool force);
void reply(const String& s) {
  Serial.println(s);
  lastMsg = s; lastMsg.replace("\"", "'"); lastMsg.replace("\\", "/");
  if (lastMsg.length() > 60) lastMsg = lastMsg.substring(0, 60);
  msgId++;
  pushStatus(true);
}

void pollSerial() {
  static String buf;
  while (Serial.available()) {
    char ch = Serial.read();
    if (ch == '\n' || ch == '\r') { buf.trim(); if (buf.length()) pushCmd(buf, 0); buf = ""; }
    else if (buf.length() < 118) buf += ch;
  }
}

// =============================== STATUS =====================================
String statusJson() {
  String j = "{\"s\":" + String(stState) + ",\"p\":" + String(stProgress) +
             ",\"t\":\"" + stText + "\",\"n\":" + String(served) + ",\"w\":\"" + stOpts +
             "\",\"e\":\"" + stErr + "\",\"a\":" + String(homed ? wrapE(posEdges) : -1) +
             ",\"h\":" + String(homed ? 1 : 0) + ",\"b\":" + String(busy ? 1 : 0) +
             ",\"g\":" + String(gateIsOpen ? 1 : 0) + ",\"au\":" + String(bleAuthed ? 1 : 0) +
             ",\"m\":\"" + lastMsg + "\",\"mi\":" + String(msgId) + "}";
  return j;
}
String configJson() {
  String j = "{";
  for (int i = 0; i < NPARAMS; i++) { if (i) j += ","; j += "\""; j += PARAMS[i].key; j += "\":"; j += String(*PARAMS[i].v); }
  j += "}";
  return j;
}
uint32_t lastStatusMs = 0; String lastStatusSent;
void pushStatus(bool force) {
  if (!bleStatus) return;
  if (!force && millis() - lastStatusMs < 300) return;
  String j = statusJson();
  if (!force && j == lastStatusSent && millis() - lastStatusMs < 1500) return;
  lastStatusMs = millis(); lastStatusSent = j;
  bleStatus->setValue((uint8_t*)j.c_str(), j.length());
  if (bleConnected) bleStatus->notify();
}
void pushConfig() {
  if (!bleConfig) return;
  String j = configJson();
  bleConfig->setValue((uint8_t*)j.c_str(), j.length());
  if (bleConnected) bleConfig->notify();
}
void setStatus(int s, int p, const String& t) { stState = s; stProgress = p; stText = t; pushStatus(true); }

// =============================== SERVICE LOOP ===============================
// called inside every wait / move so position, stop and Bluetooth keep working
void svc() {
  updatePos();
  pollSerial();
  CmdMsg m;
  while (xQueueReceive(cmdQ, &m, 0) == pdTRUE) {
    String c = String(m.t); c.trim();
    String u = c; u.toUpperCase();
    if (busy) {
      if (u == "S" || u == "STOP") { stopRequested = true; pumpsOff(); reply("!! STOP"); }
      else reply("Machine is busy - wait or press Stop");
    } else {
      handleCmd(c, m.src);
    }
  }
  pushStatus(false);
}

bool waitMs(uint32_t ms) {
  uint32_t t = millis();
  while (millis() - t < ms) { svc(); if (stopRequested) return false; delay(3); }
  return true;
}
bool waitUntil(uint32_t tEnd) {
  while ((int32_t)(millis() - tEnd) < 0) { svc(); if (stopRequested) return false; delay(3); }
  return true;
}

// =============================== MOTOR ======================================
void setDir(bool f) {
  fwd = f;
  bool a = f ^ (cfg.mrev != 0);
  digitalWrite(IN1_PIN, a ? HIGH : LOW);
  digitalWrite(IN2_PIN, a ? LOW : HIGH);
}
void motorStart(bool f) {           // start moving, kick power (caller switches to cruise duty)
  setDir(f);
  avgGapUs = 0; samples = 0;
  lastEdgeUs = micros();
  countEnable = true;
  pwmWrite(cfg.kickms > 0 ? cfg.kick : cfg.duty);
  running = true; runSince = millis();
}
void motorRun(bool f) {             // used by homing: kick, then cruise
  motorStart(f);
  if (cfg.kickms > 0) { uint32_t t = millis(); while (millis() - t < (uint32_t)cfg.kickms) updatePos(); }
  pwmWrite(cfg.duty);
  avgGapUs = 0; samples = 0; runSince = millis();
}
// one precise step: short power pulses until exactly one more edge is counted
bool jogStep(int dir) {
  int32_t start = posEdges;
  setDir(dir > 0);
  lastEdgeUs = micros(); avgGapUs = 0; samples = 0;
  countEnable = true; running = true; runSince = millis();
  for (int i = 0; i < 60 && posEdges == start && !stopRequested; i++) {
    setDir(dir > 0);
    pwmWrite(cfg.kick);
    uint32_t t = millis(); while (millis() - t < 25 && posEdges == start) updatePos();
    digitalWrite(IN1_PIN, HIGH); digitalWrite(IN2_PIN, HIGH); pwmWrite(255);        // brake
    t = millis(); while (millis() - t < 60) updatePos();
    pwmWrite(0);
    svc();
  }
  digitalWrite(IN1_PIN, LOW); digitalWrite(IN2_PIN, LOW); pwmWrite(0);
  uint32_t t = millis(); while (millis() - t < 200) updatePos();
  countEnable = false; running = false;
  if (posEdges == start && !stopRequested) { stErr = "Turntable did not move (stuck or kick too low)"; return false; }
  return true;
}
void motorStop() {
  digitalWrite(IN1_PIN, HIGH); digitalWrite(IN2_PIN, HIGH);   // brake
  pwmWrite(255);
  uint32_t t = millis(); while (millis() - t < (uint32_t)cfg.brake) updatePos();
  pwmWrite(0); digitalWrite(IN1_PIN, LOW); digitalWrite(IN2_PIN, LOW);
  t = millis(); while (millis() - t < 250) updatePos();       // count real coasting
  countEnable = false;
  updatePos();
  running = false;
}

bool doHome() {
  reply(">> Homing...");
  homed = false;
  motorRun(true);
  uint32_t t = millis();
  while (!homed && millis() - t < MOVE_TIMEOUT) { svc(); if (stopRequested) break; }
  motorStop();
  if (homed) { reply(">> HOME found"); return true; }
  stErr = "HOME not found - check encoder sensor";
  reply("!! " + stErr);
  return false;
}

bool ensureHomed() { return homed || doHome(); }
bool moveTo(int target, int lead) {
  if (!ensureHomed()) return false;                            // auto-home if needed
  target = wrapE(target);
  int fwdDist = wrapE(target - wrapE(posEdges));
  if (fwdDist == 0) return true;
  bool goFwd = fwdDist <= EDGES_REV / 2;                       // shortest way round
  int dist = goFwd ? fwdDist : EDGES_REV - fwdDist;
  if (dist <= 2) {                                             // tiny move: precise steps
    for (int i = 0; i < dist; i++) if (!jogStep(goFwd ? 1 : -1)) return false;
    return !stopRequested;
  }
  motorStart(goFwd);
  uint32_t t = millis();
  bool kicking = cfg.kickms > 0, timedOut = true;
  while (millis() - t < MOVE_TIMEOUT) {
    svc();
    if (kicking && millis() - t >= (uint32_t)cfg.kickms) {     // kick over -> cruise speed
      kicking = false; pwmWrite(cfg.duty); avgGapUs = 0; samples = 0; runSince = millis();
    }
    int rem = goFwd ? wrapE(target - wrapE(posEdges)) : wrapE(wrapE(posEdges) - target);
    if (rem <= lead || rem > EDGES_REV / 2 || stopRequested) { timedOut = false; break; }
  }
  motorStop();
  if (timedOut) { stErr = "Turntable did not reach position (motor stalled?)"; reply("!! " + stErr); return false; }
  Serial.printf("   at %.1f deg (error %d)\n", wrapE(posEdges) * DEG_PER_EDGE, signedE(wrapE(posEdges) - target));
  return !stopRequested;
}
bool moveToStation(int st) { return moveTo(stationEdges(st), cfg.lead); }

// =============================== ACTIONS ====================================
bool dropServo(Servo& s, int load, int drop) {
  s.write(drop);
  bool ok = waitMs(cfg.drop);
  s.write(load);
  return ok;
}
bool runPump(int pin, uint32_t ms) {
  relay(pin, true);
  bool ok = waitMs(ms);
  relay(pin, false);
  return ok;
}
bool stationAction(int st) {
  switch (st) {
    case ST_PAV:   return dropServo(pavServo,  cfg.pavL,  cfg.pavD);
    case ST_VADA:  return dropServo(vadaServo, cfg.vadaL, cfg.vadaD);
    case ST_SWEET: return runPump(RELAY_SWEET, cfg.sweetms);
    case ST_HOT:   return runPump(RELAY_HOT,   cfg.hotms);
    default:       return true;
  }
}

// =============================== ORDER ======================================
void failOrder(const String& why) {
  pumpsOff(); servosHome(); motorStop();
  lightAmber();
  stErr = why;
  busy = false;
  setStatus(S_ERROR, 0, "Stopped");
  reply("======== ORDER STOPPED: " + why + " ========");
}

void makeVadaPav(bool sweet, bool hot, bool top) {
  const char* LABEL[] = { "Dropping pav", "Dropping vada", "Sweet chutney", "Spicy chutney", "Serving", "Home" };
  int steps[8]; int n = 0;
  steps[n++] = ST_PAV;
  if (hot)   steps[n++] = ST_HOT;
  if (sweet) steps[n++] = ST_SWEET;
  steps[n++] = ST_VADA;
  if (top)   steps[n++] = ST_PAV;
  steps[n++] = ST_DELIVER;

  busy = true; stopRequested = false; stErr = "";
  stOpts = String(sweet ? "1" : "0") + (hot ? "1" : "0") + (top ? "1" : "0");
  uint32_t t0 = millis();
  reply("\n======== ORDER START (" + stOpts + ") ========");

  lightRed();
  gateClose();
  setStatus(S_MAKING, 2, "Closing gate");
  if (!waitMs(cfg.gatems)) { failOrder("Cancelled"); return; }

  setStatus(S_MAKING, 4, "Lining up turntable");
  if (!doHome()) { failOrder(stopRequested ? "Cancelled" : stErr); return; }

  for (int i = 0; i < n; i++) {
    int st = steps[i];
    int pct = 8 + (i * 84) / n;
    setStatus(S_MAKING, pct, String("Moving to ") + ST_NAMES[st]);
    reply(String("[") + (i + 1) + "/" + n + "] -> " + ST_NAMES[st]);
    if (!moveToStation(st)) { failOrder(stopRequested ? "Cancelled" : stErr); return; }

    uint32_t arrived = millis();
    setStatus(S_MAKING, pct + 84 / n / 2, LABEL[st]);
    if (!stationAction(st))              { failOrder("Cancelled"); return; }
    if (!waitUntil(arrived + cfg.stop))  { failOrder("Cancelled"); return; }
  }

  setStatus(S_MAKING, 95, "Returning home");
  if (!moveToStation(ST_HOME)) { failOrder(stopRequested ? "Cancelled" : stErr); return; }

  served++;
  prefs.begin("vpm", false); prefs.putUInt("served", served); prefs.end();
  lightGreen();
  gateOpen();
  busy = false;
  pickupSince = millis();
  setStatus(S_PICKUP, 100, "Ready - pick up");
  Serial.printf("======== ORDER DONE in %.1f s ========\n", (millis() - t0) / 1000.0);
}

// =============================== SETTINGS STORAGE ===========================
void applyLive() {
  debUs = cfg.deb; gapX10 = cfg.hgap;
  ring.setBrightness(cfg.bright); ring.fill(curColor); ring.show();
  if (!busy) { servosHome(); if (gateIsOpen) gateOpen(); else gateClose(); pumpsOff(); }
}
void saveCfg() {
  prefs.begin("vpm", false);
  for (int i = 0; i < NPARAMS; i++) prefs.putInt(PARAMS[i].key, *PARAMS[i].v);
  prefs.putBool("init", true);
  prefs.end();
}
void loadCfg() {
  prefs.begin("vpm", true);
  bool init = prefs.getBool("init", false);
  for (int i = 0; i < NPARAMS; i++) *PARAMS[i].v = prefs.getInt(PARAMS[i].key, *PARAMS[i].v);
  served = prefs.getUInt("served", 0);
  prefs.end();
  if (!init) {                                   // first run: import stations saved by the setup sketch
    prefs.begin("turntable", true);
    cfg.pav = prefs.getInt("pav", cfg.pav);   cfg.vada = prefs.getInt("vada", cfg.vada);
    cfg.sweet = prefs.getInt("sweet", cfg.sweet); cfg.hot = prefs.getInt("hot", cfg.hot);
    cfg.deliver = prefs.getInt("deliver", cfg.deliver);
    cfg.duty = prefs.getInt("duty", cfg.duty); cfg.lead = prefs.getInt("lead", cfg.lead);
    prefs.end();
    saveCfg();
  }
}
bool setParam(const String& key, int val) {
  for (int i = 0; i < NPARAMS; i++) {
    if (key == PARAMS[i].key) {
      int old = *PARAMS[i].v;
      *PARAMS[i].v = constrain(val, PARAMS[i].mn, PARAMS[i].mx);
      if (key == "freq" && old != *PARAMS[i].v) reattachMotorPwm();
      applyLive();
      return true;
    }
  }
  return false;
}
void printCfg() {
  Serial.println("---- settings ----");
  for (int i = 0; i < NPARAMS; i++) Serial.printf("  %-8s = %d\n", PARAMS[i].key, *PARAMS[i].v);
  Serial.printf("  pos = %s, served = %lu\n", homed ? String(wrapE(posEdges) * DEG_PER_EDGE, 1).c_str() : "not homed", (unsigned long)served);
}

// =============================== COMMANDS ===================================
/*
  Customer : O,<sweet>,<hot>,<top>   S (stop/cancel)   P (picked up)   C (clear error)
  Admin    : AUTH,<pin>  GET  SET,<key>,<val>  SAVE  DEFAULTS
             HOME  GO,<deg>  GOST,<station|home>  JOG,<+1|-1>  TEACH,<station|home>
             DROP,<pav|vada>  GATE,<0|1>  PUMP,<sweet|hot>  TEST
  Serial extras: start (= O,1,1,1)  s  list
*/
void runOp(bool (*fn)()) {        // wrapper for calibration moves: busy + status
  busy = true; stopRequested = false;
  int prevState = stState;
  setStatus(S_BUSY, 0, "Calibrating");
  bool ok = fn();
  busy = false;
  if (!ok && !stopRequested) reply("!! " + stErr);
  else if (stopRequested) reply("stopped");
  else reply(String("done - at ") + String(wrapE(posEdges) * DEG_PER_EDGE, 1) + " deg");
  setStatus(prevState == S_ERROR ? S_ERROR : (prevState == S_PICKUP ? S_PICKUP : S_READY), 0,
            prevState == S_PICKUP ? "Ready - pick up" : "Ready");
}
int opArg = 0;
bool opHome()  { return doHome() && moveTo(cfg.homep, cfg.lead); }   // find mark, then park at home position
bool opGo()    { return moveTo(opArg, cfg.lead); }
bool opJog()   { if (!ensureHomed()) return false; return jogStep(opArg); }
bool opDrop()  { return opArg == 0 ? dropServo(pavServo, cfg.pavL, cfg.pavD) : dropServo(vadaServo, cfg.vadaL, cfg.vadaD); }
bool opPump()  { return runPump(opArg == 0 ? RELAY_SWEET : RELAY_HOT, opArg == 0 ? cfg.sweetms : cfg.hotms); }

void handleCmd(String c, uint8_t src) {
  c.trim();
  c.replace(' ', ',');
  String parts[4]; int np = 0, from = 0;
  while (np < 4) {
    int k = c.indexOf(',', from);
    parts[np++] = (k < 0) ? c.substring(from) : c.substring(from, k);
    if (k < 0) break;
    from = k + 1;
  }
  String cmd = parts[0]; cmd.toUpperCase();
  bool admin = (src == 0) || bleAuthed;

  // ---------- customer ----------
  if (cmd == "O" || cmd == "START") {
    if (stState == S_ERROR) { reply("Clear the error first (C)"); return; }
    bool sw = (np > 1) ? parts[1].toInt() : 1, ho = (np > 2) ? parts[2].toInt() : 1, tp = (np > 3) ? parts[3].toInt() : 1;
    makeVadaPav(sw, ho, tp);
    return;
  }
  if (cmd == "S" || cmd == "STOP") { pumpsOff(); if (running) motorStop(); servosHome(); reply("stopped"); return; }
  if (cmd == "P") { if (stState == S_PICKUP) setStatus(S_READY, 0, "Ready"); return; }
  if (cmd == "C") { stErr = ""; lightGreen(); gateOpen(); servosHome(); setStatus(S_READY, 0, "Ready"); reply("error cleared"); return; }
  if (cmd == "AUTH") {
    bleAuthed = (parts[1] == ADMIN_PIN);
    reply(bleAuthed ? "admin unlocked" : "wrong PIN");
    pushStatus(true); if (bleAuthed) pushConfig();
    return;
  }

  // ---------- home check (allowed without PIN unless HOME_ADJUST_NEEDS_PIN) ----------
  bool homeCmd = (cmd == "HOME") || (cmd == "JOG") ||
                 ((cmd == "TEACH" || cmd == "GOST") && parts[1].equalsIgnoreCase("home"));
  if (homeCmd && !HOME_ADJUST_NEEDS_PIN) admin = true;

  // ---------- admin ----------
  if (!admin) { reply("Locked - unlock Machine settings with the PIN"); return; }
  if (cmd == "GET" || cmd == "LIST") { pushConfig(); printCfg(); return; }
  if (cmd == "SET")      { if (setParam(parts[1], parts[2].toInt())) { reply("set " + parts[1] + " = " + parts[2]); pushConfig(); } else reply("unknown key " + parts[1]); return; }
  if (cmd == "SAVE")     { saveCfg(); reply("settings saved"); pushConfig(); return; }
  if (cmd == "DEFAULTS") { int keepServed = served; cfg = DEFAULTS; served = keepServed; reattachMotorPwm(); applyLive(); saveCfg(); reply("defaults restored"); pushConfig(); return; }
  if (cmd == "HOME")     { runOp(opHome); return; }
  if (cmd == "GO")       { opArg = (int)lround(parts[1].toFloat() / DEG_PER_EDGE); runOp(opGo); return; }
  if (cmd == "GOST")     { int st = stationIndex(parts[1]); if (st < 0) { reply("stations: pav vada sweet hot deliver home"); return; }
                           opArg = stationEdges(st); runOp(opGo); return; }
  if (cmd == "JOG")      { opArg = parts[1].toInt() >= 0 ? 1 : -1; if (parts[1].toInt() == 0) opArg = 1; runOp(opJog); return; }
  if (cmd == "TEACH")    { int st = stationIndex(parts[1]);
                           if (st < 0) { reply("stations: pav vada sweet hot deliver home"); return; }
                           if (!homed) { reply("Press Home first"); return; }
                           *stationRef(st) = wrapE(posEdges); saveCfg();
                           reply(String("taught ") + ST_NAMES[st] + " = " + String(wrapE(posEdges) * DEG_PER_EDGE, 1) + " deg");
                           pushConfig(); return; }
  if (cmd == "DROP")     { String w = parts[1]; w.toLowerCase(); opArg = (w == "vada") ? 1 : 0; runOp(opDrop); return; }
  if (cmd == "GATE")     { if (parts[1].toInt()) { gateOpen(); lightGreen(); reply("gate open"); } else { gateClose(); lightRed(); reply("gate closed"); } return; }
  if (cmd == "PUMP")     { String w = parts[1]; w.toLowerCase(); opArg = (w == "hot") ? 1 : 0; runOp(opPump); return; }
  if (cmd == "TEST")     { stErr = ""; makeVadaPav(true, true, true); return; }
  reply("unknown: " + c);
}

// =============================== BLE ========================================
class SrvCb : public BLEServerCallbacks {
  void onConnect(BLEServer*) override { bleConnected = true; }
  void onDisconnect(BLEServer* s) override { bleConnected = false; bleAuthed = false; s->getAdvertising()->start(); }
};
class CmdCb : public BLECharacteristicCallbacks {
  void onWrite(BLECharacteristic* c) override {
    String v = String(c->getValue().c_str());
    pushCmd(v, 1);                       // handled in loop(), never inside the BLE task
  }
};
void setupBLE() {
  BLEDevice::init(BLE_NAME);
  BLEDevice::setMTU(247);
  BLEServer* srv = BLEDevice::createServer(); srv->setCallbacks(new SrvCb());
  BLEService* svcB = srv->createService(BLEUUID(BLE_SERVICE_UUID), 16);
  BLECharacteristic* cmd = svcB->createCharacteristic(BLE_CMD_UUID, BLECharacteristic::PROPERTY_WRITE | BLECharacteristic::PROPERTY_WRITE_NR);
  cmd->setCallbacks(new CmdCb());
  bleStatus = svcB->createCharacteristic(BLE_STATUS_UUID, BLECharacteristic::PROPERTY_READ | BLECharacteristic::PROPERTY_NOTIFY);
  bleStatus->addDescriptor(new BLE2902());
  bleConfig = svcB->createCharacteristic(BLE_CONFIG_UUID, BLECharacteristic::PROPERTY_READ | BLECharacteristic::PROPERTY_NOTIFY);
  bleConfig->addDescriptor(new BLE2902());
  svcB->start();
  BLEAdvertising* adv = BLEDevice::getAdvertising();
  adv->addServiceUUID(BLE_SERVICE_UUID);
  adv->setScanResponse(true);
  BLEDevice::startAdvertising();
}

// =============================== SETUP / LOOP ===============================
void setup() {
  Serial.begin(115200);
  cmdQ = xQueueCreate(10, sizeof(CmdMsg));
  loadCfg();

  // relays OFF before enabling outputs
  relay(RELAY_SWEET, false); relay(RELAY_HOT, false);
  pinMode(RELAY_SWEET, OUTPUT); pinMode(RELAY_HOT, OUTPUT);
  pumpsOff();

  ESP32PWM::allocateTimer(0); ESP32PWM::allocateTimer(1);
  ESP32PWM::allocateTimer(2); ESP32PWM::allocateTimer(3);
  pavServo.setPeriodHertz(50);  pavServo.attach(PAV_SERVO_PIN, 500, 2400);
  vadaServo.setPeriodHertz(50); vadaServo.attach(VADA_SERVO_PIN, 500, 2400);
  gateServo.setPeriodHertz(50); gateServo.attach(GATE_SERVO_PIN, 500, 2400);
  servosHome();
  gateClose();

  pinMode(IN1_PIN, OUTPUT); pinMode(IN2_PIN, OUTPUT);
  digitalWrite(IN1_PIN, LOW); digitalWrite(IN2_PIN, LOW);
  attachMotorPwm();

  pinMode(ENC_PIN, INPUT_PULLUP);
  attachInterrupt(digitalPinToInterrupt(ENC_PIN), onEdge, CHANGE);

  ring.begin();
  applyLive();
  lightBlue();

  setupBLE();
  Serial.printf("\nVADA PAV MACHINE  |  BLE \"%s\"  |  served %lu\n", BLE_NAME, (unsigned long)served);
  printCfg();
  pushConfig();

  if (HOME_ON_BOOT) {
    busy = true; lightRed(); setStatus(S_BUSY, 0, "Lining up turntable");
    bool ok = doHome() && moveTo(cfg.homep, cfg.lead);
    busy = false;
    if (!ok) { lightAmber(); setStatus(S_ERROR, 0, "Stopped"); return; }
  }
  lightGreen(); gateOpen();
  setStatus(S_READY, 0, "Ready");
  Serial.println("Ready. Serial: start | s | list | home | gost,pav | go,90 | jog,1 | teach,pav | set,stop,7000 | save");
}

void loop() {
  svc();
  if (stState == S_PICKUP && cfg.pickup > 0 && millis() - pickupSince > (uint32_t)cfg.pickup * 1000UL)
    setStatus(S_READY, 0, "Ready");
  delay(2);
}
