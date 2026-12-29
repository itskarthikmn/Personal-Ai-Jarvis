"""Short notes, kept in jarvis.db."""
import re

ADD = re.compile(r"^(?:(?:take|make|add|write|create)\s+(?:down\s+)?(?:an?\s+)?note|note\s+(?:down|that)|write\s+down|note)\b(?!s)[\s:,]*(?:that\s+|to\s+|saying\s+|of\s+)?(.*)$", re.IGNORECASE | re.DOTALL)
LIST = re.compile(r"^(?:what are|show|list|read|tell me)\s+(?:me\s+)?(?:my\s+|all\s+|the\s+)*notes\W*$", re.IGNORECASE)
CLEAR = re.compile(r"^(?:delete|clear|remove)\s+(?:all\s+)?(?:of\s+)?(?:my\s+|the\s+)?notes\W*$", re.IGNORECASE)


def add(conn, text):
    conn.execute("INSERT INTO notes(text, created) VALUES (?, datetime('now', 'localtime'))", (text[:1000],))
    conn.commit()


def all_notes(conn):
    """Newest first, as (id, text, created)."""
    return conn.execute("SELECT id, text, created FROM notes ORDER BY id DESC").fetchall()


def delete(conn, note_id=None):
    if note_id is None:
        conn.execute("DELETE FROM notes")
    else:
        conn.execute("DELETE FROM notes WHERE id = ?", (note_id,))
    conn.commit()
