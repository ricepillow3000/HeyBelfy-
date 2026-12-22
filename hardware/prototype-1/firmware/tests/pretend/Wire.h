#pragma once
struct PretendWire {
  void setSDA(int) {}
  void setSCL(int) {}
  void begin() {}
  void setClock(int) {}
};
inline PretendWire Wire;
