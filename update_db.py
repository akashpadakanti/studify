import sqlite3

conn = sqlite3.connect("database.db")
cur = conn.cursor()

cur.execute("ALTER TABLE task ADD COLUMN file_path TEXT;")
cur.execute("ALTER TABLE task ADD COLUMN file_name TEXT;")

conn.commit()
conn.close()

print("Columns added successfully")