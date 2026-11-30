"""PRO305 A3 starter: cloud gateway.

Subscribes to every node in the team on EMQX Cloud Serverless (TLS + login), stores
readings, actuator events and online/offline status in MySQL, and raises
alerts (stored, and published to aiat/pro305/<team>/alerts).

  pip install paho-mqtt mysql-connector-python
  cp cloud_config.example.py cloud_config.py   # then fill it in
  python cloud_gateway.py
"""
import json, logging, random
from datetime import datetime, timedelta

import mysql.connector
import paho.mqtt.client as mqtt
import cloud_config as cfg

BASE = f"aiat/pro305/{cfg.TEAM_ID}"
logging.basicConfig(filename="cloud_gateway.log", level=logging.INFO,
                    format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger(); log.addHandler(logging.StreamHandler())
db = mysql.connector.connect(**cfg.DB); db.autocommit = True
last_alert = {}                              # (node, type) -> time, to avoid alert spam


def ensure_node(cur, node):
    cur.execute("INSERT IGNORE INTO node (node_id) VALUES (%s)", (node,))


def raise_alert(client, cur, node, kind, message):
    key = (node, kind)
    if key in last_alert and datetime.now() - last_alert[key] < timedelta(minutes=10):
        return
    last_alert[key] = datetime.now()
    cur.execute("INSERT INTO alert (node_id, raised_at, alert_type, message) VALUES (%s,%s,%s,%s)",
                (node, datetime.now(), kind, message))
    client.publish(f"{BASE}/alerts", json.dumps({"node": node, "type": kind, "message": message}), qos=1)
    log.warning("ALERT %s %s: %s", node, kind, message)


def valid(r):
    try:
        return -40 <= r["temp"] <= 80 and 0 <= r["hum"] <= 100 and 0 <= r["light"] <= 100 and 0 <= r["soil"] <= 100
    except (KeyError, TypeError):
        return False


def on_connect(client, userdata, flags, rc, properties=None):
    log.info("connected to %s (rc=%s)", cfg.MQTT_HOST, rc)
    for leaf in ("data", "event", "status"):
        client.subscribe(f"{BASE}/+/{leaf}", qos=1)      # + = every node in the team


def on_message(client, userdata, msg):
    parts = msg.topic.split("/")                          # aiat/pro305/<team>/<node>/<leaf>
    if len(parts) != 5:
        return
    node, leaf = parts[3], parts[4]
    now = datetime.now()
    try:
        cur = db.cursor()
        ensure_node(cur, node)
        if leaf == "status":
            status = msg.payload.decode().strip()
            cur.execute("INSERT INTO node_status (node_id, status, updated_at) VALUES (%s,%s,%s) "
                        "ON DUPLICATE KEY UPDATE status=VALUES(status), updated_at=VALUES(updated_at)",
                        (node, status, now))
            log.info("node %s is %s", node, status)
            if status == "offline":
                raise_alert(client, cur, node, "offline", f"{node} went offline")
            return
        r = json.loads(msg.payload)
        if leaf == "data":
            if not valid(r):
                log.warning("rejected out-of-range reading from %s: %s", node, r); return
            cur.execute("INSERT INTO reading (node_id, recorded_at, temp_c, humidity, light_pct, soil_pct, motion)"
                        " VALUES (%s,%s,%s,%s,%s,%s,%s)",
                        (node, now, r["temp"], r["hum"], r["light"], r["soil"], bool(r["motion"])))
            if r["temp"] >= cfg.TEMP_ALERT_C:
                raise_alert(client, cur, node, "high_temp", f"{node} temperature {r['temp']} °C")
            if r["soil"] <= cfg.SOIL_ALERT_PCT:
                raise_alert(client, cur, node, "dry_soil", f"{node} soil moisture {r['soil']}%")
        elif leaf == "event":
            cur.execute("INSERT INTO actuator_event (node_id, recorded_at, actuator, state, reason) VALUES (%s,%s,%s,%s,%s)",
                        (node, now, r["actuator"], r["state"], r.get("reason")))
    except (json.JSONDecodeError, KeyError, mysql.connector.Error) as e:
        log.error("could not process %s: %s", msg.topic, e)


client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=f"{cfg.TEAM_ID}-gateway-{random.randint(1000, 9999)}")
client.username_pw_set(cfg.MQTT_USER, cfg.MQTT_PASS)
client.tls_set()                                          # verifies the broker's certificate
client.on_connect = on_connect
client.on_message = on_message
client.connect(cfg.MQTT_HOST, cfg.MQTT_PORT, keepalive=60)
client.loop_forever()
