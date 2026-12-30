/*
  TURNTABLE STATION SETUP — go to custom angles + save stop positions
  Motor : ENA -> GPIO 2 (jumper OFF), IN1 -> GPIO 22, IN2 -> GPIO 21
  Sensor: FC-33 DO -> GPIO 19, VCC -> 3V3, GND -> GND
  Drum  : 1 edge = 2.5 deg, 144 edges per turn, missing window = HOME

  Serial Monitor 115200, "Newline". Commands:
    home            run forward until HOME is found (do this first)
    go 90           go to 90 degrees (any angle 0-359.9, snaps to 2.5 deg steps)
    go pav          go to a saved station (pav, vada, sweet, hot, deliver)
    j  / jb         jog one step (2.5 deg) forward / back
    save pav        save the CURRENT position as a station
    list            show all saved stations
    pos             show current position
    lead 2          stop this many edges early (fixes overshoot)
    duty 85         set motor speed for moves
    s               stop
*/
#include <Preferences.h>

// ===== pins & settings =====
#define ENA_PIN      2
#define IN1_PIN      22
#define IN2_PIN      21
#define ENC_PIN      19
#define PWM_FREQ     1000
#define PWM_RES      8
#define KICK_DUTY    200
#define KICK_MS      120
#define EDGES_REV    144
#define DEG_PER_EDGE 2.5
#define DEBOUNCE_US  1500
#define MOVE_TIMEOUT 20000      // ms, safety stop
// ===========================

#if ESP_ARDUINO_VERSION_MAJOR >= 3
  void pwmSetup()      { ledcAttach(ENA_PIN, PWM_FREQ, PWM_RES); }
  void pwmWrite(int d) { ledcWrite(ENA_PIN, d); }
#else
  void pwmSetup()      { ledcSetup(0, PWM_FREQ, PWM_RES); ledcAttachPin(ENA_PIN, 0); }
  void pwmWrite(int d) { ledcWrite(0, d); }
#endif

Preferences prefs;
int runDuty = 85;
int stopLead = 2;               // edges early to cut power (tune with 'lead')

const char* ST_NAMES[] = { "pav", "vada", "sweet", "hot", "deliver" };
const int   ST_COUNT   = 5;
int stations[ST_COUNT];         // in edges, -1 = not set

// ---------- encoder ISR ----------
volatile uint32_t edgeCount = 0, lastEdgeUs = 0, avgGapUs = 0;
volatile bool homeFlag = false;
void IRAM_ATTR onEdge() {
  uint32_t now = micros(), gap = now - lastEdgeUs;
  if (gap < DEBOUNCE_US) return;
  lastEdgeUs = now;
  edgeCount++;
  if (avgGapUs > 0 && gap > avgGapUs * 2.2) homeFlag = true;
  else avgGapUs = (avgGapUs == 0) ? gap : (avgGapUs * 7 + gap) / 8;
}

// ---------- position ----------
int32_t posEdges = 0;  bool homed = false;
uint32_t prevEdgeCount = 0;
bool running = false, fwd = true;  uint32_t runSince = 0;

int wrap(int32_t e) { return ((e % EDGES_REV) + EDGES_REV) % EDGES_REV; }

void updatePos() {
  uint32_t ec = edgeCount;
  int32_t d = ec - prevEdgeCount;
  if (d) { posEdges += fwd ? d : -d; prevEdgeCount = ec; }
  if (homeFlag) {
    homeFlag = false;
    // trust HOME only when moving FORWARD at steady speed
    if (running && fwd && millis() - runSince > 800) {
      if (homed) Serial.printf("   (HOME check: drift was %d edges)\n", wrap(posEdges) > 72 ? wrap(posEdges) - EDGES_REV : wrap(posEdges));
      posEdges = 0; homed = true;
    }
  }
}

// ---------- motor ----------
void setDir(bool f) { fwd = f; digitalWrite(IN1_PIN, f ? HIGH : LOW); digitalWrite(IN2_PIN, f ? LOW : HIGH); }
void motorRun(bool f) {
  setDir(f); avgGapUs = 0;
  pwmWrite(KICK_DUTY); delay(KICK_MS); pwmWrite(runDuty);
  running = true; runSince = millis();
}
void motorStop() {
  digitalWrite(IN1_PIN, HIGH); digitalWrite(IN2_PIN, HIGH);   // brake
  pwmWrite(255);
  uint32_t t = millis(); while (millis() - t < 150) updatePos();
  pwmWrite(0); digitalWrite(IN1_PIN, LOW); digitalWrite(IN2_PIN, LOW);
  t = millis(); while (millis() - t < 250) updatePos();         // count any coasting
  running = false;
}

void printPos() {
  int p = wrap(posEdges);
  Serial.printf("pos = %d edges = %.1f deg%s\n", p, p * DEG_PER_EDGE, homed ? "" : "  [NOT HOMED - type home]");
}

// ---------- homing ----------
void doHome() {
  Serial.println(">> Homing (forward)...");
  homed = false;
  motorRun(true);
  uint32_t t = millis();
  while (!homed && millis() - t < MOVE_TIMEOUT) updatePos();
  motorStop();
  if (homed) { Serial.print(">> HOME found. "); printPos(); }
  else Serial.println(">> HOME NOT found - check sensor / drum");
}

