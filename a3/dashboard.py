"""PRO305 A3 starter: web dashboard (live values, 24-hour history, remote control, alerts).

  pip install flask paho-mqtt mysql-connector-python
  python dashboard.py        then open http://localhost:5000
"""
from datetime import datetime, timedelta

import mysql.connector
import paho.mqtt.publish as publish
from flask import Flask, jsonify, request
import cloud_config as cfg

app = Flask(__name__)
COMMANDS = {"FAN_ON", "FAN_OFF", "PUMP_ON", "PUMP_OFF", "AUTO"}


def query(sql, args=()):
    db = mysql.connector.connect(**cfg.DB)
    try:
        cur = db.cursor(dictionary=True); cur.execute(sql, args); return cur.fetchall()
    finally:
        db.close()


@app.get("/api/latest")
def latest():
    rows = query("""SELECT r.node_id, r.recorded_at, r.temp_c, r.humidity, r.light_pct, r.soil_pct, r.motion,
                           COALESCE(s.status,'unknown') AS status
                    FROM reading r JOIN (SELECT node_id, MAX(reading_id) AS m FROM reading GROUP BY node_id) x
                         ON r.reading_id = x.m
                    LEFT JOIN node_status s ON s.node_id = r.node_id ORDER BY r.node_id""")
    return jsonify(rows)


@app.get("/api/history")
def history():
    hours = int(request.args.get("hours", 24))
    since = datetime.now() - timedelta(hours=hours)
    rows = query("""SELECT node_id, DATE_FORMAT(recorded_at, '%Y-%m-%d %H:00') AS hour,
                           ROUND(AVG(temp_c),1) AS temp, ROUND(AVG(soil_pct)) AS soil
                    FROM reading WHERE recorded_at >= %s GROUP BY node_id, hour ORDER BY hour""", (since,))
    return jsonify(rows)


@app.get("/api/alerts")
def alerts():
    return jsonify(query("SELECT node_id, raised_at, alert_type, message FROM alert ORDER BY alert_id DESC LIMIT 10"))


@app.post("/api/cmd")
def cmd():
    body = request.get_json(force=True)
    node, command = str(body.get("node", "")), str(body.get("cmd", "")).upper()
    if command not in COMMANDS or not node.replace("-", "").isalnum():
        return jsonify(error="bad command"), 400
    publish.single(f"aiat/pro305/{cfg.TEAM_ID}/{node}/cmd", command, qos=1, hostname=cfg.MQTT_HOST,
                   port=cfg.MQTT_PORT, auth={"username": cfg.MQTT_USER, "password": cfg.MQTT_PASS}, tls={})
    return jsonify(ok=True)


@app.get("/")
def page():
    return PAGE


PAGE = """<!doctype html><html><head><meta charset="utf-8"><title>Greenhouse dashboard</title>
<script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
<style>body{font-family:Arial,sans-serif;margin:24px;background:#f6f7f9;color:#222}
.cards{display:flex;gap:16px;flex-wrap:wrap}.card{background:#fff;border-radius:8px;padding:16px;min-width:220px;box-shadow:0 1px 3px #0002}
.on{color:#1a7f37}.off{color:#c62828}button{margin:4px 4px 0 0;padding:6px 10px;border-radius:6px;border:1px solid #bbb;background:#fff;cursor:pointer}
table{border-collapse:collapse;background:#fff}td,th{padding:6px 10px;border-bottom:1px solid #eee;text-align:left}</style></head>
<body><h1>Greenhouse dashboard</h1><div class="cards" id="cards"></div>
<h2>Last 24 hours (hourly average temperature)</h2><canvas id="chart" height="90"></canvas>
<h2>Recent alerts</h2><table id="alerts"></table>
<script>
let chart;
async function cmd(node, c){ await fetch('/api/cmd',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({node:node,cmd:c})}); }
async function refresh(){
  const nodes = await (await fetch('/api/latest')).json();
  document.getElementById('cards').innerHTML = nodes.map(n => `<div class="card"><h3>${n.node_id}
    <small class="${n.status=='online'?'on':'off'}">${n.status}</small></h3>
    Temp ${n.temp_c} °C · Humidity ${n.humidity}%<br>Light ${n.light_pct}% · Soil ${n.soil_pct}%<br>
    Motion ${n.motion ? 'yes' : 'no'}<br><small>${n.recorded_at}</small><br>
    ${['FAN_ON','FAN_OFF','PUMP_ON','PUMP_OFF','AUTO'].map(c=>`<button onclick="cmd('${n.node_id}','${c}')">${c}</button>`).join('')}</div>`).join('');
  const h = await (await fetch('/api/history')).json();
  const hours = [...new Set(h.map(r => r.hour))];
  const sets = [...new Set(h.map(r => r.node_id))].map(id => ({label:id,
      data: hours.map(t => (h.find(r => r.node_id==id && r.hour==t)||{}).temp ?? null)}));
  if (chart) chart.destroy();
  chart = new Chart(document.getElementById('chart'), {type:'line', data:{labels:hours, datasets:sets}});
  const a = await (await fetch('/api/alerts')).json();
  document.getElementById('alerts').innerHTML = '<tr><th>Time</th><th>Node</th><th>Alert</th></tr>' +
      a.map(x => `<tr><td>${x.raised_at}</td><td>${x.node_id}</td><td>${x.message}</td></tr>`).join('');
}
refresh(); setInterval(refresh, 10000);
</script></body></html>"""

if __name__ == "__main__":
    app.run(port=5000, debug=False)
