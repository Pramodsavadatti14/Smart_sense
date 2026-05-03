# db.py
import sqlite3
from config import DB_NAME

def init_db():
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS sensor_data (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        device_ip TEXT,
        timestamp TEXT,
        roll REAL, pitch REAL, yaw REAL,
        accX REAL, accY REAL, accZ REAL,
        magX REAL, magY REAL, magZ REAL,
        label TEXT,
        ml_prob REAL DEFAULT 0.0,
        fall INTEGER DEFAULT 0,
        sleep INTEGER DEFAULT 0
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS persons (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        image_path TEXT,
        device_ip TEXT UNIQUE
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS devices (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        device_ip TEXT UNIQUE,
        enabled INTEGER DEFAULT 1,
        last_seen TEXT
    )
    """)

    cur.execute("""
    CREATE INDEX IF NOT EXISTS idx_sensor_device_time
    ON sensor_data(device_ip, id DESC)
    """)

    conn.commit()
    conn.close()
