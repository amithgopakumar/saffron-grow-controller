#include "mqtt_lite.h"
#include <WiFi.h>

void MqttLite::configure(const char *host, uint16_t port, const char *clientId,
                         const char *user, const char *pass, const char *subTopic, Handler h) {
  host_ = host; port_ = port; id_ = clientId; user_ = user; pass_ = pass; sub_ = subTopic; handler_ = h;
}

void MqttLite::writeString(uint8_t *buf, size_t &n, const char *s) {
  size_t l = strlen(s);
  buf[n++] = l >> 8; buf[n++] = l & 0xFF;
  memcpy(buf + n, s, l); n += l;
}

bool MqttLite::sendPacket(uint8_t type, const uint8_t *body, size_t len) {
  uint8_t head[5]; size_t h = 0;
  head[h++] = type;
  size_t rem = len;
  do { uint8_t b = rem % 128; rem /= 128; if (rem) b |= 0x80; head[h++] = b; } while (rem && h < 5);
  if (client_.write(head, h) != h) return false;
  if (len && client_.write(body, len) != len) return false;
  lastTx_ = millis();
  return true;
}

bool MqttLite::readPacket(uint8_t &type, uint8_t *body, size_t &len, size_t cap, uint32_t timeoutMs) {
  uint32_t t0 = millis();
  auto getByte = [&](uint8_t &b) {
    while (!client_.available()) { if (millis() - t0 > timeoutMs || !client_.connected()) return false; delay(1); }
    b = client_.read(); return true;
  };
  uint8_t b;
  if (!getByte(type)) return false;
  size_t rem = 0, mul = 1;
  do { if (!getByte(b)) return false; rem += (b & 0x7F) * mul; mul *= 128; } while ((b & 0x80) && mul < 2097152);
  len = rem;
  for (size_t i = 0; i < rem; i++) {
    if (!getByte(b)) return false;
    if (i < cap) body[i] = b;
  }
  return rem <= cap;   // too long: read and dropped
}

bool MqttLite::connect() {
  if (!client_.connect(host_, port_)) return false;
  uint8_t buf[256]; size_t n = 0;
  const uint8_t proto[] = {0, 4, 'M', 'Q', 'T', 'T', 4};
  memcpy(buf, proto, sizeof(proto)); n = sizeof(proto);
  uint8_t flags = 0x02;                      // clean session
  if (user_[0]) flags |= 0x80;
  if (pass_[0]) flags |= 0x40;
  buf[n++] = flags;
  buf[n++] = 0; buf[n++] = 60;               // keep-alive 60 s
  writeString(buf, n, id_);
  if (user_[0]) writeString(buf, n, user_);
  if (pass_[0]) writeString(buf, n, pass_);
  if (!sendPacket(0x10, buf, n)) { client_.stop(); return false; }
  uint8_t type, ack[4]; size_t len;
  if (!readPacket(type, ack, len, sizeof(ack), 3000) || type != 0x20 || len < 2 || ack[1] != 0) {
    client_.stop(); return false;
  }
  if (sub_[0]) {
    n = 0; buf[n++] = 0; buf[n++] = 1;       // packet id 1
    writeString(buf, n, sub_);
    buf[n++] = 0;                             // QoS 0
    sendPacket(0x82, buf, n);
  }
  return true;
}

void MqttLite::loop() {
  if (!host_[0] || WiFi.status() != WL_CONNECTED) { up_ = false; return; }
  if (!client_.connected()) {
    up_ = false;
    if (millis() - lastTry_ < 10000UL) return;
    lastTry_ = millis();
    up_ = connect();
    return;
  }
  static uint8_t body[512];
  while (client_.available()) {
    uint8_t type; size_t len;
    if (!readPacket(type, body, len, sizeof(body) - 1, 500)) break;
    if ((type & 0xF0) == 0x30 && len >= 2 && handler_) {        // PUBLISH from the broker
      size_t tl = (body[0] << 8) | body[1];
      size_t p = 2 + tl + (((type >> 1) & 3) ? 2 : 0);          // skip packet id if QoS > 0
      if (p > len) continue;
      String topic, payload;
      for (size_t i = 2; i < 2 + tl; i++) topic += (char)body[i];
      for (size_t i = p; i < len; i++) payload += (char)body[i];
      handler_(topic, payload);
    }
  }
  if (millis() - lastTx_ > 30000UL) {
    const uint8_t none[1] = {0};
    sendPacket(0xC0, none, 0);                                   // PINGREQ
  }
}

bool MqttLite::publish(const String &topic, const String &payload, bool retain) {
  if (!connected()) return false;
  size_t n = 0, cap = topic.length() + payload.length() + 2;
  uint8_t *buf = (uint8_t *)malloc(cap);
  if (!buf) return false;
  writeString(buf, n, topic.c_str());
  memcpy(buf + n, payload.c_str(), payload.length()); n += payload.length();
  bool ok = sendPacket(0x30 | (retain ? 1 : 0), buf, n);
  free(buf);
  return ok;
}
