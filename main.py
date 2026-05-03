# import sqlite3
#
# DB = "har.db"
#
# with sqlite3.connect(DB) as conn:
#     cur = conn.cursor()
#
#     print("🔍 Listing all tables in har.db...\n")
#
#     # Fetch table names
#     cur.execute("SELECT name FROM sqlite_master WHERE type='table'")
#     tables = [t[0] for t in cur.fetchall()]
#
#     if not tables:
#         print("❌ No tables found in DB.")
#         exit()
#
#     print("✔ Tables found:")
#     for t in tables:
#         print(" -", t)
#
#     print("\n📄 Displaying table contents:\n")
#
#     # Print data from every table
#     for t in tables:
#         print(f"===============================")
#         print(f"TABLE: {t}")
#         print(f"===============================")
#
#         try:
#             cur.execute(f"SELECT * FROM {t}")
#             rows = cur.fetchall()
#
#             # Show column names
#             col_names = [description[0] for description in cur.description]
#             print("Columns:", col_names)
#
#             if not rows:
#                 print("(empty table)\n")
#                 continue
#
#             # Print rows
#             for r in rows:
#                 print(r)
#             print("\n")
#
#         except Exception as e:
#             print(f"❌ Error reading {t}: {e}\n")
# import sqlite3
# DB = "har.db"
# TARGET = "192.168.0.104:8080"
#
# with sqlite3.connect(DB) as conn:
#     cur = conn.cursor()
#
#     cur.execute("UPDATE devices SET enabled = 0 WHERE device_ip = ?", (TARGET,))
#     conn.commit()
#
#     cur.execute("SELECT id,device_ip,enabled,last_seen FROM devices")
#     print(cur.fetchall())
# import sqlite3
#
# DB = "har.db"
#
# with sqlite3.connect(DB) as conn:
#     cur = conn.cursor()
#
#     print("Checking / Creating devices table...")
#
#     # Create devices table only if missing
#     cur.execute("""
#         CREATE TABLE IF NOT EXISTS devices (
#             id INTEGER PRIMARY KEY AUTOINCREMENT,
#             device_ip TEXT UNIQUE,
#             enabled INTEGER DEFAULT 1,
#             last_seen TEXT
#         )
#     """)
#
#     conn.commit()
#
#     print("✔ devices table ensured.")
#
#     # Show tables now present
#     cur.execute("SELECT name FROM sqlite_master WHERE type='table'")
#     print("\nTables in DB:")
#     for r in cur.fetchall():
#         print(" -", r[0])

# import sqlite3
# conn = sqlite3.connect("har.db")
# cur = conn.cursor()
# cur.execute("DELETE FROM devices WHERE device_ip = ?", ("192.168.0.104:8080",))
# print("deleted rows:", cur.rowcount)
# conn.commit(); conn.close()

#!/usr/bin/env python3
"""
delete_persons.py

Examples:
  # list all persons
  python delete_persons.py --list

  # delete a single person by device_ip
  python delete_persons.py --device "192.168.0.104:8080"

  # delete a single person by name
  python delete_persons.py --name "Pramod"

  # delete ALL persons
  python delete_persons.py --all
"""

import sqlite3
import argparse
import os
import shutil
from datetime import datetime

# DB = "har.db"
# BACKUP_DIR = "db_backups"
#
# def backup_db():
#     os.makedirs(BACKUP_DIR, exist_ok=True)
#     ts = datetime.now().strftime("%Y%m%d_%H%M%S")
#     dst = os.path.join(BACKUP_DIR, f"{DB}.{ts}.bak")
#     shutil.copy2(DB, dst)
#     print(f"✔ Backup created: {dst}")
#
# def list_persons(conn):
#     cur = conn.cursor()
#     cur.execute("SELECT id, name, image_path, device_ip FROM persons ORDER BY id")
#     rows = cur.fetchall()
#     if not rows:
#         print("→ persons table is empty.")
#         return
#     print("Persons:")
#     for r in rows:
#         print(f"  id={r[0]} | name={r[1]} | device_ip={r[3]} | image={r[2]}")
#
# def delete_by_device(conn, device_ip):
#     cur = conn.cursor()
#     cur.execute("DELETE FROM persons WHERE device_ip = ?", (device_ip,))
#     conn.commit()
#     return cur.rowcount
#
# def delete_by_name(conn, name):
#     cur = conn.cursor()
#     cur.execute("DELETE FROM persons WHERE name = ?", (name,))
#     conn.commit()
#     return cur.rowcount
#
# def delete_all(conn):
#     cur = conn.cursor()
#     cur.execute("DELETE FROM persons")
#     conn.commit()
#     return cur.rowcount
#
# def main():
#     parser = argparse.ArgumentParser()
#     parser.add_argument("--list", action="store_true")
#     parser.add_argument("--device", help="Delete person by device_ip")
#     parser.add_argument("--name", help="Delete person by name")
#     parser.add_argument("--all", action="store_true")
#     args = parser.parse_args()
#
#     if not os.path.exists(DB):
#         print(f"❌ DB not found: {DB}")
#         return
#
#     # backup before delete
#     if args.device or args.name or args.all:
#         backup_db()
#
#     conn = sqlite3.connect(DB)
#     try:
#         if args.list:
#             list_persons(conn)
#             return
#
#         if args.device:
#             n = delete_by_device(conn, args.device)
#             print(f"✔ Deleted {n} row(s) for device_ip={args.device}")
#             return
#
#         if args.name:
#             n = delete_by_name(conn, args.name)
#             print(f"✔ Deleted {n} row(s) for name={args.name}")
#             return
#
#         if args.all:
#             n = delete_all(conn)
#             print(f"✔ Deleted ALL persons ({n} rows)")
#             return
#
#         parser.print_help()
#     finally:
#         conn.close()
#
# if __name__ == "__main__":
#     main()

import sqlite3
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(BASE_DIR, "har.db")

print("Using DB:", DB)

conn = sqlite3.connect(DB)
cur = conn.cursor()

cur.execute("SELECT COUNT(*) FROM persons")
before = cur.fetchone()[0]
print(f"Persons before delete: {before}")

cur.execute("DELETE FROM persons")
conn.commit()

cur.execute("SELECT COUNT(*) FROM persons")
after = cur.fetchone()[0]
print(f"Persons after delete: {after}")

conn.close()
print("✅ All persons deleted successfully.")

