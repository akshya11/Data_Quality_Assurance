import sqlite3
import hashlib


def connect_db():
    return sqlite3.connect("users.db", check_same_thread=False)


def create_user_table():
    conn = connect_db()
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS users (
            email TEXT PRIMARY KEY,
            password TEXT
        )
    """)
    conn.commit()
    conn.close()


def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()


def signup_user(email, password):
    conn = connect_db()
    c = conn.cursor()
    try:
        c.execute(
            "INSERT INTO users VALUES (?, ?)",
            (email, hash_password(password))
        )
        conn.commit()
        return True
    except:
        return False
    finally:
        conn.close()


def login_user(email, password):
    conn = connect_db()
    c = conn.cursor()
    c.execute(
        "SELECT * FROM users WHERE email=? AND password=?",
        (email, hash_password(password))
    )
    data = c.fetchone()
    conn.close()
    return data
