// PRO305 A3 starter: cloud-connected greenhouse node (ESP32 in Wokwi)
// Same sensors/actuators as A2, plus: TLS + username/password to EMQX Cloud,
// Last Will ("offline"), retained status, topic hierarchy, QoS 1 for commands.

#include <WiFi.h>
#include <WiFiClientSecure.h>
#include <PubSubClient.h>
#include <DHTesp.h>
#include <ESP32Servo.h>
#include <ArduinoJson.h>
#include "secrets.h"

const int PIN_DHT = 15, PIN_LDR = 34, PIN_PIR = 27, PIN_SOIL = 35;
const int PIN_FAN = 26, PIN_PUMP = 25, PIN_BUZZ = 33, PIN_VENT = 13;
const float FAN_ON_TEMP = 30.0, FAN_OFF_TEMP = 27.0;
const int SOIL_DRY = 30, SOIL_WET = 45;
const unsigned long SEND_EVERY_MS = 10000;     // 10 s keeps the free cloud tier happy

WiFiClientSecure net;
PubSubClient mqtt(net);
DHTesp dht;
Servo vent;
bool fanOn = false, pumpOn = false, manual = false;
String base, tData, tEvent, tCmd, tStatus;
unsigned long lastSend = 0;

void publishEvent(const char* actuator, bool state, const char* reason) {
  StaticJsonDocument<200> e;
  e["node"] = NODE_ID; e["actuator"] = actuator; e["state"] = state ? "ON" : "OFF"; e["reason"] = reason;
  char buf[200]; serializeJson(e, buf);
  mqtt.publish(tEvent.c_str(), buf);
}
void setFan(bool on, const char* why) { if (on == fanOn) return; fanOn = on; digitalWrite(PIN_FAN, on); vent.write(on ? 90 : 0); publishEvent("fan", on, why); }
void setPump(bool on, const char* why) { if (on == pumpOn) return; pumpOn = on; digitalWrite(PIN_PUMP, on); publishEvent("pump", on, why); }

void onCommand(char* topic, byte* payload, unsigned int len) {
  String msg; for (unsigned int i = 0; i < len; i++) msg += (char)payload[i];
  msg.trim();
  if (msg == "AUTO") { manual = false; return; }
  manual = true;
  if (msg == "FAN_ON") setFan(true, "remote");   else if (msg == "FAN_OFF") setFan(false, "remote");
  else if (msg == "PUMP_ON") setPump(true, "remote"); else if (msg == "PUMP_OFF") setPump(false, "remote");
}

// ---- connection with clear status messages (read these in the Serial Monitor) ----
const char* mqttReason(int rc) {
  switch (rc) {
    case -4: return "broker did not answer in time (keepalive timeout)";
    case -3: return "connection to the broker was lost";
    case -2: return "could not reach the broker (network or broker busy)";
    case -1: return "disconnected";
    case  1: return "broker refused: wrong MQTT protocol version";
    case  2: return "broker refused: client ID rejected";
    case  3: return "broker unavailable";
    case  4: return "broker refused: wrong username or password";
    case  5: return "broker refused: not authorised";
    default: return "unknown";
  }
}

void connectWiFi() {
  if (WiFi.status() == WL_CONNECTED) return;
  int attempt = 1;
  while (WiFi.status() != WL_CONNECTED) {
    Serial.printf("[WiFi] Step 1/2: connecting to Wokwi-GUEST (attempt %d)", attempt);
    if (attempt > 1) WiFi.disconnect();                      // only reset after a failed try
    WiFi.begin("Wokwi-GUEST", "", 6);                        // Wokwi's simulated Wi-Fi
    unsigned long start = millis();
    while (WiFi.status() != WL_CONNECTED && millis() - start < 30000) { delay(500); Serial.print("."); }
    if (WiFi.status() == WL_CONNECTED) break;
    Serial.println("\n[WiFi] FAILED after 30 s - Wokwi's network is busy. Retrying...");
    if (++attempt > 3) Serial.println("[WiFi] Still failing: press Stop, wait 30 s, press Play. If it keeps failing, try again later.");
  }
  Serial.print("\n[WiFi] OK - connected, IP "); Serial.println(WiFi.localIP());
}

