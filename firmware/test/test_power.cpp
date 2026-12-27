// PC test of the power-cut handling: the thresholds and times in power.cpp, what the
// controller does while the 12 V is gone, and four simulated days with power cuts.
// Build and run from firmware/:
//   c++ -std=c++17 -O2 -Itest/shim -Isaffron_controller test/test_power.cpp saffron_controller/control.cpp saffron_controller/power.cpp -o sim && ./sim
#include <cstdio>
#include <random>
#include "control.h"
#include "power.h"

static int checks = 0, failed = 0;
static void check(bool ok, const char *what) {
  checks++;
  if (!ok) { failed++; std::printf("FAILED: %s\n", what); }
}

// Feeds constant voltages every 100 ms and returns the state at the end.
struct Bench {
  PowerMonitor m;
  uint32_t now;
  explicit Bench(float v12, uint32_t start = 1000) : now(start) { m.begin(v12); }
  PowerState run(float v12, float vbat, uint32_t ms, bool usb = false) {
    for (uint32_t t = 0; t < ms; t += POWER_PERIOD_MS) { m.update(v12, vbat, usb, now); now += POWER_PERIOD_MS; }
    return m.state();
  }
};

static void testMonitor() {
  const PowerState MAIN = PowerState::Main, BACKUP = PowerState::Backup, LOW_ = PowerState::Low;
  check(Bench(12.0f).m.state() == MAIN, "start on 12 V runs at once");
  check(Bench(10.5f).m.state() == MAIN, "start on a 10.8 V supply that reads 0.3 V low");
  check(Bench(4.0f).m.state() == BACKUP, "start on battery or USB");
  { Bench b(12); b.run(12, 4, 1000); check(b.run(0, 4, 300) == MAIN, "a dip of 0.2 s is ignored");
    b.run(12, 4, 100); check(b.run(0, 4, 300) == MAIN, "a second dip starts counting again"); }
  { Bench b(12); check(b.run(0, 4, 400) == BACKUP, "12 V gone for 0.3 s is a power cut"); }
  { Bench b(12); check(b.run(4.2f, 4, 400) == BACKUP, "about 4 V left on the capacitors is a power cut"); }
  { Bench b(12); check(b.run(9.5f, 4, 60000) == MAIN, "a sagging supply is not a power cut"); }
  { Bench b(0); check(b.run(9.5f, 4, 60000) == BACKUP, "a supply that is too low does not restart the loads"); }
  { Bench b(0); check(b.run(12, 4, 10000) == BACKUP, "12 V back for under 10 s: wait");
    check(b.run(12, 4, 100) == MAIN, "12 V back for 10 s: run"); }
  { Bench b(0); for (int i = 0; i < 20; i++) { b.run(12, 4, 9000); b.run(0, 4, 100); }
    check(b.m.state() == BACKUP, "a flickering supply does not restart the loads"); }
  { Bench b(0); check(b.run(0, 3.4f, 30000) == BACKUP, "battery low for under 30 s: wait");
    check(b.run(0, 3.4f, 100) == LOW_, "battery low for 30 s: sleep"); }
  { Bench b(0); for (int i = 0; i < 10; i++) { b.run(0, 3.4f, 20000); b.run(0, 3.6f, 100); }
    check(b.m.state() == BACKUP, "short voltage dips of the battery do not count"); }
  { Bench b(0); check(b.run(0, 3.6f, 3600000) == BACKUP, "battery at 3.6 V keeps running"); }
  { Bench b(0); check(b.run(0, 3.4f, 600000, true) == BACKUP, "no sleep with a computer connected"); }
  { Bench b(0); check(b.run(0, 0.1f, 600000) == BACKUP, "no sleep without a battery"); }
  { Bench b(12); check(b.run(12, 3.0f, 600000) == MAIN, "an empty battery does not matter on 12 V"); }
  { Bench b(0); b.run(0, 3.4f, 25000); check(b.run(12, 3.4f, 9000) == BACKUP, "no sleep while 12 V is coming back"); }
  { Bench b(12, 0xFFFFFF00u); check(b.run(0, 4, 400) == BACKUP, "power cut while millis() rolls over");
    Bench c(0, 0xFFFFF000u); check(c.run(12, 4, 9900) == BACKUP && c.run(12, 4, 200) == MAIN, "12 V back while millis() rolls over"); }
  check(!PowerMonitor::mayStart(0, 3.6f), "asleep: battery not recovered");
  check(PowerMonitor::mayStart(0, 3.75f), "asleep: battery recovered");
  check(PowerMonitor::mayStart(12, 3.0f), "asleep: 12 V back");
  check(!PowerMonitor::mayStart(4.2f, 3.4f), "asleep: leftover voltage is not a supply");
  check(PowerMonitor::mayStart(0, 0.1f), "no battery fitted: start");
}

