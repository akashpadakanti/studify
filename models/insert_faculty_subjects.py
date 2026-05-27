import sqlite3
import os

# locate database
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, "database.db")

conn = sqlite3.connect(DB_PATH)
cur = conn.cursor()

print("Using database:", DB_PATH)

# ---------------- CREATE SUBJECTS TABLE ----------------
cur.execute("""
CREATE TABLE IF NOT EXISTS subjects (
    code TEXT PRIMARY KEY,
    name TEXT
)
""")

# ---------------- CREATE FACULTY SUBJECT TABLE ----------------
cur.execute("""
CREATE TABLE IF NOT EXISTS faculty_subjects (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    faculty_username TEXT,
    subject_code TEXT
)
""")

print("Tables created successfully")


# ---------------- INSERT SUBJECTS ----------------
subjects = [

("22IT3211","ACD"),
("22IT3251","CD Lab"),

("22CS3211","ML"),
("22IT3253","ML Lab"),

("22IT3271","BCT"),

("22IT3212","DCCN"),
("22IT3252","DCCN Lab"),

("22CY3261","ICS"),

("22IT3281","Mini Projects")

]

cur.executemany(
"INSERT OR IGNORE INTO subjects(code,name) VALUES (?,?)",
subjects
)

print("Subjects inserted")


# ---------------- FACULTY SUBJECT MAPPING ----------------
faculty_subjects = [

("faculty1","22IT3211"),
("faculty1","22IT3251"),

("faculty2","22CS3211"),
("faculty2","22IT3253"),

("faculty3","22IT3271"),

("faculty4","22IT3212"),
("faculty4","22IT3252"),

("faculty5","22CY3261"),

("faculty6","22IT3281")

]

cur.executemany(
"INSERT INTO faculty_subjects (faculty_username,subject_code) VALUES (?,?)",
faculty_subjects
)

print("Faculty subjects mapped")

conn.commit()
conn.close()

print("Setup completed successfully!")