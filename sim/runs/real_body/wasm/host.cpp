#include <cstdio>
#include <iostream>
#include <map>
#include <vector>
#include "Arduino.h"

struct PinChange { uint32_t ms; int hz; float level; };
inline std::vector<PinChange> pinChanges;
inline int pinHz = 0;
inline void hostFreq(int hz) { pinHz = hz; analogWriteFreq(hz); }
inline void hostWrite(int pin, int level) {
  if (pin == buzzer.pin) pinChanges.push_back({millis(), pinHz, (float)level / buzzer.range});
  analogWrite(pin, level);
}
inline float batteryVolts = 0;
inline int hostRead(int pin) { return batteryVolts > 0 ? (int)std::lround(batteryVolts / 2 / 3.3f * 4095) : analogRead(pin); }
inline std::string dice;
inline size_t rolled = 0;
inline long hostRandom(long most) { return dice.empty() ? random(most) : (dice[rolled++ % dice.size()] - '0') % most; }
#define random hostRandom
#define analogWriteFreq hostFreq
#define analogWrite hostWrite
#define analogRead hostRead
#include "belfy_pico.ino"
#undef random
#undef analogRead
#undef analogWrite
#undef analogWriteFreq

std::vector<std::string> fields(const std::string &line) {
  std::vector<std::string> out(1);
  for (char c : line) {
    if (c == '\t') out.emplace_back();
    else if (c != '\r') out.back() += c;
  }
  return out;
}

std::string decoded(const std::string &text) {
  std::string out;
  for (size_t i = 0; i < text.size(); i++) {
    if (text[i] == '%' && i + 2 < text.size()) { out += (char)std::strtol(text.substr(i + 1, 2).c_str(), nullptr, 16); i += 2; }
    else out += text[i];
  }
  return out;
}

std::string quoted(const std::string &text) {
  std::string out = "\"";
  for (unsigned char c : text) {
    if (c == '"' || c == '\\') { out += '\\'; out += (char)c; }
    else if (c < 0x20) { char hex[8]; std::snprintf(hex, sizeof(hex), "\\u%04x", c); out += hex; }
    else out += (char)c;
  }
  return out + "\"";
}

int main() {
  bool awake = false;
  std::string line;
  while (std::getline(std::cin, line)) {
    std::vector<std::string> f = fields(line);
    if (f[0] == "unplug") { tof[std::atoi(f[1].c_str())].plugged = false; continue; }
    if (f[0] == "battery") { batteryVolts = std::strtof(f[1].c_str(), nullptr); continue; }
    if (f[0] == "dice") { dice = f[1]; rolled = 0; continue; }
    if (f[0] == "wifi") { WiFi.up = f[1] == "1"; continue; }
    if (f[0] == "range") {
      VL53L1X &eye = tof[std::atoi(f[1].c_str())];
      eye.ranging_data.range_mm = (uint16_t)std::atoi(f[2].c_str());
      eye.ranging_data.range_status = (VL53L1X::RangeStatus)std::atoi(f[3].c_str());
      continue;
    }
    if (!awake) { setup(); awake = true; }
    if (f[0] == "until") {
      uint32_t ms = std::strtoul(f[1].c_str(), nullptr, 10);
      while (millis() < ms) loop();
    } else if (f[0] == "flaps") {
      uint32_t ms = std::strtoul(f[1].c_str(), nullptr, 10);
      std::cout << "[";
      for (bool first = true; millis() < ms; first = false) {
        loop();
        std::cout << (first ? "[" : ",[");
        for (int i = 0; i < 4; i++) std::cout << (i ? "," : "") << (servo[i].attached() ? servo[i].us : 0);
        std::cout << "]";
      }
      std::cout << "]" << std::endl;
    } else if (f[0] == "ask") {
      server.args.clear();
      for (size_t i = 2; i + 1 < f.size(); i += 2) server.args[decoded(f[i])] = String(decoded(f[i + 1]).c_str());
      std::string path = decoded(f[1]);
      server.cors = false;
      auto page = server.pages.find(path);
      if (page == server.pages.end()) server.send(404, "text/html", ("Not found: " + path).c_str());
      else page->second();
      std::cout << "{\"code\":" << server.code << ",\"type\":" << quoted(server.kind) << ",\"cors\":"
                << (server.cors ? "true" : "false") << ",\"body\":" << quoted(server.body) << "}" << std::endl;
    } else if (f[0] == "clock") {
      std::cout << millis() << std::endl;
    } else if (f[0] == "pin") {
      std::cout << "[";
      for (size_t i = 0; i < pinChanges.size(); i++)
        std::cout << (i ? "," : "") << "[" << pinChanges[i].ms << "," << pinChanges[i].hz << "," << pinChanges[i].level << "]";
      std::cout << "]" << std::endl;
      pinChanges.clear();
    } else {
      return 1;
    }
  }
}
