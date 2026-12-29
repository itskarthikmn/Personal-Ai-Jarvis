"""Reminders and alarms, kept in jarvis.db."""
import re
import time
from datetime import datetime, timedelta

NUMBERS = {"a": 1, "an": 1, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7,
           "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12, "fifteen": 15, "twenty": 20,
           "thirty": 30, "forty": 40, "forty five": 45, "sixty": 60}
_WORDS = "|".join(sorted(NUMBERS, key=len, reverse=True))

START = re.compile(r"^(?:remind me|(?:set|create|add)\s+(?:an?\s+|the\s+)?(?:alarm|reminder))\b", re.IGNORECASE)
LIST = re.compile(r"^(?:what are|show|list|read|tell me)\s+(?:me\s+)?(?:my\s+|all\s+)*(?:reminders|alarms)\b", re.IGNORECASE)
CLEAR = re.compile(r"^(?:cancel|delete|clear|remove)\s+(?:all\s+)?(?:of\s+)?(?:my\s+)?(?:reminders|alarms)\b", re.IGNORECASE)

IN_HALF = re.compile(r"\b(?:in|after|for)\s+half\s+an\s+hour\b", re.IGNORECASE)
IN_TIME = re.compile(rf"\b(?:in|after|for)\s+(\d{{1,4}}|{_WORDS})\s+(second|minute|min|hour|day)s?\b", re.IGNORECASE)
CLOCK = r"(\d{1,2})(?:[:.](\d{2}))?"
AT_TIME = re.compile(rf"\b(?:at|for|by)\s+{CLOCK}(?:\s*(am|pm))?(?:\s*o'?clock)?(?![\w:])", re.IGNORECASE)
BARE_TIME = re.compile(rf"\b{CLOCK}\s*(am|pm)\b", re.IGNORECASE)
DAY = re.compile(r"\b(today|tonight|tomorrow)\b", re.IGNORECASE)
PART = re.compile(r"\b(?:in the\s+|this\s+)?(morning|afternoon|evening|night)\b", re.IGNORECASE)


def parse(query, now=None):
    """Return (what, when). when is None if no usable time was said."""
    now = now or datetime.now()
    text = re.sub(r"\b([ap])\s?\.?\s?m\b\.?", r"\1m", query, flags=re.IGNORECASE)
    is_alarm = bool(re.search(r"\balarm\b", START.match(text).group(0), re.IGNORECASE))
    text = START.sub("", text, count=1)
    when = None

    match = IN_HALF.search(text) or IN_TIME.search(text)
    if match:
        if match.re is IN_HALF:
            when = now + timedelta(minutes=30)
        else:
            amount = match.group(1).lower()
            amount = int(amount) if amount.isdigit() else NUMBERS[amount]
            unit = {"min": "minute"}.get(match.group(2).lower(), match.group(2).lower())
            when = now + timedelta(**{unit + "s": amount})
        text = _cut(text, match)
    else:
        match = AT_TIME.search(text) or BARE_TIME.search(text)
        if match:
            hour, minute = int(match.group(1)), int(match.group(2) or 0)
            half = (match.group(3) or "").lower()
            text = _cut(text, match)
            day, part = DAY.search(text), None
            day_word = day.group(1).lower() if day else ""
            if day:
                text = _cut(text, day)
            if not half:
                part = PART.search(text)
                if part:
                    text = _cut(text, part)
                    half = "am" if part.group(1).lower() == "morning" else "pm"
                elif day_word == "tonight":
                    half = "pm"
            when = _clock(now, hour, minute, half, day_word)

    what = re.sub(r"\s+", " ", text).strip(" ,.?!")
    what = re.sub(r"^(?:to|that|about|for)\b\s*", "", what, flags=re.IGNORECASE)
    return what or ("Alarm" if is_alarm else "Reminder"), when


def _cut(text, match):
    return text[:match.start()] + " " + text[match.end():]


def _clock(now, hour, minute, half, day_word):
    if minute > 59 or hour > 23 or (half and not 1 <= hour <= 12 and hour < 13):
        return None
    if half and hour <= 12:
        hours = [hour % 12 + (12 if half == "pm" else 0)]
    elif hour > 12 or hour == 0:
        hours = [hour]
    elif day_word == "tomorrow":
        # no am or pm: 7 to 11 is morning, 12 to 6 is afternoon
        hours = [hour if 7 <= hour <= 12 else hour + 12]
    else:
        hours = [hour % 12, hour % 12 + 12]  # whichever comes next

    base = now.replace(minute=minute, second=0, microsecond=0)
    if day_word == "tomorrow":
        return (base + timedelta(days=1)).replace(hour=hours[0])
    later = [base.replace(hour=h) for h in hours if base.replace(hour=h) > now]
    if later:
        return later[0]
    if day_word:
        return None  # "today" or "tonight", but that time has passed
    return (base + timedelta(days=1)).replace(hour=hours[0])


def describe(when, now=None):
    now = now or datetime.now()
    clock = when.strftime("%I:%M %p").lstrip("0")
    if when.date() == now.date():
        return clock + " today"
    if when.date() == (now + timedelta(days=1)).date():
        return clock + " tomorrow"
    return clock + when.strftime(" on %d %B").replace(" 0", " ")


def add(conn, what, when):
    conn.execute("INSERT INTO reminders(text, due) VALUES (?, ?)", (what, when.timestamp()))
    conn.commit()


def upcoming(conn):
    rows = conn.execute("SELECT id, text, due FROM reminders ORDER BY due").fetchall()
    return [(row[0], row[1], datetime.fromtimestamp(row[2])) for row in rows]


def next_due(conn):
    """Return (id, text to say) for the oldest reminder that is due, or None."""
    row = conn.execute("SELECT id, text, due FROM reminders WHERE due <= ? ORDER BY due", (time.time(),)).fetchone()
    if row is None:
        return None
    if time.time() - row[2] > 120:
        return row[0], f"You missed a reminder for {describe(datetime.fromtimestamp(row[2]))}: {row[1]}"
    return row[0], "Alarm" if row[1] == "Alarm" else "Reminder: " + row[1]


def delete(conn, reminder_id=None):
    if reminder_id is None:
        conn.execute("DELETE FROM reminders")
    else:
        conn.execute("DELETE FROM reminders WHERE id = ?", (reminder_id,))
    conn.commit()
