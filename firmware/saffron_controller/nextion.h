// Nextion NX3224T024 display on UART1. The board works without it.
//
// Page 0 needs these text components (names are what the sketch writes to):
//   tStage tAir tRh tTray tLux tOut tMode tTime tNet
// Buttons send text commands followed by a line feed, for example the Touch Release
// event of a "next stage" button:   prints "stage+",0   then   printh 0A
// The same commands work over USB serial and MQTT (see README).
#pragma once
#include <Arduino.h>

class Nextion {
 public:
  void begin(HardwareSerial &port, int rxPin, int txPin, uint32_t baud = 9600);
  void setText(const char *component, const char *text);
  void setDim(int percent);     // backlight until the next power-up, 0..100
  void sleep(bool on);
  // Returns true and fills `line` when a full command line has arrived.
  bool poll(String &line);
 private:
  void end();
  HardwareSerial *port_ = nullptr;
  String buf_;
};
