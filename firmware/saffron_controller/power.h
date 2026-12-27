// Decides from the measured 12 V and battery voltage whether the loads have a supply and
// whether the battery is low enough to sleep. No hardware access, so it also runs on a PC
// (test/test_power.cpp). Thresholds are in config.h.
#pragma once
#include <Arduino.h>
#include "config.h"

enum class PowerState : uint8_t {
  Main,     // 12 V present: normal control
  Backup,   // no 12 V: running from the battery or from USB, loads have no supply
  Low       // as Backup, and the battery is nearly empty: go to sleep
};

class PowerMonitor {
 public:
  // First reading after a start: 12 V counts at once, without the waiting time.
  void begin(float v12);
  // Call every POWER_PERIOD_MS. usbHost = a computer is connected, so never sleep.
  PowerState update(float v12, float vbat, bool usbHost, uint32_t now);
  PowerState state() const { return state_; }
  // After a low-battery sleep or a brown-out: is there enough supply to start again?
  static bool mayStart(float v12, float vbat);

 private:
  // True once a condition has held without a break for the given time.
  struct Hold {
    bool on = false;
    uint32_t since = 0;
    bool check(bool cond, uint32_t now, uint32_t ms) {
      if (!cond) { on = false; return false; }
      if (!on) { on = true; since = now; }
      return now - since >= ms;
    }
  };
  Hold lost_, back_, low_;
  PowerState state_ = PowerState::Backup;
};
