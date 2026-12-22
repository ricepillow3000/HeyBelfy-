// Belfy Prototype 1 flight rig firmware.
// Board: Seeed XIAO ESP32-S3 Sense, Arduino core esp32 3.x.
// Arduino IDE settings: Board "XIAO_ESP32S3", PSRAM "OPI PSRAM".
// Library: "VL53L1X" by Pololu.
//
// What it does:
//   * Streams the camera at http://<ip>:81/stream (open it in a browser).
//   * Takes moves from the laptop at http://<ip>/cmd?go=...  and reports at /status.
//   * Flaps 4 servos with a fast push and a slow return, so the flaps make thrust.
//   * Reads 3 VL53L1X distance sensors and backs away from walls on its own.
//   * Listens to the mic. A clap or a loud "Hey Belfy" starts a slow spin (search).
//     The laptop finds a face on the stream and tells Belfy to stop and come closer.
//   * Chirps back on a tiny piezo buzzer when she hears you, so you know she heard.
//
// Safety rules (always on, the laptop can't turn them off):
//   * No message from the laptop for 1.5 s while it is steering: flaps stop.
//   * Search gives up after 20 s.
//   * Something closer than STOP_MM in front: back away, whatever the laptop says.
//   * Low battery (if the divider on D2 is wired): flaps stop.

#include <Arduino.h>
#include <WiFi.h>
#include <Wire.h>
#include <ESP_I2S.h>
#include <VL53L1X.h>
#include "esp_camera.h"
#include "esp_http_server.h"
#include "secrets.h"  // copy secrets.example.h to secrets.h and put your Wi-Fi in it

// ---------- Pins (see ../../wiring.md) ----------
const int SERVO_PIN[4] = {D0, D1, D8, D9};  // front-left, front-right, rear-left, rear-right
const int SERVO_CH[4] = {4, 5, 6, 7};       // LEDC channels 4-7 (the camera clock uses channel 0)
const int TOF_XSHUT[3] = {D3, D10, D7};     // left, center, right
const uint8_t TOF_ADDR[3] = {0x30, 0x31, 0x32};
const int I2C_SDA = D4, I2C_SCL = D5;
const int BATT_PIN = D2;  // optional 100k/100k divider from battery +
const int MIC_CLK = 42, MIC_DATA = 41;
const int BUZZER_PIN = D6;  // passive piezo, other leg to GND
const int BUZZER_CH = 2;    // LEDC channel 2 runs on its own timer, apart from servos and camera

// ---------- Tuning (change these on the bench) ----------
// Servo trim: pulse width in microseconds for "flap straight out". 1500 is the middle.
int SERVO_CENTER_US[4] = {1500, 1500, 1500, 1500};
// +1 or -1. Flip one if that flap pushes the wrong way (the right side is usually mirrored).
int SERVO_DIR[4] = {+1, -1, +1, -1};
const int SERVO_SWING_US = 400;        // full swing each side of center (about 40 degrees)
const float FLAP_HZ = 1.2f;            // flaps per second
const float POWER_SHARE = 0.35f;       // share of each flap spent on the fast push
const float REAR_LAG = 0.25f;          // rear flaps lag the front by this share of a flap
const float RAMP_PER_S = 1.5f;         // how fast power changes, so nothing jerks

const int STOP_MM = 450;               // closer than this in front: back away
const int SLOW_MM = 900;               // closer than this: slow down and steer to the open side
const int SIDE_MM = 350;               // side sensor closer than this: steer away
const uint32_t ESCAPE_MS = 1200;       // how long to back away
const uint32_t HEARTBEAT_MS = 1500;    // laptop must talk this often while steering
const uint32_t SEARCH_MS = 20000;      // give up the spin after this
const float LOW_BATT_V = 3.45f;

const float CLAP_RATIO = 6.0f;         // a clap is this many times louder than the room
const float CLAP_MIN_RMS = 1500.0f;    // and at least this loud
const uint32_t CLAP_GAP_MS = 1500;

