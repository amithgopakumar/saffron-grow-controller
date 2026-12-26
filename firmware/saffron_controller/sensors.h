// Small drivers for the three sensors, so the sketch needs no extra libraries.
#pragma once
#include <Arduino.h>

// DHT22 / AM2302: air temperature and relative humidity on one data pin.
class Dht22 {
 public:
  explicit Dht22(uint8_t pin) : pin_(pin) {}
  void begin();
  bool read(float &tempC, float &rh);   // false on timeout or checksum error
 private:
  int32_t pulse(int level, uint32_t timeoutUs);
  uint8_t pin_;
};

// DS18B20 on its own 1-Wire bus (one sensor, skip-ROM addressing).
class Ds18b20 {
 public:
  explicit Ds18b20(uint8_t pin) : pin_(pin) {}
  bool begin();                 // true if a sensor answers the reset pulse
  void startConversion();       // takes 750 ms at 12-bit resolution
  bool readTemp(float &tempC);  // read the result of the last conversion
 private:
  bool reset();
  void writeBit(bool b);
  bool readBit();
  void writeByte(uint8_t v);
  uint8_t readByte();
  static uint8_t crc8(const uint8_t *data, uint8_t len);
  uint8_t pin_;
};

// BH1750 ambient light sensor on I2C, continuous high-resolution mode.
class Bh1750 {
 public:
  bool begin(uint8_t addr = 0x23);
  bool read(float &lux);
 private:
  uint8_t addr_ = 0x23;
};
