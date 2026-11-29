"""PRO305 toolkit: everything for Assessment 2 in one menu.

Start it in your codespace terminal with  bash start.sh  (or  .venv/bin/python toolkit.py).

Safe to close and start again at any time: it remembers your student ID, stops any
gateway left over from last time, and shows your progress so you can pick up where you left off.
"""
import os, re, signal, subprocess, sys, time, csv, shutil
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
PY = sys.executable
SETTINGS = os.path.join(HERE, "my_student_id.txt")
PIDFILE = os.path.join(HERE, "gateway.pid")
OUT = os.path.join(HERE, "report_output")
EXPORT = os.path.join(HERE, "greenhouse_export.sql")
DB = dict(host="localhost", user="gateway", password="ChangeMe123!", database="greenhouse")
IS_WIN = os.name == "nt"

try:
    import mysql.connector
except ImportError:
    print("The Python libraries are not installed yet. Run the setup first:  bash .devcontainer/setup.sh")
    sys.exit(1)


# ---------- helpers ----------
def student_id():
    if len(sys.argv) > 1:
        sid = sys.argv[1]
    elif os.path.exists(SETTINGS):
        sid = open(SETTINGS).read().strip()
    else:
        sid = ""
    while not re.fullmatch(r"[A-Za-z0-9_-]{3,20}", sid or ""):
        sid = input("Your student ID (the same as STUDENT_ID in your Wokwi sketch): ").strip()
    open(SETTINGS, "w").write(sid)
    return sid


def query(sql, args=()):
    db = mysql.connector.connect(**DB)
    try:
        cur = db.cursor(); cur.execute(sql, args); return cur.fetchall()
    finally:
        db.close()


def check_database():
    try:
        query("SELECT 1 FROM reading LIMIT 1")
        return True
    except mysql.connector.Error as e:
        print("\n✗ Can't use the database.")
        if e.errno == 2003:
            print("  The database is not running. Run:  sudo service mariadb start   (start.sh does this for you).")
        elif e.errno in (1045, 1049, 1146):
            print("  The greenhouse database is not set up. Run the setup again (it is safe to repeat).")
        else:
            print("  Details:", e)
        return False


def is_our_gateway(pid):
    try:
        if IS_WIN:
            out = subprocess.run(["tasklist", "/FI", f"PID eq {pid}"], capture_output=True, text=True).stdout
            return "python" in out.lower()
        out = subprocess.run(["ps", "-p", str(pid), "-o", "command="], capture_output=True, text=True).stdout
        return "gateway.py" in out
    except Exception:
        return False


def stop_old_gateway():
    if not os.path.exists(PIDFILE):
        return
    try:
        pid = int(open(PIDFILE).read().strip())
        if is_our_gateway(pid):
            os.kill(pid, signal.SIGTERM)
            print("Stopped a gateway left running from last time.")
    except (ValueError, OSError):
        pass
    try: os.remove(PIDFILE)
    except OSError: pass


def live_count(sid):
    return int(query("SELECT COUNT(*) FROM reading WHERE node_id=%s AND NOT simulated", (sid,))[0][0])


# ---------- progress ----------
def progress(sid):
    live = live_count(sid)
    sim = int(query("SELECT COUNT(*) FROM reading WHERE node_id=%s AND simulated", (sid,))[0][0])
    ev = query("SELECT actuator, reason FROM actuator_event WHERE node_id=%s AND NOT simulated", (sid,))
    motion = int(query("SELECT COUNT(*) FROM reading WHERE node_id=%s AND NOT simulated AND motion", (sid,))[0][0])
    steps = [
        (live > 0, f"Live readings from Wokwi saved ({live})", "Press Play in Wokwi and wait 10 seconds"),
        (any(a == "fan" and r != "manual" for a, r in ev), "Fan switched automatically", "In Wokwi, set the DHT22 to 25 °C, wait 5 s, then 32 °C (send AUTO first if you used FAN_ON/OFF)"),
        (any(a == "pump" and r != "manual" for a, r in ev), "Pump switched automatically", "In Wokwi, turn the soil dial fully right, wait 5 s, then fully left"),
        (motion > 0, "Motion detected (buzzer)", "In Wokwi, click the PIR sensor and press 'Simulate motion'"),
        (any(r == "manual" for a, r in ev), "Remote command sent and carried out", "Menu option 2"),
        (sim > 0, f"24 hours of generated history added ({sim})", "Menu option 3"),
        (os.path.exists(os.path.join(OUT, "readings.png")), "Charts and summary made", "Menu option 4"),
        (os.path.exists(EXPORT), "Database exported", "Menu option 5"),
    ]
    print(f"\nProgress for {sid}:")
    for done, text, hint in steps:
        print(f"  {'✓' if done else '○'} {text}" + ("" if done else f"   → {hint}"))

    # ---- Assessment 2 required changes ----
    rejected = 0
    try:
        with open(os.path.join(HERE, "gateway.log"), errors="ignore") as f:
            rejected = sum("rejected out-of-range" in line for line in f)
    except OSError:
        pass
    def switched_at(actuator, column):
        rows = query("SELECT r." + column + " FROM actuator_event e JOIN reading r ON r.node_id=e.node_id"
                     " AND NOT r.simulated AND ABS(TIMESTAMPDIFF(SECOND, r.recorded_at, e.recorded_at)) <= 6"
                     " WHERE e.node_id=%s AND NOT e.simulated AND e.actuator=%s AND e.state='ON' AND e.reason<>'manual'"
                     " ORDER BY e.recorded_at DESC, ABS(TIMESTAMPDIFF(SECOND, r.recorded_at, e.recorded_at)) LIMIT 1",
                     (sid, actuator))
        return rows[0][0] if rows else None
    fan_at, pump_at = switched_at("fan", "temp_c"), switched_at("pump", "soil_pct")
    print("\nAssessment 2 required changes:")
    print("  Change 1 (your thresholds): fan last switched ON at "
          + (f"{float(fan_at):.1f} °C" if fan_at is not None else "-") + " (starter: 30 °C), pump at "
          + (f"{int(pump_at)} %" if pump_at is not None else "-") + " (starter: 30 %)")
    print(f"  {'✓' if rejected else '○'} Change 2: readings rejected by your valid() check ({rejected})"
          + ("" if rejected else "   → after editing valid(), restart, then set the DHT22 outside your range"))


