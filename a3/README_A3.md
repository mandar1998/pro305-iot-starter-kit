# PRO305 Assessment 3: Cloud Starter (builds on A2)

A3 takes your A2 greenhouse into the cloud. Each student's A2 node becomes one zone of the pair's
system (`zone-a` and `zone-b`). Both nodes talk to a cloud MQTT broker (EMQX Cloud Serverless, free, no credit
card). The gateway stores everything in MySQL, raises alerts, and a web dashboard shows live values
and history and lets you control the fans and pumps remotely.

```
[Wokwi node zone-a] \                                  /-> [cloud_gateway.py] -> MySQL (readings, events,
                     >-- TLS + login --> [EMQX Cloud  ]                            status, alerts)
[Wokwi node zone-b] /      MQTT                       \<- [dashboard.py] <- you, in the browser
```

## 1. Create the cloud broker (10 minutes, once per pair)

1. Go to **emqx.com**, choose **EMQX Cloud**, and sign up (free, no credit card).
2. Create a new deployment and choose **Serverless**. Pick the region closest to you
   (e.g. **Singapore / ap-southeast-1**). **Leave the spend limit at 0**: the free quota (1 million
   session minutes a month) is far more than a pair needs, and with a limit of 0 you can never be charged.
3. When it says **Running**, open the deployment's **Overview** and copy the **Address**
   (it looks like `xxxxxxxx.ala.asia-southeast1.emqxsl.com`). The secure **MQTT over TLS** port is **8883**.
4. Go to **Access Control → Authentication** and add two logins: one for the devices (`team-device`) and
   one for the gateway (`team-gateway`), each with its own strong password. Two logins means you can revoke
   one without breaking the other. Mention this in your security section.

Never put these passwords in GitHub: they go only in `secrets.h` (Wokwi) and `cloud_config.py` (codespace).

## 2. Set up each node in Wokwi (10 minutes per node)

1. Open your A2 Wokwi project and choose **Save a copy**.
2. Replace `sketch.ino` with `wokwi_a3/sketch.ino` (copy and paste the text).
3. Use the small arrow next to the file tabs, choose **New file**, name it `secrets.h`, and paste
   the contents of `wokwi_a3/secrets.example.h`. Fill in the cluster URL, the device login and password, your team ID and a
   **different NODE_ID** for each node (`zone-a` and `zone-b`).
4. Press Play. The Serial Monitor should say `[WiFi] OK`, then `[MQTT] OK - connected with TLS`, then show a reading every 10 seconds.
   `rc=4` or `rc=5` means the login in `secrets.h` is wrong. For other messages see "If the node won't connect" in the main README.

Required change 1: grow a different plant in zone-b and set its fan temperatures (FAN_ON_TEMP and
FAN_OFF_TEMP) to match, from a growing guide you cite. Required change 2 is in the gateway: see section 3.

## 3. Run the gateway and dashboard in your codespace (10 minutes)

The A3 database tables were already created when your codespace was set up. In the codespace terminal:

```
cd a3
cp cloud_config.example.py cloud_config.py      # then open cloud_config.py and fill in the gateway login
../.venv/bin/python cloud_gateway.py            # terminal 1: stores data, raises alerts
```

Open a second terminal (the **+** in the terminal panel) and run:

```
cd a3 && ../.venv/bin/python dashboard.py       # terminal 2: the dashboard
```

Required change 2: in `cloud_gateway.py`, add a high-humidity (mould risk) alert next to the
high-temperature one, using `raise_alert()`, with its limit set in `cloud_config.py` (for example `HUMIDITY_ALERT_PCT = 85`).

Codespaces shows a pop-up for port 5000: click **Open in Browser** (or use the **Ports** tab).

On the dashboard you will see one card per node (online or offline), a 24-hour temperature chart,
recent alerts and buttons to control each node.

Things to try for your report:

- Stop one Wokwi simulation. Within about a minute its card shows **offline** and an alert appears
  (this is the Last Will message).
- Set a DHT22 above 35 °C. A high-temperature alert is raised and published to `.../alerts`.
- Press FAN_ON on the dashboard. The command travels over the cloud (QoS 1) and the relay switches on.

## 4. Data for the report

Run the nodes live for at least 30 minutes, then add 24 hours of generated history for each node.
Generated rows are marked `simulated = TRUE`.

```
../.venv/bin/python ../generate_history.py zone-a 24
../.venv/bin/python ../generate_history.py zone-b 24
```

Compare the nodes, look at how often the fans and pumps ran, the alerts raised and data quality.
Say which data is live and which is generated.

## What is already done, and what is yours

| Requirement in the brief | In the starter | Your work |
|---|---|---|
| 2 nodes, 4 sensor types, 2 actuators | Yes (one node each) | Set zone-b's fan temperatures for its plant |
| MQTT topic hierarchy, QoS, Last Will, authentication | Yes | Explain and justify the design |
| Encrypted connections (TLS) | Yes (devices skip the certificate check) | Improve it: load the CA certificate on the device |
| Cloud messaging | EMQX Cloud Serverless | Explain why you chose it, and its limits |
| Data storage, dashboard, remote control, alert | Yes (MySQL and dashboard in your codespace) | Optional extension: host the dashboard or data in the cloud |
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
