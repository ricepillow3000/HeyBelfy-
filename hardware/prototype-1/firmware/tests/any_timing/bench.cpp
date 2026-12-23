#include <iostream>
#include "belfy_pico.ino"

uint32_t answerMs = 0;
void slowCmd() { delay(answerMs); handleCmd(); }

int main() {
  std::string word;
  while (std::cin >> word) {
    if (word == "unplug") {
      int i;
      std::cin >> i;
      tof[i].plugged = false;
    } else if (word == "boot") {
      setup();
      server.pages["/cmd"] = slowCmd;
    } else if (word == "sees") {
      int i, mm, status, talking;
      std::cin >> i >> mm >> status >> talking;
      tof[i].ranging_data = {(uint16_t)mm, (VL53L1X::RangeStatus)status};
      tof[i].talking = talking;
    } else if (word == "tell") {
      std::string go, speed, x;
      std::cin >> answerMs >> go >> speed >> x;
      server.args = {{"go", String(go.c_str())}, {"speed", String(speed.c_str())}, {"x", String(x.c_str())}};
      server.asked = "/cmd";
    } else if (word == "loop") {
      uint32_t late, before[2] = {tof[0].nextAt, tof[1].nextAt};
      std::cin >> late;
      delay(late);
      bool told = !server.asked.empty();
      loop();
      uint32_t now = millis() - 10;
      handleStatus();
      std::cout << "{\"now\":" << now << ",\"told\":" << told << ",\"read\":[" << (tof[0].nextAt != before[0]) << ","
                << (tof[1].nextAt != before[1]) << "],\"look\":" << server.answer << "}\n";
    } else {
      return 1;
    }
  }
}
