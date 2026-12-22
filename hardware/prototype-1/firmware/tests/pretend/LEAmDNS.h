#pragma once
struct PretendMdns {
  void begin(const char *) {}
  void update() {}
};
inline PretendMdns MDNS;
