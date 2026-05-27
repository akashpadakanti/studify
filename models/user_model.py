import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash

DATABASE = "database.db"


def create_user(username, password, role):
    conn = sqlite3.connect(DATABASE)
    cur = conn.cursor()

    hashed_password = generate_password_hash(password)

    cur.execute("""
        INSERT INTO users (username, password, role)
        VALUES (?, ?, ?)
    """, (username, hashed_password, role))

    conn.commit()
    conn.close()


def get_user_by_username(username):
    conn = sqlite3.connect(DATABASE)
    cur = conn.cursor()

    cur.execute("SELECT * FROM users WHERE username=?", (username,))
    user = cur.fetchone()

    conn.close()
    return user


def verify_user(username, password):
    user = get_user_by_username(username)

    if user and check_password_hash(user[2], password):
        return user

    return None


def update_password(user_id, new_password):
    conn = sqlite3.connect(DATABASE)
    cur = conn.cursor()

    hashed_password = generate_password_hash(new_password)

    cur.execute("""
        UPDATE users
        SET password=?
        WHERE id=?
    """, (hashed_password, user_id))

    conn.commit()
    conn.close()