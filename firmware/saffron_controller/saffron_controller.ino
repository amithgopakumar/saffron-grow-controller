// Saffron Grow Controller firmware, ESP32-S3.
// Reads air temperature and humidity (DHT22), corm tray temperature (DS18B20) and light
// (BH1750); drives a heater, fan, mister and LED grow light from MOSFET outputs, plus a
// cooler and a spare load through a relay module. Shows values on a Nextion display,
// logs to microSD and publishes over MQTT.
//
// Arduino IDE: board "ESP32S3 Dev Module", USB CDC On Boot "Enabled",
// Flash 16 MB, PSRAM "OPI PSRAM". Or build with PlatformIO (platformio.ini).

#include <Wire.h>
#include <WiFi.h>
#include <Preferences.h>
#include <time.h>
#include "config.h"
#if __has_include("secrets.h")
#include "secrets.h"
#else
#include "secrets_example.h"
#endif
#include "sensors.h"
#include "control.h"
#include "nextion.h"
#include "logger.h"
#include "mqtt_lite.h"

Dht22 dht(PIN_DHT22);
Ds18b20 tray(PIN_DS18B20);
Bh1750 light;
ClimateController ctrl;
Nextion nex;
SdLogger sdlog;
MqttLite mqtt;
Preferences prefs;

Readings rd;
Outputs out;
uint8_t stage = DEFAULT_STAGE;
bool haveLight = false, haveTray = false;
uint32_t manualSetAt = 0;
int manualMinutes = DAY_START_HOUR * 60;   // clock used until NTP time arrives
String topicState, topicCmd;

const char *LOG_HEADER =
  "date,time,uptime_s,stage,air_c,rh,tray_c,lux,target_c,heat,fan,mist,light,cool,mode,pred_c";

// ---------- outputs ----------
enum { CH_FAN = 0, CH_LIGHT = 1 };

void setupOutputs() {
  for (int p : {PIN_HEAT, PIN_MIST, PIN_RELAY1, PIN_RELAY2, PIN_STATUS_LED}) {
    pinMode(p, OUTPUT);
    digitalWrite(p, LOW);
  }
  ledcSetup(CH_FAN, 25000, 8);     // 25 kHz: no fan whine
  ledcAttachPin(PIN_FAN, CH_FAN);
  ledcSetup(CH_LIGHT, 2000, 10);
  ledcAttachPin(PIN_LIGHT, CH_LIGHT);
  ledcWrite(CH_FAN, 0);
  ledcWrite(CH_LIGHT, 0);
}

// Heater and mister switch slowly: on for duty x window, then off.
void applyOutputs(uint32_t now) {
  uint32_t phase = now % SLOW_WINDOW_MS;
  digitalWrite(PIN_HEAT, phase < out.heat * SLOW_WINDOW_MS ? HIGH : LOW);
  digitalWrite(PIN_MIST, phase < out.mist * SLOW_WINDOW_MS ? HIGH : LOW);
  ledcWrite(CH_FAN, (uint32_t)(out.fan * 255));
  ledcWrite(CH_LIGHT, (uint32_t)(out.light * 1023));
  digitalWrite(PIN_RELAY1, out.cool ? HIGH : LOW);   // HIGH turns the driver FET on
  digitalWrite(PIN_RELAY2, out.aux ? HIGH : LOW);
}

// ---------- clock ----------
bool clockSynced() { return time(nullptr) > 1700000000; }

int minutesOfDay() {
  if (clockSynced()) {
    time_t t = time(nullptr); struct tm lt; localtime_r(&t, &lt);
    return lt.tm_hour * 60 + lt.tm_min;
  }
  return (manualMinutes + (millis() - manualSetAt) / 60000UL) % 1440;
}

// ---------- commands (serial, display, MQTT) ----------
float parseDuty(const String &v) {           // "auto" -> -1, "0".."100" -> 0..1
  if (v == "auto") return -1;
  float d = v.toFloat() / 100.0f;
  return d < 0 ? 0 : (d > 1 ? 1 : d);
}

String status();

void setStage(int s) {
  stage = (s + STAGE_COUNT) % STAGE_COUNT;
  prefs.putUChar("stage", stage);
}

