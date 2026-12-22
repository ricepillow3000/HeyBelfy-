#pragma once
#include <cmath>
#include <cstdarg>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <string>

inline uint32_t clockMs = 0;
inline uint32_t millis() { return clockMs; }
inline void delay(uint32_t ms) { clockMs += ms; }

enum { LOW, HIGH, INPUT, OUTPUT, LED_BUILTIN = 64 };
inline void pinMode(int, int) {}
inline void digitalWrite(int, int) {}
inline void analogReadResolution(int) {}
inline int analogRead(int) { return 0; }
inline void tone(int, int) {}
inline void noTone(int) {}
inline long random(long) { return 0; }
template <class T> T constrain(T v, T lo, T hi) { return v < lo ? lo : v > hi ? hi : v; }
template <class T> T min(T a, T b) { return a < b ? a : b; }

struct String : std::string {
  using std::string::string;
  float toFloat() const { return std::strtof(c_str(), nullptr); }
};

struct PretendSerial {
  void begin(int) {}
  void print(const char *) {}
  void println(const char * = "") {}
  void printf(const char *, ...) {}
};
inline PretendSerial Serial;
