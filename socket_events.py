# socket_events.py
import sqlite3
from flask_socketio import join_room, leave_room

from config import DB_NAME
from collector import lookup_person


def register_socket_events(socketio):

    @socketio.on("connect")
    def on_connect():
        print("Client connected")

    @socketio.on("disconnect")
    def on_disconnect():
        print("Client disconnected")

    @socketio.on("subscribe")
    def on_subscribe(data):
        device_ip = data.get("device_ip")
        if not device_ip:
            return

        # ✅ CORRECT WAY
        join_room(device_ip)
        print(f"Client subscribed to room {device_ip}")

        try:
            conn = sqlite3.connect(DB_NAME)
            cur = conn.cursor()
            cur.execute("""
                SELECT timestamp, roll, pitch, yaw,
                       accX, accY, accZ,
                       magX, magY, magZ,
                       label, ml_prob, fall, sleep
                FROM sensor_data
                WHERE device_ip=?
                ORDER BY id DESC LIMIT 1
            """, (device_ip,))
            row = cur.fetchone()
            conn.close()

            if not row:
                return

            keys = [
                "timestamp","roll","pitch","yaw",
                "accX","accY","accZ",
                "magX","magY","magZ",
                "label","ml_prob","fall","sleep"
            ]
            payload = dict(zip(keys, row))

            person = lookup_person(device_ip)
            payload.update({
                "device_ip": device_ip,
                "person_name": person["name"] if person else device_ip,
                "person_image": (
                    "/static/images/users/" + person["image"]
                    if person and person.get("image")
                    else "/static/images/users/default.png"
                ),
                "ok": True
            })

            socketio.emit("sensor_update", payload, room=device_ip)

        except Exception as e:
            print("❌ subscribe error:", e)

    @socketio.on("unsubscribe")
    def on_unsubscribe(data):
        device_ip = data.get("device_ip")
        if device_ip:
            # ✅ CORRECT WAY
            leave_room(device_ip)
            print(f"Client unsubscribed from room {device_ip}")