String handleCommand(String c) {
  c.trim(); c.toLowerCase();
  int eq = c.indexOf('=');
  String k = eq < 0 ? c : c.substring(0, eq), v = eq < 0 ? "" : c.substring(eq + 1);
  if (k == "stage+") setStage(stage + 1);
  else if (k == "stage-") setStage(stage - 1);
  else if (k == "stage") setStage(v.toInt());
  else if (k == "auto") ctrl.over = Overrides();
  else if (k == "heat") ctrl.over.heat = parseDuty(v);
  else if (k == "fan") ctrl.over.fan = parseDuty(v);
  else if (k == "mist") ctrl.over.mist = parseDuty(v);
  else if (k == "light") ctrl.over.light = parseDuty(v);
  else if (k == "cool") ctrl.over.cool = parseDuty(v);
  else if (k == "aux") out.aux = v == "1" || v == "on";
  else if (k == "time" && v.length() >= 4) {
    int colon = v.indexOf(':');
    manualMinutes = v.substring(0, colon).toInt() * 60 + v.substring(colon + 1).toInt();
    manualSetAt = millis();
  }
  else if (k == "status") return status();
  else return "commands: stage=0..3 stage+ stage- auto heat|fan|mist|light|cool=0..100|auto aux=on|off time=HH:MM status";
  return "ok " + status();
}

String num(float v, int d = 1) { return isnan(v) ? String("null") : String(v, d); }

String status() {
  int m = minutesOfDay();
  char t[6]; snprintf(t, sizeof(t), "%02d:%02d", m / 60, m % 60);
  return String("{\"stage\":\"") + STAGES[stage].name + "\",\"air_c\":" + num(rd.airC) +
         ",\"rh\":" + num(rd.rh) + ",\"tray_c\":" + num(rd.trayC) + ",\"lux\":" + num(rd.lux, 0) +
         ",\"target_c\":" + num(ctrl.targetC) + ",\"heat\":" + num(out.heat * 100, 0) +
         ",\"fan\":" + num(out.fan * 100, 0) + ",\"mist\":" + num(out.mist * 100, 0) +
         ",\"light\":" + num(out.light * 100, 0) + ",\"cool\":" + (out.cool ? 1 : 0) +
         ",\"mode\":\"" + (ctrl.modelActive() ? "model" : "rules") + "\",\"pred_c\":" + num(ctrl.predictedC()) +
         ",\"model_err_c\":" + num(ctrl.tempError(), 3) + ",\"samples\":" + ctrl.samples() +
         ",\"time\":\"" + t + (clockSynced() ? "" : "?") + "\",\"sd\":" + (sdlog.ok() ? 1 : 0) + "}";
}

void onMqtt(const String &topic, const String &payload) {
  mqtt.publish(topicState, handleCommand(payload).substring(0, 400));
}

// ---------- display ----------
void updateDisplay() {
  char b[48];
  nex.setText("tStage", STAGES[stage].name);
  snprintf(b, sizeof(b), "%s C (set %.1f)", num(rd.airC).c_str(), ctrl.targetC); nex.setText("tAir", b);
  snprintf(b, sizeof(b), "%s %%", num(rd.rh, 0).c_str()); nex.setText("tRh", b);
  snprintf(b, sizeof(b), "%s C", num(rd.trayC).c_str()); nex.setText("tTray", b);
  snprintf(b, sizeof(b), "%s lx", num(rd.lux, 0).c_str()); nex.setText("tLux", b);
  snprintf(b, sizeof(b), "H%d F%d M%d L%d C%d", (int)(out.heat * 100), (int)(out.fan * 100),
           (int)(out.mist * 100), (int)(out.light * 100), out.cool ? 1 : 0);
  nex.setText("tOut", b);
  nex.setText("tMode", ctrl.modelActive() ? "Model" : "Rules");
  int m = minutesOfDay();
  snprintf(b, sizeof(b), "%02d:%02d%s", m / 60, m % 60, clockSynced() ? "" : "?"); nex.setText("tTime", b);
  nex.setText("tNet", WiFi.status() == WL_CONNECTED ? (mqtt.connected() ? "MQTT" : "WiFi") : "Offline");
}

// ---------- logging ----------
void logRow() {
  char date[12] = "nodate", tm[8];
  if (clockSynced()) {
    time_t t = time(nullptr); struct tm lt; localtime_r(&t, &lt);
    strftime(date, sizeof(date), "%Y-%m-%d", &lt);
  }
  int m = minutesOfDay(); snprintf(tm, sizeof(tm), "%02d:%02d", m / 60, m % 60);
  String row = String(date) + "," + tm + "," + (millis() / 1000) + "," + stage + "," + num(rd.airC) + "," +
               num(rd.rh) + "," + num(rd.trayC) + "," + num(rd.lux, 0) + "," + num(ctrl.targetC) + "," +
               num(out.heat, 2) + "," + num(out.fan, 2) + "," + num(out.mist, 2) + "," + num(out.light, 2) + "," +
               (out.cool ? 1 : 0) + "," + (ctrl.modelActive() ? "model" : "rules") + "," + num(ctrl.predictedC());
  String file = clockSynced() ? String("/log_") + date + ".csv" : String("/log_nodate.csv");
  file.replace("-", "");
  sdlog.write(file, LOG_HEADER, row);
}

