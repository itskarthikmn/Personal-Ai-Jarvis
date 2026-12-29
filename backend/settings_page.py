"""What the settings screen can read and change. Everything here needs Jarvis to be unlocked."""
import functools
import os
import re

import eel

from backend import command, notes, reminders, settings
from backend.feature import conn

TABLES = {
    "contacts": ("contacts", "Phone"),
    "apps": ("sys_command", "path"),
    "sites": ("web_command", "url"),
}


def expose(function):
    """Expose to the page, but refuse while locked. Returns {"error": ...} on bad input."""
    @functools.wraps(function)
    def guarded(*args):
        if not command.is_unlocked():
            return {"error": "Jarvis is locked"}
        try:
            return function(*args) or {}
        except ValueError as e:
            return {"error": str(e)}
    eel.expose(guarded)
    return guarded


@expose
def get_settings():
    lists = {kind: [{"id": row[0], "name": row[1], "value": str(row[2])} for row in
                    conn.execute(f"SELECT id, name, {column} FROM {table} ORDER BY LOWER(name)")]
             for kind, (table, column) in TABLES.items()}
    lists["reminders"] = [{"id": i, "name": text, "value": reminders.describe(when)}
                          for i, text, when in reminders.upcoming(conn)]
    lists["notes"] = [{"id": i, "name": text, "value": created} for i, text, created in notes.all_notes(conn)]
    return {
        "values": {name: settings.get(name) for name in settings.DEFAULTS},
        "voices": command.voice_names(),
        "languages": settings.LANGUAGES,
        "face_limits": settings.FACE_LIMITS,
        "has_pin": settings.has_pin(),
        "lists": lists,
    }


@expose
def save_settings(values):
    if values.get("voice") not in [""] + command.voice_names():
        raise ValueError("Unknown voice")
    if values.get("language") not in settings.LANGUAGES:
        raise ValueError("Unknown language")
    if values.get("face_limit") not in settings.FACE_LIMITS:
        raise ValueError("Unknown face setting")
    values["city"] = str(values.get("city", "")).strip()[:80]
    settings.update(values)


@expose
def save_pin(pin):
    pin = str(pin).strip()
    if pin and not re.fullmatch(r"[0-9]{4,12}", pin):
        raise ValueError("The PIN must be 4 to 12 digits")
    settings.set_pin(pin)


@expose
def add_entry(kind, name, value):
    if kind not in TABLES:
        raise ValueError("Unknown list")
    name, value = str(name).strip()[:100], str(value).strip().strip('"')
    if not name or not value:
        raise ValueError("Please fill in both boxes")
    if kind == "contacts":
        digits = re.sub(r"[ ()-]", "", value)
        if not re.fullmatch(r"\+?[0-9]{7,15}", digits):
            raise ValueError("That phone number does not look right")
        value = digits
    elif kind == "sites":
        if "://" not in value:
            value = "https://" + value
        if not re.match(r"https?://[^\s/]+", value, re.IGNORECASE):
            raise ValueError("That web address does not look right")
    elif not os.path.exists(value):
        raise ValueError("That file was not found")
    table, column = TABLES[kind]
    if kind != "contacts" and conn.execute(f"SELECT 1 FROM {table} WHERE LOWER(name) = LOWER(?)", (name,)).fetchone():
        raise ValueError(name + " is already in the list")
    conn.execute(f"INSERT INTO {table}(name, {column}) VALUES (?, ?)", (name, value))
    conn.commit()


@expose
def delete_entry(kind, entry_id):
    if kind == "reminders":
        reminders.delete(conn, int(entry_id))
        return
    if kind == "notes":
        notes.delete(conn, int(entry_id))
        return
    if kind not in TABLES:
        raise ValueError("Unknown list")
    conn.execute(f"DELETE FROM {TABLES[kind][0]} WHERE id = ?", (int(entry_id),))
    conn.commit()
