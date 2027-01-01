// Belfy Prototype 1 body code, brain on the laptop.
// Board: Raspberry Pi Pico 2 W, Arduino core "Raspberry Pi Pico/RP2040/RP2350" by Earle Philhower.
// Arduino IDE: Board "Raspberry Pi Pico 2W". Library: "VL53L1X" by Pololu.
//
// The body only does simple, fast things. The laptop does the thinking.
//   * Joins Wi-Fi. Open http://belfy.local (or the address it prints) for test buttons.
//   * Takes moves from the laptop at /cmd?go=...  and reports at /status.
//   * Flaps 4 servos with a fast push and a slow return, so the flaps make thrust.
//   * Reads 2 distance sensors and backs away from walls on its own, even with no Wi-Fi.
//   * "hello": chirps on the buzzer and does a happy wiggle (the laptop sends it when you call her).
//
// Safety rules (always on):
//   * Driving by hand: no message from the laptop for 0.5 s and the flaps stop.
//   * Wi-Fi drops, or a working distance sensor goes quiet, for 0.5 s: flaps stop in every mode.
//   * A broken reading counts as a wall right in front. Seeing nothing in range counts as open air.
//   * 60 s of flapping in any mode and she stops. The clock only starts over after 5 s of real rest.
//   * Something closer than STOP_MM: back away, whatever the laptop says.
//   * Wandering with one sensor: under SLOW_MM she backs straight up to CLEAR_MM, then turns in place until she sees OPEN_MM.
//     If the light blinds her while she backs up, she remembers the wall for BLIND_MS.
//   * No working front sensor: no wander.
//   * Low battery, or its check wire comes loose (if the divider on GP26 is wired): flaps stop until she's switched off.
//   * About 1 s after she stops the motors go limp, so STOP frees a jammed one.

#include <Arduino.h>
#include <WiFi.h>
#include <WebServer.h>
#include <LEAmDNS.h>
#include <Wire.h>
#include <Servo.h>
#include <VL53L1X.h>
#include "secrets.h"  // copy secrets.example.h to secrets.h and put your Wi-Fi in it

const char *PROGRAM_VERSION = "2026-12-30";

// ---------- Pins (see ../../wiring.md) ----------
const int SERVO_PIN[4] = {10, 11, 12, 13};  // GP10 front-left, GP11 front-right, GP12 rear-left, GP13 rear-right
const int TOF_XSHUT[2] = {6, 7};            // GP6 forward sensor, GP7 angled sensor
const int TOF_ANGLED_SIDE = -1;             // -1 if the angled sensor points left, +1 if right
const uint8_t TOF_ADDR[2] = {0x30, 0x31};
const int I2C_SDA = 4, I2C_SCL = 5;         // GP4, GP5
const int BUZZER_PIN = 15;                  // GP15
const int BATT_PIN = 26;                    // GP26, optional 100k/100k divider from battery +

// ---------- Tuning (change these on the bench) ----------
int SERVO_CENTER_US[4] = {1500, 1500, 1500, 1500};  // "flap straight out"
int SERVO_DIR[4] = {+1, -1, +1, -1};                // flip one if that flap pushes the wrong way
const int SERVO_SWING_US = 400;      // swing each side of center (about 40 degrees)
const float FLAP_HZ = 1.2f;          // flaps per second
const float POWER_SHARE = 0.25f;     // share of each flap spent on the fast push
const float REAR_LAG = 0.25f;        // rear flaps lag the front by this share of a flap
const float RAMP_PER_S = 1.5f;       // how fast power changes, so nothing jerks

const int STOP_MM = 450;             // closer than this: back away
const int SLOW_MM = 900;             // closer than this: slow down and steer away
const int CLEAR_MM = 1050;
const int OPEN_MM = 1200;
const uint32_t ESCAPE_MS = 1200;
const uint32_t SURE_MS = 100;
const uint32_t BLIND_MS = 10000;
const uint32_t QUIET_MS = 500;
const uint32_t FLIGHT_MS = 60000;
const uint32_t REST_MS = 5000;
const uint32_t HELLO_MS = 2500;
const uint32_t LIMP_MS = 1000;
const uint32_t MOTOR_WAKE_MS = 125;
const float WANDER_SPEED = 0.6f;
const float LOW_BATT_V = 3.45f;
const float BATT_MIN_V = 2.5f;
const float BATT_MAX_V = 5.5f;

