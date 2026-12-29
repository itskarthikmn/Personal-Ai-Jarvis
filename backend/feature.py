import os
import re
import time
import webbrowser
from difflib import SequenceMatcher
import eel
import pywhatkit as kit
import pygame
from backend import command, computer, info, notes, reminders, settings, web, worker
from backend.command import speak
from backend.config import ASSISTANT_NAME, DEFAULT_COUNTRY_CODE
from backend.db import connect
from backend.helper import extract_yt_term, remove_words

# to define cursor
conn = connect()
cursor = conn.cursor()


@eel.expose
def play_assistant_sound():
    try:
        pygame.mixer.init()
        sound_file = r"frontend\assets\audio\start_sound.mp3"
        pygame.mixer.music.load(sound_file)
        pygame.mixer.music.play()
    except Exception as e:
        print(f"Error playing sound: {e}")

        
def openCommand(app_name):
    app_name = app_name.strip().rstrip(".?!")
    if not app_name:
        return

    cursor.execute('SELECT path FROM sys_command WHERE LOWER(name) = LOWER(?)', (app_name,))
    app = cursor.fetchone()
    cursor.execute('SELECT url FROM web_command WHERE LOWER(name) = LOWER(?)', (app_name,))
    site = cursor.fetchone()

    try:
        if app:
            os.startfile(app[0])
        elif site:
            webbrowser.open(site[0])
        elif re.fullmatch(r"[\w +-]+", app_name):
            # startfile opens one program by name and never runs it as a shell command
            os.startfile(app_name)
        else:
            speak("I can't open that")
            return
    except OSError as e:
        print(f"Could not open {app_name}: {e}")
        speak(app_name + " not found")
        return
    speak("Opening " + app_name)

def PlayYoutube(query):
    search_term = extract_yt_term(query)
    speak("Playing " + search_term + " on YouTube")
    kit.playonyt(search_term)

def similarContacts(name, contacts):
    """Contacts whose name contains, or sounds close to, the spoken name."""
    def score(contact):
        full = contact[0].lower()
        if name in full:
            return 1
        return max(SequenceMatcher(None, name, part).ratio() for part in [full] + full.split())

    matches = [(score(c), c) for c in contacts]
    matches = [m for m in matches if m[0] >= 0.6]
    matches.sort(key=lambda m: -m[0])
    return [c for _, c in matches[:3]]


def confirm(question):
    speak(question + " Say yes or no")
    answer = (command.takecommand() or "").lower()
    words = set(re.findall(r"[a-z]+", answer))
    yes = bool(words & {"yes", "yeah", "yep", "correct", "haan"})
    no = bool(words & {"no", "not", "nope", "don"})
    return yes if yes != no else None  # None when there is no clear answer


# used to find the contact which we tell
def findContact(query):
    words_to_remove = [ASSISTANT_NAME, 'hey', 'please', 'can', 'could', 'you', 'make', 'a', 'an', 'to', 'on',
                       'phone', 'voice', 'video', 'call', 'send', 'message', 'whatsapp']
    name = remove_words(query, words_to_remove).strip().lower()
    if not name:
        speak('Please say the contact name')
        return None, None

    cursor.execute("SELECT name, Phone FROM contacts WHERE name <> '' ORDER BY name")
    contacts = cursor.fetchall()
    exact = [c for c in contacts if c[0].lower() == name]
    if len(exact) == 1:
        chosen = exact[0]
    else:
        # never contact someone on a guess: ask first
        similar = similarContacts(name, contacts)
        if not similar:
            speak(name + ' does not exist in contacts')
            return None, None
        chosen = None
        for contact in similar:
            label = contact[0]
            if len(exact) > 1:
                label += ", number ending " + " ".join(str(contact[1])[-4:])
            answer = confirm(f"Did you mean {label}?")
            if answer:
                chosen = contact
            if answer is not False:
                break
        if chosen is None:
            speak("Okay, I did not contact anyone")
            return None, None

    phone = re.sub(r"[^\d+]", "", str(chosen[1]))
    if not phone.startswith('+'):
        phone = DEFAULT_COUNTRY_CODE + phone
    return phone, chosen[0]


