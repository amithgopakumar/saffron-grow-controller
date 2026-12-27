#include "nextion.h"

void Nextion::begin(HardwareSerial &port, int rxPin, int txPin, uint32_t baud) {
  port_ = &port;
  port_->begin(baud, SERIAL_8N1, rxPin, txPin);
  end();                      // flush anything half-sent at power-up
  sleep(false);               // it may still be asleep after a low battery
  port_->print("bkcmd=0");    // no return codes, so only our command lines come back
  end();
  port_->print("page 0");
  end();
}

void Nextion::end() {
  port_->write(0xFF); port_->write(0xFF); port_->write(0xFF);
}

void Nextion::setText(const char *component, const char *text) {
  if (!port_) return;
  port_->print(component);
  port_->print(".txt=\"");
  for (const char *p = text; *p; p++) if (*p != '"') port_->write(*p);
  port_->print("\"");
  end();
}

void Nextion::setDim(int percent) {
  if (!port_) return;
  port_->print("dim=");
  port_->print(percent);
  end();
}

void Nextion::sleep(bool on) {
  if (!port_) return;
  port_->print(on ? "sleep=1" : "sleep=0");
  end();
}

bool Nextion::poll(String &line) {
  if (!port_) return false;
  while (port_->available()) {
    int c = port_->read();
    if (c == 0xFF || c == 0x00) continue;   // frame ends and padding from the display
    if (c == '\n' || c == '\r') {
      if (buf_.length()) { line = buf_; buf_ = ""; return true; }
      continue;
    }
    if (c >= 0x20 && c < 0x7F && buf_.length() < 40) buf_ += (char)c;
    else buf_ = "";                          // binary event we do not use
  }
  return false;
}
