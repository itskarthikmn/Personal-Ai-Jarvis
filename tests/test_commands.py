import pytest

from backend import command, feature, info, web, worker


def test_locked_refuses_everything(jarvis):
    command.set_unlocked(False)
    jarvis.run("open notepad")
    assert jarvis.did == [] and jarvis.said == []


@pytest.mark.parametrize("query, action", [
    ("open notepad", ("start", "notepad")),
    ("Open Notepad", ("start", "Notepad")),
    ("jarvis open YouTube", ("browser", "https://www.youtube.com")),
    ("can you please open google", ("browser", "https://www.google.com")),
    ("play believer on youtube", ("youtube", "believer")),
    ("Play believer on YouTube", ("youtube", "believer")),
    ("search for python tutorials", ("browser", "https://www.google.com/search?q=python+tutorials")),
    ("google best phones & laptops", ("browser", "https://www.google.com/search?q=best+phones+%26+laptops")),
    ("search cats on youtube", ("browser", "https://www.youtube.com/results?search_query=cats")),
    ("search youtube for cats", ("browser", "https://www.youtube.com/results?search_query=cats")),
    ("what is python", ("chat", "what is python")),
    ("what do you call a baby goat", ("chat", "what do you call a baby goat")),
    ("is openai good", ("chat", "is openai good")),
    ("what is a note in music", ("chat", "what is a note in music")),
])
def test_command_goes_to_the_right_place(jarvis, query, action):
    assert jarvis.run(query).did == [action]


@pytest.mark.parametrize("query", ["open notepad & calc", "open x|y", "open ..\\evil"])
def test_open_never_runs_shell_text(jarvis, query):
    jarvis.run(query)
    assert jarvis.did == [] and jarvis.said == ["I can't open that"]


def test_time_date_weather_news(jarvis, monkeypatch):
    monkeypatch.setattr(info, "weather", lambda city, tomorrow: f"{city} {tomorrow}")
    monkeypatch.setattr(web, "news", lambda topic: f"news:{topic}")
    assert jarvis.run("what time is it").said[0].startswith("It is ")
    assert jarvis.run("what is the date").said[0].startswith("Today is ")
    assert jarvis.run("weather in mysore tomorrow").said == ["mysore True"]
    assert jarvis.run("weather").said[0].startswith("Which city")
    assert jarvis.run("latest news").said == ["news:"]
    assert jarvis.run("what's the news about cricket").said == ["news:cricket"]


def test_error_is_reported_and_jarvis_recovers(jarvis, monkeypatch):
    monkeypatch.setattr(feature, "chatBot", lambda query: 1 / 0)
    assert jarvis.run("hello").said == ["Something went wrong."]
    assert jarvis.run("open notepad").did == [("start", "notepad")]


def test_stop_ends_the_command(jarvis, monkeypatch):
    def stopped(query):
        worker.stop.set()
        worker.check_stop()

    monkeypatch.setattr(feature, "chatBot", stopped)
    assert jarvis.run("tell me a story").said == []
    assert jarvis.run("open notepad").did == [("start", "notepad")]
