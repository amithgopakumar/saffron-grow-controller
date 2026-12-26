// Minimal MQTT 3.1.1 client: QoS 0 publish, one subscription, keep-alive.
// Enough for a status topic and a command topic without an extra library.
#pragma once
#include <Arduino.h>
#include <WiFiClient.h>

class MqttLite {
 public:
  typedef void (*Handler)(const String &topic, const String &payload);
  void configure(const char *host, uint16_t port, const char *clientId,
                 const char *user, const char *pass, const char *subTopic, Handler h);
  void loop();                                   // call often: connects, pings, reads
  bool publish(const String &topic, const String &payload, bool retain = false);
  bool connected() { return up_ && client_.connected(); }
 private:
  bool connect();
  void writeString(uint8_t *buf, size_t &n, const char *s);
  bool sendPacket(uint8_t type, const uint8_t *body, size_t len);
  bool readPacket(uint8_t &type, uint8_t *body, size_t &len, size_t cap, uint32_t timeoutMs);
  WiFiClient client_;
  const char *host_ = "", *id_ = "", *user_ = "", *pass_ = "", *sub_ = "";
  uint16_t port_ = 1883;
  Handler handler_ = nullptr;
  bool up_ = false;
  uint32_t lastTx_ = 0, lastTry_ = 0;
};
