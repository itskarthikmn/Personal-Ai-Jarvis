import pytest

from backend import feature


@pytest.fixture(autouse=True)
def contacts(jarvis):
    people = [("Karthik", "9000000001"), ("Pawan", "90000 00002"), ("Pawan Kumar", "+15550003"),
              ("Ravi", "9000000006"), ("Ravi", "9000000007")]
    feature.cursor.executemany("INSERT INTO contacts(name, Phone) VALUES (?, ?)", people)


@pytest.mark.parametrize("query, replies, action", [
    ("call Karthik", [], ("call", "+919000000001", "call")),
    ("video call pawan", [], ("call", "+919000000002", "video call")),
    ("call pawan kumar", [], ("call", "+15550003", "call")),
    ("call Karti", ["yes"], ("call", "+919000000001", "call")),
    ("call ravi", ["no", "yes"], ("call", "+919000000007", "call")),
    ("send a message to pawan", ["hi & bye"], ("message", "+919000000002", "hi & bye")),
])
def test_right_person(jarvis, query, replies, action):
    assert jarvis.run(query, *replies).did == [action]


@pytest.mark.parametrize("query, replies", [
    ("call Karti", ["no"]),
    ("call Karti", []),
    ("call Karti", ["don't do that yes"]),
    ("call zzz", []),
    ("call", []),
    ("send message to pawan", []),
])
def test_nobody_is_contacted_without_a_clear_answer(jarvis, query, replies):
    assert jarvis.run(query, *replies).did == []
