// PC simulation of the climate controller against a simple grow-box model.
// Build and run from firmware/:
//   c++ -std=c++17 -O2 -Itest/shim -Isaffron_controller test/sim_control.cpp saffron_controller/control.cpp -o sim && ./sim
// The box: heat leaks to the room, the heater and LEDs warm it, the fan swaps in room air,
// the cooler pulls heat out, the mister adds moisture and the fan dries the air.
// The room swings 19..25 C over the day. Each case runs 4 days, rules only and with learning.
#include <cstdio>
#include <random>
#include "control.h"

struct Result { double err, energy, rhOut; int modelFrom; };

Result run(int stageIdx, bool learn, bool verbose, float w = -1, float band = -1) {
  ClimateController c;
  c.begin();
  if (w >= 0) c.energyWeight = w;
  if (band >= 0) c.band = band;
  c.allowModel = learn;
  std::mt19937 rng(1);
  std::normal_distribution<float> noise(0, 0.05f);
  const StageProfile &s = STAGES[stageIdx];
  float T = 21, RH = 50;
  double err = 0, energy = 0, rhOut = 0; long n = 0;
  int modelFrom = -1;
  Outputs o;
  for (long sec = 0; sec < 4L * 24 * 3600; sec += 10) {
    uint32_t now = sec * 1000 + 1;
    int hour = (7 + sec / 3600) % 24;
    float room = 22 + 3 * std::sin((sec / 3600.0 - 9) / 24 * 2 * M_PI);
    Readings r; r.airC = T + noise(rng); r.rh = RH + noise(rng) * 10; r.lux = 300 + o.light * 18000;
    r.airAt = r.luxAt = now;
    o = c.step(r, s, hour, now);
    float dt = 10 / 60.0f;
    T += dt * (-0.02f * (T - room) + 0.30f * o.heat - 0.06f * o.fan * (T - room) - 0.35f * (o.cool ? 1 : 0) + 0.03f * o.light);
    RH += dt * (-0.03f * (RH - 40) + 2.0f * o.mist - 1.0f * o.fan);
    if (sec % 60 == 0) c.learn(r, now);
    if (c.modelActive() && modelFrom < 0) modelFrom = sec / 60;
    if (sec > 24 * 3600) {                       // score days 2-4
      err += std::fabs(T - c.targetC);
      energy += (o.heat * 100 + o.fan * 15 + (o.cool ? 150 : 0)) * 10 / 3600.0;   // Wh, assumed loads
      rhOut += (RH < s.rhLow || RH > s.rhHigh) ? 1 : 0;
      n++;
    }
    if (verbose && sec % (12 * 3600) == 0)
      std::printf("  t=%4.0f h room %.1f air %.2f target %.1f RH %.0f | heat %.2f fan %.2f cool %d mist %.0f | %s err %.3f\n",
                  sec / 3600.0, room, T, c.targetC, RH, o.heat, o.fan, o.cool, o.mist,
                  c.modelActive() ? "model" : "rules", c.tempError());
  }
  return {err / n, energy / 3, 100 * rhOut / n, modelFrom};
}

int main(int argc, char **argv) {
  if (argc > 1) {   // sweep the energy weight
    for (float band : {0.2f, 0.3f, 0.5f}) for (float w : {0.05f, 0.2f, 1.0f}) {
      Result a = run(0, true, false, w, band), b = run(1, true, false, w, band);
      std::printf("band %.1f w %.2f | dormant err %.2f %4.0f Wh | flowering err %.2f %4.0f Wh\n", band, w, a.err, a.energy, b.err, b.energy);
    }
    return 0;
  }
  for (int st : {0, 1}) {
    std::printf("Stage %s (%.0f C day / %.0f C night):\n", STAGES[st].name, STAGES[st].dayC, STAGES[st].nightC);
    Result a = run(st, false, false), b = run(st, true, true);
    std::printf("  rules only : mean |T-target| %.2f C, %.0f Wh/day, RH outside band %.0f%% of the time\n", a.err, a.energy, a.rhOut);
    std::printf("  with model : mean |T-target| %.2f C, %.0f Wh/day, RH outside band %.0f%% of the time, model on from minute %d\n",
                b.err, b.energy, b.rhOut, b.modelFrom);
  }
}
