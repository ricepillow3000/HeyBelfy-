#include <iostream>
#include "LEAmDNS.h"
#include "Servo.h"
#include "VL53L1X.h"
#include "WebServer.h"
#include "WiFi.h"

bool pinOut[LED_BUILTIN + 1], pinHigh[LED_BUILTIN + 1];
void moveShut(int pin) {
  for (PretendSensor &sensor : sensors)
    if (sensor.shutPin == pin) sensor.shut(pinOut[pin] && !pinHigh[pin]);
}
void wiredMode(int pin, int how) { pinOut[pin] = how != INPUT; moveShut(pin); }
void wiredWrite(int pin, int level) { pinHigh[pin] = level == HIGH; moveShut(pin); }

#define pinMode wiredMode
#define digitalWrite wiredWrite
namespace powered_up {
#include "belfy_pico.ino"
}
namespace restarted {
#include "belfy_pico.ino"
}

struct Boot {
  void (*setup)(), (*loop)(), (*status)();
  WebServer &server;
};

int main() {
  for (int shutPin, mm; std::cin >> shutPin >> mm;) sensors.push_back({shutPin, mm});
  Boot boots[] = {{powered_up::setup, powered_up::loop, powered_up::handleStatus, powered_up::server},
                  {restarted::setup, restarted::loop, restarted::handleStatus, restarted::server}};
  for (Boot &boot : boots) {
    boot.setup();
    for (uint32_t end = millis() + 1000; millis() < end;) boot.loop();
    boot.status();
    std::cout << boot.server.answer << std::endl;
  }
}