void connectAll() {
  connectWiFi();
  int attempt = 1;
  while (!mqtt.connected()) {
    if (WiFi.status() != WL_CONNECTED) { Serial.println("[WiFi] Lost Wi-Fi"); connectWiFi(); }
    Serial.printf("[MQTT] Step 2/2: connecting to %s:%d with TLS as %s (attempt %d)...\n", MQTT_HOST, 8883, MQTT_USER, attempt);
    String id = String(TEAM_ID) + "-" + NODE_ID + "-" + String(random(10000));
    // Last Will: if this node drops off, the broker publishes "offline" (retained, QoS 1)
    if (mqtt.connect(id.c_str(), MQTT_USER, MQTT_PASS, tStatus.c_str(), 1, true, "offline")) {
      mqtt.publish(tStatus.c_str(), "online", true);
      mqtt.subscribe(tCmd.c_str(), 1);              // commands at QoS 1
      Serial.println("[MQTT] OK - connected with TLS. Sending a reading every 10 s:");
    } else {
      int rc = mqtt.state();
      Serial.printf("[MQTT] FAILED rc=%d: %s. Retrying in 5 s...\n", rc, mqttReason(rc));
      if (rc == 4 || rc == 5) Serial.println("[MQTT] Check MQTT_USER and MQTT_PASS in secrets.h match the device login in EMQX (Access Control > Authentication).");
      if (++attempt > 6) Serial.println("[MQTT] Still failing: press Stop, wait 30 s, press Play. If it keeps failing, email your lecturer.");
      delay(5000);
    }
  }
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_PIR, INPUT); pinMode(PIN_FAN, OUTPUT); pinMode(PIN_PUMP, OUTPUT); pinMode(PIN_BUZZ, OUTPUT);
  dht.setup(PIN_DHT, DHTesp::DHT22);
  vent.attach(PIN_VENT); vent.write(0);
  base   = String("aiat/pro305/") + TEAM_ID + "/" + NODE_ID;
  tData = base + "/data"; tEvent = base + "/event"; tCmd = base + "/cmd"; tStatus = base + "/status";
  // Encrypted connection. setInsecure() skips certificate checking to keep the starter simple;
  // loading the broker's CA certificate instead is a good security improvement for your report.
  net.setInsecure();
  mqtt.setServer(MQTT_HOST, 8883);
  mqtt.setKeepAlive(60);      // tolerate a slowed-down simulation (e.g. Wokwi tab in the background)
  mqtt.setSocketTimeout(30);
  mqtt.setBufferSize(512);
  mqtt.setCallback(onCommand);
  connectAll();
}

void loop() {
  if (!mqtt.connected()) { Serial.printf("[MQTT] Connection lost: %s\n", mqttReason(mqtt.state())); connectAll(); }
  mqtt.loop();
  if (millis() - lastSend < SEND_EVERY_MS) return;
  lastSend = millis();

  TempAndHumidity th = dht.getTempAndHumidity();
  if (isnan(th.temperature) || isnan(th.humidity)) { Serial.println("DHT read error, skipping"); return; }
  int light = map(analogRead(PIN_LDR), 0, 4095, 100, 0);
  int soil  = map(analogRead(PIN_SOIL), 0, 4095, 0, 100);
  bool motion = digitalRead(PIN_PIR);

  if (!manual) {
    if (th.temperature >= FAN_ON_TEMP) setFan(true, "temp high"); else if (th.temperature <= FAN_OFF_TEMP) setFan(false, "temp ok");
    if (soil <= SOIL_DRY) setPump(true, "soil dry");        else if (soil >= SOIL_WET) setPump(false, "soil wet");
  }
  digitalWrite(PIN_BUZZ, motion);

  StaticJsonDocument<256> d;
  d["node"] = NODE_ID; d["temp"] = th.temperature; d["hum"] = th.humidity;
  d["light"] = light; d["soil"] = soil; d["motion"] = motion; d["fan"] = fanOn; d["pump"] = pumpOn;
  char buf[256]; serializeJson(d, buf);
  if (!mqtt.publish(tData.c_str(), buf)) Serial.print("[MQTT] WARNING not sent: ");
  Serial.println(buf);
}
