import base64, json, struct, sys, time, datetime
import numpy as np
import paho.mqtt.client as mqtt
from scipy.io import loadmat

APP_ID  = "93971349-661c-4d10-b0b8-fe85ea3f5416"
DEV_EUI = "0102030405060708"
WINDOW, FRAG, SCALE = 4000, 20, 5000          # 200 fragments de 20 échantillons
TOPIC = f"application/{APP_ID}/device/{DEV_EUI}/event/up"
NAME="roulement-1"

def load(path):
    m = loadmat(path)
    key = [k for k in m if k.endswith("DE_time")][0]
    return m[key].flatten()

def main(path):
    x = load(path)
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    client.connect("localhost", 1883)
    client.loop_start()
    fcnt, wid = 0, 0
    for start in range(0, len(x) - WINDOW, WINDOW):
        w = np.clip(x[start:start + WINDOW] * SCALE, -32768, 32767).astype(">i2")
        total = WINDOW // FRAG
        for idx in range(total):
            raw = struct.pack(">HBB", wid, idx, total) + w[idx*FRAG:(idx+1)*FRAG].tobytes()
            msg = {
                "deviceInfo": {"devEui": DEV_EUI, "deviceName": NAME, "applicationId": APP_ID},
                "fPort": 1, "fCnt": fcnt, "dr": 5,
                "data": base64.b64encode(raw).decode(),
                "time": datetime.datetime.now(datetime.timezone.utc).isoformat(),
                "rxInfo": [{"gatewayId": "0102030405060708", "rssi": -85, "snr": 7.5}],
                "txInfo": {"frequency": 868100000,
                           "modulation": {"lora": {"bandwidth": 125000,
                                                   "spreadingFactor": 7,
                                                   "codeRate": "CR_4_5"}}},
            }
            client.publish(TOPIC, json.dumps(msg), qos=1)
            fcnt += 1
            time.sleep(0.01)
        wid += 1
        print(f"fenêtre {wid} envoyée")
        time.sleep(1)
    client.loop_stop()

if __name__ == "__main__":
    main(sys.argv[1])