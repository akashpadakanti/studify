import sqlite3
import os

# locate database
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, "database.db")

conn = sqlite3.connect(DB_PATH)
cur = conn.cursor()

faculty_list = [
    ("faculty2", "123", "faculty"),
    ("faculty3", "123", "faculty"),
    ("faculty4", "123", "faculty"),
    ("faculty5", "123", "faculty"),
    ("faculty6", "123", "faculty")
]

cur.executemany(
    "INSERT INTO users (username, password, role) VALUES (?, ?, ?)",
    faculty_list
)

conn.commit()
conn.close()

print("Faculty inserted successfully!")