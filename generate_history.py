"""Top up the database with realistic simulated history (marked simulated=TRUE).

  python generate_history.py A240224 24     # 24 hours (A2)
  python generate_history.py A240224 72     # 3 days  (A3)
  python generate_history.py A240224 24 --csv history.csv   # CSV only, no database
"""
import argparse, csv, math, random
from datetime import datetime, timedelta

p = argparse.ArgumentParser()
p.add_argument("node"); p.add_argument("hours", type=int)
p.add_argument("--csv"); p.add_argument("--every", type=int, default=60, help="seconds between readings")
a = p.parse_args()

FAN_ON, FAN_OFF, SOIL_DRY, SOIL_WET = 30.0, 27.0, 30, 45
start = datetime.now().replace(microsecond=0) - timedelta(hours=a.hours)
readings, events = [], []
fan = pump = False
soil = 55.0
random.seed(a.node)

for i in range(a.hours * 3600 // a.every):
    t = start + timedelta(seconds=i * a.every)
    h = t.hour + t.minute / 60
    sun = max(0.0, math.sin(math.pi * (h - 6) / 12))           # 6am-6pm daylight
    temp = 18 + 14 * sun + random.gauss(0, 0.4) - (2.5 if fan else 0)
    hum = 75 - 30 * sun + random.gauss(0, 1.5)
    light = int(min(100, max(0, 95 * sun + random.gauss(0, 3))))
    soil += -0.02 - 0.05 * sun + (0.6 if pump else 0) + random.gauss(0, 0.05)
    soil = min(100, max(0, soil))
    motion = 8 <= t.hour <= 17 and random.random() < 0.03
    if not fan and temp >= FAN_ON: fan = True; events.append((t, "fan", "ON", "temp high"))
    elif fan and temp <= FAN_OFF: fan = False; events.append((t, "fan", "OFF", "temp ok"))
    if not pump and soil <= SOIL_DRY: pump = True; events.append((t, "pump", "ON", "soil dry"))
    elif pump and soil >= SOIL_WET: pump = False; events.append((t, "pump", "OFF", "soil wet"))
    readings.append((t, round(temp, 2), round(min(100, max(0, hum)), 2), light, int(soil), motion))

if a.csv:
    with open(a.csv, "w", newline="") as f:
        w = csv.writer(f); w.writerow(["recorded_at", "temp_c", "humidity", "light_pct", "soil_pct", "motion"])
        w.writerows(readings)
    print(f"wrote {len(readings)} readings and {len(events)} events to {a.csv}")
else:
    import mysql.connector
    db = mysql.connector.connect(host="localhost", user="gateway", password="ChangeMe123!", database="greenhouse")
    cur = db.cursor()
    cur.execute("INSERT IGNORE INTO node (node_id) VALUES (%s)", (a.node,))
    cur.executemany("INSERT INTO reading (node_id, recorded_at, temp_c, humidity, light_pct, soil_pct, motion, simulated)"
                    " VALUES (%s,%s,%s,%s,%s,%s,%s,TRUE)", [(a.node, *r) for r in readings])
    cur.executemany("INSERT INTO actuator_event (node_id, recorded_at, actuator, state, reason, simulated)"
                    " VALUES (%s,%s,%s,%s,%s,TRUE)", [(a.node, *e) for e in events])
    db.commit()
    print(f"inserted {len(readings)} readings and {len(events)} events")
