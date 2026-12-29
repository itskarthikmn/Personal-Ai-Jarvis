"""Shared setup. Nothing here speaks, listens, opens apps or touches your own data."""
import os
import sys
import tempfile

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from backend import config

# use a throwaway database and settings file, set before other modules are loaded
_folder = tempfile.mkdtemp(prefix="jarvis-tests-")
config.DB_PATH = os.path.join(_folder, "test.db")

import eel

for name in ("receiverText", "senderText", "ShowHood", "showJarvisMessage", "showReminder", "wakeUp"):
    setattr(eel, name, lambda *args: None)

from backend import command, computer, feature, settings, whatsapp, worker


class Jarvis:
    """Runs commands and records what Jarvis would have said and done."""

    def __init__(self):
        self.said = []
        self.did = []
        self.replies = []

    def run(self, query, *replies):
        self.said.clear()
        self.did.clear()
        self.replies = list(replies)
        command.takeAllCommands(query)
        return self


@pytest.fixture
def jarvis(monkeypatch, tmp_path):
    bot = Jarvis()

    def speak(text):
        bot.said.append(str(text))

    def act(name, result=None):
        def record(*args):
            bot.did.append((name,) + args)
            return result
        return record

    monkeypatch.setattr(settings, "SETTINGS_PATH", str(tmp_path / "settings.json"))
    monkeypatch.setattr(command, "speak", speak)
    monkeypatch.setattr(feature, "speak", speak)
    monkeypatch.setattr(command, "takecommand", lambda: bot.replies.pop(0) if bot.replies else None)
    monkeypatch.setattr(feature.os, "startfile", act("start"))
    monkeypatch.setattr(feature.webbrowser, "open", act("browser"))
    monkeypatch.setattr(feature.kit, "playonyt", act("youtube"))
    monkeypatch.setattr(feature, "chatBot", act("chat"))
    monkeypatch.setattr(whatsapp, "send_message", act("message"))
    monkeypatch.setattr(whatsapp, "start_call", act("call"))
    for name in ("set_volume", "set_brightness", "set_mute", "lock", "shutdown", "screenshot"):
        monkeypatch.setattr(computer, name, act(name))
    monkeypatch.setattr(computer, "cancel_shutdown", act("cancel_shutdown", True))
    monkeypatch.setattr(computer, "get_volume", lambda: 50)
    monkeypatch.setattr(computer, "get_brightness", lambda: 95)
    for table in ("contacts", "reminders", "notes", "sys_command"):
        feature.cursor.execute(f"DELETE FROM {table}")
    feature.conn.commit()
    worker.stop.clear()
    command.set_unlocked(True)
    yield bot
    command.set_unlocked(False)
