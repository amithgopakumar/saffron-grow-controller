// Saffron Grow Controller: pins, timing and growth-stage targets.
// Pin numbers match the Saffron Grow Controller v1 PCB (hardware/ folder).
#pragma once
#include <Arduino.h>

// ---------- pins (ESP32-S3-WROOM-1) ----------
#define PIN_DHT22       4    // air temperature + humidity, 4.7k pull-up on board
#define PIN_DS18B20     5    // corm tray / substrate temperature, 4.7k pull-up on board
#define PIN_SDA         8    // BH1750 light sensor and the Qwiic port
#define PIN_SCL         9
#define PIN_NEX_TX      17   // to Nextion RX
#define PIN_NEX_RX      18   // from Nextion TX
#define PIN_HEAT        10   // MOSFET output 1, 12 V
#define PIN_FAN         11   // MOSFET output 2, 12 V, PWM
#define PIN_MIST        12   // MOSFET output 3, 12 V
#define PIN_LIGHT       13   // MOSFET output 4, 12 V, PWM (LED grow light)
#define PIN_RELAY1      14   // relay module input 1 (open drain, active low module)
#define PIN_RELAY2      21   // relay module input 2
#define PIN_SD_CS       38
#define PIN_SD_SCK      39
#define PIN_SD_MOSI     40
#define PIN_SD_MISO     41
#define PIN_STATUS_LED  47
#define PIN_BOOT_BTN    0    // BOOT button, also the user button

// ---------- timing (ms) ----------
#define SENSOR_PERIOD_MS    2500UL   // DHT22 needs at least 2 s between reads
#define CONTROL_PERIOD_MS   10000UL
#define MODEL_PERIOD_MS     60000UL  // one learning step per minute
#define LOG_PERIOD_MS       60000UL
#define MQTT_PERIOD_MS      30000UL
#define DISPLAY_PERIOD_MS   1000UL
#define SLOW_WINDOW_MS      20000UL  // time-proportioning window for heater and mister

// ---------- safety limits ----------
#define AIR_MAX_C       32.0f   // heater forced off above this, fan forced on
#define AIR_MIN_C       2.0f    // heater forced on below this (frost guard)
#define RH_MAX          90.0f   // mister forced off above this
#define SENSOR_TIMEOUT_MS 60000UL  // no valid reading for this long: outputs go safe

// ---------- growth stages ----------
// Starting points for an indoor, soil-free saffron cycle. Check them against your
// own corms and sources and edit here. Temperatures in deg C, RH in %, light in lux.
struct StageProfile {
  const char *name;
  float dayC, nightC;     // air temperature targets
  float rhLow, rhHigh;    // humidity band
  float lux;              // light target while the light period is on (0 = dark)
  uint8_t lightHours;     // hours of light per day, starting at LIGHT_ON_HOUR
};

static const StageProfile STAGES[] = {
  // name         day   night  rhLo  rhHi   lux     h
  {"Dormant",     25.0, 25.0,  40,   55,    0,      0},   // summer storage: flower buds form at about 23-27 C
  {"Flowering",   17.0, 15.0,  55,   70,    0,      0},   // flowers emerge best near 17 C; light not needed
  {"Vegetative",  16.0, 10.0,  50,   65,    15000,  10},  // leaves feed the new daughter corms
  {"Senescence",  20.0, 16.0,  40,   55,    10000,  12},  // leaves dry off before the next dormancy
};
#define STAGE_COUNT (sizeof(STAGES) / sizeof(STAGES[0]))
#define DEFAULT_STAGE   0
#define LIGHT_ON_HOUR   7        // light period starts at 07:00 local time
#define DAY_START_HOUR  7        // day temperature from 07:00 ...
#define DAY_END_HOUR    19       // ... to 19:00

// ---------- network ----------
// Wi-Fi and MQTT settings live in secrets.h (copy secrets_example.h).
#define TZ_INFO "IST-5:30"       // POSIX time zone string, India by default
#define MQTT_TOPIC_BASE "saffron"