def whatsApp(Phone, message, flag, name):
    from backend import whatsapp
    try:
        if flag == 'message':
            speak("Sending message to " + name)
            worker.run(whatsapp.send_message, Phone, message)
            speak("Message sent to " + name)
        else:
            speak(f"Starting {flag} with {name}")
            worker.run(whatsapp.start_call, Phone, flag)
    except worker.Stopped:
        raise worker.Stopped("Stopped. Please check WhatsApp")
    except whatsapp.WhatsAppError as e:
        speak(e)

def addReminder(query):
    what, when = reminders.parse(query)
    if when is None:
        speak("Please say a time that is still to come, for example: remind me at 6 pm to call mom")
        return
    reminders.add(conn, what, when)
    if what == "Alarm":
        speak("Alarm set for " + reminders.describe(when))
    else:
        speak(f"Okay, I will remind you at {reminders.describe(when)}: {what}")


def listReminders():
    items = reminders.upcoming(conn)
    if not items:
        speak("You have no reminders")
        return
    speak(". ".join(f"{what}, {reminders.describe(when)}" for _, what, when in items[:5]))


def clearReminders():
    count = len(reminders.upcoming(conn))
    if not count:
        speak("You have no reminders")
    elif confirm(f"Delete all {count} reminders?"):
        reminders.delete(conn)
        speak("Your reminders are deleted")
    else:
        speak("Okay, I kept them")


def addNote(text):
    text = text.strip()
    if not text:
        speak("What should I write down?")
        text = command.takecommand()
        if not text:
            speak("I did not hear a note")
            return
    notes.add(conn, text)
    speak("Noted: " + text)


def listNotes():
    items = notes.all_notes(conn)
    if not items:
        speak("You have no notes")
        return
    speak(". ".join(text for _, text, _ in items[:5]))


def clearNotes():
    count = len(notes.all_notes(conn))
    if not count:
        speak("You have no notes")
    elif confirm(f"Delete all {count} notes?"):
        notes.delete(conn)
        speak("Your notes are deleted")
    else:
        speak("Okay, I kept them")


def searchWeb(text):
    text, address = web.search_url(text)
    speak("Searching for " + text)
    webbrowser.open(address)


def controlComputer(query):
    """Run a computer command. Return False if the query is not one."""
    if computer.CANCEL.match(query):
        speak("Cancelled" if computer.cancel_shutdown() else "No shutdown was planned")
    elif computer.SHUTDOWN.match(query) or computer.RESTART.match(query):
        restart = bool(computer.RESTART.match(query))
        name = "restart" if restart else "shut down"
        if confirm(f"Do you want to {name} this computer?"):
            computer.shutdown(restart)
            speak(f"Your computer will {name} in {computer.SHUTDOWN_DELAY} seconds. Say cancel shutdown to stop it")
        else:
            speak(f"Okay, I will not {name}")
    elif computer.LOCK.match(query):
        speak("Locking the screen")
        computer.lock()
    elif computer.SCREENSHOT.match(query):
        computer.screenshot()
        speak("Screenshot saved in your Pictures folder, inside Jarvis")
    elif computer.MUTE.match(query):
        speak("Muting")
        computer.set_mute(True)
    elif computer.UNMUTE.match(query):
        computer.set_mute(False)
        speak("Sound is on")
    else:
        answer = worker.run(computer.change_level, query)
        if answer is None:
            return False
        speak(answer)
    return True


def tellWeather(query):
    city = info.weather_city(query) or settings.get("city")
    if not city:
        speak("Which city? Say weather in, and the city name, or set your city in settings")
        return
    command.show_status("Checking the weather...")
    speak(worker.run(info.weather, city, "tomorrow" in query.lower()))


def chatBot(query):
    from backend import chat
    if not chat.is_ready():
        speak("AI chat is not set up yet. Please run the model setup in the README")
        return None
    command.show_status("Thinking...")
    response = worker.run(chat.ask, query)
    speak(response)
    return response

# this is for feature.py
import eel

def faceRecognition():
    eel.showJarvisMessage("Recognizing Face...")
    # your face recognition logic...
    eel.showJarvisMessage("Face Match Found")
    # after success
    eel.showJarvisMessage("Access Granted")
