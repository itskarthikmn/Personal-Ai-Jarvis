import re

import eel
import pyttsx3
import speech_recognition as sr

from backend.config import ASSISTANT_NAME

# commands are refused until face unlock succeeds
_unlocked = False

# optional polite words before a command, e.g. "can you please open notepad"
POLITE = r"^(?:(?:hey|please|can you|could you)\s+)*"
OPEN_COMMAND = re.compile(POLITE + r"open\s+(.+)", re.IGNORECASE)
MESSAGE_COMMAND = re.compile(POLITE + r"send\s+(?:an?\s+)?(?:whatsapp\s+)?message\b", re.IGNORECASE)
CALL_COMMAND = re.compile(POLITE + r"(?:make\s+)?(?:an?\s+)?(?:(?:phone|voice|video|whatsapp)\s+)*call\b", re.IGNORECASE)


def set_unlocked(value):
    global _unlocked
    _unlocked = value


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


def takecommand():
    recognizer = sr.Recognizer()
    try:
        with sr.Microphone() as source:
            print("Listening...")
            recognizer.adjust_for_ambient_noise(source)
            audio = recognizer.listen(source, 10, 8)
        print("Recognizing...")
        query = recognizer.recognize_google(audio, language="en-US")
        print(f"User said: {query}")
        return query
    except sr.UnknownValueError:
        print("Could not understand the audio.")
    except sr.RequestError as e:
        print(f"API error: {e}")
    except Exception as e:
        print(f"Error: {e}")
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
        else:
            eel.showJarvisMessage("Sorry, I didn't catch that.")
    except Exception as e:
        print(f"[Error]:{e}")
        eel.showJarvisMessage("Something went wrong.")
        speak("Something went wrong.")
    finally:
        eel.ShowHood()
    return query
