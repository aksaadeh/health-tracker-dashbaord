import sqlite3
import os

os.makedirs("database", exist_ok=True)
conn = sqlite3.connect("database/health_tracker.db")
cursor = conn.cursor()
with open("create_tables.sql", "r") as f:
    cursor.executescript(f.read())

conn.commit()
conn.close()

print("health_tracker.db created and tables initialized!")
