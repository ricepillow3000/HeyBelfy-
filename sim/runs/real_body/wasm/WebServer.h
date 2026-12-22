#pragma once
#include <map>
#include "Arduino.h"
struct WebServer {
  std::map<std::string, void (*)()> pages;
  std::map<std::string, String> args;
  std::string kind, body;
  int code = 0;
  bool cors = false;
  explicit WebServer(int) {}
  void on(const char *path, void (*page)()) { pages[path] = page; }
  void begin() {}
  void handleClient() {}
  bool hasArg(const char *name) const { return args.count(name) > 0; }
  String arg(const char *name) { return args[name]; }
  void sendHeader(const char *name, const char *) { cors = cors || std::string(name) == "Access-Control-Allow-Origin"; }
  void send(int c, const char *k, const char *b) { code = c; kind = k; body = b; }
};
