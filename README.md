# PRO305 Simulation Starter Kit (Smart Greenhouse)

> **Getting your own copy:** on GitHub, click **Use this template → Create a new repository**,
> set it to **Private**, then open it in a codespace (section 2). Don't fork it: forks of a public repository are
> public, so others could see your assignment. Never commit passwords; `.gitignore` already keeps
> your settings, logs and exports out of Git.


No hardware and nothing to install on your laptop. Everything runs in your browser:
the ESP32 sensor node runs in **Wokwi** (a free simulator), and a **GitHub Codespace** plays the
role of the Raspberry Pi: it runs the Python gateway and the MySQL database (MariaDB).

```
[Wokwi ESP32 node] --MQTT--> [public broker] --MQTT--> [codespace gateway.py] --> [MySQL]
 DHT22, LDR, PIR, soil dial       broker.hivemq.com          (the "Raspberry Pi")
 fan relay, pump LED, buzzer, vent servo
```

## 1. Run the sensor node (10 minutes)

**Quickest way:** open the ready-made project at
https://wokwi.com/projects/481995457235884033, then click the arrow next to **Save** and choose
**Save a copy** (sign in first). Change `STUDENT_ID` in `sketch.ino` and press Play.
Skip to step 6.

![The node running in Wokwi](wokwi_running.png)

**Or build it yourself:**

1. Go to **wokwi.com**, sign in for free, and start a new **ESP32** project.
2. Open `wokwi/sketch.ino` in your codespace (or on GitHub), copy all the text, and paste it over
   everything in Wokwi's `sketch.ino` tab. (Don't use file upload; that is a paid feature.)
3. Do the same for `diagram.json`: copy the text of `wokwi/diagram.json` and paste it over
   everything in Wokwi's `diagram.json` tab.
4. Add the libraries by searching: on the **Library Manager** tab click the blue **+**, then type each
   name and click it: `PubSubClient`, `DHT sensor library for ESPx`, `ESP32Servo`, `ArduinoJson`.
5. In `sketch.ino`, change `STUDENT_ID` to your own student ID.
6. Press the green **Play** button. The Serial Monitor prints one JSON reading every 5 seconds.
7. Get to know the circuit (zoom out in Wokwi to see all of it):

![The circuit: what each part does](docs/circuit_map.png)

8. Click the DHT22, the light sensor, the soil dial or the PIR while it runs to change the readings.
   This is what should happen:

![What happens when you change each part](docs/what_happens.svg)

### How to test it (and tick off the checklist)

| To test | Do this in Wokwi | You should see |
|---|---|---|
| Fan + vent | DHT22 to **25 °C**, wait 5 s, then **32 °C** | `"fan":true`, relay LED on, servo turns 90° |
| Pump | Soil dial fully **right**, wait 5 s, then fully **left** | `"pump":true`, blue LED on |
| Buzzer | Click the PIR → **Simulate motion** | `"motion":true`, buzzer sounds |

- **Wait 5 seconds after each change:** a reading is sent every 5 s.
- **Cross both thresholds:** the fan only changes when the temperature goes from ≤ 27 °C to ≥ 30 °C (and the
  pump from ≥ 45 % to ≤ 30 %). In between, nothing changes. That is the hysteresis, not a fault.
- **After a remote command** (`FAN_ON`, `PUMP_OFF`...), the node ignores its sensors until you send **`AUTO`**.
- In the toolkit, choose **1** to refresh the checklist. You never need to restart it.

### Part-by-part guide

Every part, how to try it in Wokwi, and the code that uses it (`wokwi/sketch.ino`). Use this when you
explain your code in your recording and report.

