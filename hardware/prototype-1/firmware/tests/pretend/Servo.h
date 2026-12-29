#pragma once
#include "Arduino.h"
struct Servo {
  int us = 0;
  bool on = false;
  uint32_t wokeMs = 0;
  void attach(int, int, int) { on = true; wokeMs = millis(); }
  void detach() { on = false; }
  bool attached() const { return on; }
  void writeMicroseconds(int v) { us = v; }
};
