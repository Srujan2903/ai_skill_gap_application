import sqlite3

# -----------------------------------
# Initialize DB
# -----------------------------------
def init_db():
    conn = sqlite3.connect("users.db")
    c = conn.cursor()

    # Users table
    c.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE,
            password TEXT
        )
    """)

    # History table
    c.execute("""
        CREATE TABLE IF NOT EXISTS history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT,
            resume_skills TEXT,
            job_skills TEXT,
            matched_skills TEXT,
            gaps TEXT,
            match_percent REAL,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)

    conn.commit()
    conn.close()


# -----------------------------------
# User Authentication
# -----------------------------------
def add_user(username, password):
    try:
        conn = sqlite3.connect("users.db")
        c = conn.cursor()
        c.execute("INSERT INTO users (username, password) VALUES (?, ?)", (username, password))
        conn.commit()
        return True
    except:
        return False
    finally:
        conn.close()


def verify_user(username, password):
    conn = sqlite3.connect("users.db")
    c = conn.cursor()
    c.execute("SELECT * FROM users WHERE username=? AND password=?", (username, password))
    result = c.fetchone()
    conn.close()
    return result is not None


# -----------------------------------
# History Functions
# -----------------------------------
def save_history(username, resume_skills, job_skills, matched, gaps, match_percent):
    conn = sqlite3.connect("users.db")
    c = conn.cursor()

    c.execute("""
        INSERT INTO history (username, resume_skills, job_skills, matched_skills, gaps, match_percent)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (
        username,
        ",".join(resume_skills),
        ",".join(job_skills),
        ",".join(matched),
        ",".join(gaps),
        match_percent
    ))

    conn.commit()
    conn.close()


def get_history(username):
    conn = sqlite3.connect("users.db")
    c = conn.cursor()
    c.execute("SELECT * FROM history WHERE username=? ORDER BY timestamp DESC", (username,))
    rows = c.fetchall()
    conn.close()
    return rows


def delete_history(entry_id):
    conn = sqlite3.connect("users.db")
    c = conn.cursor()
    c.execute("DELETE FROM history WHERE id=?", (entry_id,))
    conn.commit()
    conn.close()    