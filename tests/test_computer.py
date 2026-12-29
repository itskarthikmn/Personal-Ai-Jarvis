import pytest

from backend import computer


@pytest.mark.parametrize("query, action", [
    ("set volume to 30", ("set_volume", 30)),
    ("volume 45 percent", ("set_volume", 45)),
    ("turn up the volume", ("set_volume", 60)),
    ("volume down", ("set_volume", 40)),
    ("increase brightness", ("set_brightness", 100)),
    ("set the brightness to 70%", ("set_brightness", 70)),
    ("mute", ("set_mute", True)),
    ("unmute", ("set_mute", False)),
    ("take a screenshot", ("screenshot",)),
    ("lock my computer", ("lock",)),
    ("cancel shutdown", ("cancel_shutdown",)),
])
def test_control(jarvis, query, action):
    assert jarvis.run(query).did == [action]


def test_level_above_100_is_refused(jarvis):
    assert jarvis.run("set volume to 300").did == []


@pytest.mark.parametrize("query, restart", [("shut down the computer", False), ("restart my laptop", True)])
def test_shutdown_needs_a_yes(jarvis, query, restart):
    assert jarvis.run(query, "yes").did == [("shutdown", restart)]
    assert jarvis.run(query, "no").did == []
    assert jarvis.run(query).did == []


def test_brightness_failure_is_explained(jarvis, monkeypatch):
    def fail(percent):
        raise OSError("no such screen")

    monkeypatch.setattr(computer, "set_brightness", fail)
    assert "could not" in jarvis.run("brightness 50").said[0]


@pytest.mark.parametrize("query", ["how do i lock my phone", "what is brightness", "how to restart a router"])
def test_questions_go_to_chat(jarvis, query):
    assert jarvis.run(query).did == [("chat", query)]