// ---------- State ----------
enum Mode { IDLE, HELLO, WANDER, MANUAL };
const char *MODE_NAME[] = {"idle", "hello", "wander", "manual"};

Mode mode = IDLE;
float wishForward = 0, wishTurn = 0;
uint32_t modeSince = 0, lastHeard = 0, lastWifi = 0;
uint32_t flownMs = 0, restSince = 0;
bool helloInWander = false;
const char *why = "";

int distMm[2] = {9999, 9999};
bool tofOk[2] = {false, false};
uint32_t tofSeen[2] = {0, 0};
float battV = 0;
int battBad = 0;
const char *battStop = nullptr;
float powerL = 0, powerR = 0;
uint32_t lastFlap = 0, lastWake = 0;
uint32_t escapeUntil = 0, clearSeen = 0, wallSeen = 0;
int escapeTurn = 1, wanderTurn = 1;

Servo servo[4];
VL53L1X tof[2];
WebServer server(80);

void setMode(Mode m, float fwd = 0, float turn = 0) {
  uint32_t now = millis();
  if (m != mode) modeSince = now;
  mode = m;
  wishForward = constrain(fwd, -1.0f, 1.0f);
  wishTurn = constrain(turn, -1.0f, 1.0f);
  lastHeard = now;
  if (m != IDLE) why = "";
}

void stopFor(const char *reason) {
  if (mode == IDLE) return;
  setMode(IDLE);
  why = reason;
}

bool wandering() { return mode == WANDER || (mode == HELLO && helloInWander); }

// ---------- Chirp ----------
const uint16_t CHIRP_HZ[] = {1800, 2400, 2700, 0};
const uint16_t CHIRP_MS[] = {40, 40, 60, 0};
const int CHIRP_POWER = 100;
int chirpStep = -1;
uint32_t chirpNext = 0;

void chirpStart() { chirpStep = 0; chirpNext = millis(); }

void chirpUpdate(uint32_t now) {
  if (chirpStep < 0 || now < chirpNext) return;
  if (CHIRP_HZ[chirpStep] == 0) { analogWrite(BUZZER_PIN, 0); chirpStep = -1; return; }
  analogWriteFreq(CHIRP_HZ[chirpStep]);
  analogWrite(BUZZER_PIN, CHIRP_POWER);
  chirpNext = now + CHIRP_MS[chirpStep];
  chirpStep++;
}

// ---------- Servos ----------
void servoWriteUs(int i, int us) { servo[i].writeMicroseconds(constrain(us, 900, 2100)); }

bool flapping() { return fabsf(powerL) >= 0.02f || fabsf(powerR) >= 0.02f; }

void wakeNextMotor(uint32_t now) {
  if (now - lastWake < MOTOR_WAKE_MS) return;
  for (int i = 0; i < 4; i++) {
    if (servo[i].attached()) continue;
    servo[i].attach(SERVO_PIN[i], 900, 2100);
    lastWake = now;
    return;
  }
}

// One flap stroke shape, phase 0..1, returns -1..+1. Fast push, slow return: that makes thrust.
float stroke(float phase) {
  phase -= floorf(phase);
  if (phase < POWER_SHARE) return 1.0f - 2.0f * phase / POWER_SHARE;
  return -1.0f + 2.0f * (phase - POWER_SHARE) / (1.0f - POWER_SHARE);
}

