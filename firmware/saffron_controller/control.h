// Climate control: a model of the grow box that learns on the board, a short
// look-ahead that picks heater, fan and cooler settings, and plain rules as backup.
#pragma once
#include <Arduino.h>
#include "config.h"

struct Readings {
  float airC = NAN, rh = NAN, trayC = NAN, lux = NAN;
  uint32_t airAt = 0, trayAt = 0, luxAt = 0;   // millis() of the last good reading
};

struct Outputs {
  float heat = 0, fan = 0, mist = 0, light = 0;  // duty 0..1
  bool cool = false, aux = false;                // relay module channels
};

// Manual override per output: negative = automatic, 0..1 = fixed duty.
struct Overrides {
  float heat = -1, fan = -1, mist = -1, light = -1, cool = -1;
};

// Recursive least squares with forgetting: y = theta . x
template <int N>
class Rls {
 public:
  void reset(float p0 = 100.0f);
  void update(const float *x, float y);
  float predict(const float *x) const;
  int samples() const { return n_; }
  float theta[N] = {0};
 private:
  float P_[N][N] = {{0}};
  float lambda_ = 0.998f;   // about 8 hours of memory at one update per minute
  int n_ = 0;
};

class ClimateController {
 public:
  void begin();
  // Called every CONTROL_PERIOD_MS with the current readings and targets.
  Outputs step(const Readings &r, const StageProfile &s, int hour, uint32_t now);
  // Called every MODEL_PERIOD_MS: one learning step from the last minute.
  void learn(const Readings &r, uint32_t now);
  // 12 V lost or back. Without it nothing can heat, cool or wet: step() returns all
  // outputs off, manual ones too, and learn() waits, so the model takes in no wrong data.
  void setPower(bool on, uint32_t now);
  // The cooler has just lost its supply, or may have (at a start): it rests before it runs.
  void restCooler(uint32_t now);

  Overrides over;
  bool modelActive() const { return useModel_; }
  float tempError() const { return tempMae_; }   // mean 1-minute prediction error, C
  float predictedC() const { return predC_; }    // air temperature expected in 10 minutes
  bool rhModelActive() const { return useRhModel_; }
  int samples() const { return tModel_.samples(); }
  float targetC = NAN;
  bool allowModel = true;
  float band = 0.3f;         // +/- C around target that costs nothing, so the box can coast
  float energyWeight = 0.2f; // higher = save more energy, hold temperature less tightly   // false = rules only (used by the PC simulation to compare)

 private:
  // u = {heat, fan, cool, light, mist}, each 0..1
  void features(float airC, const float *u, float *x) const;
  Outputs rules(const Readings &r, const StageProfile &s, float target, uint32_t now);
  void lookAhead(const Readings &r, const StageProfile &s, float target, Outputs &o);
  void safety(const Readings &r, uint32_t now, Outputs &o);

  Rls<6> tModel_;           // dT per minute from [1, T, heat, fan, cool, light]
  Rls<4> hModel_;           // dRH per minute from [1, RH, mist, fan]
  float lastU_[5] = {0};    // what was applied over the last minute (averaged)
  float sumU_[5] = {0}; int sumN_ = 0;
  float prevAir_ = NAN, prevRh_ = NAN;
  float tempMae_ = 1.0f, rhMae_ = 5.0f, predC_ = NAN;
  bool useModel_ = false, useRhModel_ = false;
  bool heatOn_ = false, mistOn_ = false, coolWant_ = false;   // hysteresis state for rules
  bool coolOn_ = false;     // cooler relay as actually switched
  // How much each actuator has been used lately (decaying count of minutes). The model
  // only plans with an actuator it has seen working; the others follow the rules.
  float usedHeat_ = 0, usedFan_ = 0, usedCool_ = 0;
  bool knownHeat() const { return usedHeat_ > 15; }
  bool knownFan() const { return usedFan_ > 15; }
  bool knownCool() const { return usedCool_ > 15; }
  uint32_t coolChanged_ = 0;
  bool powered_ = true;
  bool coolRan_ = false;    // cooler relay in the last step, manual setting included
  bool resting_ = false;    // cooler stays off, manual setting included, until ...
  uint32_t restFrom_ = 0;   // ... COOL_REST_MS after this
};
