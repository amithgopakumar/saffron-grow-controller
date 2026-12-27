#include "control.h"

static const uint32_t COOL_MIN_ON_MS = 120000UL, COOL_REST_MS = 300000UL;

static float clamp01(float v) { return v < 0 ? 0 : (v > 1 ? 1 : v); }
static bool fresh(float v, uint32_t at, uint32_t now) {
  return !isnan(v) && at != 0 && now - at < SENSOR_TIMEOUT_MS;
}

// ---------------- RLS ----------------
template <int N>
void Rls<N>::reset(float p0) {
  for (int i = 0; i < N; i++) {
    theta[i] = 0;
    for (int j = 0; j < N; j++) P_[i][j] = (i == j) ? p0 : 0;
  }
  n_ = 0;
}

template <int N>
float Rls<N>::predict(const float *x) const {
  float y = 0;
  for (int i = 0; i < N; i++) y += theta[i] * x[i];
  return y;
}

template <int N>
void Rls<N>::update(const float *x, float y) {
  float Px[N], denom = lambda_;
  for (int i = 0; i < N; i++) {
    Px[i] = 0;
    for (int j = 0; j < N; j++) Px[i] += P_[i][j] * x[j];
    denom += x[i] * Px[i];
  }
  float err = y - predict(x);
  for (int i = 0; i < N; i++) theta[i] += Px[i] / denom * err;
  float trace = 0;
  for (int i = 0; i < N; i++) {
    for (int j = 0; j < N; j++) P_[i][j] = (P_[i][j] - Px[i] * Px[j] / denom) / lambda_;
    trace += P_[i][i];
  }
  if (!(trace < 1e5f)) {   // covariance wind-up (or NaN): keep theta, restart P
    for (int i = 0; i < N; i++)
      for (int j = 0; j < N; j++) P_[i][j] = (i == j) ? 10.0f : 0;
  }
  n_++;
}

template class Rls<6>;
template class Rls<4>;

// ---------------- controller ----------------
void ClimateController::begin() {
  tModel_.reset();
  hModel_.reset();
}

void ClimateController::features(float airC, const float *u, float *x) const {
  x[0] = 1;
  x[1] = (airC - 20.0f) / 10.0f;   // scaled so all inputs are near 0..1
  x[2] = u[0];                     // heat
  x[3] = u[1];                     // fan
  x[4] = u[2];                     // cool
  x[5] = u[3];                     // light (LEDs warm the box too)
}

Outputs ClimateController::rules(const Readings &r, const StageProfile &s, float target, uint32_t now) {
  Outputs o;
  float t = r.airC;
  if (t < target - 0.5f) heatOn_ = true;
  if (t > target + 0.2f) heatOn_ = false;
  o.heat = heatOn_ ? 1 : 0;
  if (t > target + 1.0f) coolWant_ = true;
  if (t < target + 0.2f) coolWant_ = false;
  o.cool = coolWant_;
  // The fan only circulates here: without a room sensor the rules cannot tell whether
  // room air is cooler or warmer than the box. Every 2 hours, while the temperature is
  // close to target, it runs harder for 10 minutes so the model can learn what it does.
  o.fan = 0.2f;
  if (fabsf(t - target) < 1.0f && (now / 60000UL) % 120 < 10) o.fan = 0.6f;
  return o;
}