// ---------- Shared state ----------
enum Mode { IDLE, SEARCH, APPROACH, MANUAL };
const char *MODE_NAME[] = {"idle", "search", "approach", "manual"};

struct Wish {          // what the laptop (or the mic) asked for
  Mode mode = IDLE;
  float forward = 0;   // -1 back .. +1 forward
  float turn = 0;      // -1 left .. +1 right
  uint32_t since = 0;  // when the mode started
  uint32_t heard = 0;  // last message time
};
Wish wish;
portMUX_TYPE wishLock = portMUX_INITIALIZER_UNLOCKED;

volatile int distMm[3] = {9999, 9999, 9999};
bool tofOk[3] = {false, false, false};
volatile uint32_t claps = 0;
volatile float roomRms = 0;
float battV = 0;
bool battWired = false;
float powerL = 0, powerR = 0;  // smoothed side power, -1 .. +1
uint32_t escapeUntil = 0;
int escapeTurn = 1;

volatile bool chirpWanted = false;

VL53L1X tof[3];
I2SClass mic;

void setWish(Mode m, float fwd, float turn) {
  portENTER_CRITICAL(&wishLock);
  uint32_t now = millis();
  if (wish.mode != m) wish.since = now;
  wish.mode = m;
  wish.forward = constrain(fwd, -1.0f, 1.0f);
  wish.turn = constrain(turn, -1.0f, 1.0f);
  wish.heard = now;
  portEXIT_CRITICAL(&wishLock);
}

Wish readWish() {
  portENTER_CRITICAL(&wishLock);
  Wish w = wish;
  portEXIT_CRITICAL(&wishLock);
  return w;
}

// ---------- Servos ----------
void servoWriteUs(int i, int us) {
  us = constrain(us, 900, 2100);
  ledcWrite(SERVO_PIN[i], (uint32_t)us * 16384UL / 20000UL);  // 14-bit duty at 50 Hz
}

void servosBegin() {
  for (int i = 0; i < 4; i++) {
    ledcAttachChannel(SERVO_PIN[i], 50, 14, SERVO_CH[i]);
    servoWriteUs(i, SERVO_CENTER_US[i]);
  }
}

// One flap stroke shape. phase 0..1. Returns -1..+1.
// Fast push from +1 to -1, then a slow return. That difference is what makes thrust.
float stroke(float phase) {
  phase -= floorf(phase);
  if (phase < POWER_SHARE) return 1.0f - 2.0f * phase / POWER_SHARE;
  return -1.0f + 2.0f * (phase - POWER_SHARE) / (1.0f - POWER_SHARE);
}

void flap(float left, float right, float phase) {
  // left/right: -1..+1. Sign picks push direction, size picks swing.
  float side[4] = {left, right, left, right};
  float lag[4] = {0, 0, REAR_LAG, REAR_LAG};
  for (int i = 0; i < 4; i++) {
    float p = side[i];
    float s = stroke(phase - lag[i]);
    if (p < 0) s = -s;  // flipping the shape swaps the fast and slow halves: thrust backwards
    int us = SERVO_CENTER_US[i] + (int)(SERVO_DIR[i] * fabsf(p) * SERVO_SWING_US * s);
    servoWriteUs(i, us);
  }
}

// ---------- Chirp ("I heard you") ----------
// A rising three-note chirp, played from loop() without stopping the flaps.
const uint16_t CHIRP_HZ[] = {1800, 2400, 3200, 0};
const uint16_t CHIRP_MS[] = {70, 70, 120, 0};
int chirpStep = -1;
uint32_t chirpNext = 0;

