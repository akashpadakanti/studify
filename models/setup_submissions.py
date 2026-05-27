import sqlite3

conn = sqlite3.connect("database.db")
cur = conn.cursor()

cur.execute("""
CREATE TABLE IF NOT EXISTS submissions(
id INTEGER PRIMARY KEY AUTOINCREMENT,
task_id INTEGER,
student_id INTEGER,
file_path TEXT,
submitted_at TEXT,
is_late INTEGER,
late_days INTEGER,
auto_marks INTEGER,
faculty_marks INTEGER
)
""")

conn.commit()
conn.close()

print("Submissions table ready")