void flap(float left, float right, float phase) {
  float side[4] = {left, right, left, right};
  float lag[4] = {0, 0, REAR_LAG, REAR_LAG};
  for (int i = 0; i < 4; i++) {
    float s = stroke(phase - lag[i]);
    if (side[i] < 0) s = -s;  // swap fast and slow halves: thrust backwards
    servoWriteUs(i, SERVO_CENTER_US[i] + (int)(SERVO_DIR[i] * fabsf(side[i]) * SERVO_SWING_US * s));
  }
}

// ---------- Distance sensors ----------
void tofBegin() {
  for (int i = 0; i < 2; i++) { pinMode(TOF_XSHUT[i], OUTPUT); digitalWrite(TOF_XSHUT[i], LOW); }
  delay(10);
  for (int i = 0; i < 2; i++) {
    pinMode(TOF_XSHUT[i], INPUT);  // the sensor board's own pull-up wakes it
    delay(10);
    tof[i].setBus(&Wire);
    tof[i].setTimeout(100);
    if (!tof[i].init()) { Serial.printf("Distance sensor %d not found. Check its wires.\n", i); continue; }
    tof[i].setAddress(TOF_ADDR[i]);
    tof[i].setDistanceMode(VL53L1X::Medium);
    tof[i].setMeasurementTimingBudget(33000);
    tof[i].startContinuous(40);
    tofOk[i] = true;
  }
}

void tofRead(uint32_t now) {
  for (int i = 0; i < 2; i++) {
    if (!tofOk[i] || !tof[i].dataReady()) continue;
    int mm = tof[i].read(false);
    switch (tof[i].ranging_data.range_status) {
      case VL53L1X::SynchronizationInt: continue;
      case VL53L1X::RangeValid:
      case VL53L1X::RangeValidMinRangeClipped:
      case VL53L1X::RangeValidNoWrapCheckFail: distMm[i] = mm; break;
      case VL53L1X::SigmaFail:
      case VL53L1X::SignalFail:
      case VL53L1X::OutOfBoundsFail:
      case VL53L1X::WrapTargetFail: distMm[i] = 9999; break;
      default: distMm[i] = 0;
    }
    if (distMm[i] > 0) tofSeen[i] = now;
  }
}

bool tofQuiet(int i, uint32_t now) { return tofOk[i] && now - tofSeen[i] > QUIET_MS; }

// ---------- Battery ----------
void battRead() {
  float v = analogRead(BATT_PIN) * 3.3f / 4095.0f * 2.0f;  // the divider halves it
  bool sane = v > BATT_MIN_V && v < BATT_MAX_V;
  if (battV == 0 && !sane) return;
  if (sane) battV = battV == 0 ? v : battV * 0.9f + v * 0.1f;
  bool flat = battV < LOW_BATT_V;
  if (!sane || (flat && v < LOW_BATT_V)) battBad++;
  else if (!flat) battBad = 0;
  if (battBad < 2) return;
  battStop = sane ? "battery is flat, switch her off and charge it" : "battery check wire came loose, switch her off";
  if (!sane) battV = 0;
}

// ---------- Web ----------
void handleCmd() {
  String go = server.arg("go");
  float speed = server.hasArg("speed") ? server.arg("speed").toFloat() : 0.6f;
  float x = server.hasArg("x") ? server.arg("x").toFloat() : 0.0f;
  if (go == "stop") stopFor("told to stop");
  else if (go == "hello") {
    helloInWander = wandering();
    setMode(HELLO);
    chirpStart();
  }
  else if (go == "chirp") chirpStart();
  else if (go == "wander") {
    if (!wandering()) wanderTurn = random(2) ? 1 : -1;
    setMode(WANDER, WANDER_SPEED, 0);
  }
  else if (go == "forward") setMode(MANUAL, speed, x);
  else if (go == "back") setMode(MANUAL, -speed, 0);
  else if (go == "left") setMode(MANUAL, 0, -speed);
  else if (go == "right") setMode(MANUAL, 0, speed);
  else if (go == "ping") lastHeard = millis();
  else { server.send(400, "text/plain", "unknown go"); return; }
  server.sendHeader("Access-Control-Allow-Origin", "*");
  server.send(200, "text/plain", "ok");
}

