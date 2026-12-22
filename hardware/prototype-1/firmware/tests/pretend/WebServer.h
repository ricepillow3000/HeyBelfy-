#pragma once
#include <map>
#include "Arduino.h"
const uint32_t ANSWER_MS = 5;
struct WebServer {
  std::map<std::string, void (*)()> pages;
  std::map<std::string, String> args;
  std::string asked, answer;
  explicit WebServer(int) {}
  void on(const char *path, void (*page)()) { pages[path] = page; }
  void begin() {}
  bool hasArg(const char *name) const { return args.count(name) > 0; }
  String arg(const char *name) { return args[name]; }
  void sendHeader(const char *, const char *) {}
  void send(int, const char *, const char *body) { answer = body; }
  void handleClient() {
    if (asked.empty()) return;
    clockMs += ANSWER_MS;
    pages[asked]();
    asked.clear();
  }
};
