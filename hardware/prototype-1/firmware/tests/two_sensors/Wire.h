#pragma once
#include <deque>
#include <map>
#include <vector>
#include "Arduino.h"

inline void delayMicroseconds(int) {}

struct PretendSensor {
  enum : uint16_t { ADDRESS = 0x0001, NOT_READY = 0x0031, CLEAR = 0x0086, START = 0x0087 };
  int shutPin, mm;
  std::map<uint16_t, uint8_t> memory = atPowerUp();
  bool asleep = false;
  uint16_t at = 0;
  uint32_t readyAt = 0;

  std::map<uint16_t, uint8_t> atPowerUp() const {
    uint16_t raw = std::lround(mm * 2048 / 2011.0);
    return {{ADDRESS, 0x29}, {0x0006, 0xCB}, {0x00E5, 1}, {0x010F, 0xEA}, {0x0110, 0xCC},
            {0x0089, 9}, {0x008B, 1}, {0x0096, uint8_t(raw >> 8)}, {0x0097, uint8_t(raw)}};
  }
  void shut(bool low) {
    asleep = low;
    if (low) memory = atPowerUp();
  }
  bool answers(uint8_t address) { return !asleep && memory[ADDRESS] == address; }
  void hear(const std::vector<uint8_t> &sent) {
    at = sent[0] << 8 | sent[1];
    for (size_t i = 2; i < sent.size(); i++) {
      if (at == CLEAR || at == START) readyAt = millis() + 40;
      memory[at++] = sent[i];
    }
  }
  uint8_t say() {
    memory[NOT_READY] = memory[START] != 0x40 || millis() < readyAt;
    return memory[at++];
  }
};
inline std::vector<PretendSensor> sensors;

struct TwoWire {
  uint8_t to = 0;
  std::vector<uint8_t> sent;
  std::deque<uint8_t> heard;
  void setSDA(int) {}
  void setSCL(int) {}
  void begin() {}
  void setClock(int) {}
  void beginTransmission(uint8_t address) { to = address; sent.clear(); }
  void write(uint8_t byte) { sent.push_back(byte); }
  uint8_t endTransmission() {
    uint8_t nobody = 2;
    for (PretendSensor &sensor : sensors)
      if (sensor.answers(to)) { sensor.hear(sent); nobody = 0; }
    return nobody;
  }
  void requestFrom(uint8_t address, uint8_t count) {
    heard.clear();
    while (count--) {
      uint8_t lowestBits = 0xFF;
      bool anyone = false;
      for (PretendSensor &sensor : sensors)
        if (sensor.answers(address)) { lowestBits &= sensor.say(); anyone = true; }
      if (anyone) heard.push_back(lowestBits);
    }
  }
  int read() {
    if (heard.empty()) return -1;
    uint8_t byte = heard.front();
    heard.pop_front();
    return byte;
  }
};
inline TwoWire Wire;
