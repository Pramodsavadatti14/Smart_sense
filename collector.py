# collector.py
import time
import os
import pickle
import requests
import sqlite3
import numpy as np

from datetime import datetime, timezone
from collections import deque, defaultdict, Counter

from config import (
    REQUEST_VARS,
    DB_NAME,
    MODEL_NAME,
    FALL_DELTA_THRESHOLD,
    SLEEP_STD_THRESHOLD,
    SLEEP_WINDOW,
    SMOOTH_WINDOW,
    SMOOTH_REQUIRED,
    PHONE_POLL_SLEEP,
    PRINT_EVERY_N
)

# ---------------- prediction buffers ----------------
pred_buffers = defaultdict(lambda: deque(maxlen=SMOOTH_WINDOW))
current_activity = {}

acc_buffers = defaultdict(lambda: deque(maxlen=SLEEP_WINDOW))
last_acc_mag = defaultdict(lambda: None)

_save_count = 0


# ---------------- helpers ----------------
def safe_get_sensor(buf, key):
    try:
        v = buf.get(key, {}).get('buffer', [None])[0]
        return float(v) if v is not None else None
    except Exception:
        return None


def model_exists():
    return os.path.exists(MODEL_NAME)


def predict_model_label_row(row):
    if not model_exists():
        return None, 0.0
    try:
        model = pickle.load(open(MODEL_NAME, "rb"))
        import pandas as pd
        df = pd.DataFrame([row], columns=['roll','pitch','yaw','accX','accY','accZ'])

        if hasattr(model, "predict_proba"):
            probs = model.predict_proba(df)[0]
            idx = np.argmax(probs)
            return model.classes_[idx], float(probs[idx])
        else:
            return model.predict(df)[0], 1.0
    except Exception as e:
        print("❌ Model predict error:", e)
        return None, 0.0


def lookup_person(device_ip):
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute(
        "SELECT id,name,image_path FROM persons WHERE device_ip=?",
        (device_ip,)
    )
    row = cur.fetchone()
    conn.close()
    if row:
        return {"id": row[0], "name": row[1], "image": row[2]}
    return None


# ---------------- MAIN COLLECTOR ----------------
def collector_worker(device_ip, socketio):
    """
    EXACT SAME collector logic as original
    """
    global _save_count

    poll_url = "http://" + device_ip.rstrip("/") + "/get?" + "&".join(REQUEST_VARS)
    print(f"📡 Collector started for {device_ip}")

    last_emit_connected = None
    fail_count = 0
    backoff_base = 0.25

    while True:
        try:
            r = requests.get(poll_url, timeout=(2, 2))
            r.raise_for_status()
            data = r.json()
            buf = data.get("buffer", {})

            vals = {k: safe_get_sensor(buf, k) for k in REQUEST_VARS}

            fail_count = 0

            if not any(v is not None for v in vals.values()):
                if last_emit_connected is not False:
                    socketio.emit("device_status", {
                        "device_ip": device_ip,
                        "connected": False
                    })
                    last_emit_connected = False
                time.sleep(0.25)
                continue

            if last_emit_connected is not True:
                socketio.emit("device_status", {
                    "device_ip": device_ip,
                    "connected": True
                })
                last_emit_connected = True

            # ---- magnitude ----
            ax = float(vals.get('accX') or 0.0)
            ay = float(vals.get('accY') or 0.0)
            az = float(vals.get('accZ') or 0.0)

            mag = (ax*ax + ay*ay + az*az) ** 0.5
            prev_mag = last_acc_mag.get(device_ip)
            last_acc_mag[device_ip] = mag
            acc_buffers[device_ip].append(mag)

            # ---- heuristics ----
            fall_flag = False
            sleep_flag = False

            if prev_mag is not None and abs(mag - prev_mag) > FALL_DELTA_THRESHOLD:
                fall_flag = True

            buf_vals = list(acc_buffers[device_ip])
            if len(buf_vals) >= max(6, SLEEP_WINDOW // 4):
                if np.std(buf_vals) < SLEEP_STD_THRESHOLD:
                    sleep_flag = True

            # ---- ML prediction ----
            feat = [
                float(vals.get('roll') or 0),
                float(vals.get('pitch') or 0),
                float(vals.get('yaw') or 0),
                ax, ay, az
            ]
            ml_label, ml_prob = predict_model_label_row(feat)

            # ---- candidate ----
            if fall_flag:
                candidate = "FALL"
            elif sleep_flag:
                candidate = "SLEEP"
            elif ml_label:
                candidate = ml_label
            else:
                candidate = "unknown"

            buf = pred_buffers[device_ip]
            buf.append(candidate)
            major, count = Counter(buf).most_common(1)[0]

            prev = current_activity.get(device_ip)
            if count >= SMOOTH_REQUIRED:
                current_activity[device_ip] = major
                final_label = major
            else:
                final_label = prev or major

            ts = datetime.now(timezone.utc).isoformat()

            # ---- DB insert ----
            conn = sqlite3.connect(DB_NAME)
            cur = conn.cursor()
            cur.execute("""
                INSERT INTO sensor_data
                (device_ip,timestamp,roll,pitch,yaw,accX,accY,accZ,magX,magY,magZ,
                 label,ml_prob,fall,sleep)
                VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
            """, (
                device_ip,
                ts,
                vals.get('roll'), vals.get('pitch'), vals.get('yaw'),
                vals.get('accX'), vals.get('accY'), vals.get('accZ'),
                vals.get('magX'), vals.get('magY'), vals.get('magZ'),
                final_label,
                float(ml_prob or 0.0),
                int(fall_flag),
                int(sleep_flag)
            ))
            conn.commit()
            conn.close()

            _save_count += 1
            if _save_count % PRINT_EVERY_N == 0:
                print(f"✔ Saved #{_save_count} from {device_ip} [{final_label}]")

            # ---- UI emit ----
            person = lookup_person(device_ip)
            payload = {
                "device_ip": device_ip,
                "person_name": person['name'] if person else device_ip,
                "person_image": (
                    "/static/images/users/" + person['image']
                    if person and person.get('image')
                    else "/static/images/users/default.png"
                ),
                "timestamp": ts,
                **vals,
                "fall": int(fall_flag),
                "sleep": int(sleep_flag),
                "label": final_label,
                "ml_prob": float(ml_prob or 0.0)
            }

            socketio.emit("sensor_update", payload, room=device_ip)

        except requests.exceptions.RequestException:
            fail_count += 1
            if last_emit_connected is not False:
                socketio.emit("device_status", {
                    "device_ip": device_ip,
                    "connected": False
                })
                last_emit_connected = False

            time.sleep(min(5.0, backoff_base * (1 + fail_count)))
            continue

        except Exception as e:
            print(f"❌ Collector error {device_ip}:", e)
            time.sleep(0.5)

        time.sleep(PHONE_POLL_SLEEP)