// ---------- go to a target (in edges) ----------
void moveTo(int target) {
  if (!homed) { Serial.println("Not homed. Type: home"); return; }
  target = wrap(target);
  int p = wrap(posEdges);
  int fwdDist = wrap(target - p);
  if (fwdDist == 0) { Serial.println("Already there."); return; }
  bool goFwd = fwdDist <= EDGES_REV / 2;          // shortest way
  int dist = goFwd ? fwdDist : EDGES_REV - fwdDist;

  Serial.printf(">> Going to %.1f deg (%d edges %s)\n", target * DEG_PER_EDGE, dist, goFwd ? "FWD" : "REV");
  motorRun(goFwd);
  uint32_t t = millis();
  while (millis() - t < MOVE_TIMEOUT) {
    updatePos();
    int rem = goFwd ? wrap(target - wrap(posEdges)) : wrap(wrap(posEdges) - target);
    if (rem <= stopLead || rem > EDGES_REV / 2) break;   // close enough, or just passed it
  }
  motorStop();
  int err = wrap(posEdges) - target;
  if (err > 72) err -= EDGES_REV; if (err < -72) err += EDGES_REV;
  Serial.printf(">> Stopped. ");
  printPos();
  Serial.printf("   error = %d edges (%.1f deg)%s\n", err, err * DEG_PER_EDGE,
                abs(err) > 1 ? "  -> adjust with 'lead'" : "  OK");
}

void jog(bool f) {
  if (!homed) { Serial.println("Not homed. Type: home"); return; }
  int target = wrap(posEdges + (f ? 1 : -1));
  int save = stopLead; stopLead = 0;
  moveTo(target);
  stopLead = save;
}

// ---------- stations ----------
int stationIndex(String n) { for (int i = 0; i < ST_COUNT; i++) if (n == ST_NAMES[i]) return i; return -1; }
void loadStations() {
  prefs.begin("turntable", true);
  for (int i = 0; i < ST_COUNT; i++) stations[i] = prefs.getInt(ST_NAMES[i], -1);
  stopLead = prefs.getInt("lead", 2);
  runDuty  = prefs.getInt("duty", 85);
  prefs.end();
}
void saveInt(const char* k, int v) { prefs.begin("turntable", false); prefs.putInt(k, v); prefs.end(); }
void listStations() {
  Serial.println("---- saved stations ----");
  for (int i = 0; i < ST_COUNT; i++) {
    if (stations[i] < 0) Serial.printf("  %-8s : not set\n", ST_NAMES[i]);
    else Serial.printf("  %-8s : %3d edges = %6.1f deg\n", ST_NAMES[i], stations[i], stations[i] * DEG_PER_EDGE);
  }
  Serial.printf("  lead = %d, duty = %d\n", stopLead, runDuty);
}

void setup() {
  Serial.begin(115200);
  pinMode(IN1_PIN, OUTPUT); pinMode(IN2_PIN, OUTPUT);
  pwmSetup(); pwmWrite(0); digitalWrite(IN1_PIN, LOW); digitalWrite(IN2_PIN, LOW);
  pinMode(ENC_PIN, INPUT_PULLUP);
  attachInterrupt(digitalPinToInterrupt(ENC_PIN), onEdge, CHANGE);
  loadStations();
  delay(300);
  Serial.println("\nTurntable station setup ready. Type: home");
  listStations();
}

void loop() {
  updatePos();
  if (!Serial.available()) return;
  String c = Serial.readStringUntil('\n'); c.trim(); c.toLowerCase();
  if (c.length() == 0) return;

  if (c == "home")            doHome();
  else if (c == "s")          { motorStop(); printPos(); }
  else if (c == "pos")        printPos();
  else if (c == "list")       listStations();
  else if (c == "j")          jog(true);
  else if (c == "jb")         jog(false);
  else if (c.startsWith("go ")) {
    String a = c.substring(3); a.trim();
    int si = stationIndex(a);
    if (si >= 0) {
      if (stations[si] < 0) Serial.println("That station is not saved yet.");
      else moveTo(stations[si]);
    } else {
      float deg = a.toFloat();
      moveTo((int)lround(deg / DEG_PER_EDGE));
    }
  }
  else if (c.startsWith("save ")) {
    String n = c.substring(5); n.trim();
    int si = stationIndex(n);
    if (si < 0) Serial.println("Names: pav vada sweet hot deliver");
    else if (!homed) Serial.println("Not homed. Type: home");
    else { stations[si] = wrap(posEdges); saveInt(ST_NAMES[si], stations[si]);
           Serial.printf("Saved %s = %.1f deg\n", ST_NAMES[si], stations[si] * DEG_PER_EDGE); }
  }
  else if (c.startsWith("lead ")) { stopLead = constrain(c.substring(5).toInt(), 0, 10); saveInt("lead", stopLead); Serial.printf("lead = %d\n", stopLead); }
  else if (c.startsWith("duty ")) { runDuty  = constrain(c.substring(5).toInt(), 40, 255); saveInt("duty", runDuty); Serial.printf("duty = %d\n", runDuty); }
  else Serial.println("Commands: home | go 90 | go pav | j | jb | save pav | list | pos | lead 2 | duty 85 | s");
}