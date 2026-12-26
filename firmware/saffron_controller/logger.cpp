#include "logger.h"
#include <SPI.h>
#include <SD.h>

static SPIClass sdSpi(FSPI);

bool SdLogger::begin(int sck, int miso, int mosi, int cs) {
  cs_ = cs;
  sdSpi.begin(sck, miso, mosi, cs);
  ok_ = SD.begin(cs, sdSpi, 10000000);
  return ok_;
}

bool SdLogger::write(const String &fileName, const char *header, const String &row) {
  if (!ok_) {                        // card pulled or not there at boot: try again
    ok_ = SD.begin(cs_, sdSpi, 10000000);
    if (!ok_) return false;
  }
  bool isNew = !SD.exists(fileName);
  File f = SD.open(fileName, FILE_APPEND);
  if (!f) { ok_ = false; return false; }
  if (isNew) f.println(header);
  f.println(row);
  f.close();
  return true;
}
