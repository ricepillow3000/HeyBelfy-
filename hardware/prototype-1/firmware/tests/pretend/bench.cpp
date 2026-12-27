#include <iostream>
#include "belfy_pico.ino"

int main() {
  bool awake = false;
  uint32_t nextSend = 0;
  std::string word, held;
  while (std::cin >> word) {
    if (word == "unplug") { int i; std::cin >> i; tof[i].plugged = false; continue; }
    if (!awake) { setup(); awake = true; }
    if (word == "hold") { std::cin >> held; }
    else if (word == "release") { held.clear(); }
    else if (word == "wifi_off") { WiFi.up = false; }
    else if (word == "battery") { std::cin >> checkPinVolts; }
    else if (word == "luck") { std::cin >> luck; }
    else if (word == "freeze") { int i; std::cin >> i; tof[i].talking = false; }
    else if (word == "thaw") { int i; std::cin >> i; tof[i].talking = true; }
    else if (word == "sees") {
      int i, mm, status;
      std::cin >> i >> mm >> status;
      tof[i].ranging_data = {(uint16_t)mm, (VL53L1X::RangeStatus)status};
    } else if (word == "say") {
      std::string go;
      std::cin >> go;
      server.args = {{"go", String(go.c_str())}};
      server.asked = "/cmd";
    } else if (word == "run") {
      uint32_t ms;
      std::cin >> ms;
      for (uint32_t end = millis() + ms; millis() < end;) {
        if (!held.empty() && millis() >= nextSend) {
          server.args = {{"go", String(held.c_str())}};
          server.asked = "/cmd";
          nextSend = millis() + 150;
        }
        loop();
      }
    } else if (word == "status") {
      handleStatus();
      std::cout << server.answer << std::endl;
    } else if (word == "motors") {
      std::cout << "{\"on\":[" << servo[0].on << "," << servo[1].on << "," << servo[2].on << "," << servo[3].on << "],\"woke_ms\":["
                << servo[0].wokeMs << "," << servo[1].wokeMs << "," << servo[2].wokeMs << "," << servo[3].wokeMs << "]}" << std::endl;
    } else if (word == "buzzer") {
      std::cout << "{\"power\":" << buzzer.power << ",\"loudest\":" << buzzer.loudest << ",\"strongest_ma\":"
                << buzzer.strongestMa << ",\"on_ms\":" << buzzer.onMs << "}" << std::endl;
    } else {
      return 1;
    }
  }
}
