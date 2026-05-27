import sqlite3

def create_tables():
    conn = sqlite3.connect('database.db')
    cur = conn.cursor()

    # USERS TABLE
    cur.execute('''
        CREATE TABLE IF NOT EXISTS users(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE,
            password TEXT,
            role TEXT
        )
    ''')

    # SUBJECTS TABLE
    cur.execute('''
        CREATE TABLE IF NOT EXISTS subjects(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            semester INTEGER
        )
    ''')

    # TASK TABLE
    cur.execute('''
        CREATE TABLE IF NOT EXISTS task(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT,
            description TEXT,
            semester INTEGER,
            subject_id INTEGER,
            deadline TEXT,
            max_marks INTEGER,
            created_by INTEGER
        )
    ''')

    # DEFAULT USERS
    cur.execute("INSERT OR IGNORE INTO users(username,password,role) VALUES('student1','123','student')")
    cur.execute("INSERT OR IGNORE INTO users(username,password,role) VALUES('faculty1','123','faculty')")

    # SEMESTER 5 SUBJECTS
    sem5_subjects = [
        "DAA", "SE", "DWDM", "DA", "WT",
        "SELAB", "WTLAB", "FLUTTERLAB", "AECSLAB"
    ]

    for subject in sem5_subjects:
        cur.execute("INSERT OR IGNORE INTO subjects(name, semester) VALUES(?, 5)", (subject,))

    # SEMESTER 6 SUBJECTS
    sem6_subjects = [
        "ML", "ACD", "DCCN", "BCT", "ICS",
        "MLLAB", "DCCNLAB", "CDLAB"
    ]

    for subject in sem6_subjects:
        cur.execute("INSERT OR IGNORE INTO subjects(name, semester) VALUES(?, 6)", (subject,))

    conn.commit()
    conn.close()

create_tables()
