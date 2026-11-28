# PRO305 Assessment 3: Cloud Starter (builds on A2)

A3 takes your A2 greenhouse into the cloud. Each student's A2 node becomes one node of the team's
system, and you add a third. All nodes talk to a cloud MQTT broker (HiveMQ Cloud, free, no credit
card). The gateway stores everything in MySQL, raises alerts, and a web dashboard shows live values
and history and lets you control the fans and pumps remotely.

```
[Wokwi node zone-a] \                                  /-> [cloud_gateway.py] -> MySQL (readings, events,
[Wokwi node zone-b]  >-- TLS + login --> [HiveMQ Cloud]                            status, alerts)
[Wokwi node tank   ] /      MQTT                       \<- [dashboard.py] <- you, in the browser
```

## 1. Create the cloud broker (10 minutes, once per team)

1. Sign up at **hivemq.com** and create a free **HiveMQ Cloud Serverless** cluster.
2. Copy the cluster URL (it looks like `xxxxxxxx.s1.eu.hivemq.cloud`). The secure port is **8883**.
3. Under **Access Management**, create two logins: one for the devices (`team-device`) and one for
   the gateway (`team-gateway`). Use strong passwords. Two logins means you can revoke one without
   breaking the other. Mention this in your security section.

## 2. Set up each node in Wokwi (10 minutes per node)

1. Open your A2 Wokwi project and choose **Save a copy**.
2. Replace `sketch.ino` with `wokwi_a3/sketch.ino` (copy and paste the text).
3. Use the small arrow next to the file tabs, choose **New file**, name it `secrets.h`, and paste
   the contents of `wokwi_a3/secrets.example.h`. Fill in the cluster URL, the device login and password, your team ID and a
   **different NODE_ID** for each node (`zone-a`, `zone-b`, `tank`...).
4. Press Play. The Serial Monitor should say `MQTT (TLS) connected`, then show a reading every 10 seconds.

Your third node is a copy of an A2 node with a different NODE_ID. You can change what it measures
(for example, use the potentiometer as a water tank level) to make the system your own.

## 3. Run the gateway and dashboard on a laptop (15 minutes)

```
mysql -u root < ../schema.sql          # skip if you already did this for A2
mysql -u root < schema_a3.sql
cp cloud_config.example.py cloud_config.py      # then fill in the gateway login
source ../.venv/bin/activate
pip install flask paho-mqtt mysql-connector-python
python3 cloud_gateway.py                        # tab 1: stores data, raises alerts
python3 dashboard.py                            # tab 2: open http://localhost:5000
```

On the dashboard you will see one card per node (online or offline), a 24-hour temperature chart,
recent alerts and buttons to control each node.

Things to try for your report:

- Stop one Wokwi simulation. Within about a minute its card shows **offline** and an alert appears
  (this is the Last Will message).
- Set a DHT22 above 35 °C. A high-temperature alert is raised and published to `.../alerts`.
- Press FAN_ON on the dashboard. The command travels over the cloud (QoS 1) and the relay switches on.

## 4. Data for the report

Run the nodes live for at least an hour, then add 24 hours of generated history for each node.
Generated rows are marked `simulated = TRUE`.

```
python3 ../generate_history.py zone-a 24
python3 ../generate_history.py zone-b 24
python3 ../generate_history.py tank 24
```

Compare the nodes, look at how often the fans and pumps ran, the alerts raised and data quality.
Say which data is live and which is generated.

## What is already done, and what is yours

| Requirement in the brief | In the starter | Your work |
|---|---|---|
| 3+ nodes, 4 sensor types, 2 actuators | Yes (copy for each node) | Choose and justify your nodes; change at least one |
| MQTT topic hierarchy, QoS, Last Will, authentication | Yes | Explain and justify the design |
| Encrypted connections (TLS) | Yes (devices skip the certificate check) | Improve it: load the CA certificate on the device |
| Cloud messaging | HiveMQ Cloud | Explain why you chose it, and its limits |
| Data storage, dashboard, remote control, alert | Yes (MySQL and dashboard on the laptop) | Optional extension: host the dashboard or data in the cloud |
| Secrets kept out of the repository | `.gitignore` provided | Check that no passwords are in your commits |
| Data analysis, design, testing, reports | No | All of this is yours |

## Topic design used

```
aiat/pro305/<team>/<node>/data     JSON readings, every 10 s      (QoS 0)
aiat/pro305/<team>/<node>/event    actuator changes                (QoS 0)
aiat/pro305/<team>/<node>/cmd      FAN_ON, PUMP_OFF, AUTO ...      (QoS 1)
aiat/pro305/<team>/<node>/status   online / offline (Last Will)    (QoS 1, retained)
aiat/pro305/<team>/alerts          alerts raised by the gateway    (QoS 1)
```

Note: the ESP32 MQTT library can only publish at QoS 0, so readings use QoS 0 and commands use
QoS 1. Discussing this trade-off is a good point for your report.