// Try each combination for the next 10 minutes with the learned model and keep the
// cheapest: squared temperature error plus a small energy cost. Actuators the model has
// not seen in use keep the setting the rules chose.
void ClimateController::lookAhead(const Readings &r, const StageProfile &s, float target, Outputs &o) {
  static const float HEAT[] = {0, 0.25f, 0.5f, 0.75f, 1};
  static const float FAN[] = {0.2f, 0.5f, 1};
  static const float COOL[] = {0, 1};
  float ruleHeat = o.heat, ruleFan = o.fan, ruleCool = o.cool ? 1 : 0;
  const float *hs = knownHeat() ? HEAT : &ruleHeat; int nh = knownHeat() ? 5 : 1;
  const float *fs = knownFan() ? FAN : &ruleFan;    int nf = knownFan() ? 3 : 1;
  const float *cs = knownCool() ? COOL : &ruleCool; int nc = knownCool() ? 2 : 1;
  float best = 1e9f, bestEnd = r.airC;
  float x[6];
  for (int ih = 0; ih < nh; ih++)
    for (int jf = 0; jf < nf; jf++)
      for (int kc = 0; kc < nc; kc++) {
        float h = hs[ih], f = fs[jf], c = cs[kc];
        if (h > 0 && c > 0.5f) continue;                    // never heat and cool together
        float u[5] = {h, f, c, o.light, 0};
        float t = r.airC, cost = 0;
        for (int k = 0; k < 10; k++) {
          features(t, u, x);
          t += tModel_.predict(x);
          float e = fmaxf(0, fabsf(t - target) - band);
          cost += e * e;
        }
        cost += energyWeight * (h * 1.0f + f * 0.15f + c * 1.5f);   // relative power: heater, fan, cooler
        if ((c > 0.5f) != coolOn_) cost += 0.5f;             // do not chatter the cooler
        if (cost < best) { best = cost; bestEnd = t; o.heat = h; o.fan = f; o.cool = c > 0.5f; }
      }
  predC_ = bestEnd;
}

Outputs ClimateController::step(const Readings &r, const StageProfile &s, int hour, uint32_t now) {
  bool day = hour >= DAY_START_HOUR && hour < DAY_END_HOUR;
  float target = day ? s.dayC : s.nightC;
  targetC = target;
  Outputs o;
  if (!powered_) return o;     // no 12 V: everything off

  // light: hold the target lux, so daylight lets the LEDs dim instead of running full
  bool lightPeriod = s.lightHours > 0 && ((hour - LIGHT_ON_HOUR + 24) % 24) < s.lightHours;
  static float lightDuty = 0;
  if (!lightPeriod) lightDuty = 0;
  else if (fresh(r.lux, r.luxAt, now)) lightDuty = clamp01(lightDuty + 0.25f * (s.lux - r.lux) / s.lux);
  else lightDuty = 0.7f;                               // no light sensor: fixed level
  o.light = lightDuty;

  if (fresh(r.airC, r.airAt, now)) {
    Outputs b = rules(r, s, target, now);
    o.heat = b.heat; o.fan = b.fan; o.cool = b.cool;
    if (useModel_) lookAhead(r, s, target, o);
    else predC_ = NAN;
  }

  // humidity: mist below the band, extra fan above it
  if (fresh(r.rh, r.airAt, now)) {
    float mid = (s.rhLow + s.rhHigh) / 2;
    if (useRhModel_) {
      float x[4] = {1, (r.rh - 50) / 25.0f, 1, o.fan}, rhOn = r.rh, rhOff = r.rh;
      for (int k = 0; k < 10; k++) {
        x[1] = (rhOn - 50) / 25.0f; x[2] = 1; rhOn += hModel_.predict(x);
        x[1] = (rhOff - 50) / 25.0f; x[2] = 0; rhOff += hModel_.predict(x);
      }
      mistOn_ = fabsf(rhOn - mid) + 1.0f < fabsf(rhOff - mid);   // 1 % margin pays for the water
    } else {
      if (r.rh < s.rhLow) mistOn_ = true;
      if (r.rh > mid) mistOn_ = false;
    }
    o.mist = mistOn_ ? 1 : 0;
    if (r.rh > s.rhHigh) o.fan = fmaxf(o.fan, 0.7f);
  }

  // cooler (compressor) protection: at least 2 minutes on, 5 minutes off before a restart
  if (o.cool != coolOn_) {
    uint32_t since = now - coolChanged_;
    bool allowed = coolChanged_ == 0 || (coolOn_ ? since >= COOL_MIN_ON_MS : since >= COOL_REST_MS);
    if (allowed) { coolOn_ = o.cool; coolChanged_ = now; }
    else o.cool = coolOn_;
  }
  if (o.cool) o.heat = 0;

  // manual overrides from the display, MQTT or serial
  if (over.heat >= 0) o.heat = over.heat;
  if (over.fan >= 0) o.fan = over.fan;
  if (over.mist >= 0) o.mist = over.mist;
  if (over.light >= 0) o.light = over.light;
  if (over.cool >= 0) o.cool = over.cool > 0.5f;

  // after a power cut the cooler rests even if it is set to on by hand
  if (resting_ && now - restFrom_ >= COOL_REST_MS) resting_ = false;
  if (resting_) o.cool = false;

  safety(r, now, o);
  coolRan_ = o.cool;

  sumU_[0] += o.heat; sumU_[1] += o.fan; sumU_[2] += o.cool; sumU_[3] += o.light; sumU_[4] += o.mist;
  sumN_++;
  return o;
}

