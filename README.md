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
https://wokwi.com/projects/481902979433725953, then click the arrow next to **Save** and choose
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
7. Click the DHT22, the light sensor or the potentiometer while it runs to change the readings.
   - Above 30 °C: the fan relay switches on and the vent servo opens. Both switch off again below 27 °C.
   - Soil below 30%: the pump LED turns on. It turns off again above 45%.
   - When the PIR detects motion, the buzzer sounds.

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

Keep the Wokwi tab in front (browsers slow down background tabs) and run only one simulation at a time.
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

1. **Node (`sketch.ino` in Wokwi):** change `FAN_ON_TEMP` / `FAN_OFF_TEMP` (30 / 27 °C) and `SOIL_DRY` / `SOIL_WET`
   (30 / 45 %) to values that suit a seedling crop you choose. Justify them with a source.
2. **Gateway (`gateway.py`):** tighten the `valid()` check to a realistic range for your greenhouse
   (for example, reject temperatures below 0 °C or above 50 °C). Test it by setting the DHT22 in Wokwi outside your range.

## 3. Every time you work on it

1. Press **Play** in Wokwi.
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
