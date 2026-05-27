import sqlite3

conn = sqlite3.connect("your_database.db")  # 🔥 change this name
cur = conn.cursor()

cur.execute("SELECT * FROM submissions")
rows = cur.fetchall()

for row in rows:
    print(row)

conn.close()