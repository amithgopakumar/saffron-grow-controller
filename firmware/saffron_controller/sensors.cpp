#include "sensors.h"
#include <Wire.h>
#include "driver/gpio.h"

// Both one-wire style sensors share the same pin setup: open-drain output with the
// input enabled, so the line is pulled low by us and pulled high by the 4.7k resistor.
static portMUX_TYPE wireMux = portMUX_INITIALIZER_UNLOCKED;
static inline void lineLow(uint8_t p) { gpio_set_level((gpio_num_t)p, 0); }
static inline void lineRelease(uint8_t p) { gpio_set_level((gpio_num_t)p, 1); }
static inline int lineRead(uint8_t p) { return gpio_get_level((gpio_num_t)p); }

// ---------------- DHT22 ----------------
void Dht22::begin() {
  pinMode(pin_, INPUT | OUTPUT_OPEN_DRAIN);
  lineRelease(pin_);
}

// Time (us) the line stays at `level`, or -1 after timeoutUs.
int32_t Dht22::pulse(int level, uint32_t timeoutUs) {
  uint32_t start = micros();
  while (lineRead(pin_) == level) {
    if (micros() - start > timeoutUs) return -1;
  }
  return (int32_t)(micros() - start);
}

bool Dht22::read(float &tempC, float &rh) {
  uint8_t d[5] = {0};
  int32_t lowT[40], highT[40];
  lineLow(pin_);
  delayMicroseconds(1200);          // start signal, at least 1 ms
  bool ok = true;
  portENTER_CRITICAL(&wireMux);     // about 5 ms with interrupts off on this core
  lineRelease(pin_);
  delayMicroseconds(10);                          // let the pull-up lift the line first
  if (pulse(HIGH, 100) < 0) ok = false;           // wait for the sensor to answer
  if (ok && pulse(LOW, 100) < 0) ok = false;      // 80 us low
  if (ok && pulse(HIGH, 100) < 0) ok = false;     // 80 us high
  for (int i = 0; ok && i < 40; i++) {
    lowT[i] = pulse(LOW, 100);                    // 50 us low before each bit
    highT[i] = pulse(HIGH, 100);                  // 26 us = 0, 70 us = 1
    if (lowT[i] < 0 || highT[i] < 0) ok = false;
  }
  portEXIT_CRITICAL(&wireMux);
  if (!ok) return false;
  for (int i = 0; i < 40; i++) {
    d[i / 8] <<= 1;
    if (highT[i] > lowT[i]) d[i / 8] |= 1;
  }
  if (((d[0] + d[1] + d[2] + d[3]) & 0xFF) != d[4]) return false;
  rh = ((d[0] << 8) | d[1]) * 0.1f;
  int16_t t = ((d[2] & 0x7F) << 8) | d[3];
  tempC = (d[2] & 0x80 ? -t : t) * 0.1f;
  return rh >= 0 && rh <= 100 && tempC > -40 && tempC < 80;
}

// ---------------- DS18B20 ----------------
bool Ds18b20::begin() {
  pinMode(pin_, INPUT | OUTPUT_OPEN_DRAIN);
  lineRelease(pin_);
  return reset();
}

bool Ds18b20::reset() {
  lineLow(pin_);
  delayMicroseconds(480);
  portENTER_CRITICAL(&wireMux);
  lineRelease(pin_);
  delayMicroseconds(70);
  bool present = lineRead(pin_) == 0;   // sensor pulls low to say it is there
  portEXIT_CRITICAL(&wireMux);
  delayMicroseconds(410);
  return present;
}

void Ds18b20::writeBit(bool b) {
  portENTER_CRITICAL(&wireMux);
  lineLow(pin_);
  delayMicroseconds(b ? 6 : 60);
  lineRelease(pin_);
  portEXIT_CRITICAL(&wireMux);
  delayMicroseconds(b ? 64 : 10);
}

bool Ds18b20::readBit() {
  portENTER_CRITICAL(&wireMux);
  lineLow(pin_);
  delayMicroseconds(6);
  lineRelease(pin_);
  delayMicroseconds(9);
  bool b = lineRead(pin_);
  portEXIT_CRITICAL(&wireMux);
  delayMicroseconds(55);
  return b;
}

void Ds18b20::writeByte(uint8_t v) {
  for (int i = 0; i < 8; i++) writeBit(v & (1 << i));
}

uint8_t Ds18b20::readByte() {
  uint8_t v = 0;
  for (int i = 0; i < 8; i++) if (readBit()) v |= 1 << i;
  return v;
}

uint8_t Ds18b20::crc8(const uint8_t *data, uint8_t len) {
  uint8_t crc = 0;
  while (len--) {
    uint8_t in = *data++;
    for (int i = 0; i < 8; i++) {
      uint8_t mix = (crc ^ in) & 1;
      crc >>= 1;
      if (mix) crc ^= 0x8C;
      in >>= 1;
    }
  }
  return crc;
}

void Ds18b20::startConversion() {
  if (!reset()) return;
  writeByte(0xCC);   // skip ROM: only one sensor on this pin
  writeByte(0x44);   // convert T
}

bool Ds18b20::readTemp(float &tempC) {
  if (!reset()) return false;
  writeByte(0xCC);
  writeByte(0xBE);   // read scratchpad
  uint8_t s[9];
  for (int i = 0; i < 9; i++) s[i] = readByte();
  if (crc8(s, 8) != s[8]) return false;
  int16_t raw = (s[1] << 8) | s[0];
  if (raw == 0x0550) return false;   // 85.0 C power-on value: no conversion yet
  tempC = raw / 16.0f;
  return tempC > -55 && tempC < 125;
}

// ---------------- BH1750 ----------------
bool Bh1750::begin(uint8_t addr) {
  addr_ = addr;
  Wire.beginTransmission(addr_);
  Wire.write(0x01);                  // power on
  if (Wire.endTransmission() != 0) return false;
  Wire.beginTransmission(addr_);
  Wire.write(0x10);                  // continuous high-resolution mode, 1 lx steps
  return Wire.endTransmission() == 0;
}

bool Bh1750::read(float &lux) {
  if (Wire.requestFrom((int)addr_, 2) != 2) return false;
  uint16_t raw = (Wire.read() << 8) | Wire.read();
  lux = raw / 1.2f;
  return true;
}
