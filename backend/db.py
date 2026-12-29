"""SQLite database (jarvis.db) holding apps, websites and contacts.

Run from the project folder:
    python -m backend.db                              create the database
    python -m backend.db add-app "vs code" "C:\\path\\to\\Code.exe"
    python -m backend.db add-site "my site" "https://example.com"
    python -m backend.db add-contact "name" "9876543210"
"""
import sqlite3
import sys

from backend.config import DB_PATH

DEFAULT_SITES = [
    ("youtube", "https://www.youtube.com"),
    ("google", "https://www.google.com"),
    ("gmail", "https://mail.google.com"),
    ("github", "https://github.com"),
    ("whatsapp web", "https://web.whatsapp.com"),
]


def connect(path=DB_PATH):
    conn = sqlite3.connect(path)
    conn.execute("CREATE TABLE IF NOT EXISTS sys_command(id INTEGER PRIMARY KEY, name VARCHAR(100), path VARCHAR(1000))")
    conn.execute("CREATE TABLE IF NOT EXISTS web_command(id INTEGER PRIMARY KEY, name VARCHAR(100), url VARCHAR(1000))")
    conn.execute("CREATE TABLE IF NOT EXISTS contacts(id INTEGER PRIMARY KEY, name VARCHAR(200), Phone VARCHAR(255), email VARCHAR(255) NULL)")
    conn.execute("CREATE TABLE IF NOT EXISTS reminders(id INTEGER PRIMARY KEY, text VARCHAR(500), due REAL)")
    conn.execute("CREATE TABLE IF NOT EXISTS notes(id INTEGER PRIMARY KEY, text VARCHAR(1000), created VARCHAR(20))")
    # only fill in the default websites when there are none yet
    if conn.execute("SELECT COUNT(*) FROM web_command").fetchone()[0] == 0:
        conn.executemany("INSERT INTO web_command(name, url) VALUES (?, ?)", DEFAULT_SITES)
    conn.commit()
    return conn


INSERTS = {
    "add-app": "INSERT INTO sys_command(name, path) VALUES (?, ?)",
    "add-site": "INSERT INTO web_command(name, url) VALUES (?, ?)",
    "add-contact": "INSERT INTO contacts(name, Phone) VALUES (?, ?)",
}


def main(args):
    if args and (args[0] not in INSERTS or len(args) != 3):
        print(__doc__)
        return 1
    conn = connect()
    if args:
        conn.execute(INSERTS[args[0]], (args[1], args[2]))
        conn.commit()
        print("Saved " + args[1])
    else:
        print("Database ready: " + DB_PATH)
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
