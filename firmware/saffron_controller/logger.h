// CSV log on the microSD card: one row a minute, one file a day once the clock is set.
// These rows are the training data for a future Edge Impulse model.
#pragma once
#include <Arduino.h>

class SdLogger {
 public:
  bool begin(int sck, int miso, int mosi, int cs);
  bool write(const String &fileName, const char *header, const String &row);
  bool ok() const { return ok_; }
 private:
  bool ok_ = false;
  int cs_ = -1;
};
