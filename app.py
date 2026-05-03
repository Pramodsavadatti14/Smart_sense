# app.py
import os
import json
import threading
import sqlite3

from flask import (
    Flask, render_template, request,
    redirect, url_for, session
)
from flask_socketio import SocketIO

from config import DB_NAME
from db import init_db
from device_manager import device_manager_loop
from trainer import trainer_loop
from socket_events import register_socket_events

# ---------------- Flask / SocketIO ----------------
app = Flask(__name__)
app.secret_key = "super_secret_key_change_me"

socketio = SocketIO(
    app,
    cors_allowed_origins="*",
    async_mode="eventlet"
)

# register socket handlers
register_socket_events(socketio)

# ---------------- DB init ----------------
init_db()

# ---------------- AUTH ----------------
ADMIN_USER = "admin"
ADMIN_PASS = "admin123"


def login_required(fn):
    def wrapper(*args, **kwargs):
        if not session.get("logged_in"):
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    wrapper.__name__ = fn.__name__
    return wrapper


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        if (
            request.form.get("username") == ADMIN_USER and
            request.form.get("password") == ADMIN_PASS
        ):
            session["logged_in"] = True
            return redirect(url_for("dashboard"))
        return render_template(
            "login.html",
            error="Invalid username or password"
        )
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


# ---------------- DASHBOARD ----------------
@app.route("/")
@login_required
def dashboard():
    return render_template("dashboard.html")


# ---------------- REGISTER PERSON ----------------
@app.route("/register", methods=["GET", "POST"])
@login_required
def register_person():
    if request.method == "POST":
        name = request.form.get("name")
        image = request.form.get("image") or ""
        device_ip = request.form.get("device_ip")

        conn = sqlite3.connect(DB_NAME)
        cur = conn.cursor()
        try:
            cur.execute("""
                INSERT OR REPLACE INTO persons
                (name, image_path, device_ip)
                VALUES (?, ?, ?)
            """, (name, image, device_ip))

            # ensure device is enabled
            cur.execute("""
                INSERT OR IGNORE INTO devices
                (device_ip, enabled)
                VALUES (?,1)
            """, (device_ip,))
            cur.execute("""
                UPDATE devices SET enabled=1
                WHERE device_ip=?
            """, (device_ip,))

            conn.commit()
        except Exception as e:
            print("❌ register error:", e)
        finally:
            conn.close()

        return redirect(url_for("dashboard"))

    return render_template("register.html")


# ---------------- PERSON LIST ----------------
@app.route("/persons")
@login_required
def persons_list():
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute(
        "SELECT id,name,image_path,device_ip FROM persons ORDER BY name"
    )
    rows = cur.fetchall()
    conn.close()

    out = [
        {
            "id": r[0],
            "name": r[1],
            "image": r[2],
            "device_ip": r[3]
        }
        for r in rows
    ]
    return json.dumps(out)


# ---------------- DEVICES ----------------
@app.route("/devices")
@login_required
def devices_page():
    return render_template("devices.html")


@app.route("/devices/list")
@login_required
def devices_list():
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute(
        "SELECT id,device_ip,enabled,last_seen FROM devices ORDER BY id"
    )
    rows = cur.fetchall()
    conn.close()

    out = [
        {
            "id": r[0],
            "device_ip": r[1],
            "enabled": bool(r[2]),
            "last_seen": r[3]
        }
        for r in rows
    ]
    return json.dumps(out)
@app.route("/devices/remove", methods=["POST"])
@login_required
def remove_device():
    device_ip = request.form.get("device_ip")
    if not device_ip:
        return {"ok": False}

    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute(
        "UPDATE devices SET enabled=0 WHERE device_ip=?",
        (device_ip,)
    )
    conn.commit()
    conn.close()

    return {"ok": True}


# ---------------- LATEST DATA API ----------------
@app.route("/latest/<path:device_ip>")
@login_required
def latest_device(device_ip):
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
            return json.dumps({"ok": False})

        keys = [
            "timestamp","roll","pitch","yaw",
            "accX","accY","accZ",
            "magX","magY","magZ",
            "label","ml_prob","fall","sleep"
        ]
        payload = dict(zip(keys, row))
        payload["device_ip"] = device_ip
        payload["ok"] = True

        return json.dumps(payload)

    except Exception as e:
        return json.dumps({"ok": False, "error": str(e)})


# ---------------- BACKGROUND THREADS ----------------
def start_background_threads():
    if app.debug and os.environ.get("WERKZEUG_RUN_MAIN") != "true":
        return

    # device manager
    threading.Thread(
        target=device_manager_loop,
        args=(socketio,),
        daemon=True
    ).start()

    # trainer
    threading.Thread(
        target=trainer_loop,
        daemon=True
    ).start()

    print("✔ Background threads started")


# ---------------- MAIN ----------------
if __name__ == "__main__":
    start_background_threads()
    print("🚀 Smart HAR running at http://127.0.0.1:5000")
    socketio.run(app, host="0.0.0.0", port=5000)
