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

enum { LOW, HIGH, INPUT, OUTPUT, OUTPUT_2MA, LED_BUILTIN = 64 };

struct PretendBuzzer {
  int pin = 15, strengthMa = 4, strongestMa = 0, range = 255;
  float power = 0, loudest = 0;
  uint32_t since = 0, onMs = 0;
  void play(float share) {
    if (power > 0) onMs += clockMs - since;
    since = clockMs;
    power = share;
    if (power > loudest) loudest = power;
    if (power > 0 && strengthMa > strongestMa) strongestMa = strengthMa;
  }
};
inline PretendBuzzer buzzer;

inline void pinMode(int pin, int how) { if (pin == buzzer.pin) buzzer.strengthMa = how == OUTPUT_2MA ? 2 : 4; }
inline void digitalWrite(int, int) {}
inline void analogReadResolution(int) {}
inline float checkPinVolts = 0;
inline int analogRead(int) { return (int)std::lround(checkPinVolts / 2 / 3.3f * 4095); }
inline void tone(int, int) { buzzer.play(0.5f); }
inline void noTone(int) { buzzer.play(0); }
inline void analogWriteFreq(int) {}
inline void analogWriteRange(int range) { buzzer.range = range; }
inline void analogWrite(int pin, int level) { if (pin == buzzer.pin) buzzer.play((float)level / buzzer.range); }
inline long luck = 0;
inline long random(long) { return luck; }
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
