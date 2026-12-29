import re

import comtypes.client
import eel
import pygame
import speech_recognition as sr

from backend import computer, info, notes, reminders, settings, web, worker
from backend.config import ASSISTANT_NAME

# commands are refused until face unlock succeeds
_unlocked = False
# set by the wake word process, see run.py
_wake_event = None
# True while a command or reminder is running
_busy = False

# optional polite words before a command, e.g. "can you please open notepad"
POLITE = r"^(?:(?:hey|please|can you|could you)\s+)*"
OPEN_COMMAND = re.compile(POLITE + r"open\s+(.+)", re.IGNORECASE)
MESSAGE_COMMAND = re.compile(POLITE + r"send\s+(?:an?\s+)?(?:whatsapp\s+)?message\b", re.IGNORECASE)
CALL_COMMAND = re.compile(POLITE + r"(?:make\s+)?(?:an?\s+)?(?:(?:phone|voice|video|whatsapp)\s+)*call\b", re.IGNORECASE)


def set_unlocked(value):
    global _unlocked
    _unlocked = value


def is_unlocked():
    return _unlocked


def watch_wake_word(wake_event):
    """Start listening on the page whenever the wake word is heard."""
    global _wake_event
    _wake_event = wake_event
    while True:
        eel.sleep(0.2)
        if wake_event.is_set():
            wake_event.clear()
            if _unlocked:
                eel.wakeUp()


def watch_reminders():
    """Say reminders when they are due. They wait while Jarvis is locked or busy."""
    global _busy
    from backend.feature import conn, play_assistant_sound
    while True:
        eel.sleep(1)
        if not _unlocked or _busy:
            continue
        due = reminders.next_due(conn)
        if due is None:
            continue
        _busy = True
        worker.stop.clear()
        try:
            reminders.delete(conn, due[0])
            eel.showReminder(due[1])
            play_assistant_sound()
            speak(due[1])
        except worker.Stopped:
            pass
        except Exception as e:
            print(f"Reminder error: {e}")
        finally:
            _busy = False


@eel.expose
def stop_jarvis():
    if _busy:
        worker.stop.set()


def voice_names():
    voices = comtypes.client.CreateObject("SAPI.SpVoice").GetVoices()
    return [voices.Item(i).GetDescription() for i in range(voices.Count)]


def speak(text):
    text = str(text)
    worker.check_stop()
    eel.receiverText(text)
    eel.showJarvisMessage(text)
    voice = comtypes.client.CreateObject("SAPI.SpVoice")
    voices = voice.GetVoices()
    names = [voices.Item(i).GetDescription() for i in range(voices.Count)]
    chosen = settings.get("voice")
    if chosen in names:
        voice.Voice = voices.Item(names.index(chosen))
    elif len(names) > 1:
        voice.Voice = voices.Item(1)
    voice.Rate = 1
    voice.Speak(text, 1 | 16)  # in the background, as plain text
    while not voice.WaitUntilDone(10):
        if worker.stop.is_set():
            voice.Speak("", 1 | 2)  # drop the rest of the speech
            break
        eel.sleep(0.03)
    worker.check_stop()


def show_status(message):
    print(message)
    eel.showJarvisMessage(message)
    eel.sleep(0.05)  # let the message reach the screen before listening blocks


def takecommand():
    # wait for the start sound to end, so the microphone does not hear it
    while pygame.mixer.get_init() and pygame.mixer.music.get_busy():
        eel.sleep(0.05)

    try:
        show_status("Listening... speak now")
        audio = worker.run(_record)
        show_status("Recognizing...")
        query = worker.run(_recognize, audio)
        show_status("You said: " + query)
        return query
    except worker.Stopped:
        raise
    except sr.WaitTimeoutError:
        show_status("I didn't hear anything. Please check your microphone")
    except sr.UnknownValueError:
        show_status("I couldn't understand that. Please try again")
    except sr.RequestError as e:
        print(f"API error: {e}")
        show_status("Speech recognition needs an internet connection")
    except Exception as e:
        print(f"Error: {e}")
        show_status("Microphone problem. See the terminal for details")
    return None


