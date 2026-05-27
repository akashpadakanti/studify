import sqlite3
import os

# Go to project root folder
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(BASE_DIR)
DB_PATH = os.path.join(PROJECT_DIR, "database.db")

print("Using database:", DB_PATH)   # 🔍 Debug line

conn = sqlite3.connect(DB_PATH)
cur = conn.cursor()

# Check if users table exists
cur.execute("SELECT name FROM sqlite_master WHERE type='table';")
print("Tables found:", cur.fetchall())

# Now insert students
for i in range(1201, 1300):
    username = f"23p61a{i}"
    cur.execute(
        "INSERT OR IGNORE INTO users (username, password, role) VALUES (?, ?, ?)",
        (username, "123", "student")
    )

letters = ["a", "b", "c"]

for letter in letters:
    for i in range(0, 10):
        if letter == "c" and i > 7:
            break
        username = f"23p61a12{letter}{i}"
        cur.execute(
            "INSERT OR IGNORE INTO users (username, password, role) VALUES (?, ?, ?)",
            (username, "123", "student")
        )

conn.commit()
conn.close()

print("Students inserted successfully.")