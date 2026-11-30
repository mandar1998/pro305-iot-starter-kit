// PRO305 starter: Smart Greenhouse sensor node (ESP32, simulated in Wokwi)
// Sensors: DHT22 (temp/humidity), LDR (light), PIR (motion), potentiometer (soil moisture)
// Actuators: fan relay, pump LED, buzzer, vent servo
// Publishes JSON readings every 5 s over MQTT; accepts commands on .../cmd

#include <WiFi.h>
#include <PubSubClient.h>
#include <DHTesp.h>
#include <ESP32Servo.h>
#include <ArduinoJson.h>

// ---- change STUDENT_ID to your own ID so your topics are unique ----
const char* STUDENT_ID = "A240224";
const char* BROKER = "broker.hivemq.com";   // free public broker (test only)
const int   PORT = 1883;

const int PIN_DHT = 15, PIN_LDR = 34, PIN_PIR = 27, PIN_SOIL = 35;
const int PIN_FAN = 26, PIN_PUMP = 25, PIN_BUZZ = 33, PIN_VENT = 13;

// thresholds with hysteresis
const float FAN_ON_TEMP = 30.0, FAN_OFF_TEMP = 27.0;     // deg C
const int   SOIL_DRY = 30, SOIL_WET = 45;      // % moisture

WiFiClient net;
PubSubClient mqtt(net);
DHTesp dht;
Servo vent;
bool fanOn = false, pumpOn = false, manual = false;
String topicData, topicEvent, topicCmd;
unsigned long lastSend = 0;

void publishEvent(const char* actuator, bool state, const char* reason) {
  StaticJsonDocument<200> e;
  e["node"] = STUDENT_ID; e["actuator"] = actuator; e["state"] = state ? "ON" : "OFF"; e["reason"] = reason;
  char buf[200]; serializeJson(e, buf); mqtt.publish(topicEvent.c_str(), buf);
}

void setFan(bool on, const char* why) {
  if (on == fanOn) return;
  fanOn = on; digitalWrite(PIN_FAN, on); vent.write(on ? 90 : 0);
  publishEvent("fan", on, why);
}
void setPump(bool on, const char* why) {
  if (on == pumpOn) return;
  pumpOn = on; digitalWrite(PIN_PUMP, on);
  publishEvent("pump", on, why);
}

void onCommand(char* topic, byte* payload, unsigned int len) {
  String msg; for (unsigned int i = 0; i < len; i++) msg += (char)payload[i];
  msg.trim();
  if (msg == "AUTO") manual = false;
  else { manual = true;
    if (msg == "FAN_ON") setFan(true, "manual"); else if (msg == "FAN_OFF") setFan(false, "manual");
    else if (msg == "PUMP_ON") setPump(true, "manual"); else if (msg == "PUMP_OFF") setPump(false, "manual");
  }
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
    Serial.printf("[MQTT] Step 2/2: connecting to %s:%d (attempt %d)...\n", BROKER, PORT, attempt);
    String id = String("pro305-") + STUDENT_ID + "-" + String(random(10000));
    if (mqtt.connect(id.c_str())) {
      mqtt.subscribe(topicCmd.c_str());
      Serial.println("[MQTT] OK - connected. Sending a reading every 5 s:");
    } else {
      int rc = mqtt.state();
      Serial.printf("[MQTT] FAILED rc=%d: %s. Retrying in 5 s...\n", rc, mqttReason(rc));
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
  topicData  = String("aiat/pro305/") + STUDENT_ID + "/greenhouse/data";
  topicEvent = String("aiat/pro305/") + STUDENT_ID + "/greenhouse/event";
  topicCmd   = String("aiat/pro305/") + STUDENT_ID + "/greenhouse/cmd";
  mqtt.setServer(BROKER, PORT); mqtt.setCallback(onCommand);
  mqtt.setKeepAlive(60);      // tolerate a slowed-down simulation (e.g. Wokwi tab in the background)
  mqtt.setSocketTimeout(30);
  connectAll();
}

void loop() {
  if (!mqtt.connected()) { Serial.printf("[MQTT] Connection lost: %s\n", mqttReason(mqtt.state())); connectAll(); }
  mqtt.loop();
  if (millis() - lastSend < 5000) return;
  lastSend = millis();

  TempAndHumidity th = dht.getTempAndHumidity();
  int light = map(analogRead(PIN_LDR), 0, 4095, 100, 0);   // % (brighter = higher)
  int soil  = map(analogRead(PIN_SOIL), 0, 4095, 0, 100);  // % moisture
  bool motion = digitalRead(PIN_PIR);

  if (isnan(th.temperature) || isnan(th.humidity)) { Serial.println("DHT read error, skipping"); return; }

  if (!manual) {
    if (th.temperature >= FAN_ON_TEMP) setFan(true, "temp high");
    else if (th.temperature <= FAN_OFF_TEMP) setFan(false, "temp ok");
    if (soil <= SOIL_DRY) setPump(true, "soil dry");
    else if (soil >= SOIL_WET) setPump(false, "soil wet");
  }
  digitalWrite(PIN_BUZZ, motion);                           // intruder alert

  StaticJsonDocument<256> d;
  d["node"] = STUDENT_ID; d["temp"] = th.temperature; d["hum"] = th.humidity;
  d["light"] = light; d["soil"] = soil; d["motion"] = motion;
  d["fan"] = fanOn; d["pump"] = pumpOn;
  char buf[256]; serializeJson(d, buf);
  if (!mqtt.publish(topicData.c_str(), buf)) Serial.print("[MQTT] WARNING not sent: ");
  Serial.println(buf);
}