void chirpUpdate(uint32_t now) {
  if (chirpWanted && chirpStep < 0) { chirpWanted = false; chirpStep = 0; chirpNext = now; }
  if (chirpStep < 0 || now < chirpNext) return;
  ledcWriteTone(BUZZER_PIN, CHIRP_HZ[chirpStep]);
  if (CHIRP_HZ[chirpStep] == 0) { chirpStep = -1; return; }
  chirpNext = now + CHIRP_MS[chirpStep];
  chirpStep++;
}

// ---------- Distance sensors ----------
void tofBegin() {
  for (int i = 0; i < 3; i++) {
    pinMode(TOF_XSHUT[i], OUTPUT);
    digitalWrite(TOF_XSHUT[i], LOW);  // all off
  }
  delay(10);
  for (int i = 0; i < 3; i++) {
    pinMode(TOF_XSHUT[i], INPUT);  // let the board's pull-up wake this one (don't drive it high)
    delay(10);
    tof[i].setBus(&Wire);
    tof[i].setTimeout(100);
    if (!tof[i].init()) {
      Serial.printf("ToF %d not found. Check its wires.\n", i);
      continue;
    }
    tof[i].setAddress(TOF_ADDR[i]);
    tof[i].setDistanceMode(VL53L1X::Medium);  // up to about 2.9 m, steadier in room light
    tof[i].setMeasurementTimingBudget(33000);
    tof[i].startContinuous(40);
    tofOk[i] = true;
  }
}

void tofRead() {
  for (int i = 0; i < 3; i++) {
    if (!tofOk[i] || !tof[i].dataReady()) continue;
    uint16_t mm = tof[i].read(false);
    bool good = tof[i].ranging_data.range_status == VL53L1X::RangeValid;
    distMm[i] = good ? mm : 9999;  // no echo usually means open space
  }
}

// ---------- Microphone (own task, so flapping stays smooth) ----------
void micTask(void *) {
  static int16_t buf[512];  // 32 ms at 16 kHz
  float bg = 0;
  uint32_t lastClap = 0;
  for (;;) {
    size_t got = mic.readBytes((char *)buf, sizeof(buf)) / 2;
    if (got == 0) { vTaskDelay(10); continue; }
    double sum = 0, mean = 0;
    for (size_t i = 0; i < got; i++) mean += buf[i];
    mean /= got;  // the PDM mic has a DC offset
    for (size_t i = 0; i < got; i++) { double v = buf[i] - mean; sum += v * v; }
    float rms = sqrtf(sum / got);
    if (bg == 0) bg = rms;
    uint32_t now = millis();
    if (rms > CLAP_MIN_RMS && rms > bg * CLAP_RATIO && now - lastClap > CLAP_GAP_MS) {
      lastClap = now;
      claps = claps + 1;
      chirpWanted = true;
      if (readWish().mode == IDLE) setWish(SEARCH, 0, 0);
    } else {
      bg = bg * 0.98f + rms * 0.02f;  // slowly learn how loud the room is
    }
    roomRms = bg;
  }
}

// ---------- Camera ----------
bool cameraBegin() {
  camera_config_t c = {};
  c.ledc_channel = LEDC_CHANNEL_0;
  c.ledc_timer = LEDC_TIMER_0;
  c.pin_d0 = 15; c.pin_d1 = 17; c.pin_d2 = 18; c.pin_d3 = 16;
  c.pin_d4 = 14; c.pin_d5 = 12; c.pin_d6 = 11; c.pin_d7 = 48;
  c.pin_xclk = 10; c.pin_pclk = 13; c.pin_vsync = 38; c.pin_href = 47;
  c.pin_sccb_sda = 40; c.pin_sccb_scl = 39;
  c.sccb_i2c_port = 1;  // the distance sensors use port 0 (Wire)
  c.pin_pwdn = -1; c.pin_reset = -1;
  c.xclk_freq_hz = 20000000;
  c.pixel_format = PIXFORMAT_JPEG;
  c.frame_size = FRAMESIZE_QVGA;  // 320x240 is plenty for finding a face and keeps Wi-Fi light
  c.jpeg_quality = 12;
  c.fb_count = 2;
  c.fb_location = CAMERA_FB_IN_PSRAM;
  c.grab_mode = CAMERA_GRAB_LATEST;
  esp_err_t err = esp_camera_init(&c);
  if (err != ESP_OK) {
    Serial.printf("Camera failed: 0x%x. Is PSRAM set to OPI?\n", err);
    return false;
  }
  return true;
}

