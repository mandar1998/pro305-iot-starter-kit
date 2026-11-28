# PRO305 Simulation Starter Kit (Smart Greenhouse)

> **Getting your own copy:** on GitHub, click **Use this template → Create a new repository**,
> set it to **Private**, then clone or download it. Don't fork it: forks of a public repository are
> public, so others could see your assignment. Never commit passwords; `.gitignore` already keeps
> your settings, logs and exports out of Git.


This kit replaces the physical Raspberry Pi / Arduino kit for online students.
The ESP32 sensor node runs in **Wokwi**, a free simulator in the browser. Your laptop
plays the role of the Raspberry Pi: it runs the Python gateway and the MySQL database.

```
[Wokwi ESP32 node] --MQTT--> [public broker] --MQTT--> [laptop gateway.py] --> [MySQL]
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
2. Open `wokwi/sketch.ino` on your computer, copy all the text, and paste it over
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

## 2. Set up your laptop (once, about 15 minutes)

Open **Terminal** (Mac) or **Command Prompt** (Windows) and go to the kit folder:
```
cd ~/Downloads/PRO305_Simulation_Starter_Kit                 (Mac)
cd %USERPROFILE%\Downloads\PRO305_Simulation_Starter_Kit    (Windows)
```

**Mac:** run `bash setup_mac.sh`. It installs MySQL, creates the database and installs the Python
libraries. If you need Homebrew first, it tells you how.

**Windows:** first install **Python 3** (python.org, tick "Add Python to PATH") and **MySQL Community
Server** (dev.mysql.com, remember the root password). Then run `setup_windows.bat`.

The setup is safe to run again if anything went wrong.

## 3. Every time you work on it

1. Press **Play** in Wokwi.
2. In Terminal / Command Prompt, in the kit folder, run:
```
bash start_mac.sh        (Mac)
start_windows.bat        (Windows)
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
`pkill -f gateway.py` on Mac, or close its window on Windows.)

## 4. Assessment 3: taking it to the cloud

The ready-made cloud version is in the `a3` folder: start with `a3/README_A3.md`. In short:

Assessment 3 builds on this system:

- Each student's A2 node is one node. The pair adds a **third node**: copy the Wokwi project
  and change it (e.g. a second greenhouse zone, or a water tank level sensor).
- Use a **cloud MQTT broker with a login**: HiveMQ Cloud has a free tier. Use a dashboard on
  **Blynk's free plan**. AWS IoT Core is optional, and no one needs a credit card.
- Add authentication, a Last Will message and a QoS choice for each topic.
- Record a 5-minute screen recording of the working system for the demonstration.

Note: `broker.hivemq.com` is a public test broker. Anyone can read it, so never send passwords
or personal data through it.

## Where these commands come from (official docs)

- Python virtual environments (`python3 -m venv`, `source .venv/bin/activate`): https://docs.python.org/3/library/venv.html
- Installing packages with pip (`python3 -m pip install`): https://packaging.python.org/en/latest/tutorials/installing-packages/
- MySQL command-line client (`mysql -u root < schema.sql`, `mysql -e "..."`): https://dev.mysql.com/doc/refman/8.0/en/mysql.html
- MySQL from Python (mysql-connector-python): https://dev.mysql.com/doc/connector-python/en/
- MQTT from Python (paho-mqtt): https://eclipse.dev/paho/files/paho.mqtt.python/html/
- Wokwi ESP32 simulator and Wi-Fi: https://docs.wokwi.com
- Homebrew on Mac (`brew install mysql`): https://brew.sh
