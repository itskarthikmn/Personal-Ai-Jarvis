import os
import re
import struct
import time
import webbrowser
from urllib.parse import quote
import eel
from hugchat import hugchat 
import pvporcupine
import pyaudio
import pyautogui
import pywhatkit as kit
import pygame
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


# used to find the contact which we tell
def findContact(query):
    words_to_remove = [ASSISTANT_NAME, 'hey', 'please', 'can', 'could', 'you', 'make', 'a', 'an', 'to', 'on',
                       'phone', 'voice', 'video', 'call', 'send', 'message', 'whatsapp']
    name = remove_words(query, words_to_remove).strip().lower()
    if not name:
        speak('Please say the contact name')
        return None, None

    # an exact name wins over a partial match
    cursor.execute("SELECT name, Phone FROM contacts WHERE LOWER(name) LIKE ? ORDER BY LOWER(name) = ? DESC, name", ('%' + name + '%', name))
    result = cursor.fetchone()
    if result is None:
        speak(name + ' does not exist in contacts')
        return None, None

    phone = re.sub(r"[^\d+]", "", str(result[1]))
    if not phone.startswith('+'):
        phone = DEFAULT_COUNTRY_CODE + phone
    return phone, result[0]


def whatsApp(Phone, message, flag, name):
    

    if flag == 'message':
        target_tab = 21
        jarvis_message = "sending message to "+name

    elif flag == 'call':
        target_tab = 17
        message = ''
        jarvis_message = "calling to "+name

    else:
        target_tab = 11
        message = ''
        jarvis_message = "starting video call with "+name


    whatsapp_url = f"whatsapp://send?phone={Phone}&text={quote(message)}"

    # opened twice so the chat has focus once WhatsApp has finished loading
    os.startfile(whatsapp_url)
    time.sleep(5)
    os.startfile(whatsapp_url)

    pyautogui.hotkey('ctrl', 'f')

    for i in range(1, target_tab):
        pyautogui.hotkey('tab')

    pyautogui.hotkey('enter')
    speak(jarvis_message)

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