// ---------- Web: control on port 80, video on port 81 ----------
httpd_handle_t ctrlServer = nullptr, streamServer = nullptr;

float queryFloat(const char *q, const char *key, float fallback) {
  char v[16];
  if (httpd_query_key_value(q, key, v, sizeof(v)) == ESP_OK) return atof(v);
  return fallback;
}

esp_err_t cmdHandler(httpd_req_t *req) {
  char q[96] = "", go[16] = "";
  httpd_req_get_url_query_str(req, q, sizeof(q));
  httpd_query_key_value(q, "go", go, sizeof(go));
  float x = queryFloat(q, "x", 0);       // face offset or turn, -1 left .. +1 right
  float speed = queryFloat(q, "speed", 0.6f);
  String g(go);
  if (g == "chirp") chirpWanted = true;
  else if (g == "stop") setWish(IDLE, 0, 0);
  else if (g == "search") setWish(SEARCH, 0, 0);
  else if (g == "approach") setWish(APPROACH, speed, x);
  else if (g == "hold") setWish(APPROACH, 0, x);  // face found and close: just keep facing
  else if (g == "forward") setWish(MANUAL, speed, 0);
  else if (g == "back") setWish(MANUAL, -speed, 0);
  else if (g == "left") setWish(MANUAL, 0, -speed);
  else if (g == "right") setWish(MANUAL, 0, speed);
  else if (g == "ping") { Wish w = readWish(); setWish(w.mode, w.forward, w.turn); }
  else {
    httpd_resp_set_status(req, "400 Bad Request");
    return httpd_resp_sendstr(req, "unknown go");
  }
  httpd_resp_set_hdr(req, "Access-Control-Allow-Origin", "*");
  return httpd_resp_sendstr(req, "ok");
}

esp_err_t statusHandler(httpd_req_t *req) {
  Wish w = readWish();
  char out[320];
  snprintf(out, sizeof(out),
           "{\"mode\":\"%s\",\"left_mm\":%d,\"center_mm\":%d,\"right_mm\":%d,"
           "\"tof_ok\":[%d,%d,%d],\"battery_v\":%.2f,\"claps\":%lu,\"room_rms\":%.0f,"
           "\"power_left\":%.2f,\"power_right\":%.2f,\"escaping\":%s,\"rssi\":%d,\"uptime_s\":%lu}",
           MODE_NAME[w.mode], distMm[0], distMm[1], distMm[2], tofOk[0], tofOk[1], tofOk[2],
           battWired ? battV : 0.0f, (unsigned long)claps, roomRms, powerL, powerR,
           millis() < escapeUntil ? "true" : "false", WiFi.RSSI(), (unsigned long)(millis() / 1000));
  httpd_resp_set_type(req, "application/json");
  httpd_resp_set_hdr(req, "Access-Control-Allow-Origin", "*");
  return httpd_resp_sendstr(req, out);
}

esp_err_t indexHandler(httpd_req_t *req) {
  static const char page[] =
      "<!doctype html><meta name=viewport content='width=device-width'>"
      "<title>Belfy P1</title><body style='font-family:sans-serif;text-align:center'>"
      "<img id=v style='width:100%;max-width:640px'><pre id=s></pre>"
      "<p><button onclick=go('search')>search</button> <button onclick=go('forward')>forward</button> "
      "<button onclick=go('left')>left</button> <button onclick=go('right')>right</button> "
      "<button onclick=go('back')>back</button> <button onclick=go('chirp')>chirp</button> <button onclick=go('stop')>STOP</button></p>"
      "<script>v.src='http://'+location.hostname+':81/stream';"
      "function go(g){fetch('/cmd?go='+g)}"
      "setInterval(()=>fetch('/status').then(r=>r.text()).then(t=>s.textContent=t),500)</script>";
  return httpd_resp_send(req, page, sizeof(page) - 1);
}