| # | Part | Greenhouse role | ESP32 pin | How to change it in Wokwi | Value sent | Code that uses it |
|---|---|---|---|---|---|---|
| 1 | DHT22 | Air temperature and humidity | GPIO 15 | Click it, drag the temperature and humidity sliders | `temp` (°C), `hum` (%) | `dht.getTempAndHumidity()`; fan rule uses `FAN_ON_TEMP` / `FAN_OFF_TEMP` |
| 2 | Light sensor (LDR module) | Sunlight level | GPIO 34 | Click it, drag the lux slider | `light` 0–100 % | `map(analogRead(PIN_LDR), 0, 4095, 100, 0)` |
| 3 | Servo | Roof vent | GPIO 13 | Moves by itself with the fan | (in `fan`) | `vent.write(on ? 90 : 0)` in `setFan()` |
| 4 | Relay module | Fan switch | GPIO 26 | Moves by itself; or send `FAN_ON` / `FAN_OFF` / `AUTO` with the toolkit | `fan` true/false | `digitalWrite(PIN_FAN, on)` in `setFan()` |
| 5 | ESP32 | The controller | n/a | n/a | Sends all values as JSON every 5 s | `loop()` |
| 6 | Blue LED + 220 Ω resistor | Water pump | GPIO 25 | Lights by itself; or send `PUMP_ON` / `PUMP_OFF` | `pump` true/false | `digitalWrite(PIN_PUMP, on)` in `setPump()`; rule uses `SOIL_DRY` / `SOIL_WET` |
| 7 | PIR | Motion (intruder) | GPIO 27 | Click it, then **Simulate motion** | `motion` true/false | `digitalRead(PIN_PIR)` |
| 8 | Potentiometer | Soil-moisture sensor | GPIO 35 | Turn the knob: left = dry, right = wet | `soil` 0–100 % | `map(analogRead(PIN_SOIL), 0, 4095, 0, 100)` |
| 9 | Buzzer | Intruder alarm | GPIO 33 | Sounds by itself with the PIR | (in `motion`) | `digitalWrite(PIN_BUZZ, motion)` |

**Sensors** (1, 2, 7, 8) are inputs: you change them. **Actuators** (3, 4, 6, 9) are outputs: the code
switches them. The control rules are at the top of `sketch.ino`:

```
const float FAN_ON_TEMP = 30.0, FAN_OFF_TEMP = 27.0;   // fan + vent
const int   SOIL_DRY = 30, SOIL_WET = 45;              // pump
```

Two numbers per rule (hysteresis) stop the fan and pump from flickering on and off around one value.
**Assessment 2 change 1** is to set these four numbers for your chosen crop.

Check that every wire in the picture is connected. If a part is not wired, drag a wire from
its pin to the ESP32 pin named in `diagram.json`.

### If the node won't connect

The Serial Monitor tells you which step is stuck:

| You see | What it means | What to do |
|---|---|---|
| `[WiFi] Step 1/2 ...` with dots, then `FAILED after 10 s` | Wokwi's simulated Wi-Fi is busy | Wait; it retries by itself. After a few tries: **Stop**, wait 30 s, **Play** |
| `[MQTT] FAILED rc=-2: could not reach the broker` | Wi-Fi works, but the public broker is busy | Wait; it retries every 5 s |
| `[MQTT] Connection lost` | The connection dropped | It reconnects by itself |
| `[MQTT] OK - connected` then a JSON line every 5 s | Everything works | |

Keep the Wokwi tab visible: browsers slow down background tabs, and the speed shown next to the timer
(e.g. 73 %) drops. Put Wokwi and your codespace **side by side in two windows** rather than in two tabs
of one window. An occasional `Connection lost` that reconnects by itself is normal. Run only one simulation at a time.
If it still won't connect after 15 minutes, email your lecturer.

## 2. Create your codespace (once, about 5 minutes)

1. Sign in to **github.com** (the same account you used in your last subject is fine).
2. Open the PRO305 starter repository (link on OpenLearning) and click **Use this template → Create a new repository**.
   Make it **Private**.
3. In your new repository click **Code → Codespaces → Create codespace on main**.
4. Wait while it sets up (about 3 minutes the first time). The terminal at the bottom ends with
   `✓ Setup finished`. The database and Python libraries are now installed for you.

Codespaces is free for personal GitHub accounts (60 hours a month on the default machine), which is far
more than this subject needs. When you finish a session, close the tab; the codespace stops by itself.

## Your two required changes for Assessment 2