# ---------- menu actions ----------
def status(sid):
    rows = query("SELECT recorded_at, temp_c, humidity, light_pct, soil_pct, motion FROM reading "
                 "WHERE node_id=%s AND NOT simulated ORDER BY reading_id DESC LIMIT 5", (sid,))
    print("\nLatest live readings:" if rows else "\nNo live readings yet: is Wokwi playing, with STUDENT_ID = " + sid + "?")
    for t, temp, hum, light, soil, motion in rows:
        print(f"  {t:%d %b %H:%M:%S}  temp {temp} °C  hum {hum}%  light {light}%  soil {soil}%  motion {'yes' if motion else 'no'}")
    ev = query("SELECT recorded_at, actuator, state, reason FROM actuator_event WHERE node_id=%s AND NOT simulated "
               "ORDER BY event_id DESC LIMIT 5", (sid,))
    if ev:
        print("Latest fan/pump switches:")
        for t, act, state, why in ev:
            print(f"  {t:%d %b %H:%M:%S}  {act} {state}  ({why})")
    progress(sid)


def command(sid):
    opts = ["FAN_ON", "FAN_OFF", "PUMP_ON", "PUMP_OFF", "AUTO (back to automatic)"]
    for i, o in enumerate(opts, 1):
        print(f"  {i}. {o}")
    c = input("Command number: ").strip()
    if c.isdigit() and 1 <= int(c) <= len(opts):
        cmd = opts[int(c) - 1].split()[0]
        subprocess.run([PY, os.path.join(HERE, "send_command.py"), sid, cmd])
        print("Watch the relay/LED in Wokwi." + ("" if cmd == "AUTO" else " Send AUTO when you're done: until then the node ignores its sensors."))


def history(sid):
    n = int(query("SELECT COUNT(*) FROM reading WHERE node_id=%s AND simulated", (sid,))[0][0])
    if n:
        print(f"You already have {n} generated readings, so nothing was added (adding more would double them).")
        return
    subprocess.run([PY, os.path.join(HERE, "generate_history.py"), sid, "24"])


