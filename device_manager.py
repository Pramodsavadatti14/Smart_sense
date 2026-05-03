# device_manager.py
import time
import threading
import sqlite3

from config import DB_NAME
from collector import collector_worker


# device_ip -> Thread
_device_threads = {}


def device_manager_loop(socketio, poll_interval=3.0):
    """
    EXACT SAME device manager logic as your original code.
    Monitors devices table and ensures one collector per enabled device.
    """
    print("♦ device_manager_loop started")

    while True:
        try:
            conn = sqlite3.connect(DB_NAME)
            cur = conn.cursor()
            cur.execute("SELECT device_ip FROM devices WHERE enabled=1")
            rows = cur.fetchall()
            conn.close()

            desired = set(r[0] for r in rows if r[0])
            running = set(_device_threads.keys())

            # ---- start new collectors ----
            for device_ip in desired - running:
                t = threading.Thread(
                    target=collector_worker,
                    args=(device_ip, socketio),
                    daemon=True
                )
                _device_threads[device_ip] = t
                t.start()
                print("→ started collector for", device_ip)

            # ---- stop tracking removed/disabled devices ----
            for device_ip in running - desired:
                print("→ stopped tracking collector for", device_ip)
                _device_threads.pop(device_ip, None)
                try:
                    socketio.emit(
                        "device_status",
                        {"device_ip": device_ip, "connected": False}
                    )
                except Exception:
                    pass

        except Exception as e:
            print("❌ device_manager_loop error:", e)

        time.sleep(poll_interval)