void handleStatus() {
  uint32_t now = millis();
  char out[384];
  snprintf(out, sizeof(out),
           "{\"mode\":\"%s\",\"forward_mm\":%d,\"angled_mm\":%d,\"tof_ok\":[%d,%d],\"battery_v\":%.2f,"
           "\"power_left\":%.2f,\"power_right\":%.2f,\"escaping\":%s,\"rssi\":%d,\"uptime_s\":%lu,"
           "\"why\":\"%s\",\"version\":\"%s\"}",
           MODE_NAME[mode], distMm[0], distMm[1], tofOk[0] && !tofQuiet(0, now),
           tofOk[1] && !tofQuiet(1, now), battV,
           powerL, powerR, now < escapeUntil ? "true" : "false", (int)WiFi.RSSI(),
           (unsigned long)(now / 1000), battStop ? battStop : why, PROGRAM_VERSION);
  server.sendHeader("Access-Control-Allow-Origin", "*");
  server.send(200, "application/json", out);
}

void handleIndex() {
  static const char page[] =
      "<!doctype html><meta name=viewport content='width=device-width'><title>Belfy</title>"
      "<body style='font-family:sans-serif;text-align:center'><h2>Belfy</h2><pre id=s></pre><p>"
      "<button onclick=go('hello')>hello</button> <button onclick=go('wander')>wander</button> "
      "<button onclick=go('forward')>forward</button> <button onclick=go('left')>left</button> "
      "<button onclick=go('right')>right</button> <button onclick=go('back')>back</button> "
      "<button onclick=go('stop')>STOP</button></p>"
      "<script>function go(g){fetch('/cmd?go='+g)}"
      "setInterval(()=>fetch('/status').then(r=>r.text()).then(t=>s.textContent=t),500)</script>";
  server.send(200, "text/html", page);
}

// ---------- Deciding the move ----------
void decide(uint32_t now, float &left, float &right) {
  float fwd = 0, turn = 0;
  switch (mode) {
    case IDLE: break;
    case HELLO: fwd = 0.2f; turn = ((now - modeSince) / 400) % 2 ? 0.7f : -0.7f; break;  // happy wiggle
    case WANDER:
    case MANUAL: fwd = wishForward; turn = wishTurn; break;
  }
  int front = distMm[0], angled = distMm[1];
  int nearest = min(front, angled);
  bool oneEyedWander = !tofOk[1] && wandering();
  if (front >= SLOW_MM) clearSeen = now;
  bool tooClose = oneEyedWander ? now - clearSeen > SURE_MS : nearest < STOP_MM;
  if (mode != IDLE) {
    if (tooClose && now >= escapeUntil) {
      escapeUntil = now + ESCAPE_MS;
      escapeTurn = angled < front ? -TOF_ANGLED_SIDE : oneEyedWander ? wanderTurn : (random(2) ? 1 : -1);
    }
    if (now < escapeUntil) {
      fwd = -0.6f;
      turn = 0.5f * escapeTurn;
      if (oneEyedWander) {
        if (front < CLEAR_MM) wallSeen = now;
        else if (front < 9999) wallSeen = now - BLIND_MS;
        bool backing = now - wallSeen < BLIND_MS;
        if (backing || front < OPEN_MM) escapeUntil = now + ESCAPE_MS;
        fwd = backing ? -1.0f : 0;
        turn = backing ? 0 : 0.6f * wanderTurn;
      }
    } else if (fwd > 0 && nearest < SLOW_MM) {
      fwd *= 0.3f;
      turn += angled < front ? -0.4f * TOF_ANGLED_SIDE : 0.4f;
    }
    if (!tofOk[0] && fwd > 0) fwd = min(fwd, 0.3f);  // blind in front: crawl
  }
  turn = constrain(turn, -1.0f, 1.0f);
  left = constrain(fwd + turn, -1.0f, 1.0f);   // turning right: left side pushes harder
  right = constrain(fwd - turn, -1.0f, 1.0f);
}