// ---------- sensors ----------
void readSensors(uint32_t now) {
  float t, h;
  if (dht.read(t, h)) { rd.airC = t; rd.rh = h; rd.airAt = now; }
  if (haveTray) {
    float c;
    if (tray.readTemp(c)) { rd.trayC = c; rd.trayAt = now; }
    tray.startConversion();          // ready by the next call, 2.5 s later
  }
  float lx;
  if (haveLight && light.read(lx)) { rd.lux = lx; rd.luxAt = now; }
  else if (!haveLight) haveLight = light.begin();   // sensor plugged in later
}

// ---------- boot button: short press = next stage, hold 3 s = all automatic ----------
void checkButton(uint32_t now) {
  static uint32_t downAt = 0;
  static bool wasDown = false;
  bool down = digitalRead(PIN_BOOT_BTN) == LOW;
  if (down && !wasDown) downAt = now;
  if (!down && wasDown) {
    uint32_t held = now - downAt;
    if (held > 3000) ctrl.over = Overrides();
    else if (held > 50) setStage(stage + 1);
  }
  wasDown = down;
}

void setup() {
  setupOutputs();                    // everything off before anything else
  Serial.begin(115200);
  pinMode(PIN_BOOT_BTN, INPUT_PULLUP);
  prefs.begin("saffron", false);
  stage = prefs.getUChar("stage", DEFAULT_STAGE) % STAGE_COUNT;

  dht.begin();
  haveTray = tray.begin();
  if (haveTray) tray.startConversion();
  Wire.begin(PIN_SDA, PIN_SCL, 100000);
  haveLight = light.begin();
  nex.begin(Serial1, PIN_NEX_RX, PIN_NEX_TX);
  sdlog.begin(PIN_SD_SCK, PIN_SD_MISO, PIN_SD_MOSI, PIN_SD_CS);
  ctrl.begin();
  manualSetAt = millis();

  topicState = String(MQTT_TOPIC_BASE) + "/" + DEVICE_ID + "/state";
  topicCmd = String(MQTT_TOPIC_BASE) + "/" + DEVICE_ID + "/cmd";
  if (strlen(WIFI_SSID)) {
    WiFi.mode(WIFI_STA);
    WiFi.begin(WIFI_SSID, WIFI_PASS);   // connects in the background
    configTzTime(TZ_INFO, "pool.ntp.org", "time.google.com");
    mqtt.configure(MQTT_HOST, MQTT_PORT, DEVICE_ID, MQTT_USER, MQTT_PASS, topicCmd.c_str(), onMqtt);
  }
  Serial.printf("Saffron controller: stage %s, tray sensor %s, light sensor %s, SD %s\n",
                STAGES[stage].name, haveTray ? "yes" : "no", haveLight ? "yes" : "no", sdlog.ok() ? "yes" : "no");
}

void loop() {
  static uint32_t tSensor = 0, tControl = 0, tModel = 0, tLog = 0, tMqtt = 0, tDisp = 0;
  static String serialLine;
  uint32_t now = millis();

  if (now - tSensor >= SENSOR_PERIOD_MS) { tSensor = now; readSensors(now); }
  if (now - tControl >= CONTROL_PERIOD_MS) {
    tControl = now;
    out = ctrl.step(rd, STAGES[stage], minutesOfDay() / 60, now);
  }
  if (now - tModel >= MODEL_PERIOD_MS) { tModel = now; ctrl.learn(rd, now); }
  if (now - tLog >= LOG_PERIOD_MS) { tLog = now; logRow(); }
  if (now - tDisp >= DISPLAY_PERIOD_MS) { tDisp = now; updateDisplay(); }
  if (strlen(WIFI_SSID)) {
    mqtt.loop();
    if (now - tMqtt >= MQTT_PERIOD_MS && mqtt.connected()) { tMqtt = now; mqtt.publish(topicState, status(), true); }
  }
  applyOutputs(now);
  checkButton(now);

  String line;
  if (nex.poll(line)) handleCommand(line);
  while (Serial.available()) {
    char c = Serial.read();
    if (c == '\n' || c == '\r') { if (serialLine.length()) Serial.println(handleCommand(serialLine)); serialLine = ""; }
    else if (serialLine.length() < 60) serialLine += c;
  }

  // status LED: slow blink when all is well, fast blink without an air reading
  bool airOk = rd.airAt && now - rd.airAt < SENSOR_TIMEOUT_MS;
  digitalWrite(PIN_STATUS_LED, (now / (airOk ? 1000 : 150)) % 2);
  delay(5);
}
