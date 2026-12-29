import os
import re
import struct
import time
import webbrowser
from difflib import SequenceMatcher
import eel
from hugchat import hugchat 
import pvporcupine
import pyaudio
import pyautogui
import pywhatkit as kit
import pygame
from backend import command
from backend.command import speak
from backend.config import ASSISTANT_NAME, COOKIE_PATH, DEFAULT_COUNTRY_CODE, PORCUPINE_ACCESS_KEY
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

def hotword():
    if not PORCUPINE_ACCESS_KEY:
        print("Wake word is off: set PORCUPINE_ACCESS_KEY to turn it on (see README).")
        return
    porcupine=None
    paud=None
    audio_stream=None
    try:      
        # pre trained keywords    
        porcupine=pvporcupine.create(access_key=PORCUPINE_ACCESS_KEY, keywords=["jarvis","alexa"]) 
        paud=pyaudio.PyAudio()
        audio_stream=paud.open(rate=porcupine.sample_rate,channels=1,format=pyaudio.paInt16,input=True,frames_per_buffer=porcupine.frame_length)
        
        print("[Listening for hotword: 'jarvis' or 'alexa']")
        # loop for streaming
        while True:
            keyword=audio_stream.read(porcupine.frame_length)
            keyword=struct.unpack_from("h"*porcupine.frame_length,keyword)

            # processing keyword comes from mic 
            keyword_index=porcupine.process(keyword)

            # checking first keyword detetcted for not
            if keyword_index>=0:
                print("hotword detected")

                # pressing shorcut key ctrl+k
                pyautogui.hotkey("ctrl", "k")
                time.sleep(2)
    except Exception as e:
        print(f"Wake word stopped: {e}")
    finally:
        if porcupine is not None:
            porcupine.delete()
        if audio_stream is not None:
            audio_stream.close()
        if paud is not None:
            paud.terminate()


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
            whatsapp.send_message(Phone, message)
            speak("Message sent to " + name)
        else:
            speak(f"Starting {flag} with {name}")
            whatsapp.start_call(Phone, flag)
    except whatsapp.WhatsAppError as e:
        speak(e)

def chatBot(query):
    if not os.path.exists(COOKIE_PATH):
        speak("AI chat is not set up yet. Please add the cookie file.")
        return None
    user_input = query.lower()
    chatbot = hugchat.ChatBot(cookie_path=COOKIE_PATH)
    id = chatbot.new_conversation()
    chatbot.change_conversation(id)
    response =  chatbot.chat(user_input)
    print(response)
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