static Readings at(float t, float rh, uint32_t now) {
  Readings r; r.airC = t; r.rh = rh; r.lux = 100; r.airAt = r.luxAt = now; return r;
}
static bool allOff(const Outputs &o) { return o.heat == 0 && o.fan == 0 && o.mist == 0 && o.light == 0 && !o.cool && !o.aux; }

static void testController() {
  const StageProfile &s = STAGES[2];               // the stage with light
  { ClimateController c; c.begin();
    c.over.heat = c.over.fan = c.over.mist = c.over.light = c.over.cool = 1;
    check(!allOff(c.step(at(15, 60, 1000), s, 12, 1000)), "outputs run on 12 V");
    c.setPower(false, 2000);
    check(allOff(c.step(at(15, 60, 2000), s, 12, 2000)), "power cut: manual settings are off too");
    check(allOff(c.step(at(0, 60, 3000), s, 12, 3000)), "power cut: frost guard off");
    check(allOff(c.step(at(40, 60, 4000), s, 12, 4000)), "power cut: overheating fan off");
    check(allOff(c.step(Readings(), s, 12, 99000)), "power cut: fan off without an air reading");
    c.setPower(true, 5000);
    Outputs o = c.step(at(15, 60, 5000), s, 12, 5000);
    check(o.heat == 1 && o.fan == 1 && o.mist == 1 && o.light == 1, "manual settings are back after the cut"); }
  { ClimateController c; c.begin(); uint32_t t = 1000;
    auto minute = [&](float air) { for (int i = 0; i < 6; i++, t += 10000) c.step(at(air, 60, t), s, 12, t); c.learn(at(air, 60, t), t); };
    for (int i = 0; i < 30; i++) minute(15 + 0.1f * (i % 5));
    int n = c.samples(); float err = c.tempError();
    c.setPower(false, t);
    for (int i = 0; i < 30; i++) minute(15 - 0.2f * i);
    check(c.samples() == n && c.tempError() == err, "nothing is learned in a power cut");
    c.setPower(true, t);
    minute(9);  check(c.samples() == n, "the first minute after a cut is not learned");
    minute(9.1f); check(c.samples() == n + 1, "learning goes on in the second minute"); }
  for (int manual = 0; manual < 2; manual++) {
    ClimateController c; c.begin(); uint32_t t = 1000;
    if (manual) c.over.cool = 1;
    check(c.step(at(30, 60, t), s, 12, t).cool, "cooler runs");
    t += 200000; c.step(at(30, 60, t), s, 12, t);
    uint32_t cut = t += 1000; c.setPower(false, cut); c.step(at(30, 60, t), s, 12, t);
    t += 20000; c.setPower(true, t);
    bool early = false; uint32_t on = 0;
    for (; t < cut + 400000; t += 1000) if (c.step(at(30, 60, t), s, 12, t).cool) { if (t < cut + 300000) early = true; if (!on) on = t; }
    check(!early, manual ? "cooler set to on by hand rests 5 minutes after a cut" : "cooler rests 5 minutes after a cut");
    check(on && on <= cut + 302000, "cooler runs again after its rest"); }
  { ClimateController c; c.begin(); c.restCooler(500); bool early = false;
    for (uint32_t t = 1000; t < 300000; t += 10000) early |= c.step(at(30, 60, t), s, 12, t).cool;
    check(!early, "cooler rests after a start");
    check(c.step(at(30, 60, 301000), s, 12, 301000).cool, "cooler runs after that rest"); }
  { ClimateController c; c.begin(); c.step(at(16, 60, 1000), s, 12, 1000);
    c.setPower(false, 2000); c.setPower(true, 60000);
    check(c.step(at(30, 60, 61000), s, 12, 61000).cool, "a cooler that was off need not rest"); }
}