esp_err_t streamHandler(httpd_req_t *req) {
  static const char *TYPE = "multipart/x-mixed-replace;boundary=belfyframe";
  static const char *BOUNDARY = "\r\n--belfyframe\r\n";
  char head[64];
  httpd_resp_set_type(req, TYPE);
  httpd_resp_set_hdr(req, "Access-Control-Allow-Origin", "*");
  for (;;) {
    camera_fb_t *fb = esp_camera_fb_get();
    if (!fb) return ESP_FAIL;
    int n = snprintf(head, sizeof(head), "Content-Type: image/jpeg\r\nContent-Length: %u\r\n\r\n", fb->len);
    esp_err_t r = httpd_resp_send_chunk(req, BOUNDARY, strlen(BOUNDARY));
    if (r == ESP_OK) r = httpd_resp_send_chunk(req, head, n);
    if (r == ESP_OK) r = httpd_resp_send_chunk(req, (const char *)fb->buf, fb->len);
    esp_camera_fb_return(fb);
    if (r != ESP_OK) return r;  // the viewer closed the page
  }
}

void webBegin() {
  httpd_config_t cfg = HTTPD_DEFAULT_CONFIG();
  cfg.server_port = 80;
  cfg.ctrl_port = 32768;
  if (httpd_start(&ctrlServer, &cfg) == ESP_OK) {
    httpd_uri_t a = {"/", HTTP_GET, indexHandler, nullptr};
    httpd_uri_t b = {"/cmd", HTTP_GET, cmdHandler, nullptr};
    httpd_uri_t c = {"/status", HTTP_GET, statusHandler, nullptr};
    httpd_register_uri_handler(ctrlServer, &a);
    httpd_register_uri_handler(ctrlServer, &b);
    httpd_register_uri_handler(ctrlServer, &c);
  }
  cfg.server_port = 81;
  cfg.ctrl_port = 32769;
  if (httpd_start(&streamServer, &cfg) == ESP_OK) {
    httpd_uri_t s = {"/stream", HTTP_GET, streamHandler, nullptr};
    httpd_register_uri_handler(streamServer, &s);
  }
}

// ---------- Battery ----------
void battRead() {
  float v = analogReadMilliVolts(BATT_PIN) * 2 / 1000.0f;  // 100k/100k divider halves it
  battWired = v > 2.5f;  // nothing wired reads near 0
  battV = battWired ? (battV == 0 ? v : battV * 0.9f + v * 0.1f) : 0;
}

// ---------- Deciding the move ----------
// Turns the wish plus the sensors into left and right flap power.
void decide(const Wish &w, uint32_t now, float &left, float &right) {
  float fwd = 0, turn = 0;
  switch (w.mode) {
    case IDLE: break;
    case SEARCH: turn = 0.5f; break;  // slow spin to the right
    case APPROACH:
    case MANUAL: fwd = w.forward; turn = w.turn; break;
  }

  int dl = distMm[0], dc = distMm[1], dr = distMm[2];
  int nearest = min(dc, min(dl, dr));
  if (w.mode != IDLE) {
    if (nearest < STOP_MM && now >= escapeUntil) {
      escapeUntil = now + ESCAPE_MS;
      escapeTurn = dl < dr ? 1 : -1;  // turn toward the more open side
    }
    if (now < escapeUntil) {
      fwd = -0.6f;
      turn = 0.5f * escapeTurn;
    } else if (fwd > 0) {
      if (dc < SLOW_MM) {
        fwd *= 0.3f;
        turn += dl < dr ? 0.4f : -0.4f;
      }
      if (dl < SIDE_MM) turn += 0.4f;
      if (dr < SIDE_MM) turn -= 0.4f;
      if (!tofOk[1]) fwd = min(fwd, 0.3f);  // blind in front: crawl
    }
  }
  turn = constrain(turn, -1.0f, 1.0f);
  // Turning right means the left side pushes harder (like a rowing boat).
  left = constrain(fwd + turn, -1.0f, 1.0f);
  right = constrain(fwd - turn, -1.0f, 1.0f);
}

