import re

import eel
import pygame
import pyttsx3
import speech_recognition as sr

from backend.config import ASSISTANT_NAME, SPEECH_LANGUAGE

# commands are refused until face unlock succeeds
_unlocked = False
# set by the wake word process, see run.py
_wake_event = None

# optional polite words before a command, e.g. "can you please open notepad"
POLITE = r"^(?:(?:hey|please|can you|could you)\s+)*"
OPEN_COMMAND = re.compile(POLITE + r"open\s+(.+)", re.IGNORECASE)
MESSAGE_COMMAND = re.compile(POLITE + r"send\s+(?:an?\s+)?(?:whatsapp\s+)?message\b", re.IGNORECASE)
CALL_COMMAND = re.compile(POLITE + r"(?:make\s+)?(?:an?\s+)?(?:(?:phone|voice|video|whatsapp)\s+)*call\b", re.IGNORECASE)


def set_unlocked(value):
    global _unlocked
    _unlocked = value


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


def speak(text):
    text = str(text)
    engine = pyttsx3.init('sapi5')
    voices = engine.getProperty('voices')
    if voices:
        engine.setProperty('voice', voices[1].id if len(voices) > 1 else voices[0].id)
    engine.setProperty('rate', 174)
    engine.say(text)
    engine.runAndWait()
    eel.receiverText(text)


def show_status(message):
    print(message)
    eel.showJarvisMessage(message)
    eel.sleep(0.05)  # let the message reach the screen before listening blocks


def takecommand():
    # wait for the start sound to end, so the microphone does not hear it
    while pygame.mixer.get_init() and pygame.mixer.music.get_busy():
        eel.sleep(0.05)

    recognizer = sr.Recognizer()
    # start sensitive and adapt while waiting. Measuring the room noise first
    # would lose anything said during that time.
    recognizer.energy_threshold = 200
    recognizer.pause_threshold = 1.0
    recognizer.phrase_threshold = 0.1  # keep short commands such as "call mom"
    try:
        with sr.Microphone() as source:
            show_status("Listening... speak now")
            audio = recognizer.listen(source, timeout=10, phrase_time_limit=10)
        show_status("Recognizing...")
        query = recognizer.recognize_google(audio, language=SPEECH_LANGUAGE)
        show_status("You said: " + query)
        return query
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


def clean_query(query):
    # drop the assistant name when the command starts with it
    pattern = r"^\s*(?:hey\s+)?" + re.escape(ASSISTANT_NAME) + r"\b[\s,]*"
    return re.sub(pattern, "", query, flags=re.IGNORECASE).strip()


def run_command(query):
    from backend import feature

    query = clean_query(query)
    if not query:
        return

    open_match = OPEN_COMMAND.match(query)
    is_message = MESSAGE_COMMAND.match(query)

    if open_match:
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
    else:
        feature.chatBot(query)


@eel.expose
def takeAllCommands(message=None):
    if not _unlocked:
        print("Command refused: Jarvis is locked.")
        return None
    query = None
    try:
        query = takecommand() if message is None else message
        if query:
            eel.senderText(query)
            run_command(query)
    except Exception as e:
        print(f"[Error]:{e}")
        eel.showJarvisMessage("Something went wrong.")
        speak("Something went wrong.")
    finally:
        eel.ShowHood()
        # ignore a wake word heard while this command was running
        if _wake_event is not None:
            _wake_event.clear()
    return query
