"""PRO305 starter: laptop gateway / local server (stands in for the Raspberry Pi).

Subscribes to the ESP32 node's MQTT topics and stores readings and actuator
events in the local MySQL database, with validation and logging.

  pip install paho-mqtt mysql-connector-python
  python gateway.py A240224
"""
import json, logging, random, sys
from datetime import datetime

import mysql.connector
import paho.mqtt.client as mqtt

STUDENT_ID = sys.argv[1] if len(sys.argv) > 1 else "A240224"
BROKER, PORT = "broker.hivemq.com", 1883
BASE = f"aiat/pro305/{STUDENT_ID}/greenhouse"
DB = dict(host="localhost", user="gateway", password="ChangeMe123!", database="greenhouse")

logging.basicConfig(filename="gateway.log", level=logging.INFO,
                    format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger()
log.addHandler(logging.StreamHandler())

db = mysql.connector.connect(**DB)
db.autocommit = True


def valid(r):
    """Reject readings outside sensor ranges."""
    try:
        return (-40 <= r["temp"] <= 80 and 0 <= r["hum"] <= 100
                and 0 <= r["light"] <= 100 and 0 <= r["soil"] <= 100)
    except (KeyError, TypeError):
        return False


def ensure_node(cur, node):
    cur.execute("INSERT IGNORE INTO node (node_id) VALUES (%s)", (node,))


def on_connect(client, userdata, flags, rc, properties=None):
    log.info("connected to %s (rc=%s)", BROKER, rc)
    client.subscribe(f"{BASE}/data")
    client.subscribe(f"{BASE}/event")
    log.info("listening on %s/data and %s/event - waiting for Wokwi...", BASE, BASE)


def on_message(client, userdata, msg):
    try:
        r = json.loads(msg.payload)
    except json.JSONDecodeError:
        log.warning("bad JSON on %s: %r", msg.topic, msg.payload[:80])
        return
    now = datetime.now()
    try:
        cur = db.cursor()
        ensure_node(cur, r.get("node", STUDENT_ID))
        if msg.topic.endswith("/data"):
            if not valid(r):
                log.warning("rejected out-of-range reading: %s", r)
                return
            cur.execute(
                "INSERT INTO reading (node_id, recorded_at, temp_c, humidity, light_pct, soil_pct, motion)"
                " VALUES (%s,%s,%s,%s,%s,%s,%s)",
                (r["node"], now, r["temp"], r["hum"], r["light"], r["soil"], bool(r["motion"])))
            log.info("reading %s", r)
        else:
            cur.execute(
                "INSERT INTO actuator_event (node_id, recorded_at, actuator, state, reason)"
                " VALUES (%s,%s,%s,%s,%s)",
                (r["node"], now, r["actuator"], r["state"], r.get("reason")))
            log.info("event %s", r)
    except (mysql.connector.Error, KeyError) as e:
        log.error("could not store message: %s", e)


def on_disconnect(client, userdata, flags, rc, properties=None):
    log.warning("disconnected (rc=%s) - is another gateway running with the same ID?", rc)


# a unique client ID: a broker drops the older connection if two clients share an ID
client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=f"gw-{STUDENT_ID}-{random.randint(1000, 9999)}")
client.on_disconnect = on_disconnect
client.on_connect = on_connect
client.on_message = on_message
client.connect(BROKER, PORT, keepalive=60)
client.loop_forever()
