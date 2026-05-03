# socket_handlers.py
from db import latest_for_device, lookup_person
from flask_socketio import join_room, leave_room
import traceback

def register_socket_handlers(socketio):
    @socketio.on('connect')
    def on_connect():
        print('Client connected')

    @socketio.on('disconnect')
    def on_disconnect():
        print('Client disconnected')

    @socketio.on('subscribe')
    def on_subscribe(data):
        device_ip = data.get('device_ip')
        if not device_ip:
            return
        join_room(device_ip)
        print(f"Client subscribed to room {device_ip}")
        try:
            row = latest_for_device(device_ip)
            if not row:
                payload = {
                    "device_ip": device_ip,
                    "person_name": device_ip,
                    "person_image": "/static/images/users/default.png",
                    "timestamp": None,
                    "roll": None, "pitch": None, "yaw": None,
                    "accX": None, "accY": None, "accZ": None,
                    "magX": None, "magY": None, "magZ": None,
                    "label": None, "ml_prob": 0.0, "fall": 0, "sleep": 0
                }
                socketio.emit("sensor_update", payload, room=device_ip)
                return

            keys = ['timestamp','roll','pitch','yaw','accX','accY','accZ','magX','magY','magZ','label','ml_prob','fall','sleep']
            payload = dict(zip(keys, row))
            payload['ml_prob'] = float(payload.get('ml_prob') or 0.0)
            payload['fall'] = int(bool(payload.get('fall')))
            payload['sleep'] = int(bool(payload.get('sleep')))
            person = lookup_person(device_ip)
            payload.update({
                "device_ip": device_ip,
                "person_name": person['name'] if person else device_ip,
                "person_image": ("/static/images/users/" + person['image']) if person and person.get('image') else "/static/images/users/default.png",
                "ok": True
            })
            socketio.emit("sensor_update", payload, room=device_ip)
        except Exception as e:
            print("Subscribe: error fetching latest row:", e)
            traceback.print_exc()

    @socketio.on('unsubscribe')
    def on_unsubscribe(data):
        device_ip = data.get('device_ip')
        if device_ip:
            leave_room(device_ip)
            print(f"Client unsubscribed from room {device_ip}")
