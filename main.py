import eel
from backend.auth import recoganize
from backend.feature import *
from backend.command import set_unlocked, speak, watch_wake_word

def start(wake_event=None):
    eel.init("frontend")
    if wake_event is not None:
        eel.spawn(watch_wake_word, wake_event)
    play_assistant_sound()

    def ask_for_blink():
        eel.showJarvisMessage("Now blink your eyes")
        eel.sleep(0.05)

    @eel.expose
    def init():
        set_unlocked(False)
        eel.hideLoader()
        eel.showJarvisMessage("Welcome to Jarvis")
        speak("Welcome to Jarvis")

        eel.showJarvisMessage("Ready for Face Authentication")
        speak("Ready for Face Authentication")

        eel.showJarvisMessage("Recognizing Face…")
        try:
            flag = recoganize.AuthenticateFace(ask_for_blink)
        except Exception as e:
            print(f"Face unlock error: {e}")
            message = str(e) if isinstance(e, RuntimeError) else "Face unlock failed"
            eel.showJarvisMessage(message)
            speak(message)
            eel.showRetry()
            return

        if flag == 1:
            set_unlocked(True)
            eel.showJarvisMessage("Face Match Found")
            speak("Face recognized successfully")
            eel.hideFaceAuth()
            eel.hideFaceAuthSuccess()

            eel.showJarvisMessage("Access Granted")
            speak("Welcome to Your Assistant")
            eel.hideStart()
            play_assistant_sound()
        else:
            eel.showJarvisMessage("Face not recognized. Please try again")
            speak("Face not recognized. Please try again")
            eel.showRetry()

    eel.start("index.html", mode='chrome', size=(900, 700))