// ---------- Main ----------
void setup() {
  Serial.begin(115200);
  delay(300);
  servosBegin();
  ledcAttachChannel(BUZZER_PIN, 2000, 8, BUZZER_CH);
  ledcWriteTone(BUZZER_PIN, 0);
  Wire.begin(I2C_SDA, I2C_SCL, 400000);
  tofBegin();
  bool camOk = cameraBegin();

  mic.setPinsPdmRx(MIC_CLK, MIC_DATA);
  if (mic.begin(I2S_MODE_PDM_RX, 16000, I2S_DATA_BIT_WIDTH_16BIT, I2S_SLOT_MODE_MONO)) {
    xTaskCreatePinnedToCore(micTask, "mic", 4096, nullptr, 1, nullptr, 0);
  } else {
    Serial.println("Mic failed to start.");
  }

  WiFi.mode(WIFI_STA);
  WiFi.setSleep(false);  // keeps the video smooth
  WiFi.begin(WIFI_NAME, WIFI_PASSWORD);
  Serial.print("Joining Wi-Fi");
  for (int i = 0; i < 40 && WiFi.status() != WL_CONNECTED; i++) { delay(250); Serial.print("."); }
  Serial.println();
  if (WiFi.status() == WL_CONNECTED) {
    webBegin();
    Serial.printf("Belfy is at http://%s  (video: http://%s:81/stream)\n",
                  WiFi.localIP().toString().c_str(), WiFi.localIP().toString().c_str());
  } else {
    Serial.println("No Wi-Fi. Check secrets.h. Belfy still listens for claps and avoids walls.");
  }
  if (!camOk) Serial.println("Running without the camera.");
}

void loop() {
  static uint32_t last = millis(), lastBatt = 0, lastPrint = 0;
  static float phase = 0;
  uint32_t now = millis();
  float dt = (now - last) / 1000.0f;
  last = now;

  tofRead();
  chirpUpdate(now);
  if (now - lastBatt > 500) { battRead(); lastBatt = now; }

  Wish w = readWish();
  bool laptopQuiet = now - w.heard > HEARTBEAT_MS;
  if ((w.mode == APPROACH || w.mode == MANUAL) && laptopQuiet) setWish(IDLE, 0, 0);
  if (w.mode == SEARCH && now - w.since > SEARCH_MS) setWish(IDLE, 0, 0);
  if (battWired && battV < LOW_BATT_V && w.mode != IDLE) setWish(IDLE, 0, 0);
  w = readWish();

  float wantL, wantR;
  decide(w, now, wantL, wantR);
  float step = RAMP_PER_S * dt;
  powerL += constrain(wantL - powerL, -step, step);
  powerR += constrain(wantR - powerR, -step, step);

  phase += FLAP_HZ * dt;
  if (phase > 1000) phase -= 1000;
  if (fabsf(powerL) < 0.02f && fabsf(powerR) < 0.02f) {
    for (int i = 0; i < 4; i++) servoWriteUs(i, SERVO_CENTER_US[i]);  // rest flat, drift down slowly
  } else {
    flap(powerL, powerR, phase);
  }

  if (now - lastPrint > 1000) {
    lastPrint = now;
    Serial.printf("%s  L%d C%d R%d mm  bat %.2fV  power %.2f/%.2f\n", MODE_NAME[w.mode],
                  distMm[0], distMm[1], distMm[2], battV, powerL, powerR);
  }
  delay(10);
}
