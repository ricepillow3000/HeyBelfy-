#include <iostream>
#include "LEAmDNS.h"
#include "Servo.h"
#include "VL53L1X.h"
#include "WebServer.h"
#include "WiFi.h"

namespace powered_up {
#include "belfy_pico.ino"
}
namespace restarted {
#include "belfy_pico.ino"
}

struct Boot {
  void (*setup)(), (*loop)(), (*status)();
  WebServer &server;
  VL53L1X *tof;
};

int main() {
  Boot boots[] = {{powered_up::setup, powered_up::loop, powered_up::handleStatus, powered_up::server, powered_up::tof},
                  {restarted::setup, restarted::loop, restarted::handleStatus, restarted::server, restarted::tof}};
  int soldered = 0;
  for (int shutPin, mm; std::cin >> shutPin >> mm; soldered++)
    for (Boot &boot : boots) boot.tof[soldered].ranging_data.range_mm = mm;
  for (Boot &boot : boots) {
    for (int i = soldered; i < 2; i++) boot.tof[i].plugged = false;
    boot.setup();
    for (uint32_t end = millis() + 1000; millis() < end;) boot.loop();
    boot.status();
    std::cout << boot.server.answer << std::endl;
  }
}
