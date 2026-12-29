import time

import pytest

from backend import command, settings, settings_page, web


@pytest.fixture(autouse=True)
def unlocked(jarvis, monkeypatch):
    monkeypatch.setattr(command, "voice_names", lambda: ["Voice A"])


def test_pin(monkeypatch):
    assert not settings.has_pin()
    assert settings.check_pin("1234")[0] is False
    settings.set_pin("4826")
    assert settings.check_pin("4826") == (True, "")
    with open(settings.SETTINGS_PATH) as file:
        assert "4826" not in file.read()


def test_wrong_pins_are_blocked_for_a_while(monkeypatch):
    settings.set_pin("4826")
    for _ in range(settings.PIN_TRIES):
        assert settings.check_pin("0000")[0] is False
    assert settings.check_pin("4826")[0] is False
    later = time.time() + settings.PIN_WAIT + 1
    monkeypatch.setattr(settings.time, "time", lambda: later)
    assert settings.check_pin("4826")[0] is True


def test_settings_page_is_refused_while_locked():
    command.set_unlocked(False)
    assert settings_page.get_settings() == {"error": "Jarvis is locked"}
    assert settings_page.save_pin("1234") == {"error": "Jarvis is locked"}
    assert not settings.has_pin()


@pytest.mark.parametrize("kind, value", [
    ("contacts", "abc"), ("sites", "file:///c:/x"), ("sites", "javascript://x"), ("apps", "C:/nope.exe"), ("other", "x")])
def test_bad_entries_are_refused(kind, value):
    assert "error" in settings_page.add_entry(kind, "name", value)


def test_contact_can_be_added_and_deleted():
    assert settings_page.add_entry("contacts", "Mom", "98765 43210") == {}
    contact = settings_page.get_settings()["lists"]["contacts"][0]
    assert (contact["name"], contact["value"]) == ("Mom", "9876543210")
    settings_page.delete_entry("contacts", contact["id"])
    assert settings_page.get_settings()["lists"]["contacts"] == []


def test_save_settings():
    good = {"voice": "Voice A", "language": "en-US", "face_limit": 45, "city": "Mysuru"}
    assert settings_page.save_settings(dict(good)) == {}
    assert settings.get("city") == "Mysuru" and settings.get("face_limit") == 45
    assert "error" in settings_page.save_settings(dict(good, face_limit=500))


def test_news_titles(monkeypatch):
    class Response:
        content = b"<rss><item><title>Rain in Mysuru - The Paper</title></item></rss>"

        def raise_for_status(self):
            pass

    monkeypatch.setattr(web.requests, "get", lambda *args, **kwargs: Response())
    assert web.news() == "Here are the headlines. Rain in Mysuru"
