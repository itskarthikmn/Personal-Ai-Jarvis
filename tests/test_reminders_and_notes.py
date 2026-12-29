from datetime import datetime

import pytest

from backend import feature, notes, reminders

NOW = datetime(2026, 12, 29, 15, 20)


@pytest.mark.parametrize("query, what, when", [
    ("remind me at 6 to call mom", "call mom", (29, 18, 0)),
    ("remind me at 6 p.m. to call mom", "call mom", (29, 18, 0)),
    ("Remind me to call Mom at 6:30 PM", "call Mom", (29, 18, 30)),
    ("remind me at 2 to eat", "eat", (30, 2, 0)),
    ("remind me tomorrow at 7 to run", "run", (30, 7, 0)),
    ("remind me to pay rent tomorrow at 5", "pay rent", (30, 17, 0)),
    ("remind me in 10 minutes to check the oven", "check the oven", (29, 15, 30)),
    ("remind me to stretch in half an hour", "stretch", (29, 15, 50)),
    ("remind me after two hours to study", "study", (29, 17, 20)),
    ("set an alarm for 6 am", "Alarm", (30, 6, 0)),
    ("set alarm for 6:30 tomorrow morning", "Alarm", (30, 6, 30)),
    ("remind me at 18:45 to leave", "leave", (29, 18, 45)),
    ("remind me tonight at 9 to lock the door", "lock the door", (29, 21, 0)),
    ("remind me at 12 am to sleep", "sleep", (30, 0, 0)),
])
def test_reminder_time(query, what, when):
    day, hour, minute = when
    assert reminders.parse(query, NOW) == (what, datetime(2026, 12, day, hour, minute))


@pytest.mark.parametrize("query", ["remind me to call mom", "remind me at 25 to x", "remind me today at 9 am to x"])
def test_reminder_without_a_usable_time(query):
    assert reminders.parse(query, NOW)[1] is None


def test_reminder_is_saved_listed_and_deleted(jarvis):
    jarvis.run("remind me in 5 minutes to drink water")
    assert [row[1] for row in reminders.upcoming(feature.conn)] == ["drink water"]
    assert "drink water" in jarvis.run("show my reminders").said[0]
    jarvis.run("delete all reminders", "no")
    assert len(reminders.upcoming(feature.conn)) == 1
    jarvis.run("delete all reminders", "yes")
    assert reminders.upcoming(feature.conn) == []


def test_missed_reminder_says_so(jarvis):
    reminders.add(feature.conn, "old", datetime(2020, 1, 1, 9, 0))
    assert reminders.next_due(feature.conn)[1].startswith("You missed a reminder")


def test_notes(jarvis):
    assert jarvis.run("take a note buy milk").said == ["Noted: buy milk"]
    jarvis.run("note that the wifi is slow")
    jarvis.run("take a note", "call the bank")
    assert [row[1] for row in notes.all_notes(feature.conn)] == ["call the bank", "the wifi is slow", "buy milk"]
    assert "buy milk" in jarvis.run("show my notes").said[0]
    jarvis.run("delete all notes", "yes")
    assert notes.all_notes(feature.conn) == []