def analyse(sid):
    try:
        import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    except ImportError:
        print("Charts need matplotlib. Run the setup again."); return
    rows = query("SELECT recorded_at, temp_c, humidity, light_pct, soil_pct, motion, simulated FROM reading "
                 "WHERE node_id=%s ORDER BY recorded_at", (sid,))
    if not rows:
        print("No data yet."); return
    events = query("SELECT recorded_at, actuator, state FROM actuator_event WHERE node_id=%s ORDER BY recorded_at", (sid,))
    os.makedirs(OUT, exist_ok=True)
    t = [r[0] for r in rows]
    series = {"Temperature (°C)": [float(r[1]) for r in rows], "Humidity (%)": [float(r[2]) for r in rows],
              "Light (%)": [r[3] for r in rows], "Soil moisture (%)": [r[4] for r in rows]}
    fig, axes = plt.subplots(4, 1, figsize=(10, 9), sharex=True)
    for ax, (name, ys) in zip(axes, series.items()):
        ax.plot(t, ys, linewidth=1); ax.set_ylabel(name, fontsize=8); ax.grid(alpha=.3)
    for e_t, act, state in events:
        if state == "ON":
            axes[0 if act == "fan" else 3].axvline(e_t, color="red" if act == "fan" else "blue", alpha=.25, linewidth=.8)
    axes[0].axhline(30, color="red", linestyle="--", linewidth=.8); axes[0].axhline(27, color="red", linestyle=":", linewidth=.8)
    axes[3].axhline(30, color="blue", linestyle="--", linewidth=.8); axes[3].axhline(45, color="blue", linestyle=":", linewidth=.8)
    fig.suptitle(f"Greenhouse readings for {sid} (shaded lines: fan/pump switched on; dashed: thresholds)")
    fig.tight_layout(); fig.savefig(os.path.join(OUT, "readings.png"), dpi=150); plt.close(fig)
    live = sum(1 for r in rows if not r[6])
    lines = [f"Data summary for {sid}, created {datetime.now():%Y-%m-%d %H:%M}",
             f"Period: {t[0]:%Y-%m-%d %H:%M} to {t[-1]:%Y-%m-%d %H:%M}",
             f"Readings: {len(rows)} ({live} live, {len(rows) - live} generated)", "",
             f"{'Sensor':<20}{'Min':>8}{'Max':>8}{'Average':>10}"]
    for name, ys in series.items():
        lines.append(f"{name:<20}{min(ys):>8.1f}{max(ys):>8.1f}{sum(ys)/len(ys):>10.1f}")
    lines.append(f"{'Motion detected':<20}{sum(1 for r in rows if r[5]):>8} readings")
    lines.append("")
    for act in ("fan", "pump"):
        lines.append(f"{act.capitalize()} switched on {sum(1 for e in events if e[1] == act and e[2] == 'ON')} times")
    temps = series["Temperature (°C)"]; hot = sum(1 for x in temps if x >= 30)
    lines.append(f"Readings at or above 30 °C: {hot} ({100*hot/len(temps):.1f}%)")
    open(os.path.join(OUT, "summary.txt"), "w").write("\n".join(lines) + "\n")
    print("\n".join(lines))
    print(f"\nSaved readings.png and summary.txt in the report_output folder.")


def export(sid):
    os.makedirs(OUT, exist_ok=True)
    for table, cols in (("reading", "*"), ("actuator_event", "*")):
        rows = query(f"SELECT {cols} FROM {table} WHERE node_id=%s", (sid,))
        with open(os.path.join(OUT, f"{table}.csv"), "w", newline="") as f:
            csv.writer(f).writerows(rows)
    dump = shutil.which("mysqldump") or ("/opt/homebrew/bin/mysqldump" if os.path.exists("/opt/homebrew/bin/mysqldump") else None)
    ok = False
    if dump:
        with open(EXPORT, "w") as f:
            ok = subprocess.run([dump, "-u", "root", "greenhouse"], stdout=f, stderr=subprocess.DEVNULL).returncode == 0
    if not ok:
        # fallback that always works: the same data as INSERT statements
        with open(EXPORT, "w") as f:
            for table in ("node", "reading", "actuator_event"):
                for r in query(f"SELECT * FROM {table}"):
                    vals = ", ".join("NULL" if v is None else repr(str(v)) for v in r)
                    f.write(f"INSERT INTO {table} VALUES ({vals});\n")
    print(f"Saved greenhouse_export.sql (and CSV copies in report_output) for your submission.")


# ---------- main ----------
def main():
    print("PRO305 Greenhouse toolkit")
    sid = student_id()
    if not check_database():
        return
    stop_old_gateway()
    log = open(os.path.join(HERE, "gateway_output.log"), "a")
    gw = subprocess.Popen([PY, os.path.join(HERE, "gateway.py"), sid], stdout=log, stderr=log)
    open(PIDFILE, "w").write(str(gw.pid))
    print(f"Gateway started for {sid}. Checking for live readings from Wokwi...", end="", flush=True)
    before = live_count(sid)
    for _ in range(15):
        time.sleep(1); print(".", end="", flush=True)
        if live_count(sid) > before: break
    print(" ✓ Wokwi is connected." if live_count(sid) > before else
          "\n  No new readings yet. Is Wokwi playing, with STUDENT_ID = " + sid + "? You can still use the menu.")
    progress(sid)
    menu = {"1": ("Check status and progress", status), "2": ("Send a command to the node", command),
            "3": ("Add 24 hours of generated history", history), "4": ("Make charts and a data summary", analyse),
            "5": ("Export the database for submission", export)}
    try:
        while True:
            print("\n" + "\n".join(f"{k}. {v[0]}" for k, v in menu.items()) + "\n6. Quit (you can start again any time)")
            choice = input("Choose: ").strip()
            if choice == "6": break
            if choice in menu:
                try: menu[choice][1](sid)
                except mysql.connector.Error as e: print("Database problem:", e)
            if gw.poll() is not None:
                print("The gateway stopped; see gateway_output.log. Restarting it...")
                gw = subprocess.Popen([PY, os.path.join(HERE, "gateway.py"), sid], stdout=log, stderr=log)
                open(PIDFILE, "w").write(str(gw.pid))
    except (KeyboardInterrupt, EOFError):
        pass
    finally:
        gw.terminate()
        try: os.remove(PIDFILE)
        except OSError: pass
        print("\nGateway stopped. Your data is saved; start again any time.")


if __name__ == "__main__":
    main()
