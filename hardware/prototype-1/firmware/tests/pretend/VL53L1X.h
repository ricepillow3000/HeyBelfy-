#pragma once
#include "Arduino.h"
#include "Wire.h"
struct VL53L1X {
  enum RangeStatus : uint8_t {
    RangeValid = 0, SigmaFail = 1, SignalFail = 2, RangeValidMinRangeClipped = 3, OutOfBoundsFail = 4,
    HardwareFail = 5, RangeValidNoWrapCheckFail = 6, WrapTargetFail = 7, XtalkSignalFail = 9,
    SynchronizationInt = 10, MinRangeFail = 13, None = 255
  };
  enum DistanceMode { Short, Medium, Long };
  struct { uint16_t range_mm; RangeStatus range_status; } ranging_data{3000, RangeValid};
  bool plugged = true, talking = true;
  uint32_t nextAt = 0;
  void setBus(PretendWire *) {}
  void setTimeout(int) {}
  bool init() { return plugged; }
  void setAddress(uint8_t) {}
  void setDistanceMode(DistanceMode) {}
  void setMeasurementTimingBudget(int) {}
  void startContinuous(int) {}
  bool dataReady() const { return talking && millis() >= nextAt; }
  uint16_t read(bool) { nextAt = millis() + 40; return ranging_data.range_mm; }
};
