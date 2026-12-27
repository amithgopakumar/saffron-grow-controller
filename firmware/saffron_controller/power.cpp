#include "power.h"

void PowerMonitor::begin(float v12) {
  lost_ = back_ = low_ = Hold();
  state_ = v12 >= V12_BACK_V ? PowerState::Main : PowerState::Backup;
}

PowerState PowerMonitor::update(float v12, float vbat, bool usbHost, uint32_t now) {
  if (state_ == PowerState::Main) {
    if (lost_.check(!(v12 >= V12_LOST_V), now, V12_LOST_MS)) {
      state_ = PowerState::Backup;
      back_ = low_ = Hold();
    }
    return state_;
  }
  if (back_.check(v12 >= V12_BACK_V, now, V12_BACK_MS)) {
    state_ = PowerState::Main;
    lost_ = Hold();
    return state_;
  }
  // Under VBAT_NONE_V the board cannot be running from the battery: there is none and USB
  // feeds it. Never sleep then, nor with 12 V just back.
  bool isLow = vbat >= VBAT_NONE_V && vbat < VBAT_LOW_V && !(v12 >= V12_BACK_V) && !usbHost;
  state_ = low_.check(isLow, now, VBAT_LOW_MS) ? PowerState::Low : PowerState::Backup;
  return state_;
}

bool PowerMonitor::mayStart(float v12, float vbat) {
  return v12 >= V12_BACK_V || vbat >= VBAT_RESUME_V || vbat < VBAT_NONE_V;
}
