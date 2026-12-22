// Belfy's first beep. Board: Raspberry Pi Pico 2 W. Library: "VL53L1X" by Pololu.
// Put your hand near the distance sensor and she beeps. No Wi-Fi, no laptop code, no motors.
//
// Wires (Pico pin numbers, USB plug at the top, chips facing you):
//   Sensor SDA -> pin 6     Sensor SCL -> pin 7
//   Sensor GND -> pin 8     Sensor 3V3 -> pin 36   (never pin 40 or 39, that is too much power)
//   Buzzer     -> pin 20 and pin 18
//
// What you should see:
//   3 rising beeps at start     = the buzzer is wired right
//   Green light stays on        = the sensor is wired right
//   Green light blinks          = the sensor isn't found, check its 4 wires

#include <Arduino.h>
#include <Wire.h>
#include <VL53L1X.h>

const int SDA_PIN = 4;      // GP4, pin 6
const int SCL_PIN = 5;      // GP5, pin 7
const int BUZZER_PIN = 15;  // GP15, pin 20
const int NEAR_MM = 300;    // closer than this: beep
const int FAR_MM = 400;     // move back past this before she beeps again

VL53L1X sensor;
bool found = false;
bool handNear = false;
uint32_t lastReading = 0;

void buzzerOff() {
  pinMode(BUZZER_PIN, OUTPUT_2MA);
  digitalWrite(BUZZER_PIN, LOW);
}

// Gentle on purpose. We don't know how much current this buzzer pulls, so pin 20 runs at its
// weakest setting, and it's only on 10% of the time during very short beeps.
void note(int hz, int ms) {
  analogWriteFreq(hz);
  analogWriteRange(1000);
  analogWrite(BUZZER_PIN, 100);
  gpio_set_drive_strength(BUZZER_PIN, GPIO_DRIVE_STRENGTH_2MA);
  delay(ms);
  buzzerOff();
}

void chirp() {
  note(1800, 40);
  note(2400, 40);
  note(2700, 60);
}

bool findSensor() {
  if (!sensor.init()) return false;
  sensor.setDistanceMode(VL53L1X::Short);
  sensor.setMeasurementTimingBudget(33000);
  sensor.startContinuous(50);
  lastReading = millis();
  return true;
}

void setup() {
  Serial.begin(115200);
  buzzerOff();
  pinMode(LED_BUILTIN, OUTPUT);
  Wire.setSDA(SDA_PIN);
  Wire.setSCL(SCL_PIN);
  Wire.begin();
  Wire.setClock(100000);
  sensor.setBus(&Wire);
  sensor.setTimeout(200);
  delay(500);
  chirp();
}

void loop() {
  if (!found) {
    found = findSensor();
    digitalWrite(LED_BUILTIN, found);
    if (!found) {
      Serial.println("Sensor not found. Check its 4 wires.");
      delay(300);
      digitalWrite(LED_BUILTIN, HIGH);
      delay(300);
    }
    return;
  }

  if (sensor.dataReady()) {
    lastReading = millis();
    int mm = sensor.read(false);
    bool good = sensor.ranging_data.range_status == VL53L1X::RangeValid && mm > 0;
    if (!good) mm = 9999;
    Serial.printf("Distance: %d mm\n", mm);
    if (!handNear && mm < NEAR_MM) {
      handNear = true;
      chirp();
    } else if (handNear && mm > FAR_MM) {
      handNear = false;
    }
  }
  if (millis() - lastReading > 1000) {  // a wire came loose
    found = false;
    handNear = false;
  }
  delay(5);
}