1. **Node (`sketch.ino` in Wokwi):** choose one plant the nursery could grow as seedlings (e.g. lettuce,
   tomato or basil). Look up the temperature and soil moisture it needs in a reliable growing guide
   (government or university) and cite it in your report. Then change the four numbers to match that plant:
   `FAN_ON_TEMP` / `FAN_OFF_TEMP` (now 30 / 27 °C) and `SOIL_DRY` / `SOIL_WET` (now 30 / 45 %).
2. **Gateway (`gateway.py`):** tighten the `valid()` check to a realistic range for your greenhouse
   (for example, reject temperatures below 0 °C or above 50 °C). Then:
   - restart with `bash start.sh` (the gateway only reads `gateway.py` when it starts),
   - set the DHT22 in Wokwi outside your range and wait 10 s,
   - check: the toolkit checklist shows **✓ Change 2: readings rejected by your valid() check**, or run
     `grep rejected gateway.log` to see each rejected reading.

**How do I know change 1 works?** The checklist shows the temperature and soil level at which the fan and
pump last switched ON. After your change these should be your new values, not the starter 30 °C and 30 %.

## 3. Every time you work on it

> **Always start Wokwi first, then the codespace.** The codespace only receives readings while
> Wokwi is playing. If the checklist says "No new readings yet", Wokwi is not playing.

1. In Wokwi, press **▶ Play** and wait until the Serial Monitor shows `[MQTT] OK - connected`
   and a JSON line.
2. Open your codespace (github.com → your repository → **Code → Codespaces**) and in the terminal run:
```
bash start.sh
```

The first time, it asks for your student ID (the same as `STUDENT_ID` in your Wokwi sketch) and remembers it.
Each time it starts, it stops anything left running from last time, checks that MySQL is running and
that Wokwi is connected, and shows your **progress checklist**:

```
Progress for A240224:
  ✓ Live readings from Wokwi saved (37)
  ✓ Fan switched automatically
  ○ Pump switched automatically   → In Wokwi, turn the soil dial right down
  ...
```

![Reading the toolkit: checklist, refresh with 1, menu](docs/toolkit_checklist.png)


Then use the menu:

1. **Check status and progress:** latest readings, fan/pump switches and the checklist.
2. **Send a command:** fan or pump on/off, or back to automatic.
3. **Add 24 hours of generated history** (only once; it won't double up).
4. **Make charts and a data summary:** `readings.png` and `summary.txt` in `report_output/`, for your report.
5. **Export the database:** `greenhouse_export.sql` (plus CSV copies) for your submission.
6. **Quit:** your data is saved. Start again any time and carry on where you left off.

If something goes wrong, the toolkit says what to do. Details of the gateway's connection are in `gateway_output.log`.

(Advanced: `gateway.py`, `send_command.py` and `generate_history.py` can also be run on their own.
If you ran `gateway.py` yourself and readings stop or it keeps printing "connected", stop the old copy with
`pkill -f gateway.py`.)

If anything goes wrong with the setup, run `bash .devcontainer/setup.sh` again (it is safe to repeat).
If you are still stuck, email your lecturer.

## 4. Assessment 3: taking it to the cloud

The ready-made cloud version is in the `a3` folder: start with `a3/README_A3.md`. In short:

Assessment 3 builds on this system:

- Each student's A2 node becomes one zone (`zone-a` and `zone-b`) of the pair's system.
- Use a **cloud MQTT broker with a login**: HiveMQ Cloud has a free tier. Use the web dashboard in the `a3` folder (or Blynk's free plan). AWS IoT Core is optional, and no one needs a credit card.
- Add authentication, a Last Will message and a QoS choice for each topic.
- Record a 5-minute screen recording of the working system for the demonstration.

Note: `broker.hivemq.com` is a public test broker. Anyone can read it, so never send passwords
or personal data through it.

## Where these commands come from (official docs)

- GitHub Codespaces: https://docs.github.com/en/codespaces
- MariaDB (MySQL-compatible) command-line client: https://mariadb.com/kb/en/mariadb-command-line-client/
- MySQL from Python (mysql-connector-python): https://dev.mysql.com/doc/connector-python/en/
- MQTT from Python (paho-mqtt): https://eclipse.dev/paho/files/paho.mqtt.python/html/
- Wokwi ESP32 simulator and Wi-Fi: https://docs.wokwi.com
