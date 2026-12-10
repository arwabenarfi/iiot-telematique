import base64, json, sqlite3, struct, time
import numpy as np
import paho.mqtt.client as mqtt
from features import time_features, envelope_spectrum,fft_spectrum, peak_at, bpfo
from rules import Rule

SCALE, RPM = 5000, 1797
# Seuils calibrés sur 97.mat : kurt = μ+3σ / μ+σ ; bpfo entre le max du sain et le min du défaut
SEUILS = {"kurt": (3.25, 3.08), "bpfo": (0.0025, 0.0013)}
WIN_TIMEOUT = 30   # secondes avant d'abandonner une fenêtre incomplète

db = sqlite3.connect("iiot.db", check_same_thread=False)
db.execute("PRAGMA journal_mode=WAL")   # évite « database is locked » avec le dashboard
db.execute("CREATE TABLE IF NOT EXISTS fft(ts REAL, f TEXT, a TEXT)")
db.execute("CREATE TABLE IF NOT EXISTS measures(ts REAL, rms REAL, crest REAL, kurt REAL, bpfo REAL, alarm INT)")
db.execute("CREATE TABLE IF NOT EXISTS spectra(ts REAL, f TEXT, a TEXT)")

buf, stats, rules_by_dev = {}, {"ok": 0, "lost": 0}, {}

def get_rules(dev):
    if dev not in rules_by_dev:
        rules_by_dev[dev] = {k: Rule(h, l) for k, (h, l) in SEUILS.items()}
    return rules_by_dev[dev]

def process(dev, x):
    tf = time_features(x)
    f, a = envelope_spectrum(x)
    b = peak_at(f, a, bpfo(RPM))
    r = get_rules(dev)
    rk = r["kurt"].update(tf["kurt"])      # les deux règles sont toujours évaluées
    rb = r["bpfo"].update(b)
    alarm = int(rk or rb)
    ts = time.time()
    db.execute("INSERT INTO measures VALUES(?,?,?,?,?,?)",
               (ts, tf["rms"], tf["crest"], tf["kurt"], b, alarm))
    m = f < 400
    db.execute("INSERT INTO spectra VALUES(?,?,?)",
               (ts, json.dumps(f[m].tolist()), json.dumps(a[m].tolist())))
    f2, a2 = fft_spectrum(x)
    m2 = f2 < 1000
    db.execute("INSERT INTO fft VALUES(?,?,?)",
               (ts, json.dumps(f2[m2].tolist()), json.dumps(a2[m2].tolist())))
    db.commit()
    print(f"RMS={tf['rms']:.3f} crête={tf['crest']:.2f} kurt={tf['kurt']:.2f} "
          f"bpfo={b:.4f} alarme={alarm} | ok={stats['ok']} perdues={stats['lost']}")

def on_connect(c, u, flags, rc, props=None):
    print("Connecté au broker, code", rc)
    c.subscribe("application/+/device/+/event/up", qos=1)

def on_message(c, u, msg):
    j = json.loads(msg.payload)
    dev = j["deviceInfo"]["devEui"]
    raw = base64.b64decode(j["data"])
    wid, idx, total = struct.unpack(">HBB", raw[:4])
    now = time.time()
    for k in [k for k, v in buf.items() if now - v["t"] > WIN_TIMEOUT]:
        del buf[k]
        stats["lost"] += 1
        print(f"fenêtre {k} abandonnée (fragments manquants), pertes={stats['lost']}")
    e = buf.setdefault((dev, wid), {"t": now, "frags": {}})
    e["frags"][idx] = np.frombuffer(raw[4:], dtype=">i2")
    if len(e["frags"]) == total:
        x = np.concatenate([e["frags"][i] for i in range(total)]).astype(float) / SCALE
        del buf[(dev, wid)]
        stats["ok"] += 1
        process(dev, x)

c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
c.on_connect, c.on_message = on_connect, on_message
c.connect("localhost", 1883)
c.loop_forever()