// Same box as sim_control.cpp. A cut stops everything the 12 V drives.
struct Result { double err, model, energy; int learned; bool ranInCut; };

static Result days(int stageIdx, bool aware, int cutsPerDay, int cutMinutes) {
  ClimateController c; c.begin();
  PowerMonitor m; m.begin(12);
  std::mt19937 rng(1);
  std::normal_distribution<float> noise(0, 0.05f);
  const StageProfile &s = STAGES[stageIdx];
  float T = 21, RH = 50;
  double err = 0, model = 0, energy = 0; long n = 0;
  bool ranInCut = false;
  for (long sec = 0; sec < 4L * 24 * 3600; sec += 10) {
    uint32_t now = sec * 1000 + 1;
    int hour = (7 + sec / 3600) % 24;
    float room = 22 + 3 * std::sin((sec / 3600.0 - 9) / 24 * 2 * M_PI);
    long every = cutsPerDay ? 24 * 3600 / cutsPerDay : 1;
    bool cut = cutsPerDay && sec % every >= every / 2 && sec % every < every / 2 + cutMinutes * 60L;
    if (aware) for (int i = 0; i < 100; i++)
      if (m.state() != m.update(cut ? 0.3f : 12.0f, 3.9f, false, now + i * 100)) c.setPower(m.state() == PowerState::Main, now + i * 100);
    now += 9900;
    Readings r; r.airC = T + noise(rng); r.rh = RH + noise(rng) * 10; r.lux = 300;
    r.airAt = r.luxAt = now;
    Outputs o = c.step(r, s, hour, now);
    if (cut && !allOff(o)) ranInCut = true;
    if (cut) o = Outputs();
    float dt = 10 / 60.0f;
    T += dt * (-0.02f * (T - room) + 0.30f * o.heat - 0.06f * o.fan * (T - room) - 0.35f * (o.cool ? 1 : 0) + 0.03f * o.light);
    RH += dt * (-0.03f * (RH - 40) + 2.0f * o.mist - 1.0f * o.fan);
    if (sec % 60 == 0) c.learn(r, now);
    if (sec > 24 * 3600) energy += (o.heat * 100 + o.fan * 15 + (o.cool ? 150 : 0)) * 10 / 3600.0;   // Wh, assumed loads
    if (sec > 24 * 3600 && !cut) { err += std::fabs(T - c.targetC); model += c.modelActive(); n++; }
  }
  return {err / n, 100 * model / n, energy / 3, c.samples(), ranInCut};
}

int main() {
  testMonitor();
  testController();
  std::printf("%d checks, %d failed\n\n", checks, failed);
  std::printf("Four simulated days with power cuts; mean |T-target| while 12 V is present, days 2 to 4:\n");
  struct { int perDay, minutes; } cuts[] = {{0, 0}, {4, 15}, {4, 60}, {2, 180}};
  for (int st : {0, 1}) for (auto k : cuts) {
    Result a = days(st, false, k.perDay, k.minutes), b = days(st, true, k.perDay, k.minutes);
    std::printf("  %-10s %d cuts/day of %3d min | ignoring cuts %.2f C %4.0f Wh/day, model used %3.0f%% | sensing cuts %.2f C %4.0f Wh/day, model used %3.0f%%\n",
                STAGES[st].name, k.perDay, k.minutes, a.err, a.energy, a.model, b.err, b.energy, b.model);
    if (b.ranInCut) { failed++; std::printf("FAILED: an output ran during a cut\n"); }
    if (!k.perDay && (a.err != b.err || a.learned != b.learned)) { failed++; std::printf("FAILED: sensing changed a run without cuts\n"); }
  }
  std::printf("\n%s\n", failed ? "FAILED" : "all passed");
  return failed != 0;
}