def _record():
    recognizer = sr.Recognizer()
    # start sensitive and adapt while waiting. Measuring the room noise first
    # would lose anything said during that time.
    recognizer.energy_threshold = 200
    recognizer.pause_threshold = 1.0
    recognizer.phrase_threshold = 0.1  # keep short commands such as "call mom"
    with sr.Microphone() as source:
        read = source.stream.read

        def read_until_stopped(size):
            worker.check_stop()
            return read(size)

        source.stream.read = read_until_stopped
        return recognizer.listen(source, timeout=10, phrase_time_limit=10)


def _recognize(audio):
    return sr.Recognizer().recognize_google(audio, language=settings.get("language"))


def clean_query(query):
    # drop the assistant name when the command starts with it
    pattern = r"^\s*(?:hey\s+)?" + re.escape(ASSISTANT_NAME) + r"\b[\s,]*"
    return re.sub(pattern, "", query, flags=re.IGNORECASE).strip()


def run_command(query):
    from backend import feature

    query = clean_query(query)
    if not query:
        return

    spoken = re.sub(POLITE, "", query, flags=re.IGNORECASE)
    open_match = OPEN_COMMAND.match(query)
    is_message = MESSAGE_COMMAND.match(query)

    if reminders.START.match(spoken):
        feature.addReminder(spoken)
    elif reminders.LIST.match(spoken):
        feature.listReminders()
    elif reminders.CLEAR.match(spoken):
        feature.clearReminders()
    elif notes.LIST.match(spoken):
        feature.listNotes()
    elif notes.CLEAR.match(spoken):
        feature.clearNotes()
    elif notes.ADD.match(spoken):
        feature.addNote(notes.ADD.match(spoken).group(1))
    elif feature.controlComputer(spoken):
        pass
    elif web.SEARCH.match(spoken):
        feature.searchWeb(web.SEARCH.match(spoken).group(1))
    elif web.NEWS.match(spoken):
        show_status("Getting the news...")
        speak(worker.run(web.news, web.NEWS.match(spoken).group(1) or ""))
    elif open_match:
        feature.openCommand(open_match.group(1))
    elif is_message or CALL_COMMAND.match(query):
        phone, name = feature.findContact(query)
        if not phone:
            return
        message = ""
        if is_message:
            flag = "message"
            speak("What message to send?")
            message = takecommand()
            if not message:
                speak("I did not hear a message, so nothing was sent")
                return
        elif re.search(r"\bvideo\b", query, re.IGNORECASE):
            flag = "video call"
        else:
            flag = "call"
        feature.whatsApp(phone, message, flag, name)
    elif "youtube" in query.lower():
        feature.PlayYoutube(query)
    elif info.TIME.match(spoken):
        speak(info.tell_time())
    elif info.DATE.match(spoken):
        speak(info.tell_date())
    elif info.WEATHER.search(spoken):
        feature.tellWeather(spoken)
    else:
        feature.chatBot(query)


@eel.expose
def takeAllCommands(message=None):
    global _busy
    if not _unlocked:
        print("Command refused: Jarvis is locked.")
        return None
    while _busy:
        eel.sleep(0.1)  # let a reminder finish
    _busy = True
    worker.stop.clear()
    query = None
    try:
        query = takecommand() if message is None else message
        if query:
            eel.senderText(query)
            run_command(query)
    except worker.Stopped as e:
        show_status(str(e))
    except Exception as e:
        print(f"[Error]:{e}")
        eel.showJarvisMessage("Something went wrong.")
        speak("Something went wrong.")
    finally:
        _busy = False
        eel.ShowHood()
        # ignore a wake word heard while this command was running
        if _wake_event is not None:
            _wake_event.clear()
    return query