// ---------- Main ----------
void setup() {
  Serial.begin(115200);
  for (int i = 0; i < 4; i++) {
    servo[i].attach(SERVO_PIN[i], 900, 2100);
    servoWriteUs(i, SERVO_CENTER_US[i]);
    delay(MOTOR_WAKE_MS);
  }
  pinMode(BUZZER_PIN, OUTPUT_2MA);
  analogWriteRange(1000);
  pinMode(LED_BUILTIN, OUTPUT);
  analogReadResolution(12);
  Wire.setSDA(I2C_SDA);
  Wire.setSCL(I2C_SCL);
  Wire.begin();
  Wire.setClock(400000);
  tofBegin();

  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_NAME, WIFI_PASSWORD);
  Serial.print("Joining Wi-Fi");
  for (int i = 0; i < 40 && WiFi.status() != WL_CONNECTED; i++) { delay(250); Serial.print("."); }
  Serial.println();
  if (WiFi.status() == WL_CONNECTED) {
    MDNS.begin("belfy");
    server.on("/", handleIndex);
    server.on("/cmd", handleCmd);
    server.on("/status", handleStatus);
    server.begin();
    Serial.printf("Belfy is at http://belfy.local or http://%s\n", WiFi.localIP().toString().c_str());
    digitalWrite(LED_BUILTIN, HIGH);  // light on = on Wi-Fi
  } else {
    Serial.println("No Wi-Fi. Check secrets.h. She still avoids walls.");
  }
  chirpStart();  // "I'm awake"
}

void loop() {
  static uint32_t last = millis(), lastBatt = 0, lastPrint = 0;
  static float phase = 0;

  bool wasUp = mode != IDLE || flapping();
  server.handleClient();
  MDNS.update();
  uint32_t now = millis();
  uint32_t ms = now - last;
  float dt = ms / 1000.0f;
  last = now;
  tofRead(now);
  chirpUpdate(now);
  if (now - lastBatt > 500) { battRead(); lastBatt = now; }

  if (wasUp) flownMs += ms;
  if (wasUp || mode != IDLE) restSince = now;
  else if (now - restSince > REST_MS) flownMs = 0;

  if (WiFi.status() == WL_CONNECTED) lastWifi = now;
  if (mode == HELLO && now - modeSince > HELLO_MS) {
    if (helloInWander) setMode(WANDER, WANDER_SPEED, 0);
    else stopFor("hello is done");
  }
  if (battStop) stopFor(battStop);
  if (now - lastWifi > QUIET_MS) stopFor("no Wi-Fi");
  if (tofQuiet(0, now)) stopFor("front sensor went quiet");
  if (tofQuiet(1, now)) stopFor("angled sensor went quiet");
  if (mode == WANDER && !tofOk[0]) stopFor("no front sensor, so no wander");
  if (mode == MANUAL && now - lastHeard > QUIET_MS) stopFor("the laptop went quiet");
  if (flownMs > FLIGHT_MS) stopFor("60 seconds are up, let her rest for 5");

  float wantL, wantR;
  decide(now, wantL, wantR);
  float step = RAMP_PER_S * dt;
  powerL += constrain(wantL - powerL, -step, step);
  powerR += constrain(wantR - powerR, -step, step);

  phase += FLAP_HZ * dt;
  if (phase > 1000) phase -= 1000;
  if (flapping()) {
    lastFlap = now;
    wakeNextMotor(now);
    flap(powerL, powerR, phase);
  } else if (now - lastFlap < LIMP_MS) {
    for (int i = 0; i < 4; i++) servoWriteUs(i, SERVO_CENTER_US[i]);  // rest flat, drift down slowly
  } else {
    for (int i = 0; i < 4; i++) servo[i].detach();
  }

  if (now - lastPrint > 1000) {
    lastPrint = now;
    Serial.printf("%s  front %d  angled %d mm  bat %.2fV  power %.2f/%.2f\n", MODE_NAME[mode],
                  distMm[0], distMm[1], battV, powerL, powerR);
  }
  delay(10);
}
