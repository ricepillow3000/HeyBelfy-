#pragma once
#include "Arduino.h"
enum { WIFI_STA, WL_CONNECTED, WL_DISCONNECTED };
struct PretendWiFi {
  bool up = true;
  struct Ip { String toString() const { return "0.0.0.0"; } };
  void mode(int) {}
  void begin(const char *, const char *) {}
  int status() const { return up ? WL_CONNECTED : WL_DISCONNECTED; }
  int RSSI() const { return -50; }
  Ip localIP() const { return {}; }
};
inline PretendWiFi WiFi;