void ClimateController::restCooler(uint32_t now) {
  coolOn_ = coolRan_ = false;
  coolChanged_ = now ? now : 1;      // 0 means "never switched"
  resting_ = true;
  restFrom_ = now;
}

void ClimateController::setPower(bool on, uint32_t now) {
  if (on == powered_) return;
  powered_ = on;
  if (!on && coolRan_) restCooler(now);
  heatOn_ = mistOn_ = coolWant_ = false;
  predC_ = NAN;
  // Drop the unfinished minute, and start the next one from a fresh reading.
  prevAir_ = prevRh_ = NAN;
  for (int i = 0; i < 5; i++) sumU_[i] = 0;
  sumN_ = 0;
}

void ClimateController::safety(const Readings &r, uint32_t now, Outputs &o) {
  if (!fresh(r.airC, r.airAt, now)) {          // no air reading: nothing that heats or wets
    o.heat = 0; o.mist = 0; o.cool = false; o.fan = 0.3f;
    return;
  }
  if (r.airC > AIR_MAX_C) { o.heat = 0; o.fan = 1; }
  if (r.airC < AIR_MIN_C) { o.heat = 1; o.cool = false; }
  if (!isnan(r.rh) && r.rh > RH_MAX) o.mist = 0;
  o.heat = clamp01(o.heat); o.fan = clamp01(o.fan); o.mist = clamp01(o.mist); o.light = clamp01(o.light);
}

void ClimateController::learn(const Readings &r, uint32_t now) {
  if (!powered_) return;
  if (sumN_ > 0) for (int i = 0; i < 5; i++) lastU_[i] = sumU_[i] / sumN_;
  for (int i = 0; i < 5; i++) sumU_[i] = 0;
  sumN_ = 0;

  if (fresh(r.airC, r.airAt, now)) {
    if (!isnan(prevAir_)) {
      float x[6];
      features(prevAir_, lastU_, x);
      float y = r.airC - prevAir_;
      if (tModel_.samples() > 10) tempMae_ = 0.95f * tempMae_ + 0.05f * fabsf(tModel_.predict(x) - y);
      tModel_.update(x, y);
    }
    prevAir_ = r.airC;
  } else prevAir_ = NAN;

  if (fresh(r.rh, r.airAt, now)) {
    if (!isnan(prevRh_)) {
      float x[4] = {1, (prevRh_ - 50) / 25.0f, lastU_[4], lastU_[1]};
      float y = r.rh - prevRh_;
      if (hModel_.samples() > 10) rhMae_ = 0.95f * rhMae_ + 0.05f * fabsf(hModel_.predict(x) - y);
      hModel_.update(x, y);
    }
    prevRh_ = r.rh;
  } else prevRh_ = NAN;

  // Use the model only once it predicts well and makes physical sense: the box must
  // settle rather than run away, a heater it has seen must warm, a cooler must cool.
  usedHeat_ = usedHeat_ * 0.995f + (lastU_[0] > 0.2f ? 1 : 0);
  usedFan_ = usedFan_ * 0.995f + (lastU_[1] > 0.4f ? 1 : 0);
  usedCool_ = usedCool_ * 0.995f + (lastU_[2] > 0.5f ? 1 : 0);
  const float *t = tModel_.theta;
  bool sane = t[1] < 0 && (!knownHeat() || t[2] > 0.005f) && (!knownCool() || t[4] < -0.005f);
  bool useful = knownHeat() || knownCool() || knownFan();
  if (allowModel && tModel_.samples() >= 60 && sane && useful && tempMae_ < 0.15f) useModel_ = true;
  if (!sane || tempMae_ > 0.25f) useModel_ = false;
  const float *h = hModel_.theta;
  bool rhSane = h[2] > 0.05f && h[1] < 0;
  if (allowModel && hModel_.samples() >= 60 && rhSane && rhMae_ < 1.0f) useRhModel_ = true;
  if (!rhSane || rhMae_ > 2.0f) useRhModel_ = false;
}
